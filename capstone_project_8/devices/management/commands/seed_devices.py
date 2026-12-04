from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


DEMO_DEVICES = (
    ("NP-DEMO-RTR-001", "Chennai-Core-Router", "router", "10.80.1.1", "online", "Chennai"),
    ("NP-DEMO-RTR-002", "Bengaluru-Edge-Router", "router", "10.80.1.2", "online", "Bengaluru"),
    ("NP-DEMO-RTR-003", "Hyderabad-Branch-Router", "router", "10.80.1.3", "offline", "Hyderabad"),
    ("NP-DEMO-RTR-004", "Mumbai-WAN-Router", "router", "10.80.1.4", "online", "Mumbai"),
    ("NP-DEMO-RTR-005", "Coimbatore-Lab-Router", "router", "10.80.1.5", "online", "Coimbatore"),
    ("NP-DEMO-SW-001", "Chennai-Access-Switch", "switch", "10.80.2.1", "online", "Chennai"),
    ("NP-DEMO-SW-002", "Bengaluru-Office-Switch", "switch", "10.80.2.2", "online", "Bengaluru"),
    ("NP-DEMO-SW-003", "Hyderabad-Distribution-Switch", "switch", "10.80.2.3", "offline", "Hyderabad"),
    ("NP-DEMO-SW-004", "Coimbatore-Floor-Switch", "switch", "10.80.2.4", "online", "Coimbatore"),
    ("NP-DEMO-SW-005", "Mumbai-Edge-Switch", "switch", "10.80.2.5", "online", "Mumbai"),
    ("NP-DEMO-SRV-001", "Chennai-App-Server", "server", "10.80.3.1", "online", "Chennai"),
    ("NP-DEMO-SRV-002", "Hyderabad-Web-Server", "server", "10.80.3.2", "offline", "Hyderabad"),
    ("NP-DEMO-SRV-003", "Mumbai-Monitoring-Server", "server", "10.80.3.3", "online", "Mumbai"),
    ("NP-DEMO-SRV-004", "Bengaluru-File-Server", "server", "10.80.3.4", "online", "Bengaluru"),
    ("NP-DEMO-SRV-005", "Coimbatore-Backup-Server", "server", "10.80.3.5", "offline", "Coimbatore"),
)


class Command(BaseCommand):
    help = "Add 15 NetPulse demo devices, preserving any device ID that already exists."

    def handle(self, *args, **options):
        created = 0
        with transaction.atomic():
            for device_id, name, device_type, ip, status, location in DEMO_DEVICES:
                _, added = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": name,
                        "device_type": device_type,
                        "ip_address": ip,
                        "status": status,
                        "location": location,
                    },
                )
                created += int(added)
            total = Device.objects.count()

        self.stdout.write(f"Created: {created}")
        self.stdout.write(f"Existing demo IDs: {len(DEMO_DEVICES) - created}")
        self.stdout.write(f"Current total: {total}")
