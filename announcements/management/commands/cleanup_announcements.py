
from django.core.management.base import BaseCommand

from announcements.cleanup import (
    delete_expired_announcement,
    get_expired_announcements,
)
from announcements.models import Announcement


class Command(BaseCommand):
    help = 'Delete expired announcements and their unused media files.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show expired announcements without deleting them.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        expired_ids = list(
            get_expired_announcements()
            .order_by('pk')
            .values_list('pk', flat=True)
        )

        total = len(expired_ids)

        if total == 0:
            self.stdout.write(
                self.style.SUCCESS(
                    'No expired announcements found.'
                )
            )
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'Dry run: {total} announcements would be deleted.'
                )
            )

            announcements = Announcement.objects.filter(
                pk__in=expired_ids
            ).order_by('pk')

            for announcement in announcements:
                self.stdout.write(
                    f'ID: {announcement.pk} | {announcement.title}'
                )

            self.stdout.write(
                self.style.WARNING(
                    'Dry run finished. No data was deleted.'
                )
            )
            return

        deleted_count = 0
        failed_count = 0
        file_errors = 0

        for announcement_id in expired_ids:
            try:
                announcement = Announcement.objects.get(
                    pk=announcement_id
                )

                deleted_files, errors = delete_expired_announcement(
                    announcement
                )

                deleted_count += 1
                file_errors += len(errors)

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Announcement {announcement_id} deleted. '
                        f'Files deleted: {deleted_files}'
                    )
                )

                if errors:
                    self.stderr.write(
                        self.style.ERROR(
                            f'Could not delete {len(errors)} file(s) '
                            f'for announcement {announcement_id}.'
                        )
                    )

            except Announcement.DoesNotExist:
                continue

            except Exception as error:
                failed_count += 1

                self.stderr.write(
                    self.style.ERROR(
                        f'Error deleting announcement '
                        f'{announcement_id}: {error}'
                    )
                )

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(f'Announcements deleted: {deleted_count}')
        )
        self.stdout.write(f'File deletion errors: {file_errors}')

        if failed_count:
            self.stdout.write(
                self.style.ERROR(
                    f'Failed announcements: {failed_count}'
                )
            )

        self.stdout.write(f'Total expired announcements: {total}')
