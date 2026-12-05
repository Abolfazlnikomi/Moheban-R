from urllib.parse import urlsplit

from django.core.mail import get_connection, send_mail
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from publications.models import MagazineProfile, NewsletterDelivery, NewsletterSubscription, Publication
from site_info.features import get_features, route_enabled


class Command(BaseCommand):
    help = 'Send unsent notifications for the newest public issue. Schedule one instance at a time.'

    def add_arguments(self, parser):
        parser.add_argument('--site-url', required=True)

    def handle(self, *args, **options):
        if not route_enabled(get_features(), 'publications:newsletter'):
            self.stdout.write('The magazine newsletter is disabled.')
            return
        site_url = options['site_url'].rstrip('/')
        origin = urlsplit(site_url)
        if (origin.scheme not in ('https', 'http') or not origin.hostname or origin.username or
                origin.path or origin.query or origin.fragment):
            raise CommandError('Provide the site origin, without a path or credentials.')
        issue = Publication.visible().filter(is_public=True, number__isnull=False).first()
        if not issue:
            self.stdout.write('No numbered public issue is published.')
            return
        profile = MagazineProfile.objects.filter(pk=1).first() or MagazineProfile()
        subscriptions = NewsletterSubscription.objects.filter(
            user__is_active=True, created_at__lte=issue.published_at,
        ).exclude(user__email='').exclude(newsletterdelivery__issue=issue).select_related('user')
        issue_url = site_url + issue.get_absolute_url()
        unsubscribe = site_url + reverse('publications:newsletter')
        subject = f'{" ".join(profile.name.split())} — شمارهٔ {issue.number}'
        body = f'{issue.title}\n\nمطالعهٔ شماره: {issue_url}\n\nمدیریت یا لغو عضویت: {unsubscribe}'
        sent = 0
        with get_connection() as connection:
            for subscription in subscriptions.iterator():
                if send_mail(subject, body, None, [subscription.user.email], connection=connection):
                    NewsletterDelivery.objects.create(issue=issue, subscription=subscription)
                    sent += 1
        self.stdout.write(f'{sent} newsletter message(s) sent.')
