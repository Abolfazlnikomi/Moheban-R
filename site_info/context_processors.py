from .features import get_features


def site_features(request):
    return {'features': get_features(request)}
