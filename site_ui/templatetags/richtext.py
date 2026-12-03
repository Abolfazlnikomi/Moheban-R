from django import template

from site_ui.richtext import rich_html, rich_plain


register = template.Library()
register.filter('rich_html', rich_html)
register.filter('rich_plain', rich_plain)
