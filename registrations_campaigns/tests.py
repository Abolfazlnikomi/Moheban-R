from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
from io import BytesIO

from openpyxl import load_workbook

from .forms import VolunteerQuestionSet
from .models import Campaign, CampaignEntry, CampaignField, VolunteerApplication, VolunteerField, VolunteerSettings


class RegistrationTests(TestCase):
    def test_volunteer_switch_and_validation(self):
        url = reverse('registrations_campaigns:volunteer')
        config = VolunteerSettings.objects.get()
        skills = config.questions.get(kind=VolunteerField.Kind.LONG_TEXT)
        birth_date = config.questions.get(key='birth_date')
        data = dict(first_name='Ali', last_name='Test', national_id='۰۰۱۳۵۴۰۸۲۳', phone='+989123456789')
        self.assertEqual(self.client.post(url, data).status_code, 403)
        config.enabled = True
        config.save()
        skills.required = True
        skills.save()
        birth_date.required = False
        birth_date.save()
        self.assertIn(f'custom_{skills.pk}', self.client.post(url, data).context['form'].errors)
        data.update({f'custom_{skills.pk}': 'Photo', 'national_id': '۰۰۰۰۰۰۰۰۰۰'})
        self.assertIn('national_id', self.client.post(url, data).context['form'].errors)
        data['national_id'] = '۰۰۱۳۵۴۰۸۲۳'
        self.assertRedirects(self.client.post(url, data), url)
        entry = VolunteerApplication.objects.get()
        self.assertEqual(entry.phone, '09123456789')
        self.assertEqual(entry.status, VolunteerApplication.Status.PENDING)
        self.assertFalse(get_user_model().objects.exists())

    def test_public_volunteer_choices_and_jalali_dates(self):
        config = VolunteerSettings.objects.get()
        config.enabled = True
        config.save()
        single = config.questions.create(label='نقش', kind='single', options='هماهنگی\nپشتیبانی', required=True)
        multiple = config.questions.create(label='توانمندی‌ها', kind='multiple', options='تدوین\nعکاسی', required=True)
        other_date = config.questions.create(label='تاریخ شروع', kind='date')
        url = reverse('registrations_campaigns:volunteer')
        page = self.client.get(url)
        self.assertContains(page, 'type="radio"')
        self.assertContains(page, 'type="checkbox"')
        self.assertContains(page, 'فروردین')
        self.assertNotContains(page, 'availability')
        self.assertNotContains(page, 'type="date"')
        data = dict(first_name='Ali', last_name='Test', national_id='0013540823', phone='09123456789',
                    birth_date_year='1403', birth_date_month='12', birth_date_day='30')
        data.update({
            f'custom_{single.pk}': ['هماهنگی', 'پشتیبانی'], f'custom_{multiple.pk}': ['ناشناخته'],
            f'custom_{other_date.pk}_year': '1404',
        })
        invalid = self.client.post(url, data).context['form'].errors
        self.assertNotIn('birth_date', invalid)
        for question in (single, multiple, other_date):
            self.assertIn(f'custom_{question.pk}', invalid)
        data.update({
            f'custom_{single.pk}': 'هماهنگی', f'custom_{multiple.pk}': ['تدوین', 'عکاسی'],
            f'custom_{other_date.pk}_month': '1', f'custom_{other_date.pk}_day': '1',
            'birth_date_year': '1404',
        })
        self.assertIn('birth_date', self.client.post(url, data).context['form'].errors)
        data.update(birth_date_year='1403', birth_date_month='1', birth_date_day='1')
        self.assertRedirects(self.client.post(url, data), url)
        application = VolunteerApplication.objects.get()
        self.assertEqual(application.birth_date, date(2024, 3, 20))
        self.assertEqual(application.selections.count(), 3)
        self.assertEqual({answer['id']: answer['value'] for answer in application.answers}[other_date.pk], '1404/01/01')

    def test_builder_saves_question_and_required_flag_in_same_form(self):
        config = VolunteerSettings.objects.get()
        manager = get_user_model().objects.create_superuser(username='manager')
        self.client.force_login(manager)
        url = reverse('staff_panel:registrations_campaigns_volunteersettings_change', args=[config.pk])
        self.assertContains(self.client.get(url), 'افزودن سؤال جدید')
        existing = list(config.questions.all())
        prefix = VolunteerQuestionSet.get_default_prefix()
        data = {
            'enabled': 'on', f'{prefix}-TOTAL_FORMS': len(existing) + 1, f'{prefix}-INITIAL_FORMS': len(existing),
        }
        for index, question in enumerate(existing):
            base = f'{prefix}-{index}'
            data.update({f'{base}-id': question.pk, f'{base}-label': question.label,
                         f'{base}-kind': question.kind, f'{base}-options': question.options,
                         f'{base}-order': question.order, f'{base}-active': 'on'})
        base = f'{prefix}-{len(existing)}'
        data.update({f'{base}-label': 'توانمندی‌ها', f'{base}-kind': 'multiple',
                     f'{base}-options': 'تدوین\nعکاسی', f'{base}-order': 90,
                     f'{base}-active': 'on', f'{base}-required': 'on'})
        self.assertRedirects(self.client.post(url, data), url)
        question = config.questions.get(label='توانمندی‌ها')
        self.assertTrue(question.required)
        self.assertEqual(question.option_values(), ['تدوین', 'عکاسی'])
        self.assertFalse(config.questions.get(key='birth_date').required)
        self.assertContains(self.client.get(reverse('registrations_campaigns:volunteer')), 'تدوین')

    def test_volunteer_exports_exact_choice_and_all_pages(self):
        config = VolunteerSettings.objects.get()
        config.enabled = True
        config.save()
        first = config.questions.create(label='توانمندی‌ها', kind='multiple', options='تدوین\nتدوین صدا')
        second = config.questions.create(label='علاقه‌مندی‌ها', kind='multiple', options='تدوین')
        url = reverse('registrations_campaigns:volunteer')
        data = dict(first_name='=1+1', last_name='Test', national_id='0013540823', phone='09123456789',
                    birth_date_year='1403', birth_date_month='1', birth_date_day='1')
        for answers in ({f'custom_{first.pk}': ['تدوین']}, {f'custom_{first.pk}': ['تدوین صدا']},
                        {f'custom_{second.pk}': ['تدوین']}):
            self.assertEqual(self.client.post(url, {**data, **answers}).status_code, 302)
        VolunteerApplication.objects.bulk_create([VolunteerApplication(first_name='Extra') for _ in range(28)])

        manager = get_user_model().objects.create_user(username='reviewer', is_staff=True)
        manager.user_permissions.add(Permission.objects.get(codename='view_volunteerapplication'))
        self.client.force_login(manager)
        urls = (reverse('staff_panel:registrations_campaigns_volunteerapplication_export'),
                reverse('admin:registrations_campaigns_volunteer_export'))
        self.assertEqual(self.client.post(urls[0], {'mode': 'all'}).status_code, 403)
        self.assertEqual(self.client.post(urls[1], {'mode': 'all'}).status_code, 302)
        manager.user_permissions.add(Permission.objects.get(codename='export_volunteerapplication'))

        first.options = 'تدوین صدا'
        first.save()
        workspace_list = reverse('staff_panel:registrations_campaigns_volunteerapplication_changelist')
        admin_list = reverse('admin:registrations_campaigns_volunteerapplication_changelist')
        self.assertContains(self.client.get(workspace_list), f'value="{first.pk}:تدوین"')
        for index, export_url in enumerate(urls):
            with self.subTest(export_url=export_url):
                if index == 1:
                    self.client.force_login(get_user_model().objects.create_superuser(username='admin'))
                    self.assertContains(self.client.get(admin_list), f'value="{first.pk}:تدوین"')
                result = self.client.post(export_url, {'mode': 'option', 'option': f'{first.pk}:تدوین'})
                workbook = load_workbook(BytesIO(b''.join(result.streaming_content)))
                self.assertEqual(workbook.active.max_row, 2)
                self.assertEqual(workbook.active['A2'].data_type, 's')
                self.assertEqual(workbook.active['E2'].value, '1403/01/01')
                column = next(cell.column for cell in workbook.active[1] if cell.value == first.label)
                self.assertEqual(workbook.active.cell(row=2, column=column).value, 'تدوین')
                result = self.client.post(export_url, {'mode': 'all'})
                workbook = load_workbook(BytesIO(b''.join(result.streaming_content)))
                self.assertEqual(workbook.active.max_row, 32)

    def test_campaign_form_and_export(self):
        today = timezone.localdate()
        campaign = Campaign.objects.create(title='Test', description='Description', status=Campaign.Status.ACTIVE,
                                            starts_on=today, ends_on=today)
        field = CampaignField.objects.create(campaign=campaign, label='Options', kind=CampaignField.Kind.CHOICE,
                                             required=True, options='First\nSecond')
        url = reverse('registrations_campaigns:detail', args=[campaign.pk])
        data = {'full_name': '=1+1', 'phone': '09123456789', f'custom_{field.pk}': 'Other'}
        self.assertIn(f'custom_{field.pk}', self.client.post(url, data).context['form'].errors)
        data[f'custom_{field.pk}'] = 'First'
        self.assertRedirects(self.client.post(url, data), url)
        self.assertEqual(CampaignEntry.objects.get().answers[0]['value'], 'First')
        self.assertFalse(get_user_model().objects.exists())
        campaign.starts_on = campaign.ends_on = today - timedelta(days=1)
        campaign.save()
        self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 200)
        export_url = reverse('staff_panel:registrations_campaigns_campaign_export', args=[campaign.pk])
        user = get_user_model().objects.create_user(username='staff', is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(export_url).status_code, 403)
        user.user_permissions.add(Permission.objects.get(
            content_type__app_label='registrations_campaigns', codename='view_campaign',
        ))
        self.assertEqual(self.client.get(export_url).status_code, 403)
        self.client.force_login(get_user_model().objects.create_superuser(username='manager'))
        response = self.client.get(export_url)
        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(BytesIO(b''.join(response.streaming_content)))
        self.assertEqual(workbook.active['A2'].data_type, 's')
        self.assertEqual(workbook.active['A2'].value, '=1+1')
        self.assertEqual(workbook.active['D2'].value, 'First')
