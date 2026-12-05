import reports_media.assets
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reports_media', '0003_alter_mediafile_caption_alter_mediafile_embed_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='mediafile',
            name='embed',
            field=models.CharField(blank=True, help_text='لینک مستقیم HTTPS عکس، صدا، ویدیو یا PDF، یا پیوند اشتراک آپارات، یوتیوب یا SoundCloud.', max_length=3000, validators=[reports_media.assets.validate_embed], verbose_name='پیوند یا کد اشتراک (آپارات، یوتیوب و...)'),
        ),
    ]
