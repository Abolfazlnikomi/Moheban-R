
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError


class Audio(models.Model):

    CATEGORY_CHOICES = [
        ('rowzeh', 'روضه'),
        ('zamineh', 'زمینه'),
        ('shoor', 'شور'),
        ('vahed', 'واحد'),
        ('shoor_payani', 'شور پایانی'),
        ('veladat', 'ولادت'),
        ('maddahi', 'مدح'),
        ('speech', 'سخنرانی'),
    ]

    title = models.CharField(
        max_length=250,
        verbose_name='عنوان صوت'
    )

    audio_file = models.FileField(
        upload_to='audios/%Y/%m/',
        blank=True,
        null=True,
        verbose_name='فایل صوتی'
    )

    external_url = models.URLField(
        blank=True,
        null=True,
        verbose_name='لینک صوت در فضای ابری'
    )

    event_date = models.DateField(
        verbose_name='تاریخ مراسم'
    )

    is_public = models.BooleanField(
        default=True,
        verbose_name='انتشار عمومی'
    )

    publish_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='تاریخ و ساعت انتشار'
    )

    description = models.TextField(
        blank=True,
        verbose_name='متن یا توضیحات'
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        verbose_name='نوع صوت'
    )

    speaker = models.CharField(
        max_length=200,
        verbose_name='نام مداح یا سخنران'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    class Meta:
        verbose_name = 'صوت'
        verbose_name_plural = 'صوت‌ها'
        ordering = ['-event_date', '-created_at']

    def clean(self):
        super().clean()

        if bool(self.audio_file) == bool(self.external_url):
            raise ValidationError(
                'باید دقیقاً یکی از دو مورد فایل صوتی یا لینک صوت را وارد کنید.'
            )

    @property
    def is_published(self):
        return (
            self.is_public
            and (
                self.publish_at is None
                or self.publish_at <= timezone.now()
            )
        )

    def __str__(self):
        return self.title
