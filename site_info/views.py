from pathlib import Path

from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe

from .models import FooterSettings, LOGO_TYPES


@require_safe
def logo(request):
    settings = FooterSettings.objects.filter(pk=1).only('logo').first()
    if not settings or not settings.logo:
        raise Http404
    content_type = LOGO_TYPES.get(Path(settings.logo.name).suffix.lower())
    if not content_type:
        raise Http404
    try:
        stream = settings.logo.open('rb')
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(stream, content_type=content_type)
    response['Cache-Control'] = 'public, no-cache'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
