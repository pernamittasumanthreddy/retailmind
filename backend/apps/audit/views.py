"""Audit log serializers and views."""

from rest_framework import serializers, viewsets
from apps.accounts.permissions import RolePermission
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default=None)
    actor_name = serializers.SerializerMethodField()
    store_name = serializers.CharField(source="store.name", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_name",
            "store",
            "store_name",
            "action",
            "resource_type",
            "resource_id",
            "summary",
            "metadata",
            "ip_address",
            "created_at",
        ]

    def get_actor_name(self, obj):
        if not obj.actor:
            return "System"
        return obj.actor.get_full_name() or obj.actor.username


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for security and operational audit logs."""

    serializer_class = AuditLogSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner"]
    filterset_fields = ["action", "resource_type", "store"]
    search_fields = ["summary", "action", "resource_type", "actor__email"]
    ordering_fields = ["created_at", "action"]

    def get_queryset(self):
        user = self.request.user
        qs = AuditLog.objects.select_related("actor", "store").all()
        if user.is_super_admin:
            return qs
        return qs.filter(store__in=user.assigned_stores.all())
