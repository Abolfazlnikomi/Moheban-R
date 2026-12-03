from pathlib import Path

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone


class AppPresentationTests(TestCase):
    def assert_app_page(self, route, template_name, *, args=()):
        owner = template_name.split('/')[0]
        response = self.client.get(reverse(route, args=args))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, template_name)
        for template in response.templates:
            name = template.name or ''
            if '/' not in name or name.startswith('django/'):
                continue
            app_label = name.split('/')[0]
            self.assertIn(app_label, {owner, 'site_ui', 'site_info', 'django_ckeditor_5'}, name)
            expected = Path(apps.get_app_config(app_label).path, 'templates', name)
            self.assertEqual(Path(template.origin.name).resolve(), expected.resolve())

    def test_public_pages_use_their_own_app_templates(self):
        pages = (
            ('home', 'home_page/index.html'),
            ('login', 'accounts/login.html'),
            ('announcements:list', 'announcements/list.html'),
            ('reports_media:archive', 'reports_media/archive.html'),
            ('publications:list', 'publications/list.html'),
            ('feedback_polls:index', 'feedback_polls/index.html'),
            ('night_gatherings:list', 'night_gatherings/list.html'),
            ('registrations_campaigns:campaigns', 'registrations_campaigns/campaigns.html'),
            ('registrations_campaigns:volunteer', 'registrations_campaigns/volunteer.html'),
            ('live:live_page', 'live/live_page.html'),
            ('donations:page', 'donations/donation_page.html'),
        )
        for route, template_name in pages:
            with self.subTest(route=route):
                self.assert_app_page(route, template_name)

    def test_signed_in_pages_use_their_own_app_templates(self):
        staff = get_user_model().objects.create_superuser('staff-editor')
        self.client.force_login(staff)
        self.assert_app_page('account', 'accounts/account.html')
        self.assert_app_page('password_change', 'accounts/password_change.html')
        self.assert_app_page('experience_writing:index', 'experience_writing/index.html')
        self.assert_app_page('staff_panel:section', 'workspace/section.html', args=('reports_media',))
        self.assert_app_page('staff_panel:live_management', 'live/management.html')
        self.assert_app_page('reports_media:archive', 'reports_media/archive.html')

    def test_assets_are_found_in_the_owning_apps(self):
        assets = (
            'site_ui/base.css',
            'site_ui/Vazirmatn.woff2',
            'site_ui/account-portal.js',
            'home_page/courtyard-hero.webp',
            'home_page/landing.css',
            'home_page/donation-card.css',
            'donations/donation.css',
            'live/live.css',
            'live/management.css',
            'night_gatherings/gatherings.css',
            'site_info/footer.css',
            'site_info/images/social/eitaa.jpg',
            'site_info/brand.svg',
            'accounts/auth.css',
            'feedback_polls/feedback.css',
            'reports_media/archive.css',
            'workspace/records.css',
        )
        for name in assets:
            with self.subTest(asset=name):
                app_label = name.split('/')[0]
                found = finders.find(name)
                self.assertIsNotNone(found)
                expected = Path(apps.get_app_config(app_label).path, 'static', name)
                self.assertEqual(Path(found).resolve(), expected.resolve())

    def test_sections_do_not_load_each_others_theme(self):
        themes = (
            ('home', 'home', 'home_page/landing.css'),
            ('login', 'account', 'accounts/auth.css'),
            ('announcements:list', 'announcements', 'announcements/list.css'),
            ('reports_media:archive', 'reports', 'reports_media/archive.css'),
            ('publications:list', 'magazine', 'publications/magazine.css'),
            ('feedback_polls:index', 'feedback', 'feedback_polls/feedback.css'),
            ('night_gatherings:list', 'gatherings', 'night_gatherings/gatherings.css'),
            ('registrations_campaigns:campaigns', 'campaigns', 'registrations_campaigns/forms.css'),
            ('registrations_campaigns:volunteer', 'volunteer', 'registrations_campaigns/forms.css'),
            ('live:live_page', 'live', 'live/live.css'),
            ('donations:page', 'donations', 'donations/donation.css'),
        )
        for route, theme, asset in themes:
            with self.subTest(theme=theme):
                page = self.client.get(reverse(route))
                self.assertContains(page, f'data-theme="{theme}"')
                self.assertContains(page, f'href="/static/{asset}"')
                for other in {entry[2] for entry in themes} - {asset}:
                    self.assertNotContains(page, f'href="/static/{other}"')

    def test_workspace_displays_real_entries_and_editor_fields(self):
        from reports_media.models import Category, MediaPost

        self.client.force_login(get_user_model().objects.create_superuser('workspace-editor'))
        category = Category.objects.create(name='Theme category')
        post = MediaPost.objects.create(
            title='Theme smoke test', description='Content', event_date=timezone.localdate(), category=category,
        )
        page = self.client.get(reverse('staff_panel:reports_media_mediapost_changelist'))
        self.assertContains(page, post.title)
        self.assertContains(page, reverse('staff_panel:reports_media_mediapost_detail', args=[post.pk]))
        form = self.client.get(reverse('staff_panel:reports_media_mediapost_change', args=[post.pk]))
        self.assertContains(form, 'name="description"')
        self.assertContains(form, 'name="status"')
        self.assertNotContains(form, 'name="content"')
