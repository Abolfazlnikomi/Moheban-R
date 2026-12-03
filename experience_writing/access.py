from .models import Scope


def experience_access(request):
    if not hasattr(request, '_experience_access'):
        user = request.user
        request._experience_access = None
        if user.is_authenticated and user.is_active:
            if user.is_superuser:
                request._experience_access = Scope.objects.all()
            else:
                access = getattr(user, 'experience_access', None)
                if access is not None and access.enabled:
                    request._experience_access = access.scopes.all()
    return request._experience_access


def can_write_experiences(request):
    if experience_access(request) is None:
        return False
    return request.user.is_superuser or request.user.experience_access.can_write
