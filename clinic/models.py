from django.conf import settings
from django.db import models
from django.db.models import Q


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    full_name = models.CharField(max_length=120)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="doctors"
    )
    specialty = models.CharField(max_length=120)
    room_number = models.CharField(max_length=30)
    office_hours = models.CharField(max_length=100, default="Mon-Fri, 09:00 - 16:30")
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["department__name", "full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.department.name})"


class Appointment(models.Model):
    TIME_SLOTS = [
        ("09:00", "09:00 AM"),
        ("09:30", "09:30 AM"),
        ("10:00", "10:00 AM"),
        ("10:30", "10:30 AM"),
        ("11:00", "11:00 AM"),
        ("11:30", "11:30 AM"),
        ("13:30", "01:30 PM"),
        ("14:00", "02:00 PM"),
        ("14:30", "02:30 PM"),
        ("15:00", "03:00 PM"),
        ("15:30", "03:30 PM"),
        ("16:00", "04:00 PM"),
    ]

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    appointment_date = models.DateField()
    time_slot = models.CharField(max_length=5, choices=TIME_SLOTS)
    reason = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    staff_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-appointment_date", "time_slot"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "appointment_date", "time_slot"],
                condition=Q(status__in=["pending", "confirmed", "completed"]),
                name="unique_active_doctor_slot",
            )
        ]

    def __str__(self):
        return f"{self.patient.username} - {self.doctor.full_name} ({self.appointment_date} {self.time_slot})"

    @property
    def can_be_modified(self):
        return self.status in (self.Status.PENDING, self.Status.CONFIRMED)
