import datetime
import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, Department, Doctor


class CampusClinicTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(
            name="General Medicine",
            description="Routine student consultations.",
        )
        self.doctor = Doctor.objects.create(
            full_name="Dr. Hannah Mensah",
            department=self.dept,
            specialty="Primary Care",
            room_number="Room 104",
        )
        self.student_a = User.objects.create_user(
            username="alice",
            email="alice@campus.edu",
            password="StrongPassword123!",
        )
        self.student_b = User.objects.create_user(
            username="bob",
            email="bob@campus.edu",
            password="StrongPassword123!",
        )
        self.staff_user = User.objects.create_user(
            username="nurse_admin",
            email="staff@campus.edu",
            password="StrongPassword123!",
            is_staff=True,
        )
        self.future_date = timezone.localdate() + datetime.timedelta(days=2)

    def test_public_pages_load(self):
        for route in ("home", "doctor_list", "api_docs", "login", "register"):
            response = self.client.get(reverse(route))
            self.assertEqual(response.status_code, 200)

    def test_booking_and_double_booking_prevention(self):
        self.client.force_login(self.student_a)
        response = self.client.post(
            reverse("appointment_create"),
            {
                "doctor": self.doctor.id,
                "appointment_date": self.future_date.isoformat(),
                "time_slot": "10:00",
                "reason": "Persistent cough",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)

        # Second student cannot book the exact same doctor/date/slot
        self.client.force_login(self.student_b)
        conflict_response = self.client.post(
            reverse("appointment_create"),
            {
                "doctor": self.doctor.id,
                "appointment_date": self.future_date.isoformat(),
                "time_slot": "10:00",
                "reason": "Routine checkup",
            },
        )
        self.assertEqual(conflict_response.status_code, 200)
        self.assertContains(conflict_response, "already booked")
        self.assertEqual(Appointment.objects.count(), 1)

    def test_appointment_ownership_enforced(self):
        appt = Appointment.objects.create(
            patient=self.student_a,
            doctor=self.doctor,
            appointment_date=self.future_date,
            time_slot="11:00",
            reason="Headache",
        )
        self.client.force_login(self.student_b)
        self.assertEqual(
            self.client.get(reverse("appointment_detail", args=[appt.pk])).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("appointment_cancel", args=[appt.pk])).status_code,
            403,
        )

    def test_staff_can_update_appointment_status(self):
        appt = Appointment.objects.create(
            patient=self.student_a,
            doctor=self.doctor,
            appointment_date=self.future_date,
            time_slot="14:00",
            reason="Sprained ankle",
        )
        self.client.force_login(self.staff_user)
        response = self.client.post(
            reverse("appointment_detail", args=[appt.pk]),
            {"status": Appointment.Status.CONFIRMED, "staff_notes": "Bring campus ID."},
        )
        self.assertEqual(response.status_code, 302)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.CONFIRMED)
        self.assertEqual(appt.staff_notes, "Bring campus ID.")

    def test_json_api_endpoints(self):
        doctors_res = self.client.get(reverse("api_doctors"))
        self.assertEqual(doctors_res.status_code, 200)
        self.assertEqual(len(doctors_res.json()["doctors"]), 1)

        anon_res = self.client.get(reverse("api_appointments"))
        self.assertEqual(anon_res.status_code, 401)

        self.client.force_login(self.student_a)
        create_res = self.client.post(
            reverse("api_appointments"),
            data=json.dumps(
                {
                    "doctor": self.doctor.id,
                    "appointment_date": self.future_date.isoformat(),
                    "time_slot": "15:00",
                    "reason": "Flu shot",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(create_res.status_code, 201)
        appt_id = create_res.json()["appointment"]["id"]

        delete_res = self.client.delete(reverse("api_appointment_detail", args=[appt_id]))
        self.assertEqual(delete_res.status_code, 200)
        self.assertEqual(delete_res.json()["appointment"]["status"], "cancelled")

    def test_register_and_login_with_csrf_behind_https_proxy(self):
        from django.test import Client

        csrf_client = Client(enforce_csrf_checks=True)
        proxy_headers = {
            "HTTP_X_FORWARDED_HOST": "demo-app.europe-west2.run.app",
            "HTTP_X_FORWARDED_PROTO": "http",
            "HTTP_ORIGIN": "https://demo-app.europe-west2.run.app",
        }

        get_res = csrf_client.get(reverse("register"), **proxy_headers)
        self.assertEqual(get_res.status_code, 200)
        csrf_cookie = get_res.cookies["csrftoken"]
        self.assertEqual(csrf_cookie["samesite"], "None")
        self.assertTrue(csrf_cookie["secure"])
        self.assertTrue(csrf_cookie["partitioned"])

        post_res = csrf_client.post(
            reverse("register"),
            {
                "username": "newstudent",
                "first_name": "Nadia",
                "last_name": "Kofi",
                "email": "nadia@campus.edu",
                "password1": "CampusPass2026!",
                "password2": "CampusPass2026!",
                "csrfmiddlewaretoken": csrf_cookie.value,
            },
            **proxy_headers,
        )
        self.assertEqual(post_res.status_code, 302)
        self.assertIn("sessionid", post_res.cookies)
        self.assertTrue(post_res.cookies["sessionid"]["partitioned"])

