from datetime import datetime, timezone
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.audit import log_audit_event
from accounts.models import TravelPreference, TravellerProfile, UserRole
from accounts.serializers import (
    LoginSerializer,
    RegisterSerializer,
    TravelPreferenceSerializer,
    TravellerProfileSerializer,
    UserSummarySerializer,
)


def _issue_tokens(user) -> dict[str, str]:
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_audit_event(
            request,
            action="USER_REGISTERED",
            entity_type="UserAccount",
            entity_id=user.id,
            actor_user=user,
            after_json={"email": user.email, "full_name": user.full_name},
        )
        return Response(
            {
                "user": UserSummarySerializer(user).data,
                "tokens": _issue_tokens(user),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        log_audit_event(
            request,
            action="USER_LOGGED_IN",
            entity_type="UserAccount",
            entity_id=user.id,
            actor_user=user,
        )
        return Response(
            {
                "user": UserSummarySerializer(user).data,
                "tokens": _issue_tokens(user),
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        raw_refresh = request.data.get("refresh")
        if not raw_refresh:
            return Response(
                {"error": {"code": "MISSING_REFRESH_TOKEN", "message": "Refresh token is required.", "details": {}, "correlation_id": getattr(request, "correlation_id", "")}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(raw_refresh)
            token.blacklist()
        except TokenError:
            pass

        log_audit_event(
            request,
            action="USER_LOGGED_OUT",
            entity_type="UserAccount",
            entity_id=request.user.id,
        )
        return Response({"status": "logged_out"}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = TravellerProfile.objects.get_or_create(user=request.user)
        return Response(
            {
                "user": UserSummarySerializer(request.user).data,
                "profile": TravellerProfileSerializer(profile).data,
            }
        )

    def patch(self, request):
        profile, _ = TravellerProfile.objects.get_or_create(user=request.user)
        before = TravellerProfileSerializer(profile).data
        serializer = TravellerProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        after = TravellerProfileSerializer(profile).data

        log_audit_event(
            request,
            action="PROFILE_UPDATED",
            entity_type="TravellerProfile",
            entity_id=profile.id,
            before_json=before,
            after_json=after,
        )
        return Response(
            {
                "user": UserSummarySerializer(request.user).data,
                "profile": after,
            }
        )

    @transaction.atomic
    def delete(self, request):
        user = request.user
        user_id = user.id

        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)

        TravellerProfile.objects.filter(user=user).delete()
        TravelPreference.objects.filter(user=user).delete()
        UserRole.objects.filter(user=user).delete()

        user.email = f"deleted-{user_id}@redacted.local"
        user.full_name = "Deleted User"
        user.set_unusable_password()
        user.is_active = False
        user.save()

        log_audit_event(
            request,
            action="ACCOUNT_PII_ERASED",
            entity_type="UserAccount",
            entity_id=user_id,
            actor_user=user,
            reason="User-initiated account deletion and PII erasure (FR-004).",
        )
        return Response({"status": "account_erased"}, status=status.HTTP_200_OK)


class PreferenceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefs = TravelPreference.objects.filter(user=request.user).order_by("category", "preference_key")
        return Response(TravelPreferenceSerializer(prefs, many=True).data)

    def post(self, request):
        serializer = TravelPreferenceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pref = serializer.save(user=request.user)
        log_audit_event(
            request,
            action="PREFERENCE_CREATED",
            entity_type="TravelPreference",
            entity_id=pref.id,
            after_json=TravelPreferenceSerializer(pref).data,
        )
        return Response(TravelPreferenceSerializer(pref).data, status=status.HTTP_201_CREATED)


class PreferenceDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pref_id):
        pref = get_object_or_404(TravelPreference, id=pref_id, user=request.user)
        snapshot = TravelPreferenceSerializer(pref).data
        pid = pref.id
        pref.delete()
        log_audit_event(
            request,
            action="PREFERENCE_DELETED",
            entity_type="TravelPreference",
            entity_id=pid,
            before_json=snapshot,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile, _ = TravellerProfile.objects.get_or_create(user=user)
        prefs = TravelPreference.objects.filter(user=user)
        log_audit_event(
            request,
            action="PROFILE_DATA_EXPORTED",
            entity_type="UserAccount",
            entity_id=user.id,
        )
        return Response(
            {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "user": UserSummarySerializer(user).data,
                "profile": TravellerProfileSerializer(profile).data,
                "preferences": TravelPreferenceSerializer(prefs, many=True).data,
                "audit_event_count": user.audit_events.count(),
            }
        )