
from urllib.parse import urlsplit

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from reports_media.assets import extension, format_for
from reports_media.views import serve_asset

from .models import Audio


AUDIO_TYPES = {
    '.aac': 'audio/aac', '.flac': 'audio/flac', '.m4a': 'audio/mp4',
    '.oga': 'audio/ogg', '.opus': 'audio/ogg',
}


def published_audios():
    return Audio.objects.filter(
        Q(publish_at__isnull=True) |
        Q(publish_at__lte=timezone.now()),
        is_public=True,
    )


def external_audio(url):
    try:
        parsed = urlsplit(url or '')
    except ValueError:
        return '', False
    if parsed.scheme not in ('https', 'http') or not parsed.hostname:
        return '', False
    playable = format_for(parsed.path)[0] == 'audio' or extension(parsed.path) in AUDIO_TYPES
    return url, playable


@require_safe
@never_cache
def audio_list(request):
    audios = published_audios()
    categories = dict(Audio.CATEGORY_CHOICES)
    category = request.GET.get('category', '')
    if category in categories:
        audios = audios.filter(category=category)
    else:
        category = ''
    page = Paginator(audios.order_by('-event_date', '-created_at', '-pk'), 12).get_page(request.GET.get('page'))
    return render(request, 'audios/audio_list.html', {
        'page': page,
        'tracks': [(audio, *external_audio(audio.external_url)) for audio in page],
        'categories': Audio.CATEGORY_CHOICES,
        'category': category,
    })


@require_safe
@never_cache
def audio_file(request, pk):
    user = request.user
    can_preview = user.is_active and user.is_staff and (
        user.has_perm('audios.view_audio') or user.has_perm('audios.change_audio')
    )
    audio = get_object_or_404(Audio.objects.all() if can_preview else published_audios(), pk=pk)
    return serve_asset(request, audio.audio_file, mime_override=AUDIO_TYPES.get(extension(audio.audio_file.name or '')))
