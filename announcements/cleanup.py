
import logging
from datetime import timedelta
from django.db.models import FileField, Q
from django.apps import apps
from django.db import transaction
from django.db.models import FileField
from django.utils import timezone

from .models import Announcement


logger = logging.getLogger(__name__)


def get_expired_announcements(now=None):
    if now is None:
        now = timezone.now()

    default_expiration = now - timedelta(days=14)

    return Announcement.objects.filter(
        published=True,
        published_at__isnull=False,
    ).filter(
        Q(expires_at__lte=now)
        | Q(
            expires_at__isnull=True,
            published_at__lte=default_expiration,
        )
    )


# def models_expiration_filter(now, default_expiration):
#     from django.db.models import Q

#     return (
#         Q(expires_at__lte=now)
#         | Q(
#             expires_at__isnull=True,
#             published_at__lte=default_expiration,
#         )
#     )


def collect_announcement_files(announcement):
    """
    فایل‌های عکس شاخص، ویدئو و تصاویر پیوست را جمع‌آوری می‌کند.
    تمام فیلدهای FileField و ImageField مدل اطلاعیه بررسی می‌شوند.
    """
    files = []
    objects = [announcement]
    objects.extend(announcement.images.all())

    for obj in objects:
        for field in obj._meta.concrete_fields:
            if not isinstance(field, FileField):
                continue

            file_value = getattr(obj, field.name, None)

            if file_value and file_value.name:
                files.append((field.storage, file_value.name))

    # حذف فایل‌های تکراری
    unique_files = []
    seen = set()

    for storage, name in files:
        key = (id(storage), name)

        if key not in seen:
            seen.add(key)
            unique_files.append((storage, name))

    return unique_files


def file_is_used_elsewhere(storage, file_name):
    """
    بررسی می‌کند فایل در رکورد دیگری از پروژه استفاده نشده باشد.
    """
    for model in apps.get_models():
        for field in model._meta.concrete_fields:
            if not isinstance(field, FileField):
                continue

            if field.storage != storage:
                continue

            if model._default_manager.filter(
                **{field.name: file_name}
            ).exists():
                return True

    return False


def delete_unused_files(files):
    """
    فقط فایل‌هایی را حذف می‌کند که دیگر در دیتابیس استفاده نمی‌شوند.
    خطای هر فایل جداگانه ثبت می‌شود.
    """
    errors = []
    deleted_count = 0

    for storage, file_name in files:
        try:
            if file_is_used_elsewhere(storage, file_name):
                logger.warning(
                    'File was not deleted because it is still in use: %s',
                    file_name,
                )
                continue

            storage.delete(file_name)
            deleted_count += 1

        except Exception:
            logger.exception(
                'Could not delete announcement file: %s',
                file_name,
            )
            errors.append(file_name)

    return deleted_count, errors


def delete_expired_announcement(announcement):
    """
    ابتدا اطلاعیه را از دیتابیس حذف می‌کند،
    سپس فایل‌های رسانه‌ای بدون استفاده آن را پاک می‌کند.
    """
    files = collect_announcement_files(announcement)

    with transaction.atomic():
        announcement.delete()

    # این قسمت پس از موفقیت تراکنش دیتابیس اجرا می‌شود.
    return delete_unused_files(files)
