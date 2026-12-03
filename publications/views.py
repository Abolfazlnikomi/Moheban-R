from datetime import datetime

import jdatetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from dorm_heiat.unit_filter import unit_filter
from site_ui.jalali import jalali_display

from .forms import CommentForm, RatingForm
from .models import Article, ArticleRating, ArticleTag, MagazineProfile, NewsletterSubscription, Publication

DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')

def magazine(request, template, **kwargs):
    profile = MagazineProfile.objects.filter(pk=1).first() or MagazineProfile()
    return render(request, f'publications/{template}.html', {
        'profile': profile, 'label': profile.name, 'scope': unit_filter(request), **kwargs,
    })


def issue_date(item):
    return jalali_display(timezone.localtime(item.published_at).date())


def visible_issue(pk):
    return get_object_or_404(Publication.visible().prefetch_related('units__parent', 'units__unit_type'), pk=pk)


@require_safe
def publication_list(request):
    scope = unit_filter(request)
    issues = scope.apply(Publication.visible())
    years = sorted({int(jalali_display(timezone.localtime(value).date()).split('/')[0])
                    for value in issues.values_list('published_at', flat=True)}, reverse=True)
    selected_year = request.GET.get('year', '').translate(DIGITS)
    year = next((value for value in years if str(value) == selected_year), None)
    if year:
        start = jdatetime.date(year, 1, 1).togregorian()
        end = jdatetime.date(year + 1, 1, 1).togregorian()
        issues = issues.filter(published_at__gte=timezone.make_aware(datetime.combine(start, datetime.min.time())),
                               published_at__lt=timezone.make_aware(datetime.combine(end, datetime.min.time())))
    number = request.GET.get('number', '').strip().translate(DIGITS)
    if number:
        issues = (issues.filter(number=int(number)) if len(number) <= 10 and number.isascii()
                  and number.isdigit() else issues.none())
    page = Paginator(issues, 12).get_page(request.GET.get('page'))
    for item in page:
        item.shamsi_date = issue_date(item)
    return magazine(request, 'list', page=page, years=years, year=year, number=number[:10])


@require_safe
def publication_detail(request, pk):
    item = visible_issue(pk)
    return magazine(request, 'detail', item=item, shamsi_date=issue_date(item),
                    articles=item.articles.filter(published=True).select_related('category'))


@require_safe
def about(request):
    return magazine(request, 'about')


@require_safe
def pdf(request, pk):
    item = visible_issue(pk)
    if not item.pdf:
        raise Http404
    try:
        stream = item.pdf.open('rb')
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(stream, content_type='application/pdf', as_attachment=True,
                            filename=f'publication-{item.number or item.pk}.pdf')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@require_safe
def articles(request):
    scope = unit_filter(request)
    visible = Article.visible().filter(issue__in=scope.apply(Publication.visible()))
    tags = ArticleTag.objects.filter(articles__in=visible).distinct()
    tag = request.GET.get('tag', '').strip()[:80]
    query = request.GET.get('q', '').strip()[:150]
    if tag:
        visible = visible.filter(tags__name=tag)
    if query:
        visible = visible.filter(Q(title__icontains=query) | Q(summary__icontains=query) |
                                 Q(body__icontains=query) | Q(author__icontains=query))
    return magazine(request, 'articles', page=Paginator(visible.select_related('issue', 'category'), 15)
                    .get_page(request.GET.get('page')), tags=tags, tag=tag, query=query)


def visible_article(pk, article_pk):
    return get_object_or_404(Article.visible().select_related('issue', 'category').prefetch_related('tags'),
                             issue_id=pk, pk=article_pk)


def article_page(request, item, *, comment=None, rating=None):
    comments = item.comments.filter(approved=True).select_related('author')
    score = item.ratings.filter(user=request.user).values_list('score', flat=True).first() if (
        request.user.is_authenticated
    ) else None
    return magazine(request, 'article', item=item,
                    comments=Paginator(comments, 20).get_page(request.GET.get('page')),
                    scores=item.ratings.aggregate(average=Avg('score'), count=Count('pk')),
                    comment_form=comment if comment is not None else CommentForm(),
                    rating_form=rating if rating is not None else RatingForm(initial={'score': score}),
                    canonical=request.build_absolute_uri(item.get_absolute_url()))


@require_safe
def article(request, pk, article_pk):
    return article_page(request, visible_article(pk, article_pk))


@login_required
@require_POST
def comment(request, pk, article_pk):
    item = visible_article(pk, article_pk)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return article_page(request, item, comment=form)
    note = form.save(commit=False)
    note.article = item
    note.author = request.user
    note.save()
    messages.success(request, 'نظر ثبت شد و پس از تأیید نمایش داده می‌شود.')
    return redirect(item)


@login_required
@require_POST
def rate(request, pk, article_pk):
    item = visible_article(pk, article_pk)
    form = RatingForm(request.POST)
    if not form.is_valid():
        return article_page(request, item, rating=form)
    ArticleRating.objects.update_or_create(article=item, user=request.user,
                                           defaults={'score': form.cleaned_data['score']})
    messages.success(request, 'امتیاز شما ذخیره شد.')
    return redirect(item)


@require_safe
def newsletter(request):
    subscribed = request.user.is_authenticated and NewsletterSubscription.objects.filter(user=request.user).exists()
    return magazine(request, 'newsletter', subscribed=subscribed)


@login_required
@require_POST
def subscription(request):
    if request.POST.get('action') == 'leave':
        NewsletterSubscription.objects.filter(user=request.user).delete()
        messages.success(request, 'عضویت در خبرنامه لغو شد.')
    elif request.POST.get('action') == 'join' and request.user.email:
        NewsletterSubscription.objects.get_or_create(user=request.user)
        messages.success(request, 'عضویت در خبرنامه ثبت شد.')
    else:
        messages.error(request, 'برای عضویت، حساب شما باید ایمیل داشته باشد.')
    return redirect('publications:newsletter')
