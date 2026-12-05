from django.http import Http404

from .models import SiteFeatures


SECTION_FEATURES = {
    'announcements': 'announcements',
    'audios': 'audios',
    'donations': 'donations',
    'experience_writing': 'experiences',
    'live': 'live',
    'night_gatherings': 'gatherings',
    'publications': 'publications',
    'registrations_campaigns': 'campaigns',
    'reports_media': 'reports',
}
ROUTE_FEATURES = {
    'registrations_campaigns:volunteer': ('volunteers',),
    'publications:newsletter': ('publications', 'newsletter'),
    'publications:subscription': ('publications', 'newsletter'),
    'publications:comment': ('publications', 'article_comments'),
    'publications:rate': ('publications', 'article_ratings'),
}


def get_features(request=None):
    if request is None or not hasattr(request, '_site_features'):
        config = SiteFeatures.objects.filter(pk=1).first() or SiteFeatures(pk=1)
        if request is None:
            return config
        request._site_features = config
    return request._site_features


def required_features(view_name):
    if view_name in ROUTE_FEATURES:
        return ROUTE_FEATURES[view_name]
    feature = SECTION_FEATURES.get(view_name.split(':', 1)[0])
    return (feature,) if feature else ()


def route_enabled(config, view_name):
    return all(getattr(config, key) for key in required_features(view_name))


class SiteFeaturesMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view, args, kwargs):
        if (match := request.resolver_match) and required_features(match.view_name):
            if not route_enabled(get_features(request), match.view_name):
                raise Http404
