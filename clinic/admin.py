from django.contrib import admin
from .models import Appointment, Department, Doctor


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("full_name", "department", "specialty", "room_number", "is_active")
    list_filter = ("department", "is_active")
    search_fields = ("full_name", "specialty", "room_number")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "patient",
        "doctor",
        "appointment_date",
        "time_slot",
        "status",
    )
    list_filter = ("status", "appointment_date", "doctor__department")
    search_fields = ("patient__username", "doctor__full_name", "reason")
    date_hierarchy = "appointment_date"
