
from django.contrib import admin
from django.db import models

from dorm_heiat.admin import EditorialAdmin
from reports_media.admin import ProtectedFileWidget

from .forms import AnnouncementForm
from .models import Announcement, AnnouncementAttachment


class AnnouncementAttachmentWidget(ProtectedFileWidget):
    def route(self, instance):
        return 'announcements:file'


class AnnouncementAttachmentInline(admin.StackedInline):
    model = AnnouncementAttachment
    extra = 1
    fields = ('caption', 'file', 'embed', 'order')
    formfield_overrides = {models.FileField: {'widget': AnnouncementAttachmentWidget}}


@admin.register(Announcement)
class AnnouncementAdmin(EditorialAdmin):
    form = AnnouncementForm
    inlines = (AnnouncementAttachmentInline,)

    fields = (
        *AnnouncementForm.Meta.fields,
        'new_images',
        'remove_images',
    )

    list_display = (
        'title',
        'published',
        'published_at',
        'expires_at',
        'has_cover',
        'has_video',
    )

    list_filter = (
        'published',
        'is_public',
    )

    search_fields = (
        'title',
        'summary',
        'description',
    )

    date_hierarchy = 'published_at'

    @admin.display(description='عکس شاخص', boolean=True)
    def has_cover(self, obj):
        return bool(obj.cover)

    @admin.display(description='ویدئو', boolean=True)
    def has_video(self, obj):
        return bool(obj.video)

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)

        if not obj or not obj.images.exists():
            fields = tuple(
                field for field in fields
                if field != 'remove_images'
            )

        return fields

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in {'cover', 'video'}:
            route_name = 'announcements:' + db_field.name

            class ExistingAssetWidget(ProtectedFileWidget):
                def route(self, instance):
                    return route_name

            kwargs['widget'] = ExistingAssetWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)
