from datetime import timedelta
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Audio


class AudioArchiveTests(TestCase):
    def test_archive_renders_empty_and_filters_scheduled_private_and_unselected_items(self):
        url = reverse('audios:audio_list')
        self.assertContains(self.client.get(url), 'هنوز فایل صوتی')
        defaults = {'event_date': timezone.localdate(), 'external_url': 'https://example.com/track.mp3'}
        Audio.objects.create(title='Selected track', category='speech', **defaults)
        Audio.objects.create(title='Other track', category='shoor', **defaults)
        Audio.objects.create(title='Private track', category='speech', is_public=False, **defaults)
        Audio.objects.create(
            title='Scheduled track', category='speech', publish_at=timezone.now() + timedelta(days=1), **defaults,
        )
        response = self.client.get(url, {'category': 'speech'})
        self.assertContains(response, 'Selected track')
        self.assertContains(response, '<audio controls preload="none" src="https://example.com/track.mp3"')
        for title in ('Other track', 'Private track', 'Scheduled track'):
            self.assertNotContains(response, title)

    def test_uploaded_audio_streams_and_nonpublic_file_is_blocked(self):
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            track = Audio.objects.create(
                title='Uploaded track', category='speech', event_date=timezone.localdate(),
                audio_file=SimpleUploadedFile('voice.m4a', b'123456789'),
            )
            url = reverse('audios:file', args=[track.pk])
            self.assertContains(self.client.get(reverse('audios:audio_list')), url)
            response = self.client.get(url, headers={'Range': 'bytes=2-4'})
            try:
                self.assertEqual(response.status_code, 206)
                self.assertEqual(response['Content-Type'], 'audio/mp4')
                self.assertEqual(b''.join(response.streaming_content), b'345')
            finally:
                response.close()
            Audio.objects.filter(pk=track.pk).update(is_public=False)
            self.assertEqual(self.client.get(url).status_code, 404)
