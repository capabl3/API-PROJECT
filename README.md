# CampusClinic

A campus health clinic appointment booking and schedule management web application built with Django and SQLite.

## Project Overview

1. **What problem am I solving?**
   Students often face unpredictable wait times at campus health clinics and have no way to check doctor availability, reserve a time slot, or reschedule without visiting the front desk. Clinic staff also deal with paper sign-in logs and double-booked slots.

2. **Who will use the application?**
   - **Students / Patients**: Browse doctors by department, check open slots, book appointments, reschedule or cancel upcoming visits, and view visit notes.
   - **Clinic Staff**: Manage the clinic doctor directory, review daily bookings, confirm or complete appointments, and record short visit notes.

3. **What will users be able to do with it?**
   - Create an account, sign in, and manage their own appointment schedule.
   - Search and filter doctors by department, name, or specialty.
   - Book appointments with built-in validation against past dates and double-booked time slots.
   - Update or cancel pending appointments.
   - Access staff tools to confirm/complete visits and add or edit doctors (plus Django's `/admin/` panel).
   - Interact with JSON API endpoints (`/api/doctors/` and `/api/appointments/`).

## Screenshots

### Home Overview
Landing page showing clinic summary stats, departments, and available doctors.

![CampusClinic Home Page](public/assets/screenshots/01-home.png)

### Doctors Directory
Search and filter campus clinic practitioners by department, specialty, or room number.

![Doctors Directory](public/assets/screenshots/02-doctors.png)

### Student Registration
Self-service student sign-up with Django authentication and password validation.

![Student Registration](public/assets/screenshots/03-register.png)

### My Appointments Dashboard
Student dashboard with status filter tabs and quick reschedule or cancel actions.

![My Appointments](public/assets/screenshots/04-my-appointments.png)

### Book an Appointment
Booking form with past-date validation and double-booking slot protection.

![Book Appointment](public/assets/screenshots/05-book-appointment.png)

### Clinic Staff Schedule
Staff view for filtering all bookings by status or date and monitoring clinic workload.

![Staff Schedule](public/assets/screenshots/06-staff-dashboard.png)

### Appointment Detail & Staff Notes
Detailed visit view where clinic staff can confirm/complete appointments and leave follow-up notes.

![Appointment Detail](public/assets/screenshots/08-appointment-detail.png)

### JSON API Reference
Pure Django `JsonResponse` endpoints for doctors and authenticated appointment management.

![JSON API Reference](public/assets/screenshots/07-api-docs.png)

## Environment Variables & Secrets

No third-party API keys or seed secrets are required to run this project locally.

For production deployment (or persistent sessions across restarts), copy `.env.example` to `.env` and set these variables:

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Production only | Random key generated per startup | Django cryptographic signing key for sessions and CSRF tokens. |
| `DJANGO_DEBUG` | Optional | `True` | Set to `False` in production. |
| `DJANGO_ALLOWED_HOSTS` | Optional | `*` | Comma-separated hostnames allowed to serve the app (e.g. `localhost,127.0.0.1`). |
| `APP_URL` | Optional | *(empty)* | Full HTTPS deployment URL added to `CSRF_TRUSTED_ORIGINS`. |

Generate a strong `DJANGO_SECRET_KEY` using Django:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Seeding & Accounts

No default or hardcoded user passwords are stored in the codebase.

- **Seed clinic departments & doctors** (idempotent, no secret needed):
  ```bash
  python manage.py seed_data
  ```
- **Student accounts**: Register directly at `/register/`.
- **Initial clinic staff / admin account**: Visit `/setup-staff/` on first run (this page locks automatically once one staff account exists), or create one from the terminal:
  ```bash
  python manage.py createsuperuser
  ```

## Running Locally

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Then open `http://127.0.0.1:8000/`.

## Running Tests

```bash
python manage.py test
```
