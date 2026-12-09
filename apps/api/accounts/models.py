import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from core.models import BaseUUIDModel


class UserAccountManager(BaseUserManager):
    def create_user(self, email: str, full_name: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        normalized_email = self.normalize_email(email).lower()
        user = self.model(email=normalized_email, full_name=full_name.strip(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, full_name: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(email=email, full_name=full_name, password=password, **extra_fields)


class UserAccount(AbstractBaseUser, PermissionsMixin, BaseUUIDModel):
    email = models.EmailField(unique=True, max_length=255)
    full_name = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserAccountManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "user_account"

    def __str__(self) -> str:
        return self.email

    def has_role(self, *role_codes: str) -> bool:
        if self.is_superuser:
            return True
        return self.user_roles.filter(role__code__in=role_codes).exists()


class Role(BaseUUIDModel):
    class Code(models.TextChoices):
        TRAVELLER = "TRAVELLER", "Traveller"
        ORGANISER = "ORGANISER", "Organiser"
        REVIEWER = "REVIEWER", "Reviewer"
        SUPPORT_ADMIN = "SUPPORT_ADMIN", "Support Admin"
        SUPPLIER_ADMIN = "SUPPLIER_ADMIN", "Supplier Admin"
        CONTENT_ADMIN = "CONTENT_ADMIN", "Content Admin"
        SYSTEM_ADMIN = "SYSTEM_ADMIN", "System Admin"

    code = models.CharField(max_length=32, unique=True, choices=Code.choices)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "role"

    def __str__(self) -> str:
        return self.code


class UserRole(BaseUUIDModel):
    user = models.ForeignKey(UserAccount, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.RESTRICT, related_name="role_users")
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_role"
        unique_together = ("user", "role")


class TravellerProfile(BaseUUIDModel):
    user = models.OneToOneField(UserAccount, on_delete=models.CASCADE, related_name="profile")
    home_airport_iata = models.CharField(max_length=3, blank=True, default="")
    preferred_currency = models.CharField(max_length=3, default="USD")
    default_timezone = models.CharField(max_length=64, default="UTC")
    accessibility_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "traveller_profile"


class TravelPreference(BaseUUIDModel):
    class Category(models.TextChoices):
        DIETARY = "DIETARY", "Dietary"
        MOBILITY = "MOBILITY", "Mobility"
        BUDGET_TIER = "BUDGET_TIER", "Budget Tier"
        SEATING = "SEATING", "Seating"
        LODGING = "LODGING", "Lodging"

    class Visibility(models.TextChoices):
        PRIVATE = "PRIVATE", "Private"
        SHARED = "SHARED", "Shared"

    user = models.ForeignKey(UserAccount, on_delete=models.CASCADE, related_name="preferences")
    category = models.CharField(max_length=32, choices=Category.choices)
    preference_key = models.CharField(max_length=64)
    preference_value = models.CharField(max_length=255)
    visibility = models.CharField(max_length=16, choices=Visibility.choices, default=Visibility.PRIVATE)

    class Meta:
        db_table = "travel_preference"


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor_user = models.ForeignKey(
        UserAccount, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_events"
    )
    actor_role = models.CharField(max_length=32, blank=True, default="")
    correlation_id = models.UUIDField(db_index=True)
    action = models.CharField(max_length=64)
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField(null=True, blank=True)
    before_json = models.JSONField(null=True, blank=True)
    after_json = models.JSONField(null=True, blank=True)
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_event"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("AuditEvent records are immutable and append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("AuditEvent records cannot be deleted.")