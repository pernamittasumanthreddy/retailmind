"""Audit service helpers and standardized DRF exception handler."""

import logging
from typing import Any
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler
from .models import AuditLog

logger = logging.getLogger(__name__)


def get_client_ip(request) -> str | None:
    """Extract client IP safely from request headers."""
    if not request:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def record_audit_log(
    *,
    actor=None,
    store=None,
    action: str,
    resource_type: str,
    resource_id: Any = "",
    summary: str,
    metadata: dict | None = None,
    request=None,
) -> AuditLog:
    """Persist an audit log record."""
    return AuditLog.objects.create(
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        store=store,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else "",
        summary=summary,
        metadata=metadata or {},
        ip_address=get_client_ip(request),
    )


def retailmind_exception_handler(exc, context):
    """Consistent structured error responses without leaking internals."""
    response = exception_handler(exc, context)
    if response is not None:
        return response
    logger.exception("Unhandled API error in %s", context.get("view"))
    return Response(
        {"detail": "An unexpected internal error occurred. Please try again."},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
