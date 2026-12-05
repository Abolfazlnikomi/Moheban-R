from django.conf import settings
from django.db import models
from site_ui.richtext import RichTextField


class FeedbackCategory(models.Model):
    name = models.CharField('عنوان دسته', max_length=100, unique=True)
    position = models.PositiveIntegerField('ترتیب نمایش', default=0)

    class Meta:
        ordering = ('position', 'name')
        default_permissions = ()
        verbose_name = 'دستهٔ بازخورد'
        verbose_name_plural = 'دسته‌های بازخورد'

    def __str__(self):
        return self.name


class Feedback(models.Model):
    class Kind(models.TextChoices):
        COMMENT = 'comment', 'نظر'
        CRITIQUE = 'critique', 'انتقاد'
        SUGGESTION = 'suggestion', 'پیشنهاد'

    class Status(models.TextChoices):
        PENDING = 'pending', 'در انتظار بررسی'
        APPROVED = 'approved', 'منتشرشده'
        HIDDEN = 'hidden', 'پنهان'

    category = models.ForeignKey(FeedbackCategory, models.PROTECT, verbose_name='دسته')
    kind = models.CharField('نوع بازخورد', max_length=12, choices=Kind.choices)
    title = models.CharField('عنوان', max_length=150)
    body = RichTextField('متن بازخورد', max_length=4000)
    status = models.CharField('وضعیت انتشار', max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, blank=True, verbose_name='نویسنده')
    created_at = models.DateTimeField('زمان ثبت', auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        default_permissions = ()
        verbose_name = 'بازخورد'
        verbose_name_plural = 'بازخوردها'

    def __str__(self):
        return self.title
