from django.core.management.base import BaseCommand
from accounts.models import Role

ROLE_DESCRIPTIONS = {
    Role.Code.TRAVELLER: "Standard traveller managing personal trips, wallet, documents, and RAG Q&A.",
    Role.Code.ORGANISER: "Group trip organiser managing members, itinerary approvals, and AI plan generation.",
    Role.Code.REVIEWER: "Human-in-the-loop reviewer resolving document extraction diffs and collisions.",
    Role.Code.SUPPORT_ADMIN: "Support operator auditing traveller issues and review escalations.",
    Role.Code.SUPPLIER_ADMIN: "Supplier operator configuring simulator and sandbox adapter modes.",
    Role.Code.CONTENT_ADMIN: "Content curator managing destinations, POIs, and RAG knowledge sources.",
    Role.Code.SYSTEM_ADMIN: "Platform administrator monitoring system health, audit logs, and operations.",
}


class Command(BaseCommand):
    help = "Seed the 7 canonical TripSphere RBAC roles."

    def handle(self, *args, **options):
        for code, desc in ROLE_DESCRIPTIONS.items():
            _, created = Role.objects.get_or_create(code=code, defaults={"description": desc})
            status_label = "CREATED" if created else "EXISTS"
            self.stdout.write(f"[{status_label}] {code}")