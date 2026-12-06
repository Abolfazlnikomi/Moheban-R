from django import template
from django.templatetags.static import static
from django.urls import reverse

from site_info.models import FooterSettings

register = template.Library()


@register.simple_tag(takes_context=True)
def site_brand(context):
    request = context.get('request')
    if request is not None and hasattr(request, '_site_brand'):
        return request._site_brand
    settings = FooterSettings.objects.filter(pk=1).first()
    brand = {
        'settings': settings,
        'logo_url': reverse('site_logo') if settings and settings.logo else static('site_info/brand.svg'),
    }
    if request is not None:
        request._site_brand = brand
    return brand


@register.inclusion_tag('site_info/footer.html', takes_context=True)
def site_footer(context):
    brand = site_brand(context)
    settings = brand['settings']
    return {'footer_settings': settings, 'social_links': settings.links.all() if settings else (), 'brand': brand}
