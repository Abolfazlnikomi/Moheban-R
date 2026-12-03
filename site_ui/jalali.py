from datetime import date

import jdatetime
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone


def jalali_display(value):
    if not value:
        return ''
    converted = jdatetime.date.fromgregorian(date=value)
    return f'{converted.year:04d}/{converted.month:02d}/{converted.day:02d}'


class JalaliWidget(forms.MultiWidget):
    use_fieldset = True

    def __init__(self, years):
        months = ('فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
                  'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند')
        super().__init__({
            'year': forms.Select(attrs={'aria-label': 'سال شمسی'}, choices=[('', 'سال'), *((n, n) for n in years)]),
            'month': forms.Select(attrs={'aria-label': 'ماه شمسی'},
                                  choices=[('', 'ماه'), *enumerate(months, 1)]),
            'day': forms.Select(attrs={'aria-label': 'روز ماه'}, choices=[('', 'روز'), *((n, n) for n in range(1, 32))]),
        })

    def decompress(self, value):
        if not value:
            return ['', '', '']
        converted = jdatetime.date.fromgregorian(date=value)
        return [converted.year, converted.month, converted.day]


class JalaliDateField(forms.Field):
    def __init__(self, *, birth_date=False, **kwargs):
        self.birth_date = birth_date
        self.today = timezone.localdate()
        year = jdatetime.date.fromgregorian(date=self.today).year
        self.min_year = 1278 if birth_date else 1200
        self.max_year = year if birth_date else year + 100
        super().__init__(widget=JalaliWidget(range(self.max_year, self.min_year - 1, -1)), **kwargs)

    def to_python(self, value):
        if not value or not any(value):
            return None
        try:
            year, month, day = map(int, value)
            if not self.min_year <= year <= self.max_year:
                raise ValueError
            result = jdatetime.date(year, month, day).togregorian()
            if self.birth_date and not date(1900, 1, 1) <= result <= self.today:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            raise ValidationError('روز، ماه و سال شمسی معتبر انتخاب کنید.', code='invalid')
        return result
