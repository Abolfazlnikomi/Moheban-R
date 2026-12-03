from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from site_ui.jalali import jalali_display

from .access import can_write_experiences, experience_access
from .forms import ExperienceAccessForm, ExperienceFilter, ExperienceForm
from .media import experience_file_response
from .models import Experience, ExperienceAccess, Subgroup


def private_experience_view(view):
    @never_cache
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        scopes = experience_access(request)
        if scopes is None:
            raise PermissionDenied
        return view(request, scopes, *args, **kwargs)
    return wrapped


def render_experience(request, template, **context):
    from workspace.registry import workspace_navigation

    return render(request, f'experience_writing/{template}.html', {**workspace_navigation(request), **context})


def visible_experiences(scopes):
    return Experience.objects.filter(subgroup__scope__in=scopes).select_related('subgroup__scope', 'author')


def has_writable_scope(request, scopes):
    return can_write_experiences(request) and Subgroup.objects.filter(scope__in=scopes).exists()


@private_experience_view
@require_safe
def index(request, scopes):
    search = ExperienceFilter(request.GET, scopes=scopes)
    items = visible_experiences(scopes)
    if search.is_valid():
        if query := search.cleaned_data['q']:
            items = items.filter(Q(title__icontains=query) | Q(body__icontains=query))
        if scope := search.cleaned_data['scope']:
            items = items.filter(subgroup__scope=scope)
    else:
        items = items.none()
    page = Paginator(items, 20).get_page(request.GET.get('page'))
    for item in page:
        item.display_date = jalali_display(item.happened_on or timezone.localtime(item.recorded_at).date())
    return render_experience(
        request, 'index', page=page, scopes=scopes, search=search,
        filtered=bool(request.GET.get('q') or request.GET.get('scope')),
        can_record=has_writable_scope(request, scopes),
        has_subgroups=Subgroup.objects.filter(scope__in=scopes).exists(),
    )


@private_experience_view
@require_http_methods(('GET', 'HEAD', 'POST'))
def create(request, scopes):
    if not has_writable_scope(request, scopes):
        raise PermissionDenied
    bound = request.method == 'POST'
    form = ExperienceForm(request.POST if bound else None, request.FILES if bound else None, scopes=scopes)
    if bound and form.is_valid():
        experience = form.save(commit=False)
        experience.author = request.user
        experience.save()
        return redirect('experience_writing:detail', pk=experience.pk)
    return render_experience(request, 'form', form=form)


@private_experience_view
@require_safe
def detail(request, scopes, pk):
    experience = get_object_or_404(visible_experiences(scopes), pk=pk)
    return render_experience(
        request, 'detail', experience=experience, can_edit=can_edit_experience(request, experience),
        recorded_shamsi=jalali_display(timezone.localtime(experience.recorded_at).date()),
        happened_shamsi=jalali_display(experience.happened_on),
    )


def can_edit_experience(request, experience):
    return can_write_experiences(request) and (
        request.user.is_superuser or experience.author_id == request.user.pk
    )


@private_experience_view
@require_http_methods(('GET', 'HEAD', 'POST'))
@transaction.atomic
def edit(request, scopes, pk):
    bound = request.method == 'POST'
    queryset = visible_experiences(scopes)
    if bound:
        queryset = queryset.select_related(None).select_for_update()
    experience = get_object_or_404(queryset, pk=pk)
    if not can_edit_experience(request, experience):
        raise PermissionDenied
    previous_files = {field: getattr(experience, field) for field in ('photo', 'video')}
    form = ExperienceForm(request.POST if bound else None, request.FILES if bound else None,
                          instance=experience, scopes=scopes)
    if bound and form.is_valid():
        form.save()
        for field, previous in previous_files.items():
            if previous and previous.name != getattr(experience, field).name:
                transaction.on_commit(lambda previous=previous: previous.storage.delete(previous.name), robust=True)
        messages.success(request, 'تغییرات تجربه ذخیره شد.')
        return redirect('experience_writing:detail', pk=pk)
    return render_experience(request, 'form', form=form, experience=experience)


@private_experience_view
@require_safe
def media(request, scopes, pk, kind):
    experience = get_object_or_404(visible_experiences(scopes), pk=pk)
    file = experience.photo if kind == 'photo' else experience.video
    if not file:
        raise Http404
    return experience_file_response(request, file, kind)


def grantable_users(request):
    if not request.user.is_superuser or not request.user.is_active:
        raise PermissionDenied
    return get_user_model().objects.filter(is_superuser=False)


@private_experience_view
@require_safe
def access_list(request, scopes):
    users = grantable_users(request).select_related('experience_access').order_by('username', 'pk')
    query = request.GET.get('q', '').strip()[:150]
    if query:
        users = users.filter(Q(username__icontains=query) | Q(first_name__icontains=query) |
                             Q(last_name__icontains=query))
    page = Paginator(users, 25).get_page(request.GET.get('page'))
    return render_experience(request, 'access_list', page=page, query=query)


@private_experience_view
@require_http_methods(('GET', 'HEAD', 'POST'))
@transaction.atomic
def access_edit(request, scopes, user_pk):
    users = grantable_users(request)
    if request.method == 'POST':
        users = users.select_for_update()
    target = get_object_or_404(users, pk=user_pk)
    grant = ExperienceAccess.objects.filter(user=target).first() or ExperienceAccess(user=target)
    bound = request.method == 'POST'
    form = ExperienceAccessForm(request.POST if bound else None, instance=grant)
    if bound and form.is_valid():
        form.save()
        messages.success(request, 'دسترسی تجربه‌نگاری ذخیره شد.')
        return redirect('experience_writing:access_list')
    return render_experience(request, 'access_edit', form=form, target=target)
