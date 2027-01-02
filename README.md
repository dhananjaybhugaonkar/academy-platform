# Academy Platform

A web platform for small academies, tutors and coaching centers. It launches with
chess and is designed to grow to math, science and other subjects.

Status: the main parts work on your own PC. It is not online yet.

## Set up on Windows

You need Python 3.10 or newer and Git. Run these in PowerShell from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

Paste the printed value after `SECRET_KEY=` in `.env`, then create the database:

```powershell
.\.venv\Scripts\python.exe backend\manage.py migrate
```

Create your own account and your academy. You choose the email and password:

```powershell
.\.venv\Scripts\python.exe backend\manage.py setup_academy
```

Add the five chess courses with empty fees (safe to run twice):

```powershell
.\.venv\Scripts\python.exe backend\manage.py add_chess_courses
```

## Run the site

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver
```

Open http://127.0.0.1:8000/admin/ and press Ctrl+C in the terminal to stop the site.

## Emails

An academy's owners and admins get an email when a parent asks for a free demo. With `DEBUG=True` and
no `EMAIL_HOST_USER` in `.env`, nothing is sent: each email is saved as a file in
`backend/practice_emails/`. To send real emails, fill in `EMAIL_HOST_USER` and
`EMAIL_HOST_PASSWORD` in `.env` and restart the site.

## Run the tests

```powershell
.\.venv\Scripts\python.exe backend\manage.py test backend
```

## Folders

| Path | Purpose |
| --- | --- |
| `backend/manage.py` | Runs Django commands |
| `backend/config/` | Project settings and web addresses (URLs) |
| `backend/accounts/` | People who sign in (by email) |
| `backend/academies/` | Academies, and who has which role in them |
| `backend/demos/` | Free demo booking and the owner's private request list |
| `backend/website/` | Website editor: the owner's words, photos and contact details |
| `backend/courses/` | Courses and fees, public and private pages |
| `backend/families/` | Parents, children and their shared account |
| `backend/classes/` | Groups, class times, attendance, homework and the family's page |
| `backend/media/` | Uploaded photos, never committed |
| `backend/pages/` | Public home page and sample pages. Sample words are in `sample_data.py` |
| `backend/pages/static/pages/` | Colors, spacing and pictures |
| `.env` | Your local secrets, never committed |
| `requirements.txt` | Python packages the project needs |

## Safety rules

- Use fictional students during development.
- Never commit `.env`, database files, student data or API keys.
