
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from dorm_heiat.models import EditorialContent, discoverable
from reports_media.assets import LINK_HELP, UPLOAD_HELP, extension, validate_cover, validate_embed, validate_upload


def image_path(instance, filename):
    return f'announcements/{uuid4().hex}{extension(filename)}'


def video_path(instance, filename):
    return f'announcements/videos/{uuid4().hex}{extension(filename)}'


def attachment_path(instance, filename):
    return f'announcements/attachments/{uuid4().hex}{extension(filename)}'


class Announcement(EditorialContent):
    cover = models.ImageField(
        'عکس شاخص',
        upload_to=image_path,
        validators=[validate_cover],
        blank=True,
    )

    video = models.FileField(
        'ویدئوی اطلاعیه',
        upload_to=video_path,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['mp4', 'webm', 'ogg'],
            )
        ],
        blank=True,
    )

    expires_at = models.DateTimeField(
        'زمان انقضا',
        blank=True,
        null=True,
        db_index=True,
        help_text='خالی بگذارید تا اطلاعیه خودکار حذف نشود.',
    )

    gathering = models.ForeignKey(
        'night_gatherings.Gathering',
        models.SET_NULL,
        blank=True,
        null=True,
        related_name='site_announcements',
        verbose_name='برنامهٔ مرتبط هیئت',
    )

    class Meta(EditorialContent.Meta):
        verbose_name = 'اطلاعیه'
        verbose_name_plural = 'اطلاعیه‌ها'

    def clean(self):
        super().clean()

        if (
            self.expires_at
            and self.published_at
            and self.expires_at <= self.published_at
        ):
            raise ValidationError({
                'expires_at': 'زمان انقضا باید بعد از زمان انتشار باشد.'
            })

    def get_absolute_url(self):
        return reverse('announcements:detail', args=[self.pk])

    @classmethod
    def visible(cls, now=None):
        now = now or timezone.now()
        return discoverable(cls.objects.filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=now),
            published=True, published_at__lte=now,
        ))


class AnnouncementImage(models.Model):
    announcement = models.ForeignKey(
        Announcement,
        models.CASCADE,
        related_name='images',
    )

    file = models.ImageField(
        'تصویر',
        upload_to=image_path,
        validators=[validate_cover],
    )

    class Meta:
        ordering = ('pk',)
        verbose_name = 'تصویر اطلاعیه'
        verbose_name_plural = 'تصاویر اطلاعیه'

    def __str__(self):
        return self.file.name.rsplit('/', 1)[-1]


class AnnouncementAttachment(models.Model):
    announcement = models.ForeignKey(Announcement, models.CASCADE, related_name='attachments')
    file = models.FileField('فایل بارگذاری‌شده', upload_to=attachment_path, blank=True,
                            validators=[validate_upload], help_text=UPLOAD_HELP)
    embed = models.CharField('پیوند رسانه', max_length=3000, blank=True,
                             validators=[validate_embed], help_text=LINK_HELP)
    caption = models.CharField('عنوان یا توضیح رسانه', max_length=200, blank=True)
    order = models.PositiveIntegerField('ترتیب نمایش', default=0)

    class Meta:
        ordering = ('order', 'pk')
        verbose_name = 'رسانهٔ اطلاعیه'
        verbose_name_plural = 'رسانه‌های اطلاعیه'

    def clean(self):
        super().clean()
        if not self.file and not self.embed:
            raise ValidationError('حداقل یک فایل یا پیوند رسانه وارد کنید.')

    def __str__(self):
        return self.caption or f'رسانهٔ {self.announcement}'
