import re
from html import unescape

import bleach
from django import forms
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.html import escape, linebreaks, strip_tags
from django.utils.safestring import mark_safe
from django_ckeditor_5.widgets import CKEditor5Widget


TAGS = ('p', 'br', 'h2', 'h3', 'h4', 'strong', 'b', 'em', 'i', 'u', 's', 'blockquote', 'a',
        'ul', 'ol', 'li', 'hr', 'figure', 'figcaption', 'table', 'thead', 'tbody', 'tr', 'th', 'td')
ATTRIBUTES = {
    'a': ['href', 'title'],
    'th': ['colspan', 'rowspan'], 'td': ['colspan', 'rowspan'],
    'figure': lambda tag, name, value: name == 'class' and value == 'table',
}
MARKUP = re.compile(r'</?(?:' + '|'.join(TAGS) + r')(?=[\s/>])', re.IGNORECASE)


def rich_html(value):
    if not value:
        return ''
    value = str(value)
    if not MARKUP.search(value):
        return mark_safe(linebreaks(escape(value)))
    return mark_safe(bleach.clean(
        value, tags=TAGS, attributes=ATTRIBUTES, protocols=('http', 'https', 'mailto'),
        strip=True,
    ))


def rich_plain(value):
    return ' '.join(unescape(strip_tags(rich_html(value))).split())


class EditorialWidget(CKEditor5Widget):
    def __init__(self, **kwargs):
        super().__init__(config_name='extends', **kwargs)

    def format_value(self, value):
        return str(rich_html(value))

    def use_required_attribute(self, initial):
        return False


class RichTextFormField(forms.CharField):
    widget = EditorialWidget

    def clean(self, value):
        value = super().clean(value)
        if not rich_plain(value):
            if self.required:
                raise ValidationError(self.error_messages['required'], code='required')
            return ''
        return str(rich_html(value))


class RichTextField(models.TextField):
    def formfield(self, **kwargs):
        kwargs.setdefault('widget', EditorialWidget)
        return super().formfield(form_class=RichTextFormField, **kwargs)
