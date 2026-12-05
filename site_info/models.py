from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, URLValidator
from django.db import models
from site_ui.richtext import RichTextField


web_link = URLValidator(schemes=['https', 'http'])
LOGO_TYPES = {'.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'}


def logo_path(instance, filename):
    return f'branding/{uuid4().hex}{Path(filename).suffix.lower()}'


def validate_logo_size(value):
    if not getattr(value, '_committed', False) and value.size > 2 * 1024 * 1024:
        raise ValidationError('حجم تصویر لوگو نباید بیشتر از ۲ مگابایت باشد.')


class FooterSettings(models.Model):
    logo = models.ImageField('لوگوی سایت', upload_to=logo_path, blank=True, validators=[
        FileExtensionValidator([extension[1:] for extension in LOGO_TYPES]), validate_logo_size,
    ], help_text='PNG، WebP یا JPEG تا ۲ مگابایت. در هدر، فوتر، حساب کاربری، پنل و تب مرورگر نمایش داده می‌شود.')
    name = models.CharField('نام هیئت', max_length=150, default='هیئت محبان اهل‌بیت علیهم‌السلام')
    about = RichTextField('معرفی هیئت', blank=True, default='پایگاه فرهنگی و مذهبی محبان')
    goals = RichTextField('اهداف', blank=True)
    activities = RichTextField('فعالیت‌ها', blank=True)
    contact = RichTextField('توضیحات تماس', blank=True)
    phone = models.CharField('شماره تماس', max_length=80, blank=True)
    email = models.EmailField('ایمیل', blank=True)
    address = models.TextField('نشانی', blank=True)
    channel_url = models.URLField('لینک کانال اصلی', blank=True, validators=[web_link])
    instagram_url = models.URLField('لینک اینستاگرام', blank=True, validators=[web_link])

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name='site_info_single_footer')]
        verbose_name = 'هویت بصری و فوتر'
        verbose_name_plural = 'هویت بصری و فوتر'

    def __str__(self):
        return self.name


class SocialLink(models.Model):
    footer = models.ForeignKey(FooterSettings, models.CASCADE, related_name='links')
    label = models.CharField('عنوان کانال یا شبکه', max_length=100)
    url = models.URLField('نشانی پیوند', validators=[web_link])
    position = models.PositiveIntegerField('ترتیب نمایش', default=0)

    class Meta:
        ordering = ('position', 'pk')
        verbose_name = 'پیوند شبکه یا کانال'
        verbose_name_plural = 'کانال‌ها و شبکه‌های بیشتر'

    def __str__(self):
        return self.label


class SiteFeatures(models.Model):
    announcements = models.BooleanField('اطلاعیه‌ها', default=True)
    reports = models.BooleanField('گزارش‌ها و رسانه', default=True)
    gatherings = models.BooleanField('فعالیت‌ها و جلسات', default=True)
    publications = models.BooleanField('نشریات', default=True)
    newsletter = models.BooleanField('خبرنامهٔ نشریات', default=True)
    article_comments = models.BooleanField('نظرهای مقالات', default=True)
    article_ratings = models.BooleanField('امتیازدهی مقالات', default=True)
    campaigns = models.BooleanField('پویش‌ها', default=True)
    volunteers = models.BooleanField('ثبت‌نام خُدام', default=True)
    live = models.BooleanField('پخش زنده', default=True)
    donations = models.BooleanField('کمک‌های مردمی', default=True)
    audios = models.BooleanField('آرشیو صوتی', default=True)
    experiences = models.BooleanField('تجربه‌نویسی', default=True)
    units = models.BooleanField('انتخاب و فیلتر واحدها', default=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name='site_info_single_features')]
        verbose_name = verbose_name_plural = 'امکانات سایت'

    def __str__(self):
        return 'فعال‌سازی و غیرفعال‌سازی امکانات'
