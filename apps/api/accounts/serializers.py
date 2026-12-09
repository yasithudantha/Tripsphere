from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from accounts.models import TravelPreference, TravellerProfile, UserAccount


class UserSummarySerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = UserAccount
        fields = ["id", "email", "full_name", "roles", "created_at"]

    def get_roles(self, obj: UserAccount) -> list[str]:
        return list(obj.user_roles.select_related("role").values_list("role__code", flat=True))


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150, min_length=2)
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if UserAccount.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def create(self, validated_data):
        return UserAccount.objects.create_user(
            email=validated_data["email"],
            full_name=validated_data["full_name"],
            password=validated_data["password"],
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        user = authenticate(request=self.context.get("request"), username=email, password=attrs["password"])
        if user is None or not user.is_active:
            raise AuthenticationFailed("Invalid email or password.")
        attrs["user"] = user
        return attrs


class TravellerProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", max_length=150, required=False)

    class Meta:
        model = TravellerProfile
        fields = ["full_name", "home_airport_iata", "preferred_currency", "default_timezone", "accessibility_notes", "updated_at"]
        read_only_fields = ["updated_at"]

    def validate_home_airport_iata(self, value: str) -> str:
        cleaned = value.strip().upper()
        if cleaned and (len(cleaned) != 3 or not cleaned.isalpha()):
            raise serializers.ValidationError("IATA code must be 3 letters (e.g., CMB, JFK) or empty.")
        return cleaned

    def validate_preferred_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO-4217 code (e.g., USD, LKR).")
        return cleaned

    def validate_default_timezone(self, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise serializers.ValidationError("Invalid IANA timezone identifier (e.g., UTC, Asia/Colombo).")
        return value

    def update(self, instance: TravellerProfile, validated_data):
        user_data = validated_data.pop("user", None)
        if user_data and "full_name" in user_data:
            instance.user.full_name = user_data["full_name"].strip()
            instance.user.save(update_fields=["full_name", "updated_at"])
        return super().update(instance, validated_data)


class TravelPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TravelPreference
        fields = ["id", "category", "preference_key", "preference_value", "visibility", "created_at"]
        read_only_fields = ["id", "created_at"]