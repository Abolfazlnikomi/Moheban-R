from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from MohebanAE.admin_roles import FULL_ADMIN_GROUP

from .models import SiteFeatures


class FeatureTests(TestCase):
    def test_disabled_sections_hide_navigation_and_block_direct_requests(self):
        routes = {
            'announcements': 'announcements:list',
            'reports': 'reports_media:archive',
            'gatherings': 'night_gatherings:list',
            'publications': 'publications:list',
            'campaigns': 'registrations_campaigns:campaigns',
            'volunteers': 'registrations_campaigns:volunteer',
            'live': 'live:live_page',
            'donations': 'donations:page',
            'audios': 'audios:audio_list',
            'experiences': 'experience_writing:index',
            'newsletter': 'publications:newsletter',
        }
        SiteFeatures.objects.filter(pk=1).update(**dict.fromkeys(routes, False), units=False)
        home = self.client.get(reverse('home'), {'unit': 'public'})
        self.assertEqual(home.status_code, 200)
        self.assertEqual(home.context['scope'].selected, '')
        for name in routes.values():
            with self.subTest(name=name):
                url = reverse(name)
                self.assertNotContains(home, f'href="{url}')
                self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(reverse('registrations_campaigns:volunteer')).status_code, 404)
        SiteFeatures.objects.filter(pk=1).update(audios=True)
        self.assertContains(self.client.get(reverse('home')), reverse('audios:audio_list'))
        self.assertEqual(self.client.get(reverse('audios:audio_list')).status_code, 200)

    def test_full_admin_can_toggle_a_feature_in_workspace_but_regular_staff_cannot(self):
        url = reverse('staff_panel:site_info_sitefeatures_change', args=[1])
        staff = User.objects.create_user('staff', is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(url).status_code, 403)
        staff.groups.add(Group.objects.get(name=FULL_ADMIN_GROUP))
        form = self.client.get(url)
        self.assertContains(form, 'name="reports"')
        self.assertNotContains(form, 'name="feedback"')
        data = {field.name: 'on' for field in SiteFeatures._meta.fields if not field.primary_key}
        data.pop('reports')
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertFalse(SiteFeatures.objects.get(pk=1).reports)
        self.assertContains(self.client.get(reverse('staff_panel:reports_media_mediapost_changelist')), 'گزارش')
