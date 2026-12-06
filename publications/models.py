from os.path import abspath
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator, URLValidator
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models.fields.files import FieldFile
from django.urls import reverse
from django.utils import timezone
from django.utils.deconstruct import deconstructible

from dorm_heiat.models import EditorialContent
from site_ui.richtext import RichTextField


def pdf_path(instance, filename):
    return f'publication-pdfs/{uuid4().hex}.pdf'


@deconstructible
class IssueStorage(FileSystemStorage):
    @property
    def base_location(self):
        return settings.PUBLICATION_PDF_ROOT

    @property
    def location(self):
        return abspath(self.base_location)

    def url(self, name):
        raise ValueError('Use the publication PDF route.')


def validate_pdf(file):
    if isinstance(file, FieldFile) and file._committed:
        return
    if file.size > 50 * 1024 * 1024:
        raise ValidationError('حجم PDF نباید بیشتر از ۵۰ مگابایت باشد.')
    stream = file.file if isinstance(file, FieldFile) else file
    position = stream.tell()
    try:
        stream.seek(0)
        if stream.read(5) != b'%PDF-':
            raise ValidationError('فایل PDF معتبر انتخاب کنید.')
    finally:
        stream.seek(position)


class MagazineProfile(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField('نام ثابت نشریه', max_length=150, default='نشریهٔ محبان')
    frequency = models.CharField('دورهٔ انتشار', max_length=100, blank=True)
    publisher = models.CharField('مدیرمسئول', max_length=150, blank=True)
    editor = models.CharField('سردبیر', max_length=150, blank=True)
    staff = RichTextField('اعضای تحریریه', blank=True)
    about = RichTextField('دربارهٔ نشریه', blank=True)
    email = models.EmailField('ایمیل ارتباطی', blank=True)
    contact_url = models.URLField('نشانی ارتباطی', blank=True, validators=[URLValidator(schemes=['http', 'https'])])

    class Meta:
        verbose_name = verbose_name_plural = 'شناسنامهٔ نشریه'
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='magazine_profile_singleton')]

    def __str__(self):
        return self.name


class Publication(EditorialContent):
    number = models.PositiveIntegerField('شمارهٔ مسلسل', null=True, blank=True, unique=True,
                                         validators=[MinValueValidator(1)])
    edition = models.CharField('عنوان دوره (مثلاً پاییز ۱۴۰۵)', max_length=100, blank=True)
    description = RichTextField('سرمقاله')
    pdf = models.FileField('نسخهٔ PDF', blank=True, upload_to=pdf_path, storage=IssueStorage(),
                           validators=[FileExtensionValidator(['pdf']), validate_pdf])

    class Meta(EditorialContent.Meta):
        verbose_name = 'نشریه'
        verbose_name_plural = 'نشریات'

    def get_absolute_url(self):
        return reverse('publications:detail', args=[self.pk])


class ArticleCategory(models.Model):
    name = models.CharField('نام دسته', max_length=100, unique=True)

    class Meta:
        ordering = ('name',)
        verbose_name = 'دستهٔ مقاله'
        verbose_name_plural = 'دسته‌های مقاله'

    def __str__(self):
        return self.name


class ArticleTag(models.Model):
    name = models.CharField('نام برچسب', max_length=80, unique=True)

    class Meta:
        ordering = ('name',)
        verbose_name = 'برچسب مقاله'
        verbose_name_plural = 'برچسب‌های مقاله'

    def __str__(self):
        return self.name


class Article(models.Model):
    issue = models.ForeignKey(Publication, models.CASCADE, related_name='articles', verbose_name='شماره')
    title = models.CharField('عنوان مقاله', max_length=200)
    author = models.CharField('نام نویسنده', max_length=150, blank=True)
    summary = models.CharField('چکیده', max_length=500, blank=True)
    body = RichTextField('متن مقاله')
    category = models.ForeignKey(ArticleCategory, models.PROTECT, related_name='articles', verbose_name='دسته')
    tags = models.ManyToManyField(ArticleTag, blank=True, related_name='articles', verbose_name='برچسب‌ها')
    position = models.PositiveSmallIntegerField('ترتیب در فهرست', default=0)
    published = models.BooleanField('منتشرشده', default=False)

    class Meta:
        ordering = ('category__name', 'position', 'pk')
        verbose_name = 'مقالهٔ نشریه'
        verbose_name_plural = 'مقاله‌های نشریه'

    def __str__(self):
        return self.title

    @classmethod
    def visible(cls):
        return cls.objects.filter(published=True, issue__in=Publication.visible())

    def get_absolute_url(self):
        return reverse('publications:article', args=[self.issue_id, self.pk])


class ArticleComment(models.Model):
    article = models.ForeignKey(Article, models.CASCADE, related_name='comments', verbose_name='مقاله')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, verbose_name='نویسنده')
    body = RichTextField('متن نظر', max_length=3000)
    approved = models.BooleanField('تأیید برای نمایش', default=False)
    created_at = models.DateTimeField('زمان ثبت', auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        verbose_name = 'نظر مقاله'
        verbose_name_plural = 'نظرات مقالات'

    def __str__(self):
        return f'{self.article} — {self.author}'


class ArticleRating(models.Model):
    article = models.ForeignKey(Article, models.CASCADE, related_name='ratings')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE)
    score = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=('article', 'user'), name='magazine_rating_once'),
            models.CheckConstraint(condition=models.Q(score__range=(1, 5)), name='magazine_rating_range'),
        ]


class NewsletterSubscription(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name='magazine_subscription')
    created_at = models.DateTimeField(default=timezone.now)


class NewsletterDelivery(models.Model):
    issue = models.ForeignKey(Publication, models.CASCADE)
    subscription = models.ForeignKey(NewsletterSubscription, models.CASCADE)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=('issue', 'subscription'), name='magazine_delivery_once')]
