from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('announcements', '0006_announcementattachment')]

    operations = [
        migrations.AlterField(
            model_name='announcement',
            name='expires_at',
            field=models.DateTimeField(
                'زمان انقضا', blank=True, null=True, db_index=True,
                help_text='خالی بگذارید تا اطلاعیه خودکار حذف نشود.',
            ),
        ),
    ]
