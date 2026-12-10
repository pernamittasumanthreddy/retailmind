"""Authentication, profile, user administration, and local password reset views."""

from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.services import get_client_ip, record_audit_log
from .models import LoginActivity, PasswordResetToken, Role, User
from .permissions import RolePermission
from .serializers import (
    LoginActivitySerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    RoleSerializer,
    UserSerializer,
    ensure_default_roles,
)


def _issue_tokens(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class RegisterView(APIView):
    """Self-service registration for new retail store users."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = _issue_tokens(user)
        record_audit_log(
            actor=user,
            store=user.active_store,
            action="USER_REGISTERED",
            resource_type="User",
            resource_id=user.id,
            summary=f"Registered user {user.email} as {user.role_code}",
            request=request,
        )
        return Response(
            {
                "tokens": tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate user with email/password, issue JWT, and log login activity."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        ip = get_client_ip(request)
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:512]
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            candidate = User.objects.filter(email__iexact=email).first()
            LoginActivity.objects.create(
                user=candidate,
                email_attempted=email or "unknown@local",
                success=False,
                ip_address=ip,
                user_agent=ua,
                failure_reason=str(serializer.errors.get("detail", "Invalid credentials")),
            )
            return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)

        user = serializer.validated_data["user"]
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        LoginActivity.objects.create(
            user=user,
            email_attempted=user.email,
            success=True,
            ip_address=ip,
            user_agent=ua,
        )
        record_audit_log(
            actor=user,
            store=user.active_store,
            action="USER_LOGIN",
            resource_type="User",
            resource_id=user.id,
            summary=f"User {user.email} signed in",
            request=request,
        )
        return Response(
            {
                "tokens": _issue_tokens(user),
                "user": UserSerializer(user).data,
            }
        )


class LogoutView(APIView):
    """Blacklist refresh token on logout."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        record_audit_log(
            actor=request.user,
            store=request.user.active_store,
            action="USER_LOGOUT",
            resource_type="User",
            resource_id=request.user.id,
            summary=f"User {request.user.email} signed out",
            request=request,
        )
        return Response({"detail": "Successfully signed out."})


class ProfileView(APIView):
    """Read or update authenticated user's own profile and active store."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        record_audit_log(
            actor=request.user,
            store=request.user.active_store,
            action="PROFILE_UPDATED",
            resource_type="User",
            resource_id=request.user.id,
            summary=f"Updated profile for {request.user.email}",
            request=request,
        )
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    """Allow authenticated user to change their password."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"current_password": ["Current password is incorrect."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()
        record_audit_log(
            actor=request.user,
            store=request.user.active_store,
            action="PASSWORD_CHANGED",
            resource_type="User",
            resource_id=request.user.id,
            summary=f"User {request.user.email} changed password",
            request=request,
        )
        return Response({"detail": "Password updated successfully."})


class PasswordResetRequestView(APIView):
    """Local offline password reset token generator."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, account_status=User.STATUS_ACTIVE).first()
        if not user:
            return Response(
                {
                    "detail": "If an active account exists for that email, a local reset token was generated.",
                }
            )
        reset_obj = PasswordResetToken.issue_for_user(user)
        record_audit_log(
            actor=user,
            store=user.active_store,
            action="PASSWORD_RESET_REQUESTED",
            resource_type="User",
            resource_id=user.id,
            summary=f"Local password reset token generated for {user.email}",
            request=request,
        )
        return Response(
            {
                "detail": "Local password reset token generated. Enter this token to set a new password.",
                "local_reset_token": reset_obj.token,
                "expires_at": reset_obj.expires_at,
            }
        )


class PasswordResetConfirmView(APIView):
    """Confirm local password reset using generated verification token."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reset_obj = (
            PasswordResetToken.objects.select_related("user")
            .filter(token=serializer.validated_data["token"])
            .first()
        )
        if not reset_obj or not reset_obj.is_valid:
            return Response(
                {"detail": "Reset token is invalid or expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = reset_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        reset_obj.used_at = timezone.now()
        reset_obj.save(update_fields=["used_at"])
        record_audit_log(
            actor=user,
            store=user.active_store,
            action="PASSWORD_RESET_COMPLETED",
            resource_type="User",
            resource_id=user.id,
            summary=f"Password reset completed for {user.email}",
            request=request,
        )
        return Response({"detail": "Password has been reset. You may now log in."})


class RoleListView(APIView):
    """List system RBAC roles."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        ensure_default_roles()
        return Response(RoleSerializer(Role.objects.all(), many=True).data)


class UserViewSet(viewsets.ModelViewSet):
    """Super Admin and Store Owner user administration."""

    serializer_class = UserSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner"]
    search_fields = ["email", "first_name", "last_name", "username"]
    filterset_fields = ["account_status", "role__code"]

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.select_related("role", "active_store").prefetch_related("assigned_stores")
        if user.is_super_admin:
            return qs.order_by("-created_at")
        return qs.filter(assigned_stores__in=user.assigned_stores.all()).distinct().order_by("-created_at")

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        password = data.pop("password", None) or "RetailMind#2026"
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        user.set_password(password)
        if not user.active_store and user.assigned_stores.exists():
            user.active_store = user.assigned_stores.first()
        user.save()
        record_audit_log(
            actor=request.user,
            store=user.active_store,
            action="USER_CREATED",
            resource_type="User",
            resource_id=user.id,
            summary=f"Admin created user {user.email} ({user.role_code})",
            request=request,
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        user = serializer.save()
        record_audit_log(
            actor=self.request.user,
            store=user.active_store,
            action="USER_UPDATED",
            resource_type="User",
            resource_id=user.id,
            summary=f"Updated user {user.email} (status={user.account_status}, role={user.role_code})",
            request=self.request,
        )


class LoginActivityViewSet(viewsets.ReadOnlyModelViewSet):
    """View login activity logs scoped by role."""

    serializer_class = LoginActivitySerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner"]
    filterset_fields = ["success"]
    search_fields = ["email_attempted", "ip_address"]

    def get_queryset(self):
        user = self.request.user
        qs = LoginActivity.objects.select_related("user").all()
        if user.is_super_admin:
            return qs
        return qs.filter(user__assigned_stores__in=user.assigned_stores.all()).distinct()
