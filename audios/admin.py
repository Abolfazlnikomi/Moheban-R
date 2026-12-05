
from django.contrib import admin
from reports_media.admin import ProtectedFileWidget
from .models import Audio
from .forms import AudioAdminForm


class AudioFileWidget(ProtectedFileWidget):
    def route(self, instance):
        return 'audios:file'


@admin.register(Audio)
class AudioAdmin(admin.ModelAdmin):
    form = AudioAdminForm

    list_display = (
        'title',
        'category',
        'speaker',
        'event_date',
        'is_public',
        'publish_at',
        'created_at',
    )

    list_filter = (
        'category',
        'is_public',
        'event_date',
    )

    search_fields = (
        'title',
        'speaker',
        'description',
    )

    date_hierarchy = 'event_date'

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': (
                'title',
                'category',
                'speaker',
                'event_date',
            )
        }),
        ('فایل صوتی', {
            'fields': (
                'audio_file',
                'external_url',
            )
        }),
        ('انتشار', {
            'fields': (
                'is_public',
                'publish_at',
            )
        }),
        ('متن همراه صوت', {
            'fields': (
                'description',
            )
        }),
    )

    readonly_fields = ('created_at',)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'audio_file':
            kwargs['widget'] = AudioFileWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)
