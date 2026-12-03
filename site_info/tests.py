from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import FooterSettings


class FooterTests(TestCase):
    def test_footer_is_shared_and_optional_links_are_hidden(self):
        for name in ('home', 'login', 'announcements:list', 'feedback_polls:index'):
            response = self.client.get(reverse(name))
            self.assertContains(response, '<footer class="site-footer mohban-footer"', count=1)
            self.assertContains(response, 'درباره ما')
            self.assertContains(response, 'تماس با ما')
            self.assertNotContains(response, 'اینستاگرام هیئت')

    def test_admin_can_edit_footer_and_add_social_link(self):
        footer = FooterSettings.objects.get(pk=1)
        change_url = reverse('staff_panel:site_info_footersettings_change', args=[footer.pk])
        data = {
            'name': 'Updated group', 'goals': 'Updated goals', 'activities': 'Updated activities',
            'email': 'contact@example.org', 'channel_url': 'https://example.org/channel',
            'instagram_url': 'https://example.org/instagram',
        }
        user = User.objects.create_user(username='visitor', is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.post(change_url, data).status_code, 403)
        self.client.force_login(User.objects.create_superuser(username='administrator'))
        self.assertEqual(self.client.post(change_url, data).status_code, 302)
        add_link = reverse('staff_panel:site_info_sociallink_add', args=[footer.pk])
        invalid = self.client.post(add_link, {'label': 'Invalid', 'url': 'ftp://example.org/', 'position': 1})
        self.assertIn('url', invalid.context['form'].errors)
        valid = self.client.post(add_link, {'label': 'Additional channel', 'url': 'https://example.org/other', 'position': 1})
        self.assertEqual(valid.status_code, 302)
        self.client.logout()
        for name in ('home', 'login', 'announcements:list'):
            response = self.client.get(reverse(name))
            for value in (*data.values(), 'Additional channel', 'https://example.org/other'):
                self.assertContains(response, value)

    def test_admin_uploads_one_logo_for_public_account_and_admin_pages(self):
        fallback = '/static/site_info/brand.svg'
        self.assertContains(self.client.get(reverse('home')), f'href="{fallback}"')
        admin = User.objects.create_superuser(username='brand-admin')
        editor = reverse('staff_panel:site_info_footersettings_change', args=[1])
        logo_url = reverse('site_logo')
        image = BytesIO()
        Image.new('RGBA', (120, 40), (49, 91, 71, 255)).save(image, format='PNG')
        content = image.getvalue()
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.client.force_login(admin)
            self.assertContains(self.client.get(editor), 'name="logo"')
            invalid = self.client.post(editor, {'name': 'محبان', 'logo': SimpleUploadedFile('logo.png', b'bad')})
            self.assertIn('logo', invalid.context['form'].errors)
            response = self.client.post(editor, {
                'name': 'محبان', 'logo': SimpleUploadedFile('logo.png', content, content_type='image/png'),
            })
            self.assertEqual(response.status_code, 302)
            for route, count in [('home', 2), ('account', 4), ('admin:index', 1)]:
                page = self.client.get(reverse(route))
                self.assertContains(page, f'href="{logo_url}"')
                self.assertContains(page, f'src="{logo_url}"', count=count)
                self.assertContains(page, '/static/site_info/brand.css')
                self.assertContains(page, 'class="site-logo-frame', count=count)
            served = self.client.get(logo_url)
            self.assertEqual(served['Content-Type'], 'image/png')
            self.assertEqual(b''.join(served.streaming_content), content)
            served.close()
            self.client.post(editor, {'name': 'محبان', 'logo-clear': 'on'})
            self.assertEqual(self.client.get(logo_url).status_code, 404)
            self.assertContains(self.client.get(reverse('home')), f'href="{fallback}"')
