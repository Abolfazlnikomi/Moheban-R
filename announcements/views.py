from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from dorm_heiat.unit_filter import unit_filter
from night_gatherings.models import Gathering
from reports_media.assets import attachment_items, extension
from reports_media.views import serve_asset
from site_info.features import get_features

from .models import Announcement, AnnouncementAttachment, AnnouncementImage


def _can_preview(request):
    user = request.user
    return (
        user.is_active
        and user.is_staff
        and (
            user.has_perm('announcements.view_announcement')
            or user.has_perm('announcements.change_announcement')
        )
    )


@never_cache
@require_safe
def listing(request, archived=False):
    now = timezone.now()
    scope = unit_filter(request)

    entries = scope.apply(Announcement.visible(now)).order_by(
        '-published_at', '-pk',
    )
    recent_ids = list(entries.values_list('pk', flat=True)[:12])

    if archived:
        shown = entries.exclude(pk__in=recent_ids)
    else:
        shown = entries.filter(pk__in=recent_ids)

    page = Paginator(shown, 12).get_page(request.GET.get('page'))
    return render(request, 'announcements/list.html', {
        'scope': scope,
        'page': page,
        'archived': archived,
    })


@never_cache
@require_safe
def detail(request, pk):
    item = get_object_or_404(
        Announcement.visible().prefetch_related(
            'images', 'attachments', 'units__parent', 'units__unit_type',
        ),
        pk=pk,
    )
    gathering = (
        Gathering.visible().filter(pk=item.gathering_id).first()
        if item.gathering_id and get_features(request).gatherings else None
    )
    attachments = attachment_items(item.attachments.all(), 'announcements:file')
    if item.video:
        attachments.insert(0, {
            'caption': 'ویدئوی اطلاعیه',
            'sources': [{'kind': 'video', 'url': reverse('announcements:video', args=[item.pk]), 'uploaded': True}],
        })
    return render(request, 'announcements/detail.html', {
        'item': item,
        'gathering': gathering,
        'items': attachments,
        'scope': unit_filter(request),
    })


@never_cache
@require_safe
def image(request, pk):
    images = AnnouncementImage.objects.all()

    if not _can_preview(request):
        images = images.filter(
            announcement__in=Announcement.visible()
        )

    image_obj = get_object_or_404(images, pk=pk)
    return serve_asset(request, image_obj.file)


@never_cache
@require_safe
def cover(request, pk):
    announcements = (
        Announcement.objects.all()
        if _can_preview(request)
        else Announcement.visible()
    )
    item = get_object_or_404(announcements, pk=pk)

    if not item.cover:
        raise Http404('این اطلاعیه عکس شاخص ندارد.')

    return serve_asset(request, item.cover)


@never_cache
@require_safe
def video(request, pk):
    announcements = Announcement.objects.all() if _can_preview(request) else Announcement.visible()
    file = get_object_or_404(announcements, pk=pk).video
    return serve_asset(request, file, mime_override='video/ogg' if extension(file.name or '') == '.ogg' else None)


@never_cache
@require_safe
def attachment(request, pk):
    files = AnnouncementAttachment.objects.all()
    if not (_can_preview(request) and any(
        request.user.has_perm(f'announcements.{action}_announcementattachment') for action in ('view', 'change')
    )):
        files = files.filter(announcement__in=Announcement.visible())
    return serve_asset(request, get_object_or_404(files, pk=pk).file)
