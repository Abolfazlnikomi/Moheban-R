
from django.contrib import admin

from dorm_heiat.admin import EditorialAdmin

from .forms import AnnouncementForm
from .models import Announcement


@admin.register(Announcement)
class AnnouncementAdmin(EditorialAdmin):
    form = AnnouncementForm

    fields = (
        *AnnouncementForm.Meta.fields,
        'new_images',
        'remove_images',
        'remove_video',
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

        if not obj or not obj.video:
            fields = tuple(
                field for field in fields
                if field != 'remove_video'
            )

        return fields
