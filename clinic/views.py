import datetime
import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from .forms import (
    AppointmentForm,
    AppointmentStatusForm,
    DoctorForm,
    RegisterForm,
    StaffSetupForm,
)
from .models import Appointment, Department, Doctor


def is_staff_user(user):
    return user.is_authenticated and user.is_staff


def home(request):
    departments = Department.objects.all()
    featured_doctors = Doctor.objects.filter(is_active=True).select_related("department")[:4]
    today = timezone.localdate()

    upcoming_appointments = []
    if request.user.is_authenticated:
        upcoming_appointments = (
            Appointment.objects.filter(
                patient=request.user,
                appointment_date__gte=today,
            )
            .exclude(status=Appointment.Status.CANCELLED)
            .select_related("doctor", "doctor__department")
            .order_by("appointment_date", "time_slot")[:3]
        )

    context = {
        "departments": departments,
        "featured_doctors": featured_doctors,
        "doctor_count": Doctor.objects.filter(is_active=True).count(),
        "department_count": departments.count(),
        "today_bookings": Appointment.objects.filter(appointment_date=today)
        .exclude(status=Appointment.Status.CANCELLED)
        .count(),
        "upcoming_appointments": upcoming_appointments,
        "staff_unclaimed": not User.objects.filter(is_staff=True).exists(),
    }
    return render(request, "clinic/home.html", context)


def doctor_list(request):
    query = request.GET.get("q", "").strip()
    dept_id = request.GET.get("department", "").strip()

    doctors = Doctor.objects.select_related("department")
    if not (request.user.is_authenticated and request.user.is_staff):
        doctors = doctors.filter(is_active=True)

    if query:
        doctors = doctors.filter(
            Q(full_name__icontains=query)
            | Q(specialty__icontains=query)
            | Q(room_number__icontains=query)
            | Q(department__name__icontains=query)
        )

    if dept_id.isdigit():
        doctors = doctors.filter(department_id=int(dept_id))

    context = {
        "doctors": doctors,
        "departments": Department.objects.all(),
        "query": query,
        "selected_department": dept_id,
    }
    return render(request, "clinic/doctor_list.html", context)


@login_required
def appointment_list(request):
    status_filter = request.GET.get("status", "").strip()
    appointments = Appointment.objects.filter(patient=request.user).select_related(
        "doctor", "doctor__department"
    )

    valid_statuses = {choice[0] for choice in Appointment.Status.choices}
    if status_filter in valid_statuses:
        appointments = appointments.filter(status=status_filter)
    else:
        status_filter = ""

    context = {
        "appointments": appointments,
        "status_filter": status_filter,
        "status_choices": Appointment.Status.choices,
    }
    return render(request, "clinic/appointment_list.html", context)


@login_required
def appointment_create(request):
    initial = {}
    doctor_id = request.GET.get("doctor", "").strip()
    if doctor_id.isdigit():
        if Doctor.objects.filter(pk=int(doctor_id), is_active=True).exists():
            initial["doctor"] = int(doctor_id)

    if request.method == "POST":
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = request.user
            try:
                appointment.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "That time slot was just booked. Please pick another available time.",
                )
            else:
                messages.success(request, "Appointment booked.")
                return redirect("appointment_detail", pk=appointment.pk)
    else:
        form = AppointmentForm(initial=initial)

    return render(
        request,
        "clinic/appointment_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def appointment_detail(request, pk):
    appointment = get_object_or_404(
        Appointment.objects.select_related("patient", "doctor", "doctor__department"),
        pk=pk,
    )

    if appointment.patient != request.user and not request.user.is_staff:
        raise PermissionDenied("You do not have access to this appointment.")

    status_form = None
    if request.user.is_staff:
        if request.method == "POST":
            status_form = AppointmentStatusForm(request.POST, instance=appointment)
            if status_form.is_valid():
                status_form.save()
                messages.success(request, "Appointment status updated.")
                return redirect("appointment_detail", pk=appointment.pk)
        else:
            status_form = AppointmentStatusForm(instance=appointment)

    return render(
        request,
        "clinic/appointment_detail.html",
        {"appointment": appointment, "status_form": status_form},
    )


@login_required
def appointment_edit(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)

    if appointment.patient != request.user and not request.user.is_staff:
        raise PermissionDenied("You cannot edit this appointment.")

    if not appointment.can_be_modified:
        messages.error(request, "Completed or cancelled appointments cannot be edited.")
        return redirect("appointment_detail", pk=appointment.pk)

    if request.method == "POST":
        form = AppointmentForm(request.POST, instance=appointment)
        if form.is_valid():
            try:
                form.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "That time slot is already taken. Please pick another time.",
                )
            else:
                messages.success(request, "Appointment updated.")
                return redirect("appointment_detail", pk=appointment.pk)
    else:
        form = AppointmentForm(instance=appointment)

    return render(
        request,
        "clinic/appointment_form.html",
        {"form": form, "appointment": appointment, "is_edit": True},
    )


@login_required
@require_POST
def appointment_cancel(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)

    if appointment.patient != request.user and not request.user.is_staff:
        raise PermissionDenied("You cannot cancel this appointment.")

    if appointment.status == Appointment.Status.COMPLETED:
        messages.error(request, "Completed appointments cannot be cancelled.")
    else:
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status", "updated_at"])
        messages.success(request, "Appointment cancelled.")

    return redirect("appointment_detail", pk=appointment.pk)


@login_required
@require_POST
def appointment_delete(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)

    if appointment.patient != request.user and not request.user.is_staff:
        raise PermissionDenied("You cannot delete this appointment.")

    if appointment.status == Appointment.Status.COMPLETED and not request.user.is_staff:
        messages.error(request, "Completed visit records cannot be deleted.")
        return redirect("appointment_detail", pk=appointment.pk)

    appointment.delete()
    messages.success(request, "Appointment removed.")
    if request.user.is_staff and appointment.patient_id != request.user.id:
        return redirect("staff_dashboard")
    return redirect("appointment_list")


@login_required
@user_passes_test(is_staff_user)
def staff_dashboard(request):
    status_filter = request.GET.get("status", "").strip()
    date_filter = request.GET.get("date", "").strip()

    appointments = Appointment.objects.select_related(
        "patient", "doctor", "doctor__department"
    )

    valid_statuses = {choice[0] for choice in Appointment.Status.choices}
    if status_filter in valid_statuses:
        appointments = appointments.filter(status=status_filter)
    else:
        status_filter = ""

    if date_filter:
        try:
            parsed_date = datetime.date.fromisoformat(date_filter)
        except ValueError:
            date_filter = ""
        else:
            appointments = appointments.filter(appointment_date=parsed_date)

    all_appointments = Appointment.objects.all()
    context = {
        "appointments": appointments,
        "status_filter": status_filter,
        "date_filter": date_filter,
        "status_choices": Appointment.Status.choices,
        "pending_count": all_appointments.filter(status=Appointment.Status.PENDING).count(),
        "confirmed_count": all_appointments.filter(status=Appointment.Status.CONFIRMED).count(),
        "completed_count": all_appointments.filter(status=Appointment.Status.COMPLETED).count(),
        "doctors_count": Doctor.objects.filter(is_active=True).count(),
    }
    return render(request, "clinic/staff_dashboard.html", context)


@login_required
@user_passes_test(is_staff_user)
def doctor_create(request):
    if request.method == "POST":
        form = DoctorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Doctor added to directory.")
            return redirect("doctor_list")
    else:
        form = DoctorForm()

    return render(request, "clinic/doctor_form.html", {"form": form, "is_edit": False})


@login_required
@user_passes_test(is_staff_user)
def doctor_edit(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == "POST":
        form = DoctorForm(request.POST, instance=doctor)
        if form.is_valid():
            form.save()
            messages.success(request, "Doctor profile updated.")
            return redirect("doctor_list")
    else:
        form = DoctorForm(instance=doctor)

    return render(
        request,
        "clinic/doctor_form.html",
        {"form": form, "doctor": doctor, "is_edit": True},
    )


@login_required
@user_passes_test(is_staff_user)
@require_POST
def doctor_delete(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if doctor.appointments.exists():
        doctor.is_active = False
        doctor.save(update_fields=["is_active"])
        messages.info(
            request,
            "Doctor has existing appointment history and was marked inactive instead of deleted.",
        )
    else:
        doctor.delete()
        messages.success(request, "Doctor deleted.")
    return redirect("doctor_list")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("appointment_list")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created. You can now book appointments.")
            return redirect("appointment_list")
    else:
        form = RegisterForm()

    return render(request, "clinic/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("appointment_list")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            if user.is_staff:
                return redirect("staff_dashboard")
            return redirect("appointment_list")
    else:
        form = AuthenticationForm()

    return render(
        request,
        "clinic/login.html",
        {
            "form": form,
            "next": request.GET.get("next", ""),
            "staff_unclaimed": not User.objects.filter(is_staff=True).exists(),
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("home")


def staff_setup_view(request):
    if User.objects.filter(is_staff=True).exists():
        messages.info(request, "A clinic staff account already exists. Please sign in.")
        return redirect("login")

    if request.method == "POST":
        form = StaffSetupForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                if User.objects.filter(is_staff=True).exists():
                    messages.info(request, "A clinic staff account was already created.")
                    return redirect("login")
                user = form.save(commit=False)
                user.is_staff = True
                user.is_superuser = True
                user.save()
            login(request, user)
            messages.success(request, "Clinic staff account created.")
            return redirect("staff_dashboard")
    else:
        form = StaffSetupForm()

    return render(request, "clinic/staff_setup.html", {"form": form})


def api_docs(request):
    return render(request, "clinic/api_docs.html")


def _serialize_doctor(doctor):
    return {
        "id": doctor.id,
        "full_name": doctor.full_name,
        "department": doctor.department.name,
        "specialty": doctor.specialty,
        "room_number": doctor.room_number,
        "office_hours": doctor.office_hours,
        "is_active": doctor.is_active,
    }


def _serialize_appointment(appointment):
    return {
        "id": appointment.id,
        "patient": appointment.patient.username,
        "doctor_id": appointment.doctor_id,
        "doctor_name": appointment.doctor.full_name,
        "department": appointment.doctor.department.name,
        "appointment_date": appointment.appointment_date.isoformat(),
        "time_slot": appointment.time_slot,
        "reason": appointment.reason,
        "status": appointment.status,
        "staff_notes": appointment.staff_notes,
        "created_at": appointment.created_at.isoformat(),
    }


@require_http_methods(["GET"])
def api_doctors(request):
    doctors = Doctor.objects.filter(is_active=True).select_related("department")
    query = request.GET.get("q", "").strip()
    dept = request.GET.get("department", "").strip()

    if query:
        doctors = doctors.filter(
            Q(full_name__icontains=query) | Q(specialty__icontains=query)
        )
    if dept:
        doctors = doctors.filter(department__name__iexact=dept)

    return JsonResponse({"doctors": [_serialize_doctor(d) for d in doctors]})


@require_http_methods(["GET", "POST"])
def api_appointments(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    if request.method == "GET":
        qs = Appointment.objects.select_related("patient", "doctor", "doctor__department")
        if not request.user.is_staff:
            qs = qs.filter(patient=request.user)
        return JsonResponse({"appointments": [_serialize_appointment(a) for a in qs]})

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "JSON object expected."}, status=400)

    form = AppointmentForm(
        {
            "doctor": payload.get("doctor"),
            "appointment_date": payload.get("appointment_date"),
            "time_slot": payload.get("time_slot"),
            "reason": payload.get("reason", ""),
        }
    )

    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    appointment = form.save(commit=False)
    appointment.patient = request.user
    try:
        appointment.save()
    except IntegrityError:
        return JsonResponse(
            {"error": "Selected time slot is already booked."}, status=409
        )

    return JsonResponse(
        {"appointment": _serialize_appointment(appointment)}, status=201
    )


@require_http_methods(["GET", "DELETE"])
def api_appointment_detail(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    appointment = get_object_or_404(
        Appointment.objects.select_related("patient", "doctor", "doctor__department"),
        pk=pk,
    )

    if appointment.patient != request.user and not request.user.is_staff:
        return JsonResponse({"error": "Permission denied."}, status=403)

    if request.method == "GET":
        return JsonResponse({"appointment": _serialize_appointment(appointment)})

    if appointment.status == Appointment.Status.COMPLETED and not request.user.is_staff:
        return JsonResponse(
            {"error": "Completed appointments cannot be cancelled."}, status=400
        )

    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status", "updated_at"])
    return JsonResponse({"appointment": _serialize_appointment(appointment)})
