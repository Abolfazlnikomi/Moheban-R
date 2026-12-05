from django.db import migrations, models



def create_site_features(apps, schema_editor):
    features = apps.get_model('site_info', 'SiteFeatures')
    features.objects.using(schema_editor.connection.alias).get_or_create(pk=1)


class Migration(migrations.Migration):

    dependencies = [
        ('site_info', '0004_shared_brand_logo'),
    ]

    operations = [
        migrations.CreateModel(
            name='SiteFeatures',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('announcements', models.BooleanField(default=True, verbose_name='اطلاعیه\u200cها')),
                ('reports', models.BooleanField(default=True, verbose_name='گزارش\u200cها و رسانه')),
                ('gatherings', models.BooleanField(default=True, verbose_name='فعالیت\u200cها و جلسات')),
                ('publications', models.BooleanField(default=True, verbose_name='نشریات')),
                ('newsletter', models.BooleanField(default=True, verbose_name='خبرنامهٔ نشریات')),
                ('article_comments', models.BooleanField(default=True, verbose_name='نظرهای مقالات')),
                ('article_ratings', models.BooleanField(default=True, verbose_name='امتیازدهی مقالات')),
                ('campaigns', models.BooleanField(default=True, verbose_name='پویش\u200cها')),
                ('volunteers', models.BooleanField(default=True, verbose_name='ثبت\u200cنام خُدام')),
                ('live', models.BooleanField(default=True, verbose_name='پخش زنده')),
                ('donations', models.BooleanField(default=True, verbose_name='کمک\u200cهای مردمی')),
                ('audios', models.BooleanField(default=True, verbose_name='آرشیو صوتی')),
                ('feedback', models.BooleanField(default=True, verbose_name='نظرات و پیشنهادها')),
                ('experiences', models.BooleanField(default=True, verbose_name='تجربه\u200cنویسی')),
                ('units', models.BooleanField(default=True, verbose_name='انتخاب و فیلتر واحدها')),
            ],
            options={
                'verbose_name': 'امکانات سایت',
                'verbose_name_plural': 'امکانات سایت',
                'constraints': [models.CheckConstraint(condition=models.Q(('pk', 1)), name='site_info_single_features')],
            },
        ),
        migrations.RunPython(create_site_features, migrations.RunPython.noop),
    ]
