from .cleanup_expired_content import Command as CleanupCommand


class Command(CleanupCommand):
    help = 'Delete announcements with an explicit elapsed expiration and their unused media files.'
    announcement_only = True
