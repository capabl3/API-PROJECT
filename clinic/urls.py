from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("doctors/", views.doctor_list, name="doctor_list"),
    path("doctors/add/", views.doctor_create, name="doctor_create"),
    path("doctors/<int:pk>/edit/", views.doctor_edit, name="doctor_edit"),
    path("doctors/<int:pk>/delete/", views.doctor_delete, name="doctor_delete"),
    path("appointments/", views.appointment_list, name="appointment_list"),
    path("appointments/book/", views.appointment_create, name="appointment_create"),
    path("appointments/<int:pk>/", views.appointment_detail, name="appointment_detail"),
    path("appointments/<int:pk>/edit/", views.appointment_edit, name="appointment_edit"),
    path("appointments/<int:pk>/cancel/", views.appointment_cancel, name="appointment_cancel"),
    path("appointments/<int:pk>/delete/", views.appointment_delete, name="appointment_delete"),
    path("staff/", views.staff_dashboard, name="staff_dashboard"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("setup-staff/", views.staff_setup_view, name="staff_setup"),
    path("api/", views.api_docs, name="api_docs"),
    path("api/doctors/", views.api_doctors, name="api_doctors"),
    path("api/appointments/", views.api_appointments, name="api_appointments"),
    path(
        "api/appointments/<int:pk>/",
        views.api_appointment_detail,
        name="api_appointment_detail",
    ),
]
