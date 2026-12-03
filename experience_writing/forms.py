from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from site_ui.jalali import JalaliDateField

from .media import IMAGE_TYPES
from .models import Experience, ExperienceAccess, Scope, Subgroup


class ExperienceAccessForm(forms.ModelForm):
    class Meta:
        model = ExperienceAccess
        fields = ('enabled', 'can_write', 'scopes')
        widgets = {'scopes': forms.CheckboxSelectMultiple}

    def clean(self):
        data = super().clean()
        if data.get('enabled') and not data.get('scopes'):
            self.add_error('scopes', 'برای فعال کردن دسترسی، دست‌کم یک حوزه انتخاب کنید.')
        return data


class ExperienceFilter(forms.Form):
    q = forms.CharField(label='جست‌وجو', required=False, max_length=150,
                        widget=forms.SearchInput(attrs={'placeholder': 'عنوان یا توضیحات'}))
    scope = forms.ModelChoiceField(label='حوزه', required=False, queryset=Scope.objects.none(),
                                   empty_label='همهٔ حوزه‌های مجاز')

    def __init__(self, *args, scopes, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['scope'].queryset = scopes


class ExperienceForm(forms.ModelForm):
    scope = forms.ModelChoiceField(label='موضوع اصلی', queryset=Scope.objects.none())
    video_url = forms.URLField(label='لینک ویدیو', required=False, max_length=1000, assume_scheme='https',
                               help_text='مثلاً لینک صفحهٔ ویدیو در آپارات. لینک در برگه‌ای جدا باز می‌شود.')
    remove_photo = forms.BooleanField(label='حذف تصویر فعلی', required=False)
    remove_video = forms.BooleanField(label='حذف فایل ویدیوی فعلی', required=False)

    class Meta:
        model = Experience
        fields = ('scope', 'subgroup', 'title', 'body', 'happened_on', 'photo', 'remove_photo',
                  'video', 'remove_video', 'video_url')
        widgets = {
            'photo': forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
            'video': forms.FileInput(attrs={'accept': 'video/mp4,video/webm'}),
        }
        help_texts = {'photo': 'JPG، PNG یا WebP تا ۱۰ مگابایت.',
                      'video': 'MP4 یا WebM تا ۱۰۰ مگابایت.'}

    def __init__(self, *args, scopes, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            scopes = scopes.filter(pk=self.instance.subgroup.scope_id)
            self.initial['scope'] = self.instance.subgroup.scope_id
        else:
            self.initial['happened_on'] = timezone.localdate()
        self.fields['happened_on'] = JalaliDateField(label='تاریخ رخداد (شمسی)', required=False)
        for field in ('photo', 'video'):
            if not getattr(self.instance, field):
                del self.fields[f'remove_{field}']
        self.fields['scope'].queryset = scopes
        self.fields['subgroup'].queryset = Subgroup.objects.filter(scope__in=scopes).select_related('scope')

    def clean_photo(self):
        upload = self.cleaned_data['photo']
        if isinstance(upload, UploadedFile):
            expected = IMAGE_TYPES.get(Path(upload.name).suffix.lower())
            if not expected or upload.image.format != expected[1]:
                raise ValidationError('پسوند تصویر با فرمت فایل سازگار نیست.')
            if upload.image.width * upload.image.height > 30_000_000:
                raise ValidationError('ابعاد تصویر نباید بیشتر از ۳۰ مگاپیکسل باشد.')
        return upload

    def clean(self):
        data = super().clean()
        scope, subgroup = data.get('scope'), data.get('subgroup')
        if scope is not None and subgroup is not None and subgroup.scope_id != scope.pk:
            self.add_error('subgroup', 'زیرگروه باید متعلق به موضوع اصلی انتخاب‌شده باشد.')
        for field in ('photo', 'video'):
            if data.get(f'remove_{field}') and field not in self.errors:
                if isinstance(data.get(field), UploadedFile):
                    self.add_error(field, 'برای جایگزینی فایل، تیک حذف را بردارید.')
                else:
                    data[field] = False
        return data
