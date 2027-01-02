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

## Online classes

Coaches schedule classes on the website, and it makes the Zoom or Google Meet link. Each service
is set up once. Without them, coaches can still paste a link that they made themselves.

**Zoom:** sign in as the academy's owner, click **My pages**, then **Online classes**, and follow
the steps there. Nothing goes in `.env`.

**Google Meet:** the website needs two codes from Google. After that, each coach connects their own
Google account on their coach page.

1. Open https://console.cloud.google.com/ and sign in. Click the menu, **IAM & Admin**, then
   **Create a Project**. Type a name and click **Create**.
2. Click the menu, **APIs & Services**, then **Library**. Under **Google Workspace**, open the
   **Google Calendar API** and click **Enable**.
3. Click the menu, **Google Auth platform**, then **Branding** and **Get Started**. Fill in an app
   name and your email, choose **External**, fill in your email again, agree, and click **Create**.
4. Click **Audience**. Under **Test users**, click **Add users**, add the Google email of each
   coach and click **Save**.
5. Click **Clients**, then **Create Client**. Choose **Web application** and type a name. Under
   **Authorized redirect URIs**, click **Add URI** and paste the address that the "Online classes"
   page shows. On your own PC it is `http://127.0.0.1:8000/google/done/`. Click **Create**.
6. Copy both codes right away, because Google may not show the secret again. Paste them after
   `GOOGLE_CLIENT_ID=` and `GOOGLE_CLIENT_SECRET=` in `.env`, and restart the site.

A new Google project is in **Testing**: only the test users can connect, and they must connect
again after 7 days. **Publish app** on the **Audience** page ends both limits, but coaches then see
a warning from Google until Google has checked the app.

## Run the tests

```powershell
.\.venv\Scripts\python.exe backend\manage.py test backend
```

The chess board also has JavaScript tests. They run in the same command when Node.js 22.7 or newer
is installed, and are skipped without it.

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
| `backend/coaches/` | The coach's own page and profile |
| `backend/meetings/` | Zoom and Google Meet: connecting accounts and making class links |
| `backend/chessboard/` | Chess board for everyone: tactics and board analysis |
| `backend/media/` | Uploaded photos, never committed |
| `backend/pages/` | Public home page and sample pages. Sample words are in `sample_data.py` |
| `backend/pages/static/pages/` | Colors, spacing, pictures, and `forms.js` for all forms |
| `.env` | Your local secrets, never committed |
| `requirements.txt` | Python packages the project needs |

## Safety rules

- Use fictional students during development.
- Never commit `.env`, database files, student data or API keys.
