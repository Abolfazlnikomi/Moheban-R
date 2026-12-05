from django.db import migrations


def remove_feedback_permissions(apps, schema_editor):
    permission = apps.get_model('auth', 'Permission')
    permission.objects.using(schema_editor.connection.alias).filter(
        content_type__app_label='feedback_polls',
        content_type__model__in=('feedback', 'feedbackcategory'),
    ).delete()


class Migration(migrations.Migration):
    dependencies = [('feedback_polls', '0004_remove_polling')]

    operations = [
        migrations.AlterModelOptions(
            name='feedback',
            options={
                'default_permissions': (),
                'ordering': ('-created_at', '-pk'),
                'verbose_name': 'بازخورد',
                'verbose_name_plural': 'بازخوردها',
            },
        ),
        migrations.AlterModelOptions(
            name='feedbackcategory',
            options={
                'default_permissions': (),
                'ordering': ('position', 'name'),
                'verbose_name': 'دستهٔ بازخورد',
                'verbose_name_plural': 'دسته‌های بازخورد',
            },
        ),
        migrations.RunPython(remove_feedback_permissions, migrations.RunPython.noop),
    ]
