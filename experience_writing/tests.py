from datetime import date
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Experience, ExperienceAccess, Scope, Subgroup


class ExperienceTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(username='writer')
        self.scope = Scope.objects.create(name='Fatemiyeh')
        self.other = Scope.objects.create(name='Private other scope')
        self.subgroup = Subgroup.objects.create(scope=self.scope, name='Weekly')
        self.hidden_subgroup = Subgroup.objects.create(scope=self.other, name='Private media')
        self.allowed = Experience.objects.create(subgroup=self.subgroup, title='Allowed experience', body='Visible')
        self.hidden = Experience.objects.create(
            subgroup=self.hidden_subgroup, title='Hidden experience', body='Private body',
        )
        self.index_url = reverse('experience_writing:index')
        self.create_url = reverse('experience_writing:create')

    def enable(self):
        grant = ExperienceAccess.objects.create(user=self.member, enabled=True)
        grant.scopes.add(self.scope)
        return grant

    def test_private_pages_require_login_and_explicit_flag(self):
        hidden_url = reverse('experience_writing:detail', args=[self.hidden.pk])
        for url in (self.index_url, self.create_url, hidden_url):
            self.assertRedirects(self.client.get(url), f'/login/?next={url}')
        self.client.force_login(self.member)
        self.assertNotContains(self.client.get(reverse('home')), self.index_url)
        self.assertNotContains(self.client.get(reverse('account')), self.index_url)
        self.assertEqual(self.client.get(self.index_url).status_code, 403)
        grant = self.enable()
        self.assertContains(self.client.get(reverse('account')), self.index_url)
        self.assertNotContains(self.client.get(reverse('home')), self.index_url)
        response = self.client.get(self.index_url)
        self.assertContains(response, self.allowed.title)
        self.assertNotContains(response, self.hidden.title)
        self.assertIn('no-store', response.headers['Cache-Control'])
        self.assertEqual(self.client.get(hidden_url).status_code, 404)
        grant.scopes.clear()
        self.assertNotContains(self.client.get(self.index_url), self.allowed.title)
        self.assertEqual(self.client.post(self.create_url).status_code, 403)
        grant.enabled = False
        grant.save()
        self.assertEqual(self.client.get(self.index_url).status_code, 403)

    def test_member_can_only_record_in_assigned_consistent_scope(self):
        grant = self.enable()
        self.client.force_login(self.member)
        data = {'scope': self.scope.pk, 'subgroup': self.subgroup.pk, 'title': 'New experience', 'body': 'Share this'}
        form = self.client.get(self.create_url)
        self.assertContains(form, 'موضوع اصلی')
        self.assertNotContains(form, self.hidden_subgroup.name)
        rejected = self.client.post(self.create_url, {**data, 'subgroup': self.hidden_subgroup.pk})
        self.assertIn('subgroup', rejected.context['form'].errors)
        self.assertFalse(Experience.objects.filter(title=data['title']).exists())
        grant.scopes.add(self.other)
        mismatched = self.client.post(self.create_url, {**data, 'subgroup': self.hidden_subgroup.pk})
        self.assertIn('subgroup', mismatched.context['form'].errors)
        saved = self.client.post(self.create_url, {**data, 'author': 999999})
        item = Experience.objects.get(title=data['title'])
        self.assertEqual(item.author, self.member)
        self.assertIsNotNone(item.recorded_at)
        self.assertRedirects(saved, reverse('experience_writing:detail', args=[item.pk]))

    def test_superuser_can_assign_scope_on_existing_account(self):
        self.client.force_login(User.objects.create_superuser(username='administrator'))
        self.assertContains(self.client.get(self.index_url), self.hidden.title)
        self.assertContains(self.client.get(reverse('admin:experience_writing_scope_add')), 'subgroups-TOTAL_FORMS')
        user_url = reverse('admin:auth_user_change', args=[self.member.pk])
        response = self.client.get(user_url)
        formset = response.context['inline_admin_formsets'][0].formset
        prefix = formset.prefix
        self.assertContains(response, f'{prefix}-0-enabled')
        result = self.client.post(user_url, {
            'username': self.member.username, 'is_active': 'on',
            'date_joined_0': '2026-01-01', 'date_joined_1': '12:00:00',
            f'{prefix}-TOTAL_FORMS': 1, f'{prefix}-INITIAL_FORMS': 0,
            f'{prefix}-0-enabled': 'on', f'{prefix}-0-can_write': 'on',
            f'{prefix}-0-scopes': [self.scope.pk, self.other.pk],
        })
        self.assertEqual(result.status_code, 302)
        grant = ExperienceAccess.objects.get(user=self.member)
        self.assertTrue(grant.enabled)
        self.assertTrue(grant.can_write)
        self.assertCountEqual(grant.scopes.all(), [self.scope, self.other])

    def test_manager_can_grant_read_only_or_write_access_to_any_member(self):
        manager = User.objects.create_superuser(username='manager')
        edit_url = reverse('experience_writing:access_edit', args=[self.member.pk])
        access_url = reverse('experience_writing:access_list')
        self.client.force_login(manager)
        self.assertContains(self.client.get(access_url, {'q': self.member.username}), edit_url)
        self.assertContains(self.client.get(edit_url), self.scope.name)
        self.assertContains(self.client.post(edit_url, {'enabled': 'on'}), 'دست‌کم یک حوزه')
        self.assertRedirects(self.client.post(edit_url, {'enabled': 'on', 'scopes': [self.scope.pk]}), access_url)
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_staff)
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.index_url), self.allowed.title)
        self.assertNotContains(self.client.get(self.index_url), self.create_url)
        self.assertEqual(self.client.get(self.create_url).status_code, 403)
        self.assertEqual(self.client.post(edit_url, {'enabled': 'on', 'can_write': 'on'}).status_code, 403)
        self.client.force_login(manager)
        self.assertRedirects(self.client.post(edit_url, {
            'enabled': 'on', 'can_write': 'on', 'scopes': [self.scope.pk],
        }), access_url)
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.index_url), self.create_url)
        self.assertNotContains(self.client.get(self.index_url, {'q': 'Hidden'}), self.hidden.title)
        self.assertNotContains(self.client.get(self.index_url, {'scope': self.other.pk}), self.hidden.title)

    def test_jalali_date_and_external_video_are_validated(self):
        self.enable()
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.create_url), 'فروردین')
        data = {'scope': self.scope.pk, 'subgroup': self.subgroup.pk, 'title': 'Event', 'body': 'Details',
                'happened_on_year': '1404', 'happened_on_month': '12', 'happened_on_day': '30',
                'video_url': 'ftp://example.org/video'}
        errors = self.client.post(self.create_url, data).context['form'].errors
        self.assertIn('happened_on', errors)
        self.assertIn('video_url', errors)
        data.update(happened_on_year='1403', happened_on_month='1', happened_on_day='1',
                    video_url='https://example.org/video')
        saved = self.client.post(self.create_url, data)
        item = Experience.objects.get(title='Event')
        self.assertEqual(item.happened_on, date(2024, 3, 20))
        self.assertRedirects(saved, reverse('experience_writing:detail', args=[item.pk]))
        detail = self.client.get(saved.url)
        self.assertContains(detail, '1403/01/01')
        self.assertContains(detail, 'https://example.org/video')

    def test_private_media_and_author_edit(self):
        grant = self.enable()
        self.client.force_login(self.member)
        photo = BytesIO()
        Image.new('RGB', (4, 4), color='green').save(photo, format='PNG')
        video = b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom'
        base_data = {'scope': self.scope.pk, 'subgroup': self.subgroup.pk, 'title': 'Media', 'body': 'Details'}
        with TemporaryDirectory() as directory, override_settings(EXPERIENCE_MEDIA_ROOT=directory):
            rejected = self.client.post(self.create_url, {
                **base_data, 'video': SimpleUploadedFile('demo.mp4', b'invalid', content_type='video/mp4'),
            })
            self.assertIn('video', rejected.context['form'].errors)
            saved = self.client.post(self.create_url, {
                **base_data,
                'photo': SimpleUploadedFile('photo.png', photo.getvalue(), content_type='image/png'),
                'video': SimpleUploadedFile('demo.mp4', video, content_type='video/mp4'),
            })
            self.assertEqual(saved.status_code, 302)
            item = Experience.objects.get(title='Media')
            photo_url = reverse('experience_writing:photo', args=[item.pk])
            video_url = reverse('experience_writing:video', args=[item.pk])
            edit_url = reverse('experience_writing:edit', args=[item.pk])
            detail = self.client.get(saved.url)
            self.assertContains(detail, photo_url)
            self.assertContains(detail, video_url)
            self.assertNotContains(detail, item.photo.name)
            response = self.client.get(photo_url)
            self.assertEqual(response.headers['Content-Type'], 'image/png')
            self.assertIn('no-store', response.headers['Cache-Control'])
            self.assertEqual(b''.join(response.streaming_content), photo.getvalue())
            response.close()
            response = self.client.get(video_url, headers={'Range': 'bytes=4-7'})
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response.headers['Content-Range'], f'bytes 4-7/{len(video)}')
            self.assertEqual(b''.join(response.streaming_content), b'ftyp')
            response.close()
            self.assertEqual(self.client.get(video_url, headers={'Range': 'bytes=99-'}).status_code, 416)

            editor = User.objects.create_user(username='other-writer')
            ExperienceAccess.objects.create(user=editor, enabled=True).scopes.add(self.scope)
            self.client.force_login(editor)
            self.assertEqual(self.client.get(edit_url).status_code, 403)
            self.client.force_login(self.member)
            self.assertContains(self.client.get(edit_url), 'حذف تصویر فعلی')
            stored_photo = Path(item.photo.path)
            with self.captureOnCommitCallbacks(execute=True):
                edited = self.client.post(edit_url, {**base_data, 'title': 'Edited', 'remove_photo': 'on'})
            self.assertRedirects(edited, saved.url)
            self.assertFalse(stored_photo.exists())
            self.assertEqual(self.client.get(photo_url).status_code, 404)
            grant.scopes.set([self.other])
            self.assertEqual(self.client.get(video_url, headers={'Range': 'bytes=0-1'}).status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(video_url).status_code, 302)
