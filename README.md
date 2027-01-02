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

Create your own account and your academy. You choose the email and password. The website gets its
first words, which you change later:

```powershell
.\.venv\Scripts\python.exe backend\manage.py setup_academy
```

Add the five chess courses with empty fees (safe to run twice):

```powershell
.\.venv\Scripts\python.exe backend\manage.py add_chess_courses
```

After an update of the code, run `migrate` again. An academy that is older than the website editor
gets its first words with `add_website_texts`. Words that are already there stay.

## Run the site

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver
```

Open http://127.0.0.1:8000/ and press Ctrl+C in the terminal to stop the site.

## The website of an academy

Owners and admins change their website without code: sign in, click **My pages**, then **My website**.
They can change words, photos, colors, courses, team, reviews, stories, questions and the shop, and
switch off parts that they do not need.

One installation can hold many academies. The website of the main academy opens at `/`, and every
other one at `/academy/its-web-name/`. To add one, sign in with a platform account (the one that
`setup_academy` made), open `/academies/` and click **Add an academy**. Its owner gets an email and does
the rest. `MAIN_ACADEMY` in `.env` says which academy is the main one.

**Reviews and photos** of people need a tick that they allowed it. **Amazon links** in the shop earn
something when the owner adds a tracking ID from Amazon Associates. The shop then shows the sentence
and the "(paid link)" signs that Amazon asks for, so keep them.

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

The chess board and the history pages also have JavaScript tests. They run in the same command when
Node.js 22.7 or newer is installed, and are skipped without it.

## Folders

| Path | Purpose |
| --- | --- |
| `backend/manage.py` | Runs Django commands |
| `backend/config/` | Project settings and web addresses (URLs) |
| `backend/accounts/` | People who sign in (by email) |
| `backend/academies/` | Academies, and who has which role in them |
| `backend/demos/` | Free demo booking and the owner's private request list |
| `backend/website/` | The public website of each academy and its editor, contact form and shop |
| `backend/courses/` | Courses and fees, public and private pages |
| `backend/families/` | Parents, children and their shared account |
| `backend/classes/` | Groups, class times, attendance, homework and the family's page |
| `backend/coaches/` | The coach's own page and profile |
| `backend/meetings/` | Zoom and Google Meet: connecting accounts and making class links |
| `backend/chessboard/` | Chess board for everyone: play the computer, puzzles, analysis, board editor, lessons, clock |
| `backend/chesshistory/` | The history of chess: map, old rules, champions, famous games and a quiz |
| `backend/media/` | Uploaded photos, never committed |
| `backend/pages/` | The frame of every page, and sample pages with made-up people (`sample_data.py`) |
| `backend/pages/static/pages/` | Colors, spacing, font, icons, and `forms.js` for all forms |
| `.env` | Your local secrets, never committed |
| `requirements.txt` | Python packages the project needs |

## Safety rules

- Use fictional students during development.
- Never commit `.env`, database files, student data or API keys.
