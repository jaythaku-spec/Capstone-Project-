from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


ROUTER = {
    "device_id": "RTR-101",
    "device_name": "Chennai Core Router",
    "device_type": Device.Type.ROUTER,
    "ip_address": "192.168.10.1",
    "location": "Chennai",
}


class DeviceModelTests(TestCase):
    def test_default_status_creation_time_and_string(self):
        device = Device.objects.create(**ROUTER)
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertIsNotNone(device.created_at)
        self.assertEqual(str(device), "Chennai Core Router (RTR-101)")

    def test_device_id_is_unique_in_the_database(self):
        Device.objects.create(**ROUTER)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(**{**ROUTER, "device_name": "Duplicate router"})
        self.assertEqual(Device.objects.count(), 1)

    def test_ip_field_rejects_an_invalid_address(self):
        device = Device(**{**ROUTER, "ip_address": "192.168.10.256"})
        with self.assertRaises(ValidationError) as error:
            device.full_clean()
        self.assertIn("ip_address", error.exception.message_dict)


class DeviceAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = get_user_model().objects.create_user(
            username="admin-test", is_staff=True, is_superuser=True,
        )

    def test_model_registration_and_changelist_configuration(self):
        self.assertTrue(admin.site.is_registered(Device))
        model_admin = admin.site.get_model_admin(Device)
        self.assertEqual(model_admin.list_display, (
            "device_id", "device_name", "device_type", "ip_address", "status", "location",
        ))
        self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))

    def test_admin_creates_updates_and_deletes_a_device(self):
        self.client.force_login(self.admin_user)
        add_url = reverse("admin:devices_device_add")
        form = {**ROUTER, "status": Device.Status.ONLINE}
        self.assertEqual(self.client.get(add_url).status_code, 200)
        self.assertEqual(self.client.post(add_url, form).status_code, 302)
        device = Device.objects.get(device_id=ROUTER["device_id"])

        change_url = reverse("admin:devices_device_change", args=[device.pk])
        changed = {**form, "device_name": "Chennai Edge Router", "status": Device.Status.OFFLINE}
        self.assertEqual(self.client.post(change_url, changed).status_code, 302)
        device.refresh_from_db()
        self.assertEqual((device.device_name, device.status), (changed["device_name"], Device.Status.OFFLINE))

        delete_url = reverse("admin:devices_device_delete", args=[device.pk])
        self.assertEqual(self.client.post(delete_url, {"post": "yes"}).status_code, 302)
        self.assertFalse(Device.objects.filter(pk=device.pk).exists())

    def test_admin_search_and_filter_use_the_registered_fields(self):
        Device.objects.create(**ROUTER)
        Device.objects.create(
            device_id="SW-201", device_name="Bengaluru Access Switch", device_type=Device.Type.SWITCH,
            ip_address="192.168.20.1", status=Device.Status.OFFLINE, location="Bengaluru",
        )
        self.client.force_login(self.admin_user)
        changelist = reverse("admin:devices_device_changelist")
        response = self.client.get(changelist, {"q": "192.168.20", "status__exact": Device.Status.OFFLINE})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bengaluru Access Switch")
        self.assertNotContains(response, "Chennai Core Router")


class InventoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Device.objects.create(**ROUTER)
        Device.objects.create(
            device_id="SW-201", device_name="Bengaluru Access Switch", device_type=Device.Type.SWITCH,
            ip_address="192.168.20.1", status=Device.Status.OFFLINE, location="Bengaluru",
        )
        Device.objects.create(
            device_id="SRV-301", device_name="Chennai Files", device_type=Device.Type.SERVER,
            ip_address="192.168.30.1", location="Chennai",
        )

    def test_dashboard_counts_devices_statuses_and_distinct_locations(self):
        response = self.client.get(reverse("devices:dashboard"), {"status": "offline"})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "devices/dashboard.html")
        self.assertEqual(response.context["totals"], dict(total=3, online=2, offline=1, locations=2))
        self.assertEqual([device.device_id for device in response.context["devices"]], ["SW-201"])

    def test_inventory_renders_required_columns_and_admin_add_link(self):
        response = self.client.get(reverse("devices:device_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "devices/device_list.html")
        for text in ("RTR-101", "Chennai Core Router", "Router", "192.168.10.1", "Online", "Chennai", "Added"):
            self.assertContains(response, text)
        self.assertContains(response, f'href="{reverse("admin:devices_device_add")}"')

    def test_search_matches_name_id_ip_and_location(self):
        url = reverse("devices:device_list")
        for search, expected in (
            ("core router", ["RTR-101"]),
            ("sw-201", ["SW-201"]),
            ("192.168.30", ["SRV-301"]),
            ("Bengaluru", ["SW-201"]),
        ):
            with self.subTest(search=search):
                response = self.client.get(url, {"search": search})
                self.assertEqual([device.device_id for device in response.context["devices"]], expected)
                self.assertEqual(response.context["filters"]["search"].value(), search)

    def test_search_status_and_type_combine_and_clear(self):
        url = reverse("devices:device_list")
        query = {"search": "Chennai", "device_type": Device.Type.ROUTER, "status": Device.Status.ONLINE}
        response = self.client.get(url, query)
        self.assertEqual([device.device_id for device in response.context["devices"]], ["RTR-101"])
        self.assertContains(response, f'href="{url}">Clear filters</a>')
        self.assertEqual(len(self.client.get(url).context["devices"]), 3)
        self.assertEqual(Device.objects.count(), 3)

    def test_no_match_and_invalid_choices_render_safely(self):
        url = reverse("devices:device_list")
        response = self.client.get(url, {"search": "nothing here"})
        self.assertContains(response, "No devices match these filters.")

        response = self.client.get(url, {"status": "paused", "device_type": Device.Type.SWITCH})
        self.assertIn("status", response.context["filters"].errors)
        self.assertEqual([device.device_id for device in response.context["devices"]], ["SW-201"])


class EmptyDashboardTests(TestCase):
    def test_empty_database_has_zero_totals_and_empty_inventory(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["totals"], dict(total=0, online=0, offline=0, locations=0))
        self.assertContains(response, "No devices registered yet.")
        self.assertContains(self.client.get(reverse("devices:device_list")), "No devices registered yet.")


class SeedTests(TestCase):
    def seed(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue().splitlines()

    def test_first_seed_and_repeat_return_expected_counts(self):
        self.assertEqual(self.seed(), ["Created: 15", "Existing demo IDs: 0", "Current total: 15"])
        first = list(Device.objects.values())
        self.assertEqual(self.seed(), ["Created: 0", "Existing demo IDs: 15", "Current total: 15"])
        self.assertEqual(list(Device.objects.values()), first)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(Device.objects.values("location").order_by().distinct().count(), 5)
        for device_type in Device.Type.values:
            self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
        self.assertEqual(
            self.client.get(reverse("devices:dashboard")).context["totals"],
            dict(total=15, online=11, offline=4, locations=5),
        )

    def test_seed_preserves_colliding_ids_and_unrelated_learner_devices(self):
        owned = Device.objects.create(**ROUTER)
        collision = Device.objects.create(**{
            **ROUTER, "device_id": "NP-DEMO-RTR-001", "device_name": "Existing learner router",
            "ip_address": "192.168.22.7", "location": "Pune", "status": Device.Status.OFFLINE,
        })
        before = list(Device.objects.filter(pk__in=[owned.pk, collision.pk]).values())
        self.assertEqual(self.seed(), ["Created: 14", "Existing demo IDs: 1", "Current total: 16"])
        self.assertEqual(list(Device.objects.filter(pk__in=[owned.pk, collision.pk]).values()), before)
