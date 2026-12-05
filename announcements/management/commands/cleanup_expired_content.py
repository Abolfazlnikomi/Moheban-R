from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from announcements.cleanup import delete_expired
from announcements.models import Announcement
from reports_media.models import MediaPost


class Command(BaseCommand):
    help = 'Delete expired announcements and reports, including files no longer in use.'
    announcement_only = False

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='List expired content without deleting it.')

    def handle(self, *args, **options):
        now = timezone.now()
        targets = [(Announcement, ('images', 'attachments'))]
        if not self.announcement_only:
            targets.append((MediaPost, ('attachments',)))
        removed = files = errors = 0
        for model, related in targets:
            expired = model.objects.filter(expires_at__lte=now)
            records = list(expired.order_by('pk').values_list('pk', 'title'))
            for pk, title in records:
                if options['dry_run']:
                    self.stdout.write(f'{model.__name__} {pk}: {title}')
                    continue
                deleted, file_count, file_errors = delete_expired(expired, pk, related)
                removed += deleted
                files += file_count
                errors += file_errors
        if options['dry_run']:
            self.stdout.write('Dry run finished. No data was deleted.')
        else:
            self.stdout.write(f'Deleted {removed} content records and {files} files.')
        if errors:
            raise CommandError(f'Could not remove {errors} file(s); see logs.')
