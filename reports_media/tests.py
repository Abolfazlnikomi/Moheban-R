from datetime import date
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from site_info.models import SiteFeatures

from .models import Category, MediaFile, MediaPost


class ReportAttachmentTests(TestCase):
    def test_uploaded_and_linked_media_display_together_and_private_files_do_not_leak(self):
        report = MediaPost.objects.create(
            title='Event report', event_date=date.today(), category=Category.objects.create(name='Events'),
            status=MediaPost.Status.PUBLISHED,
        )
        editor = User.objects.create_superuser(username='admin')
        add_url = reverse('staff_panel:reports_media_mediafile_add', args=[report.pk])
        payload = b'ID3' + bytes(range(32))
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            self.client.force_login(editor)
            response = self.client.post(add_url, {
                'caption': 'Audio and linked video', 'order': 0,
                'file': SimpleUploadedFile('clip.mp3', payload),
                'embed': 'https://www.aparat.com/v/a1B2',
            })
            self.assertEqual(response.status_code, 302)
            media = MediaFile.objects.get()
            file_url = reverse('reports_media:file', args=[media.pk])
            private = report.attachments.create(file=media.file.name, private=True, caption='Private caption')
            private_url = reverse('reports_media:file', args=[private.pk])
            self.client.logout()
            detail = self.client.get(report.get_absolute_url())
            self.assertContains(detail, 'Audio and linked video')
            self.assertContains(detail, f'<audio src="{file_url}"')
            self.assertContains(detail, 'https://www.aparat.com/video/video/embed/videohash/a1B2/vt/frame')
            self.assertNotContains(detail, 'Private caption')
            self.assertEqual(self.client.get(private_url).status_code, 404)
            ranged = self.client.get(file_url, headers={'Range': 'bytes=1-5'})
            self.assertEqual(ranged.status_code, 206)
            self.assertEqual(ranged['Content-Range'], f'bytes 1-5/{len(payload)}')
            self.assertEqual(b''.join(ranged.streaming_content), payload[1:6])
            ranged.close()
            SiteFeatures.objects.filter(pk=1).update(reports=False)
            self.assertEqual(self.client.get(file_url).status_code, 404)
            self.assertNotContains(self.client.get(reverse('home')), reverse('reports_media:archive'))
