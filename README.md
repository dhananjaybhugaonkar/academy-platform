# Academy Platform

A web platform for small academies, tutors and coaching centers. It launches with
chess and is designed to grow to math, science and other subjects.

Status: ticket 1 of 10 (project setup).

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

## Run the site

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver
```

Open http://127.0.0.1:8000/ and press Ctrl+C in the terminal to stop the site.

## Folders

| Path | Purpose |
| --- | --- |
| `backend/manage.py` | Runs Django commands |
| `backend/config/` | Project settings and web addresses (URLs) |
| `.env` | Your local secrets, never committed |
| `requirements.txt` | Python packages the project needs |

## Safety rules

- Use fictional students during development.
- Never commit `.env`, database files, student data or API keys.
