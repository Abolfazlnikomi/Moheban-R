from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('site_info', '0005_sitefeatures')]

    operations = [
        migrations.RemoveField(model_name='sitefeatures', name='feedback'),
    ]
