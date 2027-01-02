# Academy Platform: guidance for Claude

## Teaching the owner
The owner, Dhananjay, is a beginner who is learning while building.
- Go slowly: one small step per reply, then wait for the owner before the next one.
- Use plain words, and explain any new technical term the first time it appears.
- Name the life cycle stage of each step (plan, design, build, test, review, release) and
  say why it matters.
- Show how something looks first, with made-up data, before building the real part.
- For an error, explain what it means in simple words, then fix it.
- When the owner has to act, give exact clicks or one PowerShell command.

## Product
Multi-academy, multi-subject SaaS. Chess first, then math, science and others.
Keep it a modular Django monolith; subject modules stay separate from shared code.

## Where things are
- `backend/accounts/`: users, sign in by email
- `backend/academies/`: academies, memberships and roles, private pages, `setup_academy` command
- `backend/demos/`: free demo booking and the owner's private request list
- `backend/website/`: website editor. Once the owner saves it, the home page stops showing samples.
- `backend/courses/`: courses and fees. An empty fee shows "Ask us about the fee".
- `backend/families/`: families, children, and approving a family after payment
- `backend/classes/`: groups, class times, attendance, homework, and the parent pages
- `backend/academies/access.py`: `academy_page(roles)` guards private pages. Use it for new ones.
- `backend/academies/testing.py`: made-up people for permission tests
- `backend/pages/`: home page and sample coach, student and parent pages. All their words and
  made-up numbers are in `sample_data.py`; colors and spacing are in `static/pages/style.css`.
- The site is for Chess Hacks Academy, with the owner's real name, logo and photo. The coaches,
  students and numbers are made up. The owner's bio and the About text are still placeholders.
  Do not invent facts about the owner.
- Look: simple, clutter free and beautiful, on computers and phones.

## Current state (2027-01-02)
- Next step: the owner tries the new pages with made-up people, then hosting decisions.
- The site runs only on the owner's PC, so links in emails do not open for parents yet.
- `main` holds only ticket 1. Later work is on branches stacked on each other, and the newest,
  `sample-website-editor`, contains all of it. The owner has not approved merging to `main`
  yet, so ask first. Start new work on a new branch from the newest one.

## Way of working
- Implement only the ticket that was asked for, then stop.
- Say which files changed and why, and give a short manual test checklist.
- Add tests for permissions and edge cases.
- Do not modify unrelated code, invent API capabilities or store credentials in code.
- Use fictional students only. Never commit `.env`, databases or student data.
- Every academy-owned record must be authorized on the server through academy membership.
  Start queries from `Academy.objects.for_user(user)` or `Membership.objects.visible_to(user)`.
- Django admin shows every academy, so only platform staff may have `is_staff`.
- The GitHub repository is public: never commit secrets or personal data.
- Do not claim coaches are FIDE rated until the owner confirms it.

## Commands (from the repository root)
- The site may already be running at http://127.0.0.1:8000/. Check before starting it again.
- Run: `.venv\Scripts\python.exe backend\manage.py runserver`
- Test: `.venv\Scripts\python.exe backend\manage.py test backend`
- Migrate: `.venv\Scripts\python.exe backend\manage.py migrate`

## Tickets
1. Django project, requirements, .gitignore, README, environment example (done)
2. Custom user model (email sign-in), Academy and Membership models, admin views (done)
3. Sign-in, private academy pages, tests proving cross-academy access is denied (done)
4. Teacher, Student and Guardian relationships (done)
5. Subject, Course, Batch and Enrollment models (done: a batch is called `Group`)
6. ClassSession with time zone and Zoom URL (done)
7. Assignment, Submission and basic scoring models (done: `Homework`)
8. Coach and student dashboards with test accounts (done: groups page and `my-children`)
9. Chessboard, PGN upload, game and variation navigation
10. PGN-based homework exercise with recorded completion

### Added by the owner on 2026-12-31 (A to E come before ticket 4)
- A. Free demo booking: public form, private request list, assign a coach (done)
- B. Website editor for academy owners and admins, without code: About text and photos (done)
- C. Website editor: courses and fees (done; the owner has not chosen the fees yet)
- D. Website editor: reviews and student success stories. Publish only with permission,
  and with a parent's permission for any child's name or photo.
- E. Email the owner and admins about new demo requests (done; real sending needs a mailbox in `.env`),
  and show coaches their assigned demos (done)
- F. Parent dashboard: homework, FIDE, Chess.com and Lichess ratings, classes and hours,
  playing time. The sample page is done. Real numbers need tickets 4 to 7 and the rating
  connections. Always show the source and update time, and never guess missing time.
- G. Family accounts after payment (decided by the owner on 2026-12-31, done; payment is taken outside the site):
  - Booking a free demo never needs an account. The admin gets the email, phones the parent
    and arranges the free demo.
  - After the parent pays, the admin approves them and the site emails the parent a link to
    create their account. Parents cannot sign up without this approval.
  - The students are kids without email, so parent and child share one account that uses the
    parent's email: live classes, homework, practice and progress.
- Before real visitors use the site: limit repeated form posts, and decide how long to
  keep parents' contact details.
