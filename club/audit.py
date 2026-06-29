"""Append-only audit logging for security-sensitive operations."""
from .models import AuditLog


def get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_action(request, action, resource_type, resource_id='', details=None):
    user = request.user if request.user.is_authenticated else None
    AuditLog.objects.create(
        actor=user,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else '',
        details=details or {},
        ip_address=get_client_ip(request),
    )
