# Dance Club Management System

Secure web application for directors and coaches to manage artist records, attendance, injuries, and performance statistics. Built for a performance and dance group with members aged 7–70.

## Technology Stack

- **Backend:** Django 4.2 (Python)
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript

## Features

- Personal accounts for directors and coaches
- Artist CRUD with age validation (7–70) and minor consent rules
- Team-scoped access for coaches
- Attendance tracking (single and bulk entry)
- Injury records with visibility levels
- Performance statistics and events
- Audit logging and CSV export (directors)
- Session timeout, login lockout, CSRF protection

## Quick Start

```bash
cd danceclub
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open http://127.0.0.1:8000/

### Demo accounts

| Username  | Password    | Role     |
|-----------|-------------|----------|
| director  | Coach123!   | Director |
| coach1    | Coach123!   | Coach    |

## Running Tests

```bash
python manage.py test club
```

## Security Design

- Role-based access control (director vs coach)
- Team-scoped data for coaches
- OWASP-aligned settings (CSRF, session cookies, password validators)
- Append-only audit log for sensitive actions
- See `docs/FORMAL_METHODS.md` for formal specification mapping

## Project Structure

```
danceclub/
├── config/          # Django settings
├── club/            # Main application
├── templates/       # HTML templates
├── static/          # CSS and JavaScript
├── docs/            # Formal methods documentation
└── manage.py
```

## Production Notes

Set `DEBUG=False`, use a strong `SECRET_KEY` environment variable, and deploy behind HTTPS.
