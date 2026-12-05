from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('reports_media', '0004_alter_mediafile_embed')]

    operations = [
        migrations.AddField(
            model_name='mediapost',
            name='expires_at',
            field=models.DateTimeField(
                'زمان انقضا', blank=True, null=True, db_index=True,
                help_text='خالی بگذارید تا گزارش خودکار حذف نشود.',
            ),
        ),
    ]
