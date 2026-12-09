from decimal import Decimal
from rest_framework import serializers
from accounts.models import TravelPreference, UserAccount
from trips.models import Trip, TripMember


class TripSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source="owner_user.email", read_only=True)
    my_role = serializers.SerializerMethodField()
    my_invite_status = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            "id",
            "title",
            "start_date",
            "end_date",
            "party_size",
            "base_currency",
            "budget_cap",
            "status",
            "owner_user",
            "owner_email",
            "my_role",
            "my_invite_status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner_user", "owner_email", "my_role", "my_invite_status", "created_at", "updated_at"]

    def _get_membership(self, obj: Trip):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        return obj.members.filter(user=request.user).first()

    def get_my_role(self, obj: Trip):
        m = self._get_membership(obj)
        return m.member_role if m else None

    def get_my_invite_status(self, obj: Trip):
        m = self._get_membership(obj)
        return m.invite_status if m else None

    def validate_party_size(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError("Party size must be at least 1.")
        return value

    def validate_base_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Base currency must be a 3-letter ISO-4217 code (e.g., USD, LKR).")
        return cleaned

    def validate_budget_cap(self, value: Decimal) -> Decimal:
        if value < Decimal("0.00"):
            raise serializers.ValidationError("Budget cap cannot be negative.")
        return value

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and start > end:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})

        if self.instance is not None and "status" in attrs:
            new_status = attrs["status"]
            if not self.instance.can_transition_to(new_status):
                raise serializers.ValidationError(
                    {"status": f"Invalid status transition from {self.instance.status} to {new_status}."}
                )
        return attrs


class SharedPreferenceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = TravelPreference
        fields = ["id", "category", "preference_key", "preference_value"]


class TripMemberSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    shared_preferences = serializers.SerializerMethodField()

    class Meta:
        model = TripMember
        fields = [
            "id",
            "user_id",
            "email",
            "full_name",
            "member_role",
            "invite_status",
            "joined_at",
            "shared_preferences",
        ]
        read_only_fields = ["id", "user_id", "email", "full_name", "joined_at", "shared_preferences"]

    def get_shared_preferences(self, obj: TripMember):
        if obj.invite_status != TripMember.InviteStatus.ACCEPTED:
            return []
        shared_qs = TravelPreference.objects.filter(
            user=obj.user, visibility=TravelPreference.Visibility.SHARED
        ).order_by("category", "preference_key")
        return SharedPreferenceItemSerializer(shared_qs, many=True).data


class TripInviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    member_role = serializers.ChoiceField(
        choices=TripMember.MemberRole.choices, default=TripMember.MemberRole.PARTICIPANT
    )

    def validate_email(self, value: str) -> UserAccount:
        normalized = value.strip().lower()
        user = UserAccount.objects.filter(email=normalized, is_active=True).first()
        if user is None:
            raise serializers.ValidationError("No active TripSphere user found with this email.")
        return user