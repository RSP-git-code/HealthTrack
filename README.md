# HealthTrack Patient Symptom Tracker
HealthTrack is a web-based patient symptom tracking application developed using Django. It allows users to record symptoms along with their severity levels (1–10) and view their symptom history using a Patient ID. Each record is stored in an SQL database with a timestamp, making it easy to track symptoms in chronological order.
The application uses only fictional patient IDs and synthetic symptom data for development and demonstration. No real patient or medical data is used.

## 1. Introduction
Users submit a symptom (patient ID, description, severity (1-10)); the
server stores it with a timezone-aware timestamp in SQL. A page shows
each patient's logs in a table, oldest first, newest at the bottom and the users can view severity  of the symptom.
The application provides a simple interface for recording symptom descriptions and severity levels (1–10) against a Patient ID. Each entry is stored in an SQL database with a timezone-aware timestamp. Patients can retrieve their symptom history and view severity levels in a chronological table, with the oldest entries displayed first and the latest entries at the bottom.

## 2. Objectives

-   Record a patient's symptom description and severity.
-   Store each entry with its Patient ID and timestamp.
-   Validate symptom descriptions and severity values.
-   Retrieve one patient's logs in ascending timestamp order.
-   Display symptom history in a table, with the latest entry at the
    bottom.
-   Handle validation, network, and server errors clearly.
-   Visualize average severity over the last 30 days.

## 3. Methodology

The application was built in four phases, following a phased development
process.

![Phase 1 data model, phase 2 backend API, phase 3 frontend, phase 4
severity chart](docs/methodology.svg)

## 4. Features

-   Symptom entry with backend validation (blank description, severity
    outside 1-10, bad JSON are rejected with clear errors)
-   Patient-specific log retrieval, ascending by timestamp
-   Frontend error handling (validation, network and server errors; no
    false success; submit button disabled while saving)
-   Patient IDs in the form `PT-1`, with a "Did you mean?" prompt for
    near-misses such as `pt1`
-   Separate Table and Graph views
-   Line chart of average severity per day over the last 30 days (plain
    SVG, no chart library; severity colour-coded as mild 1-3, moderate
    4-6, severe 7-10 in both table and chart), in its own Graph view,
    with each day's symptoms on hover and a status line (latest level;
    last 7 days compared with the 7 before; not a medical assessment)

## 5. Technology Stack

Python 3.12, Django 5.2, SQLite, HTML/CSS/vanilla JavaScript.

## 6. Project Structure

-   `config/` - Django project settings and root URLs
-   `symptoms/` - app: `models.py` (SymptomLog), `views.py` (API +
    page), `tests.py`, `templates/`, `static/`,
    `management/commands/seed_demo.py`
-   `START_DEMO.bat` / `STOP_DEMO.bat` - Windows launcher/stopper

## 7. Setup and Installation

Requires Python 3.12 (the version used) and Git.

    git clone https://github.com/RSP-git-code/HealthTrack.git
    cd HealthTrack
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo      # optional: 30 days of synthetic logs for each of PT-1 to PT-6

Run `python manage.py seed_demo --reset` to rebuild the sample data so
it ends today (this deletes all logs for PT-1 to PT-6).

## 8. Running the Application

Double-click `START_DEMO.bat` (checks venv/dependencies, applies
migrations without touching existing data, waits until the server
responds, then opens `http://127.0.0.1:8000/`). Stop with `Ctrl+C` in
the server window, or double-click `STOP_DEMO.bat` (stops only the
process running this project's `manage.py runserver` on port 8000).
Manual fallback: `python manage.py runserver 127.0.0.1:8000`. If port
8000 is used by something else, the launcher says so; use
e.g. `python manage.py runserver 127.0.0.1:8001`.

## 9. API Documentation

### `POST /api/patients/<patient_id>/symptoms/`

Request: `{"symptom_description": "Headache", "severity": 6}` Success
`201`:

``` json
{"message": "Symptom logged successfully.",
 "symptom": {"id": 1, "patient_id": "PT-1", "symptom_description": "Headache", "severity": 6, "timestamp": "2026-12-07T10:00:00+00:00"}}
```

Error `400`: `{"error": "Severity must be between 1 and 10."}`

### `GET /api/patients/<patient_id>/symptoms/`

`200`:
`{"patient_id": "PT-1", "count": 1, "symptoms": [ ...oldest first... ]}`;
empty list if the patient has no logs.

### `GET /api/patients/<patient_id>/severity-trend/?tz=Asia/Kolkata`

`200`:
`{"patient_id": "PT-1", "start_date": "2026-11-08", "end_date": "2026-12-07", "days": [{"date": "2026-12-07", "average_severity": 5.5, "count": 2, "symptoms": ["Cough", "Fever"]}]}`
Only days with entries are listed. `tz` sets which calendar day an entry
belongs to (default UTC); an unknown value returns 400. The chart's line
joins days that have entries.

Status codes: 201 created, 200 OK, 400 invalid input, 405 wrong method.

## 10. Validation and Error Handling

Backend: description must be a non-blank string; severity must be an
integer 1-10 (booleans, strings, decimals rejected); body must be a JSON
object; patient ID non-empty, max 64 chars; to create a log it must be
`PT`, an optional hyphen and a number (`PT-1`), case-insensitive (stored
in upper case). If an ID has no logs but one differing only by spaces or
punctuation exists (`pt1` and `PT-1`), the GET response lists it in
`suggestions` and the page asks "Did you mean?" on both viewing and
saving; it never switches patients without a click. This check is in the
page, so a direct API POST can still create `PT1`. A DB check constraint
also enforces severity 1-10. The frontend validates first, then shows
the server's `error` message, or a network/server error message; it only
shows success after a 201 and then reloads the table from the server.

## Output

Captured from a local run with synthetic data.

### Data model: five logs for one patient

Five entries submitted for `PT-7` are stored and retrieved, each with a
unique timestamp (shown in local time).

![Patient log table for PT-7 with five entries, latest at the bottom](docs/output/patient-log.png)

### Submit API: success and error messages

Valid entry, `201`:

``` json
{"message": "Symptom logged successfully.",
 "symptom": {"id": 181, "patient_id": "PT-7", "symptom_description": "Headache", "severity": 6, "timestamp": "2026-12-07T21:40:00.737034+00:00"}}
```

Invalid entries, `400`:

| Input | Response |
|---|---|
| Empty description | `{"error": "Symptom description is required and must not be blank."}` |
| Severity `0` | `{"error": "Severity must be between 1 and 10."}` |
| Severity `11` | `{"error": "Severity must be between 1 and 10."}` |

### Retrieve API: logs in ascending timestamp order

`GET /api/patients/PT-7/symptoms/`, `200`:

``` json
{"patient_id": "PT-7", "count": 5, "symptoms": [
  {"id": 181, "patient_id": "PT-7", "symptom_description": "Headache", "severity": 6, "timestamp": "2026-12-07T21:40:00.737034+00:00"},
  {"id": 182, "patient_id": "PT-7", "symptom_description": "Fever", "severity": 8, "timestamp": "2026-12-07T21:40:01.864308+00:00"},
  {"id": 183, "patient_id": "PT-7", "symptom_description": "Cough", "severity": 5, "timestamp": "2026-12-07T21:40:02.984227+00:00"},
  {"id": 184, "patient_id": "PT-7", "symptom_description": "Sore throat", "severity": 4, "timestamp": "2026-12-07T21:40:04.104475+00:00"},
  {"id": 185, "patient_id": "PT-7", "symptom_description": "Fatigue", "severity": 2, "timestamp": "2026-12-07T21:40:05.238589+00:00"}
], "suggestions": []}
```

### Front-end error handling

Invalid input is reported on the form:

![Form showing the error for severity 11](docs/output/validation-error.png)

A network failure is reported and no success is shown:

![Form showing the network error, entry not saved](docs/output/network-error.png)

### Severity trend chart

Average severity per day over the last 30 days for `PT-1`.

![Line chart of PT-1 average daily severity over the last 30 days](docs/output/severity-chart.png)

### Test results: 19 tests passed

Output of `python manage.py test -v 2` (setup lines omitted).

![Test run showing all 19 tests passed](docs/output/test-results.png)

## 11. Testing

`python manage.py test` - 19 tests covering the patient ID format, ID
suggestions, patient ID case, sample data, daily averages for the chart,
model fields, aware timestamps, validation and boundaries (1, 10
accepted; 0, 11 rejected), malformed JSON, patient filtering, and
ascending order. The five-record requirement is verified by
`RetrieveApiTests.test_five_logs_ascending_unique_and_patient_filtered`
(five logs inserted out of order with distinct timestamps, returned
sorted and unique), and `seed_demo` creates 30 logs one day apart for
each of six patients.

## 12. Design Decisions

-   Django and SQL: minimal setup, built-in ORM, tests and migrations.
-   Logs are tied to a patient via a plain indexed `patient_id` string
    (no patient table/auth, per assignment).
-   Timestamps are timezone-aware (UTC, ISO 8601 in the API) so they are
    unambiguous; the browser displays local time.
-   Ascending order is applied in the DB query (`timestamp`, then `id`),
    not in the browser.
-   Patient IDs must be `PT` plus a number when creating a log, so names
    and typos are not saved as patients.
-   A near-miss ID is suggested, never switched automatically: in health
    data the user should confirm whose record it is.
-   A patient dropdown was tried and removed, because it made it easy to
    pick someone else's record by mistake.
-   The chart is hand-written SVG, so there is no chart library and the
    demo works offline.
-   Severity is colour-coded and also written in words, so it does not
    depend on colour alone.
-   Limitations: anyone who knows or guesses a patient ID can read its
    logs; no authentication, no deployment, demo data only, no
    production medical-data claims.

## 13. AI Usage

Claude Code (Claude Sonnet) was used to assist with parts of the
implementation. The tools used, areas assisted, testing performed,
issues identified, and changes made during development are documented in
[AI_USAGE.md](AI_USAGE.md).
