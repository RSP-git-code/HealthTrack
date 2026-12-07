from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from symptoms.models import SymptomLog

# Synthetic 30-day stories: (first day of the phase, description, severity per day).
# Day 1 is 29 days ago; day 30 is today. Not medical guidance.
DEMO = {
    'PT-1': [  # viral flu
        (1, 'Fever, body ache and chills', [8, 9, 9, 10]),
        (5, 'Started medication; fever still high', [9, 8, 8]),
        (8, 'Fever coming down, still tired', [7, 7, 6, 6, 5, 5, 5]),
        (15, 'Mild cough and sore throat', [4, 4, 4, 3, 3, 3, 3, 3]),
        (23, 'Slight tiredness, otherwise well', [2, 2, 2, 2, 1, 1, 1, 1]),
    ],
    'PT-2': [  # migraine
        (1, 'Severe throbbing headache with nausea', [9, 8, 9, 9, 8, 9]),
        (7, 'Started medication; headache with light sensitivity', [8, 7, 7, 6, 7]),
        (12, 'Headache less intense, nausea gone', [6, 5, 5, 6, 5, 4, 4]),
        (19, 'Occasional mild headache', [4, 3, 3, 4, 3, 3]),
        (25, 'Almost headache-free', [2, 2, 2, 1, 2, 1]),
    ],
    'PT-3': [  # bronchitis
        (1, 'Persistent cough with chest tightness', [7, 8, 8, 9, 9]),
        (6, 'Started medication; coughing at night', [8, 8, 7, 7, 7, 6]),
        (12, 'Breathing easier, cough with mucus', [6, 6, 5, 5, 5, 4, 4]),
        (19, 'Dry cough now and then', [4, 4, 3, 3, 3, 3]),
        (25, 'Cough nearly gone', [2, 2, 2, 2, 1, 1]),
    ],
    'PT-4': [  # acid reflux, with one setback
        (1, 'Burning stomach pain after meals', [7, 7, 8, 8]),
        (5, 'Started medication; heartburn and bloating', [7, 6, 6, 5, 5, 5]),
        (11, 'Mild discomfort after meals', [4, 4, 4, 3, 3]),
        (16, 'Flare-up after missing medication', [7, 7, 6]),
        (19, 'Resumed medication; discomfort easing', [5, 4, 4, 3, 3, 3]),
        (25, 'Occasional mild heartburn', [2, 2, 2, 2, 2, 1]),
    ],
    'PT-5': [  # kidney infection that does not respond to medication
        (1, 'Fever and pain in the side of the lower back', [6, 6, 5, 6, 6]),
        (6, 'Started medication; fever and pain continue', [6, 6, 5, 6, 6, 7]),
        (12, 'No improvement on medication', [7, 7, 7, 8, 7, 8, 8]),
        (19, 'Medication not working; high fever and vomiting', [8, 8, 9, 8, 9, 9]),
        (25, 'At risk: worsening fever and severe pain, needs urgent review', [9, 9, 10, 9, 10, 10]),
    ],
    'PT-6': [  # allergy that comes and goes
        (1, 'Sneezing and blocked nose', [3, 4, 6]),
        (4, 'Allergy flare-up with itchy eyes', [8, 7, 5]),
        (7, 'Symptoms settling', [3, 2, 3]),
        (10, 'Flare-up after dust exposure', [6, 8, 7]),
        (13, 'Mild congestion', [4, 3, 2]),
        (16, 'Headache and sinus pressure', [5, 7, 6]),
        (19, 'Feeling better', [4, 2, 3]),
        (22, 'Sneezing fits and fatigue', [6, 7, 5]),
        (25, 'Mild symptoms', [3, 4, 3]),
        (28, 'Sore throat starting', [5, 6, 7]),
    ],
}


class Command(BaseCommand):
    help = 'Load 30 days of synthetic logs for PT-1 to PT-6 (skips patients that already have data).'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Delete the logs of PT-1 to PT-6 first, so the dates end today again.')

    def handle(self, *args, **opts):
        if opts['reset']:
            SymptomLog.objects.filter(patient_id__in=DEMO).delete()
        latest = timezone.now().replace(microsecond=0) - timedelta(minutes=10)
        for number, (patient_id, phases) in enumerate(DEMO.items()):
            if SymptomLog.objects.filter(patient_id=patient_id).exists():
                self.stdout.write(f'{patient_id} already has data; nothing added.')
                continue
            entries = [(start + i, description, severity)
                       for start, description, severities in phases
                       for i, severity in enumerate(severities)]
            SymptomLog.objects.bulk_create(
                SymptomLog(patient_id=patient_id, symptom_description=description, severity=severity,
                           timestamp=latest - timedelta(days=30 - day, minutes=number * 7))
                for day, description, severity in entries
            )
            self.stdout.write(self.style.SUCCESS(f'{patient_id}: added {len(entries)} synthetic logs.'))
