from django import template

from site_ui.jalali import jalali_display

register = template.Library()
register.filter('jalali_date', jalali_display)
