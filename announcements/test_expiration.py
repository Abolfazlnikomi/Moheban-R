from datetime import timedelta
from io import StringIO
from tempfile import TemporaryDirectory

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from reports_media.models import Category, MediaPost

from .models import Announcement


class ContentExpirationTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.published_at = self.now - timedelta(days=30)
        self.category = Category.objects.create(name='Events')

    def report(self, **overrides):
        values = {
            'title': 'Report', 'event_date': timezone.localdate(), 'category': self.category,
            'status': MediaPost.Status.PUBLISHED, 'published_at': self.published_at,
        }
        return MediaPost.objects.create(**(values | overrides))

    def test_expired_records_and_their_media_are_hidden_before_cleanup(self):
        expired = self.now - timedelta(seconds=1)
        notice = Announcement.objects.create(
            title='Expired notice', published=True, published_at=self.published_at, expires_at=expired,
        )
        report = self.report(
            title='Expired report', expires_at=expired, status=MediaPost.Status.ARCHIVED, show_in_archive=True,
        )
        attachment = report.attachments.create(file='reports_media/expired.mp3')
        self.assertNotContains(self.client.get(reverse('home')), notice.title)
        self.assertNotContains(self.client.get(reverse('announcements:archive')), notice.title)
        self.assertNotContains(self.client.get(reverse('reports_media:archive')), report.title)
        for url in (
            notice.get_absolute_url(), report.get_absolute_url(), reverse('reports_media:file', args=[attachment.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertTrue(Announcement.objects.filter(pk=notice.pk).exists())
        self.assertTrue(MediaPost.objects.filter(pk=report.pk).exists())

    def test_cleanup_explicit_expirations_preserves_old_content_and_shared_files(self):
        expired = self.now - timedelta(seconds=1)
        future = self.now + timedelta(days=3)
        with TemporaryDirectory() as directory, self.settings(MEDIA_ROOT=directory):
            notice = Announcement.objects.create(
                title='Expired', published=True, published_at=self.published_at, expires_at=expired,
            )
            old = Announcement.objects.create(title='No expiration', published=True, published_at=self.published_at)
            report = self.report(expires_at=expired)
            preserved = self.report(expires_at=future)
            shared = report.attachments.create(file=SimpleUploadedFile('shared.mp3', b'ID3'))
            preserved.attachments.create(file=shared.file.name)
            uploaded = notice.attachments.create(file=SimpleUploadedFile('expired.pdf', b'%PDF-1.4'))
            output = StringIO()
            call_command('cleanup_expired_content', dry_run=True, stdout=output)
            self.assertIn(f'Announcement {notice.pk}:', output.getvalue())
            self.assertTrue(uploaded.file.storage.exists(uploaded.file.name))
            call_command('cleanup_expired_content', stdout=StringIO())
            self.assertEqual(list(Announcement.objects.values_list('pk', flat=True)), [old.pk])
            self.assertEqual(list(MediaPost.objects.values_list('pk', flat=True)), [preserved.pk])
            self.assertFalse(uploaded.file.storage.exists(uploaded.file.name))
            self.assertTrue(shared.file.storage.exists(shared.file.name))

    def test_report_expiration_must_follow_publication(self):
        report = self.report(expires_at=self.published_at)
        with self.assertRaises(ValidationError) as error:
            report.clean()
        self.assertIn('expires_at', error.exception.message_dict)
