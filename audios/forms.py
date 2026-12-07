
import re
import jdatetime

from datetime import date
from django import forms
from django.core.exceptions import ValidationError

from .models import Audio


class JalaliDateInput(forms.TextInput):
    def format_value(self, value):
        if isinstance(value, date):
            value = jdatetime.date.fromgregorian(date=value)
            return value.strftime('%Y/%m/%d')

        return super().format_value(value)


class JalaliDateField(forms.DateField):
    def to_python(self, value):
        if not value:
            return None

        value = str(value).strip()

        # تبدیل اعداد فارسی و عربی به انگلیسی
        digits = '۰۱۲۳۴۵۶۷۸۹'
        arabic_digits = '٠١٢٣٤٥٦٧٨٩'

        for i in range(10):
            value = value.replace(digits[i], str(i))
            value = value.replace(arabic_digits[i], str(i))

        parts = re.split(r'[/.-]', value)

        if len(parts) != 3:
            raise ValidationError('تاریخ را به شکل 1405/09/15 وارد کنید.')

        try:
            year, month, day = map(int, parts)
            jalali_date = jdatetime.date(year, month, day)
            return jalali_date.togregorian()
        except ValueError:
            raise ValidationError('تاریخ شمسی واردشده معتبر نیست.')


class AudioAdminForm(forms.ModelForm):
    event_date = JalaliDateField(
        label='تاریخ مراسم (شمسی)',
        widget=JalaliDateInput(
            attrs={'placeholder': 'مثلاً 1405/09/15'}
        )
    )

    class Meta:
        model = Audio
        fields = '__all__'
