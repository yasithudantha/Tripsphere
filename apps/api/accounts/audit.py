import json
import uuid
from django.core.serializers.json import DjangoJSONEncoder
from accounts.models import AuditEvent
from core.middleware import current_correlation_id


def _to_json_safe(payload):
    if payload is None:
        return None
    return json.loads(json.dumps(payload, cls=DjangoJSONEncoder))


def log_audit_event(
    request,
    action: str,
    entity_type: str,
    entity_id=None,
    actor_user=None,
    before_json=None,
    after_json=None,
    reason: str = "",
):
    raw_cid = getattr(request, "correlation_id", None) or current_correlation_id.get()
    try:
        cid = uuid.UUID(str(raw_cid))
    except (ValueError, TypeError):
        cid = uuid.uuid4()

    user = actor_user
    if user is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        user = request.user

    actor_role = ""
    if user is not None:
        first_role = user.user_roles.select_related("role").first()
        actor_role = first_role.role.code if first_role else ("SUPERUSER" if user.is_superuser else "")

    return AuditEvent.objects.create(
        actor_user=user,
        actor_role=actor_role,
        correlation_id=cid,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_json=_to_json_safe(before_json),
        after_json=_to_json_safe(after_json),
        reason=reason,
    )