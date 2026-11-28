from django.core.management.base import BaseCommand
from clinic.models import Department, Doctor


DEPARTMENTS = [
    ("General Medicine", "Routine checkups, illness consultations, and referrals."),
    ("Dental Care", "Preventive cleanings, toothache assessments, and oral health."),
    ("Counseling & Wellness", "Short-term student counseling and stress support."),
    ("Physiotherapy", "Sports injury recovery, mobility therapy, and rehabilitation."),
]

DOCTORS = [
    {
        "full_name": "Dr. Hannah Mensah",
        "department": "General Medicine",
        "specialty": "Primary Care & Preventive Health",
        "room_number": "Room 104",
        "office_hours": "Mon-Fri, 09:00 - 16:00",
        "bio": "Handles general student consultations, seasonal illnesses, and medical certificates.",
    },
    {
        "full_name": "Dr. Daniel Okafor",
        "department": "General Medicine",
        "specialty": "Internal Medicine",
        "room_number": "Room 108",
        "office_hours": "Mon-Thu, 09:30 - 16:30",
        "bio": "Focuses on chronic condition follow-ups, lab reviews, and travel vaccinations.",
    },
    {
        "full_name": "Dr. Priya Nair",
        "department": "Dental Care",
        "specialty": "General Dentistry",
        "room_number": "Room 202",
        "office_hours": "Mon-Fri, 09:00 - 15:30",
        "bio": "Provides dental exams, emergency toothache care, and preventive oral hygiene.",
    },
    {
        "full_name": "Dr. Samuel Boateng",
        "department": "Counseling & Wellness",
        "specialty": "Student Mental Health",
        "room_number": "Room 305",
        "office_hours": "Tue-Fri, 10:00 - 16:30",
        "bio": "Supports students with academic stress, sleep issues, and confidential counseling.",
    },
    {
        "full_name": "Dr. Clara Lindholm",
        "department": "Physiotherapy",
        "specialty": "Sports & Musculoskeletal Rehab",
        "room_number": "Room 115",
        "office_hours": "Mon, Wed, Fri, 09:00 - 16:00",
        "bio": "Treats campus athletics injuries, sprains, and posture-related strain.",
    },
]


class Command(BaseCommand):
    help = "Populate initial campus clinic departments and doctors."

    def handle(self, *args, **options):
        dept_map = {}
        for name, description in DEPARTMENTS:
            dept, _ = Department.objects.get_or_create(
                name=name,
                defaults={"description": description},
            )
            dept_map[name] = dept

        created_count = 0
        for item in DOCTORS:
            _, created = Doctor.objects.get_or_create(
                full_name=item["full_name"],
                defaults={
                    "department": dept_map[item["department"]],
                    "specialty": item["specialty"],
                    "room_number": item["room_number"],
                    "office_hours": item["office_hours"],
                    "bio": item["bio"],
                    "is_active": True,
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {Department.objects.count()} departments, {Doctor.objects.count()} doctors ({created_count} newly added)."
            )
        )
