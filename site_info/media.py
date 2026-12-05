from pathlib import Path

from django.http import Http404
from django.utils._os import safe_join
from django.views.static import serve

from .features import get_features


def serve_development_media(request, path, document_root):
    root = Path(document_root).resolve()
    target = Path(safe_join(root, path)).resolve()
    if not target.is_relative_to(root):
        raise Http404
    parts = target.relative_to(root).parts
    directory = parts[0].casefold().rstrip(' .') if parts else ''
    if directory in {'announcements', 'reports_media', 'night_gatherings', 'campaign_banners', 'audios'}:
        raise Http404
    if directory == 'donations' and not get_features(request).donations:
        raise Http404
    return serve(request, path, document_root=document_root)
