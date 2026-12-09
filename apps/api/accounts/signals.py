from django.db.models.signals import post_save
from django.dispatch import receiver
from accounts.models import Role, TravellerProfile, UserAccount, UserRole


@receiver(post_save, sender=UserAccount)
def create_default_profile_and_role(sender, instance: UserAccount, created: bool, **kwargs):
    if not created:
        return
    TravellerProfile.objects.get_or_create(user=instance)
    traveller_role, _ = Role.objects.get_or_create(
        code=Role.Code.TRAVELLER,
        defaults={"description": "Default authenticated traveller role"},
    )
    UserRole.objects.get_or_create(user=instance, role=traveller_role)