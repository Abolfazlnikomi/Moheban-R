import re
from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.forms import inlineformset_factory

from .jalali import JalaliDateField, jalali_display
from .models import (CampaignEntry, CampaignField, VolunteerApplication, VolunteerField,
                     VolunteerSelection, VolunteerSettings)

DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def normalize_phone(value):
    value = re.sub(r'[\s-]+', '', value.translate(DIGITS))
    value = re.sub(r'^(?:\+98|0098)', '0', value)
    if not re.fullmatch(r'09[0-9]{9}', value):
        raise ValidationError('شمارهٔ موبایل معتبر وارد کنید؛ مانند 09123456789.')
    return value


class PhoneField(forms.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=32, widget=forms.TextInput(attrs={'type': 'tel', 'dir': 'ltr'}), **kwargs)

    def clean(self, value):
        value = super().clean(value)
        return normalize_phone(value) if value else ''


class VolunteerQuestionForm(forms.ModelForm):
    class Meta:
        model = VolunteerField
        fields = ('label', 'kind', 'options', 'required', 'active', 'order')
        widgets = {'options': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.key:
            self.fields['kind'].disabled = True


VolunteerQuestionSet = inlineformset_factory(
    VolunteerSettings, VolunteerField, form=VolunteerQuestionForm,
    extra=1, can_delete=False, max_num=80, validate_max=True,
)


class SingleOptionField(forms.ChoiceField):
    def clean(self, value):
        if isinstance(value, list):
            if len(value) != 1:
                raise ValidationError('فقط یک گزینه انتخاب کنید.')
            value = value[0]
        return super().clean(value)


class SingleOptionWidget(forms.RadioSelect):
    def value_from_datadict(self, data, files, name):
        return data.getlist(name) if hasattr(data, 'getlist') and len(data.getlist(name)) > 1 else data.get(name)


class NationalIDField(forms.CharField):
    def clean(self, value):
        value = super().clean(value).translate(DIGITS)
        if not value:
            return ''
        if re.fullmatch(r'[0-9]{10}', value) and len(set(value)) > 1:
            remainder = sum(int(digit) * weight for digit, weight in zip(value[:9], range(10, 1, -1))) % 11
            if int(value[-1]) == (remainder if remainder < 2 else 11 - remainder):
                return value
        raise ValidationError('کد ملی معتبر وارد کنید.')


class VolunteerForm(forms.Form):
    def __init__(self, *args, questions, **kwargs):
        super().__init__(*args, **kwargs)
        self.questions = questions
        for question in questions:
            self.fields[self.field_name(question)] = self.build_field(question)

    @staticmethod
    def field_name(question):
        return question.key or f'custom_{question.pk}'

    @staticmethod
    def build_field(question):
        args = {'label': question.label, 'required': question.required}
        if question.key == 'phone':
            return PhoneField(**args)
        if question.key == 'national_id':
            return NationalIDField(max_length=10, min_length=10,
                                   widget=forms.TextInput(attrs={'inputmode': 'numeric', 'dir': 'ltr'}), **args)
        if question.kind == VolunteerField.Kind.DATE:
            return JalaliDateField(birth_date=question.key == 'birth_date', **args)
        if question.kind in VolunteerField.CHOICE_KINDS:
            choices = [(value, value) for value in question.option_values()]
            if question.kind == VolunteerField.Kind.MULTIPLE:
                return forms.MultipleChoiceField(choices=choices, widget=forms.CheckboxSelectMultiple, **args)
            if not question.required:
                choices.insert(0, ('', 'بدون انتخاب'))
            return SingleOptionField(choices=choices, widget=SingleOptionWidget, **args)
        if question.kind == VolunteerField.Kind.LONG_TEXT:
            return forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows': 4}), **args)
        return forms.CharField(max_length=100 if question.key else 250, **args)

    @transaction.atomic
    def save(self):
        application = VolunteerApplication()
        selections = []
        for question in self.questions:
            value = self.cleaned_data[self.field_name(question)]
            if question.key:
                setattr(application, question.key, value)
                continue
            if question.kind in VolunteerField.CHOICE_KINDS and value:
                for option in dict.fromkeys(value if isinstance(value, list) else [value]):
                    selections.append(VolunteerSelection(application=application, field=question, value=option))
            if question.kind == VolunteerField.Kind.DATE:
                value = jalali_display(value)
            application.answers.append({'id': question.pk, 'label': question.label, 'value': value})
        application.save()
        VolunteerSelection.objects.bulk_create(selections)
        return application


class CampaignEntryForm(forms.ModelForm):
    phone = PhoneField(label='شماره تماس')

    class Meta:
        model = CampaignEntry
        fields = ('full_name', 'phone')

    def __init__(self, *args, campaign, **kwargs):
        super().__init__(*args, **kwargs)
        self.campaign = campaign
        self.definitions = list(campaign.fields.all())
        for definition in self.definitions:
            options = {'label': definition.label, 'required': definition.required}
            if definition.kind in (CampaignField.Kind.CHOICE, CampaignField.Kind.YES_NO):
                values = definition.option_values() if definition.kind == CampaignField.Kind.CHOICE else ['بله', 'خیر']
                form_field = forms.ChoiceField(choices=[('', 'انتخاب کنید'), *((value, value) for value in values)], **options)
            elif definition.kind == CampaignField.Kind.LONG_TEXT:
                form_field = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows': 4}), **options)
            else:
                form_field = forms.CharField(max_length=250, **options)
            self.fields[f'custom_{definition.pk}'] = form_field

    def save(self, commit=True):
        entry = super().save(commit=False)
        entry.campaign = self.campaign
        entry.answers = [
            {'id': definition.pk, 'label': definition.label, 'value': self.cleaned_data[f'custom_{definition.pk}']}
            for definition in self.definitions
        ]
        if commit:
            entry.save()
        return entry
