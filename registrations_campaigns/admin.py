from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.views.decorators.http import require_POST

from dorm_heiat.admin import UnitContentAdmin

from .exports import (campaign_export, display_volunteer_answer, filter_volunteer_option,
                      volunteer_export, volunteer_export_options)
from .forms import VolunteerQuestionForm
from .jalali import jalali_display
from .models import Campaign, CampaignEntry, CampaignField, VolunteerApplication, VolunteerField, VolunteerSettings


class VolunteerQuestionInline(admin.StackedInline):
    model = VolunteerField
    form = VolunteerQuestionForm
    extra = 1
    max_num = 80
    can_delete = False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm('registrations_campaigns.view_volunteersettings')

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm('registrations_campaigns.change_volunteersettings')

    has_add_permission = has_change_permission


@admin.register(VolunteerSettings)
class VolunteerSettingsAdmin(admin.ModelAdmin):
    inlines = (VolunteerQuestionInline,)

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not VolunteerSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VolunteerApplication)
class VolunteerApplicationAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'phone', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('first_name', 'last_name', 'phone', 'national_id')
    readonly_fields = ('first_name', 'last_name', 'phone', 'national_id', 'display_birth_date',
                       'display_answers', 'created_at')
    fields = (*readonly_fields, 'status')
    actions = ('export_excel',)
    change_list_template = 'registrations_campaigns/admin_volunteer_list.html'

    def has_add_permission(self, request):
        return False

    def has_export_permission(self, request):
        return self.has_view_or_change_permission(request) and request.user.has_perm(
            'registrations_campaigns.export_volunteerapplication'
        )

    @admin.action(permissions=['export'], description='خروجی Excel درخواست‌های انتخاب‌شده')
    def export_excel(self, request, queryset):
        return volunteer_export(queryset)

    @admin.display(description='تاریخ تولد (شمسی)')
    def display_birth_date(self, obj):
        return jalali_display(obj.birth_date)

    @admin.display(description='پاسخ‌های فرم')
    def display_answers(self, obj):
        return format_html_join('', '<p><strong>{}:</strong> {}</p>', (
            (answer['label'], display_volunteer_answer(answer['value'])) for answer in obj.answers
        ))

    def changelist_view(self, request, extra_context=None):
        if self.has_export_permission(request):
            extra_context = {
                **(extra_context or {}),
                'export_url': reverse('admin:registrations_campaigns_volunteer_export',
                                      current_app=self.admin_site.name),
                'export_options': volunteer_export_options(self.get_queryset(request)),
            }
        return super().changelist_view(request, extra_context)

    def get_urls(self):
        return [
            path('export/', self.admin_site.admin_view(require_POST(self.export_view)),
                 name='registrations_campaigns_volunteer_export'),
        ] + super().get_urls()

    def export_view(self, request):
        if not self.has_export_permission(request):
            raise PermissionDenied
        queryset = self.get_queryset(request)
        if request.POST.get('mode') != 'all':
            queryset = filter_volunteer_option(queryset, request.POST.get('option', ''))
        return volunteer_export(queryset)


class CampaignFieldInline(admin.TabularInline):
    model = CampaignField
    extra = 0


@admin.register(Campaign)
class CampaignAdmin(UnitContentAdmin):
    list_display = ('title', 'status', 'starts_on', 'ends_on', 'participation')
    list_filter = ('status', 'participation', 'starts_on', 'ends_on', 'units', 'is_public')
    search_fields = ('title', 'description')
    inlines = (CampaignFieldInline,)

    def can_export(self, request):
        user = request.user
        return user.has_perm('registrations_campaigns.export_campaignentry') and (
            user.has_perm('registrations_campaigns.view_campaignentry')
            or user.has_perm('registrations_campaigns.change_campaignentry')
        )

    def get_readonly_fields(self, request, obj=None):
        return ('excel_link',) if obj and self.can_export(request) else ()

    @admin.display(description='خروجی مشارکت‌کنندگان')
    def excel_link(self, obj):
        url = reverse('admin:registrations_campaigns_campaign_export', args=[obj.pk], current_app=self.admin_site.name)
        return format_html('<a href="{}">دریافت Excel این پویش</a>', url)

    def get_urls(self):
        return [
            path('<int:object_id>/export/', self.admin_site.admin_view(self.export_view),
                 name='registrations_campaigns_campaign_export'),
        ] + super().get_urls()

    def export_view(self, request, object_id):
        if not self.has_view_or_change_permission(request) or not self.can_export(request):
            raise PermissionDenied
        campaign = self.get_object(request, object_id)
        if campaign is None:
            raise Http404
        if not self.has_view_or_change_permission(request, campaign):
            raise PermissionDenied
        return campaign_export(campaign)


@admin.register(CampaignEntry)
class CampaignEntryAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'campaign', 'created_at')
    list_filter = ('campaign', 'created_at')
    search_fields = ('full_name', 'phone', 'campaign__title', 'answers')
    fields = readonly_fields = ('campaign', 'full_name', 'phone', 'created_at', 'display_answers')

    def has_add_permission(self, request):
        return False

    @admin.display(description='پاسخ‌ها')
    def display_answers(self, obj):
        return format_html_join(
            '', '<p><strong>{}:</strong> {}</p>',
            ((answer['label'], answer['value']) for answer in obj.answers),
        )
