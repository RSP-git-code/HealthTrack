import json
import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .models import SymptomLog

MAX_PATIENT_ID_LEN = 64
TREND_DAYS = 30
# New logs only: "PT", an optional hyphen, then digits (IDs are upper-cased first).
PATIENT_ID_PATTERN = re.compile(r'PT-?[0-9]+')


@ensure_csrf_cookie
def index(request):
    return render(request, 'symptoms/index.html')


def _error(message, status=400):
    return JsonResponse({'error': message}, status=status)


def _similar_ids(patient_id):
    """Existing IDs that differ only by spaces or punctuation, e.g. PT1 -> PT-1."""
    def key(value):
        return re.sub(r'[^A-Z0-9]', '', value.upper())

    if not key(patient_id):
        return []
    ids = SymptomLog.objects.order_by('patient_id').values_list('patient_id', flat=True).distinct()
    return [other for other in ids if other != patient_id and key(other) == key(patient_id)]


def _serialize(log):
    return {
        'id': log.id,
        'patient_id': log.patient_id,
        'symptom_description': log.symptom_description,
        'severity': log.severity,
        'timestamp': log.timestamp.isoformat(),
    }


@require_http_methods(['GET', 'POST'])
def patient_symptoms(request, patient_id):
    patient_id = patient_id.strip().upper()
    if not patient_id:
        return _error('Patient ID must not be empty.')
    if len(patient_id) > MAX_PATIENT_ID_LEN:
        return _error(f'Patient ID must be at most {MAX_PATIENT_ID_LEN} characters.')

    if request.method == 'GET':
        logs = SymptomLog.objects.filter(patient_id=patient_id).order_by('timestamp', 'id')
        return JsonResponse({
            'patient_id': patient_id,
            'count': len(logs),
            'symptoms': [_serialize(l) for l in logs],
            'suggestions': [] if logs else _similar_ids(patient_id),
        })

    if not PATIENT_ID_PATTERN.fullmatch(patient_id):
        return _error('Patient ID must be PT followed by a number, for example PT-1.')

    try:
        data = json.loads(request.body or b'')
    except (ValueError, UnicodeDecodeError):
        return _error('Request body must be valid JSON.')
    if not isinstance(data, dict):
        return _error('Request body must be a JSON object.')

    description = data.get('symptom_description')
    if not isinstance(description, str) or not description.strip():
        return _error('Symptom description is required and must not be blank.')

    severity = data.get('severity')
    if severity is None or severity == '':
        return _error('Severity is required.')
    if isinstance(severity, bool) or not isinstance(severity, int):
        return _error('Severity must be a whole number between 1 and 10.')
    if not 1 <= severity <= 10:
        return _error('Severity must be between 1 and 10.')

    log = SymptomLog.objects.create(
        patient_id=patient_id,
        symptom_description=description.strip(),
        severity=severity,
    )
    return JsonResponse({'message': 'Symptom logged successfully.', 'symptom': _serialize(log)}, status=201)


@require_http_methods(['GET'])
def severity_trend(request, patient_id):
    """Average severity per calendar day for the last 30 days (today included)."""
    patient_id = patient_id.strip().upper()
    if not patient_id:
        return _error('Patient ID must not be empty.')
    try:
        tz = ZoneInfo(request.GET.get('tz') or 'UTC')
    except Exception:  # unknown or malformed timezone name
        return _error('Unknown timezone.')

    today = timezone.now().astimezone(tz).date()
    start = today - timedelta(days=TREND_DAYS - 1)
    logs = SymptomLog.objects.filter(
        patient_id=patient_id,
        timestamp__gte=datetime.combine(start, time.min, tzinfo=tz),
        timestamp__lt=datetime.combine(today + timedelta(days=1), time.min, tzinfo=tz),
    )
    by_day = {}
    for log in logs:
        by_day.setdefault(log.timestamp.astimezone(tz).date(), []).append(log)

    return JsonResponse({
        'patient_id': patient_id,
        'start_date': start.isoformat(),
        'end_date': today.isoformat(),
        'days': [
            {
                'date': day.isoformat(),
                'average_severity': round(sum(l.severity for l in day_logs) / len(day_logs), 1),
                'count': len(day_logs),
                'symptoms': list(dict.fromkeys(l.symptom_description for l in day_logs)),
            }
            for day, day_logs in sorted(by_day.items())
        ],
    })
