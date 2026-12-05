from django.contrib import admin

from MohebanAE.admin_access import ManageAccounts

from .models import FooterSettings, SiteFeatures, SocialLink


class SocialLinkInline(admin.TabularInline):
    model = SocialLink
    extra = 1


@admin.register(FooterSettings)
class FooterSettingsAdmin(admin.ModelAdmin):
    inlines = (SocialLinkInline,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SiteFeatures)
class SiteFeaturesAdmin(ManageAccounts, admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
