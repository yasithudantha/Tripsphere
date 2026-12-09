from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseUUIDModel

ALLOWED_STATUS_TRANSITIONS = {
    "DRAFT": {"ACTIVE", "ARCHIVED"},
    "ACTIVE": {"COMPLETED", "ARCHIVED"},
    "COMPLETED": {"ARCHIVED"},
    "ARCHIVED": set(),
}


class Trip(BaseUUIDModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        ARCHIVED = "ARCHIVED", "Archived"

    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_trips"
    )
    title = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    party_size = models.PositiveIntegerField(default=1)
    base_currency = models.CharField(max_length=3, default="USD")
    budget_cap = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        db_table = "trip"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.status})"

    def can_transition_to(self, new_status: str) -> bool:
        if new_status == self.status:
            return True
        return new_status in ALLOWED_STATUS_TRANSITIONS.get(self.status, set())


class TripMember(BaseUUIDModel):
    class MemberRole(models.TextChoices):
        ORGANISER = "ORGANISER", "Organiser"
        PARTICIPANT = "PARTICIPANT", "Participant"

    class InviteStatus(models.TextChoices):
        INVITED = "INVITED", "Invited"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trip_memberships"
    )
    member_role = models.CharField(
        max_length=24, choices=MemberRole.choices, default=MemberRole.PARTICIPANT
    )
    invite_status = models.CharField(
        max_length=24, choices=InviteStatus.choices, default=InviteStatus.INVITED
    )
    joined_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "trip_member"
        unique_together = ("trip", "user")
        ordering = ["created_at"]