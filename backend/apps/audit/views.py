from rest_framework import generics
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.users.permissions import HasAdminPermission


class AuditLogListView(generics.ListAPIView):
    """Read-only admin endpoint to inspect platform audit logs."""

    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [HasAdminPermission("audit.view")]
    filterset_fields = ("action", "entity_type", "actor_role")
    search_fields = ("entity_id", "action", "actor__email")
