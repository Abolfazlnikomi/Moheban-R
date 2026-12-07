
from django.shortcuts import render
from django.db.models import Q
from django.utils import timezone

from .models import Audio


def audio_list(request):
    audios = Audio.objects.filter(
        Q(publish_at__isnull=True) |
        Q(publish_at__lte=timezone.now()),
        is_public=True
    )

    return render(request, 'audios/audio_list.html', {
        'audios': audios
    })
