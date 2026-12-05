from django.db import migrations


def remove_poll_permissions(apps, schema_editor):
    content_types = apps.get_model('contenttypes', 'ContentType')
    content_types.objects.using(schema_editor.connection.alias).filter(
        app_label='feedback_polls', model__in=('poll', 'polloption', 'vote'),
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('feedback_polls', '0003_alter_feedback_body'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.DeleteModel('Vote'),
        migrations.DeleteModel('PollOption'),
        migrations.DeleteModel('Poll'),
        migrations.RunPython(remove_poll_permissions, migrations.RunPython.noop),
    ]
