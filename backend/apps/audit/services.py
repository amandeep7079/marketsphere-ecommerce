from apps.audit.middleware import get_current_ip
from apps.audit.models import AuditLog


def log_audit_event(
    *,
    actor=None,
    action: str,
    entity_type: str,
    entity_id: str,
    before_state=None,
    after_state=None,
    request=None,
):
    """Create an immutable audit log entry."""
    ip = None
    if request is not None:
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
    else:
        ip = get_current_ip()

    return AuditLog.objects.create(
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        actor_role=getattr(actor, "role", "") if actor else "",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        before_state=before_state,
        after_state=after_state,
        ip_address=ip,
    )
