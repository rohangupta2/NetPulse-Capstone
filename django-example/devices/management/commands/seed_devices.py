from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


ROUTER, SWITCH, SERVER = Device.Type
ONLINE, OFFLINE = Device.Status

DEMO_DEVICES = (
    ("NP-DEMO-RTR-001", "Chennai-Core-Router", ROUTER, "10.80.1.1", ONLINE, "Chennai"),
    ("NP-DEMO-RTR-002", "Bengaluru-Edge-Router", ROUTER, "10.80.1.2", ONLINE, "Bengaluru"),
    ("NP-DEMO-RTR-003", "Hyderabad-Branch-Router", ROUTER, "10.80.1.3", OFFLINE, "Hyderabad"),
    ("NP-DEMO-RTR-004", "Coimbatore-WAN-Router", ROUTER, "10.80.1.4", ONLINE, "Coimbatore"),
    ("NP-DEMO-RTR-005", "Mumbai-Backup-Router", ROUTER, "10.80.1.5", ONLINE, "Mumbai"),
    ("NP-DEMO-SW-001", "Chennai-Core-Switch", SWITCH, "10.80.2.1", ONLINE, "Chennai"),
    ("NP-DEMO-SW-002", "Bengaluru-Floor-Switch", SWITCH, "10.80.2.2", ONLINE, "Bengaluru"),
    ("NP-DEMO-SW-003", "Hyderabad-Distribution-Switch", SWITCH, "10.80.2.3", ONLINE, "Hyderabad"),
    ("NP-DEMO-SW-004", "Coimbatore-Office-Switch", SWITCH, "10.80.2.4", ONLINE, "Coimbatore"),
    ("NP-DEMO-SW-005", "Mumbai-Access-Switch", SWITCH, "10.80.2.5", OFFLINE, "Mumbai"),
    ("NP-DEMO-SRV-001", "Chennai-App-Server", SERVER, "10.80.3.1", ONLINE, "Chennai"),
    ("NP-DEMO-SRV-002", "Mumbai-Database-Server", SERVER, "10.80.3.2", OFFLINE, "Mumbai"),
    ("NP-DEMO-SRV-003", "Hyderabad-Web-Server", SERVER, "10.80.3.3", ONLINE, "Hyderabad"),
    ("NP-DEMO-SRV-004", "Bengaluru-File-Server", SERVER, "10.80.3.4", ONLINE, "Bengaluru"),
    ("NP-DEMO-SRV-005", "Coimbatore-Backup-Server", SERVER, "10.80.3.5", OFFLINE, "Coimbatore"),
)


class Command(BaseCommand):
    help = "Insert missing demo devices while preserving existing device IDs and records."

    def handle(self, *args, **options):
        created = 0
        with transaction.atomic():
            for device_id, name, kind, ip_address, status, location in DEMO_DEVICES:
                _, inserted = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": name,
                        "device_type": kind,
                        "ip_address": ip_address,
                        "status": status,
                        "location": location,
                    },
                )
                created += int(inserted)
            total = Device.objects.count()
        self.stdout.write(f"Created: {created} | Existing: {len(DEMO_DEVICES) - created} | Total: {total}")
