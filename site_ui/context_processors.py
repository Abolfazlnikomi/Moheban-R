THEMES = {
    'accounts': 'account',
    'announcements': 'announcements',
    'donations': 'donations',
    'experience_writing': 'experience',
    'feedback_polls': 'feedback',
    'home_page': 'home',
    'live': 'live',
    'night_gatherings': 'gatherings',
    'publications': 'magazine',
    'reports_media': 'reports',
    'staff_panel': 'workspace',
}


def site_theme(request):
    match = request.resolver_match
    if match and match.namespace == 'registrations_campaigns':
        theme = 'volunteer' if match.url_name == 'volunteer' else 'campaigns'
    elif match and match.namespace == 'staff_panel' and match.url_name == 'live_management':
        theme = 'live-management'
    elif match and match.url_name in ('home', 'login', 'account', 'password_change', 'password_change_done'):
        theme = 'home' if match.url_name == 'home' else 'account'
    else:
        theme = THEMES.get(match.namespace, 'default') if match else 'default'
    return {'site_theme': theme}
