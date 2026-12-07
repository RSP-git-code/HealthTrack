import json
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import SymptomLog


def post(client, pid, payload, raw=False):
    body = payload if raw else json.dumps(payload)
    return client.post(f'/api/patients/{pid}/symptoms/', data=body, content_type='application/json')


class ModelTests(TestCase):
    def test_saves_fields_and_timestamp_is_aware(self):
        log = SymptomLog.objects.create(patient_id='PT-1', symptom_description='Cough', severity=3)
        log.refresh_from_db()
        self.assertEqual((log.patient_id, log.symptom_description, log.severity), ('PT-1', 'Cough', 3))
        self.assertTrue(timezone.is_aware(log.timestamp))


class CreateApiTests(TestCase):
    def test_valid(self):
        r = post(self.client, 'PT-1', {'symptom_description': 'Headache', 'severity': 6})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['symptom']['severity'], 6)
        self.assertEqual(SymptomLog.objects.count(), 1)

    def test_boundaries(self):
        for sev in (1, 10):
            self.assertEqual(post(self.client, 'PT-1', {'symptom_description': 'x', 'severity': sev}).status_code, 201)
        for sev in (0, 11, -1):
            self.assertEqual(post(self.client, 'PT-1', {'symptom_description': 'x', 'severity': sev}).status_code, 400)

    def test_blank_description(self):
        for d in ('', '   \n\t', None, 5):
            self.assertEqual(post(self.client, 'PT-1', {'symptom_description': d, 'severity': 5}).status_code, 400)
        self.assertEqual(post(self.client, 'PT-1', {'severity': 5}).status_code, 400)

    def test_bad_severity(self):
        for sev in (None, '5', 5.5, True, 'abc'):
            self.assertEqual(post(self.client, 'PT-1', {'symptom_description': 'x', 'severity': sev}).status_code, 400)
        self.assertEqual(post(self.client, 'PT-1', {'symptom_description': 'x'}).status_code, 400)

    def test_malformed_json(self):
        r = post(self.client, 'PT-1', '{bad', raw=True)
        self.assertEqual(r.status_code, 400)
        self.assertIn('error', r.json())
        self.assertEqual(post(self.client, 'PT-1', '[1]', raw=True).status_code, 400)

    def test_blank_patient_id(self):
        self.assertEqual(post(self.client, '%20', {'symptom_description': 'x', 'severity': 5}).status_code, 400)

    def test_nothing_saved_on_error(self):
        post(self.client, 'PT-1', {'symptom_description': ' ', 'severity': 5})
        self.assertEqual(SymptomLog.objects.count(), 0)


class RetrieveApiTests(TestCase):
    def test_five_logs_ascending_unique_and_patient_filtered(self):
        base = timezone.now() - timedelta(days=10)
        # Insert out of order to prove the API sorts.
        for i in (3, 0, 4, 1, 2):
            SymptomLog.objects.create(patient_id='PT-1', symptom_description=f's{i}', severity=i + 1,
                                      timestamp=base + timedelta(hours=i))
        SymptomLog.objects.create(patient_id='PT-2', symptom_description='other', severity=2)
        data = self.client.get('/api/patients/PT-1/symptoms/').json()
        self.assertEqual(data['count'], 5)
        stamps = [s['timestamp'] for s in data['symptoms']]
        self.assertEqual(stamps, sorted(stamps))
        self.assertEqual(len(set(stamps)), 5)
        self.assertEqual([s['symptom_description'] for s in data['symptoms']], [f's{i}' for i in range(5)])
        self.assertTrue(all(s['patient_id'] == 'PT-1' for s in data['symptoms']))

    def test_empty(self):
        r = self.client.get('/api/patients/NOBODY/symptoms/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['symptoms'], [])

    def test_index_loads(self):
        self.assertEqual(self.client.get('/').status_code, 200)


class TrendApiTests(TestCase):
    def add(self, severity, when, pid='PT-1'):
        SymptomLog.objects.create(patient_id=pid, symptom_description='x', severity=severity, timestamp=when)

    def test_daily_average_within_30_days_for_one_patient(self):
        noon = timezone.now().replace(hour=12, minute=0, second=0, microsecond=0)
        self.add(4, noon - timedelta(days=2))
        self.add(7, noon - timedelta(days=2, hours=1))
        self.add(9, noon - timedelta(days=29))
        self.add(1, noon - timedelta(days=30))  # too old
        self.add(1, noon - timedelta(days=2), pid='PT-2')
        days = self.client.get('/api/patients/PT-1/severity-trend/').json()['days']
        self.assertEqual([(d['average_severity'], d['count']) for d in days], [(9.0, 1), (5.5, 2)])
        self.assertEqual(days[1]['symptoms'], ['x'])

    def test_groups_by_requested_timezone(self):
        late = timezone.now().replace(hour=20, minute=0, second=0, microsecond=0) - timedelta(days=3)
        self.add(5, late)
        day = self.client.get('/api/patients/PT-1/severity-trend/?tz=Asia/Kolkata').json()['days'][0]['date']
        self.assertEqual(day, (late.date() + timedelta(days=1)).isoformat())

    def test_empty_and_bad_timezone(self):
        self.assertEqual(self.client.get('/api/patients/NOBODY/severity-trend/').json()['days'], [])
        self.assertEqual(self.client.get('/api/patients/PT-1/severity-trend/?tz=Mars/Base').status_code, 400)


class PatientIdCaseTests(TestCase):
    def test_id_case_does_not_matter(self):
        post(self.client, 'pt-1', {'symptom_description': 'Cough', 'severity': 3})
        for pid in ('PT-1', 'pt-1', 'Pt-1'):
            self.assertEqual(self.client.get(f'/api/patients/{pid}/symptoms/').json()['count'], 1)


class SeedDemoTests(TestCase):
    def test_six_patients_with_30_distinct_days_and_no_duplicates(self):
        for _ in range(2):
            call_command('seed_demo', stdout=StringIO())
        for number in range(1, 7):
            logs = SymptomLog.objects.filter(patient_id=f'PT-{number}')
            self.assertEqual(logs.count(), 30)
            self.assertEqual(len({log.timestamp for log in logs}), 30)
        days = self.client.get('/api/patients/PT-1/severity-trend/').json()['days']
        self.assertEqual(len(days), 30)
        self.assertGreater(days[0]['average_severity'], days[-1]['average_severity'])
        worsening = self.client.get('/api/patients/PT-5/severity-trend/').json()['days']
        self.assertLess(worsening[0]['average_severity'], worsening[-1]['average_severity'])


class SuggestionTests(TestCase):
    def setUp(self):
        SymptomLog.objects.create(patient_id='PT-1', symptom_description='x', severity=5)

    def suggestions(self, pid):
        return self.client.get(f'/api/patients/{pid}/symptoms/').json()['suggestions']

    def test_suggests_id_that_differs_only_by_punctuation_or_spaces(self):
        for typed in ('pt1', 'PT%201', 'pt_1'):
            self.assertEqual(self.suggestions(typed), ['PT-1'])

    def test_never_suggests_a_different_number_or_an_exact_match(self):
        for typed in ('PT-2', 'PT-11', 'PT-1', '---'):
            self.assertEqual(self.suggestions(typed), [])


class PatientIdFormatTests(TestCase):
    def test_new_logs_need_pt_and_a_number(self):
        payload = {'symptom_description': 'x', 'severity': 5}
        for pid in ('PT-1', 'pt-2', 'PT3', 'pt45'):
            self.assertEqual(post(self.client, pid, payload).status_code, 201, pid)
        for pid in ('riya', 'PT', 'PT-', 'PTabc', 'XPT-1', 'PT-1a', 'PT--1', 'PT%201'):
            self.assertEqual(post(self.client, pid, payload).status_code, 400, pid)
        self.assertEqual(SymptomLog.objects.count(), 4)

