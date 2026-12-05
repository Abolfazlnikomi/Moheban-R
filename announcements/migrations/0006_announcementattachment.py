import announcements.models
import django.db.models.deletion
import reports_media.assets
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('announcements', '0005_announcement_video'),
    ]

    operations = [
        migrations.CreateModel(
            name='AnnouncementAttachment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('file', models.FileField(blank=True, help_text='عکس JPG/PNG/WebP: ۱۰، ویدیو MP4/WebM: ۱۵۰، صدا MP3/WAV/OGG: ۳۰ و PDF: ۲۰ مگابایت.', upload_to=announcements.models.attachment_path, validators=[reports_media.assets.validate_upload], verbose_name='فایل بارگذاری\u200cشده')),
                ('embed', models.CharField(blank=True, help_text='لینک مستقیم HTTPS عکس، صدا، ویدیو یا PDF، یا پیوند اشتراک آپارات، یوتیوب یا SoundCloud.', max_length=3000, validators=[reports_media.assets.validate_embed], verbose_name='پیوند رسانه')),
                ('caption', models.CharField(blank=True, max_length=200, verbose_name='عنوان یا توضیح رسانه')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')),
                ('announcement', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='announcements.announcement')),
            ],
            options={
                'verbose_name': 'رسانهٔ اطلاعیه',
                'verbose_name_plural': 'رسانه\u200cهای اطلاعیه',
                'ordering': ('order', 'pk'),
            },
        ),
    ]
