from django.core.management.base import BaseCommand
from suppliers.models import SupplierProvider

PROVIDERS = [
    ("SIM_AIR", "TripSphere Air Simulator", SupplierProvider.Vertical.FLIGHT),
    ("SIM_STAY", "TripSphere Stays Simulator", SupplierProvider.Vertical.HOTEL),
    ("SIM_RAIL", "TripSphere Rail Simulator", SupplierProvider.Vertical.RAIL),
    ("SIM_BUS", "TripSphere Intercity Bus Simulator", SupplierProvider.Vertical.BUS),
    ("SIM_DRIVE", "TripSphere Car Rental Simulator", SupplierProvider.Vertical.CAR_RENTAL),
    ("SIM_EVENTS", "TripSphere Experiences & Events Simulator", SupplierProvider.Vertical.EVENT),
]


class Command(BaseCommand):
    help = "Seed the 6 canonical TripSphere supplier adapters across all travel verticals."

    def handle(self, *args, **options):
        for code, name, vertical in PROVIDERS:
            _, created = SupplierProvider.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "vertical": vertical,
                    "source_mode": SupplierProvider.SourceMode.SIMULATED,
                    "is_enabled": True,
                },
            )
            label = "CREATED" if created else "UPDATED"
            self.stdout.write(f"[{label}] {code} ({vertical})")