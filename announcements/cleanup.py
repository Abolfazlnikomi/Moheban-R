import logging

from django.apps import apps
from django.db import transaction
from django.db.models import FileField

logger = logging.getLogger(__name__)


def _files_for(objects):
    files = {}
    for instance in objects:
        for field in instance._meta.concrete_fields:
            if isinstance(field, FileField) and (value := getattr(instance, field.name)):
                files[id(field.storage), value.name] = (field.storage, value.name)
    return files.values()


def _file_in_use(storage, name):
    for model in apps.get_models():
        for field in model._meta.concrete_fields:
            if isinstance(field, FileField) and field.storage == storage:
                if model._base_manager.filter(**{field.name: name}).exists():
                    return True
    return False


def delete_expired(queryset, pk, related_names):
    with transaction.atomic():
        instance = queryset.select_for_update().filter(pk=pk).first()
        if instance is None:
            return False, 0, 0
        objects = [instance]
        for name in related_names:
            objects.extend(getattr(instance, name).all())
        files = _files_for(objects)
        instance.delete()

    deleted = errors = 0
    for storage, name in files:
        try:
            if not _file_in_use(storage, name):
                storage.delete(name)
                deleted += 1
        except Exception:
            errors += 1
            logger.exception('Could not remove expired content file: %s', name)
    return True, deleted, errors
