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

## Running Locally

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

To create a Django admin/staff account from the terminal:

```bash
python manage.py createsuperuser
```

Or open `/setup-staff/` in the browser on first run to create the initial clinic staff account.

## Running Tests

```bash
python manage.py test
```
