from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Appointment, Doctor


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=60, required=True)
    last_name = forms.CharField(max_length=60, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "password1",
            "password2",
        )


class StaffSetupForm(RegisterForm):
    pass


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("doctor", "appointment_date", "time_slot", "reason")
        widgets = {
            "appointment_date": forms.DateInput(attrs={"type": "date"}),
            "reason": forms.TextInput(
                attrs={"placeholder": "Brief reason for visit (e.g. fever, dental checkup)"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = Doctor.objects.filter(is_active=True).select_related(
            "department"
        )
        self.fields["appointment_date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_appointment_date(self):
        chosen_date = self.cleaned_data["appointment_date"]
        if chosen_date < timezone.localdate():
            raise forms.ValidationError("Please choose today or a future date.")
        return chosen_date

    def clean(self):
        cleaned = super().clean()
        doctor = cleaned.get("doctor")
        appointment_date = cleaned.get("appointment_date")
        time_slot = cleaned.get("time_slot")

        if doctor and appointment_date and time_slot:
            conflict = Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appointment_date,
                time_slot=time_slot,
            ).exclude(status=Appointment.Status.CANCELLED)

            if self.instance.pk:
                conflict = conflict.exclude(pk=self.instance.pk)

            if conflict.exists():
                raise forms.ValidationError(
                    "That time slot is already booked for this doctor. Please select another time."
                )

        return cleaned


class AppointmentStatusForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("status", "staff_notes")
        widgets = {
            "staff_notes": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Optional clinical summary or follow-up instructions",
                }
            )
        }


class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = (
            "full_name",
            "department",
            "specialty",
            "room_number",
            "office_hours",
            "bio",
            "is_active",
        )
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3}),
        }
