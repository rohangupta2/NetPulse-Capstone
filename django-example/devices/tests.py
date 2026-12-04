from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .admin import DeviceAdmin
from .models import Device


def device_fields(device_id="LAB-RTR-001", **overrides):
    return {
        "device_id": device_id,
        "device_name": "Chennai-Core-Router",
        "device_type": Device.Type.ROUTER,
        "ip_address": "10.80.1.10",
        "location": "Chennai",
        **overrides,
    }


def seed_output():
    output = StringIO()
    call_command("seed_devices", stdout=output)
    return output.getvalue()


class DeviceModelTests(TestCase):
    def test_model_defaults_and_display_name(self):
        device = Device.objects.create(**device_fields())
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertTrue(timezone.is_aware(device.created_at))
        self.assertEqual(str(device), "LAB-RTR-001 · Chennai-Core-Router")

    def test_id_is_unique_in_sqlite(self):
        Device.objects.create(**device_fields())
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(**device_fields())

    def test_ip_validation(self):
        invalid = Device(**device_fields(ip_address="999.80.1.10"))
        with self.assertRaises(ValidationError) as error:
            invalid.full_clean()
        self.assertIn("ip_address", error.exception.message_dict)
        Device(**device_fields(ip_address="2001:db8::1")).full_clean()


class DeviceAdminTests(TestCase):
    def setUp(self):
        # A disposable test user with no usable password.
        self.user = get_user_model().objects.create_user(
            username="test-staff", is_staff=True, is_superuser=True,
        )

    def test_model_is_registered_with_expected_admin_controls(self):
        model_admin = admin.site._registry[Device]
        self.assertIsInstance(model_admin, DeviceAdmin)
        self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))

    def test_unauthenticated_add_device_redirects_to_login(self):
        add_url = reverse("admin:devices_device_add")
        response = self.client.get(add_url)
        self.assertRedirects(response, reverse("admin:login") + "?next=" + add_url)

    def test_admin_add_change_and_delete(self):
        self.client.force_login(self.user)
        fields = device_fields(status=Device.Status.ONLINE)
        result = self.client.post(reverse("admin:devices_device_add"), fields)
        self.assertEqual(result.status_code, 302)
        device = Device.objects.get(device_id=fields["device_id"])

        changed = self.client.post(
            reverse("admin:devices_device_change", args=[device.pk]),
            fields | {"location": "Bengaluru"},
        )
        self.assertEqual(changed.status_code, 302)
        device.refresh_from_db()
        self.assertEqual(device.location, "Bengaluru")

        removed = self.client.post(
            reverse("admin:devices_device_delete", args=[device.pk]), {"post": "yes"},
        )
        self.assertEqual(removed.status_code, 302)
        self.assertFalse(Device.objects.filter(pk=device.pk).exists())

    def test_admin_search_and_filter_together(self):
        seed_output()
        self.client.force_login(self.user)
        response = self.client.get(reverse("admin:devices_device_changelist"), {
            "q": "Coimbatore",
            "device_type__exact": Device.Type.SERVER,
            "status__exact": Device.Status.OFFLINE,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [device.device_id for device in response.context["cl"].result_list],
            ["NP-DEMO-SRV-005"],
        )


class DeviceViewTests(TestCase):
    def test_empty_database_and_add_device_url(self):
        overview = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(overview.context["totals"], {
            "total": 0, "online": 0, "offline": 0, "locations": 0,
        })
        self.assertContains(overview, "No devices registered yet.")
        self.assertContains(overview, f'href="{reverse("admin:devices_device_add")}"')
        inventory = self.client.get(reverse("devices:inventory"))
        self.assertContains(inventory, "No devices registered yet.")
        self.assertTemplateUsed(inventory, "devices/device_list.html")

    def test_dashboard_totals_are_real_and_independent_of_filters(self):
        seed_output()
        overview = self.client.get(reverse("devices:dashboard"), {"status": "Offline"})
        self.assertTemplateUsed(overview, "devices/dashboard.html")
        self.assertEqual(overview.context["totals"], {
            "total": 15, "online": 11, "offline": 4, "locations": 5,
        })
        self.assertEqual(len(overview.context["devices"]), 4)

    def test_inventory_searches_name_id_ip_and_location(self):
        Device.objects.create(**device_fields())
        Device.objects.create(**device_fields(
            "LAB-SRV-009", device_type=Device.Type.SERVER,
            device_name="Archive Host", ip_address="10.80.2.40", location="Mumbai",
        ))
        for term, expected_id in (
            ("core-router", "LAB-RTR-001"), ("srv-009", "LAB-SRV-009"),
            ("10.80.2.40", "LAB-SRV-009"), ("  MUMBAI ", "LAB-SRV-009"),
        ):
            with self.subTest(term=term):
                result = self.client.get(reverse("devices:inventory"), {"search": term})
                self.assertEqual([row.device_id for row in result.context["devices"]], [expected_id])

    def test_filter_combination_and_clear_filters(self):
        seed_output()
        url = reverse("devices:inventory")
        result = self.client.get(url, {
            "search": "Mumbai", "device_type": "Server", "status": "Offline",
        })
        self.assertContains(result, "Mumbai-Database-Server")
        self.assertEqual(len(result.context["devices"]), 1)
        self.assertContains(result, f'href="{url}">Clear filters</a>')
        self.assertEqual(len(self.client.get(url).context["devices"]), 15)

    def test_no_matches_and_invalid_choices_are_safe(self):
        seed_output()
        url = reverse("devices:inventory")
        result = self.client.get(url, {"search": "Nonexistent device"})
        self.assertContains(result, "No devices match these filters.")
        invalid = self.client.get(url, {"device_type": "Printer", "status": "Offline"})
        self.assertIn("device_type", invalid.context["filters"].errors)
        self.assertEqual(len(invalid.context["devices"]), 4)
        self.assertEqual(Device.objects.count(), 15)

    def test_search_text_is_escaped_in_html(self):
        location = '<script>window.invalid = true</script>'
        Device.objects.create(**device_fields(location=location))
        result = self.client.get(reverse("devices:inventory"), {"search": location})
        self.assertEqual(len(result.context["devices"]), 1)
        self.assertNotContains(result, location)
        self.assertContains(result, "&lt;script&gt;")


class SeedTests(TestCase):
    def test_seed_creates_exact_distribution_and_is_repeatable(self):
        self.assertIn("Created: 15 | Existing: 0 | Total: 15", seed_output())
        self.assertIn("Created: 0 | Existing: 15 | Total: 15", seed_output())
        for kind in Device.Type:
            self.assertEqual(Device.objects.filter(device_type=kind).count(), 5)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(
            set(Device.objects.values_list("location", flat=True)),
            {"Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"},
        )
        for device in Device.objects.all():
            device.full_clean()

    def test_seed_preserves_existing_matching_id_and_extra_learner_record(self):
        matching = Device.objects.create(**device_fields(
            "NP-DEMO-RTR-001", device_name="Learner router", location="Learner lab",
        ))
        extra = Device.objects.create(**device_fields("MY-OWN-DEVICE"))
        self.assertIn("Created: 14 | Existing: 1 | Total: 16", seed_output())
        matching.refresh_from_db()
        self.assertEqual(matching.device_name, "Learner router")
        self.assertEqual(matching.location, "Learner lab")
        self.assertTrue(Device.objects.filter(pk=extra.pk).exists())
