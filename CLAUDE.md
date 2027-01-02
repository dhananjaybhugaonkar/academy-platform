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
- `backend/accounts/`: users, sign in by email. The "Coach" choice opens the coach's own page.
- `backend/academies/`: academies, memberships and roles, private pages, `setup_academy` command
- `backend/demos/`: free demo booking and the owner's private request list
- `backend/website/`: the public website of each academy and its editor. `parts.py` lists what an owner
  can change, `site.py` collects it (`site_info` in every template), `starter.py` has the first words.
  The main academy is at `/` (`MAIN_ACADEMY`), others at `/academy/<web name>/`. Platform staff add an
  academy at `/academies/new/`.
- `backend/courses/`: courses and fees. An empty fee shows "Ask us about the fee".
- `backend/families/`: families, children, and approving a family after payment
- `backend/classes/`: groups, class times, attendance, homework, and the parent pages
- `backend/coaches/`: the coach's own page (`coaches:me`) and profile
- `backend/meetings/`: Zoom and Google Meet. Other apps use only `rooms.py`. Its `testing.py` has
  a pretend Zoom and Google, so tests never go online.
- `backend/chessboard/`: public pages: play the computer, tactics, analysis with "Find mistakes", board
  editor for teaching, lessons, squares, clock, puzzles to print. Everything happens in the visitor's
  browser, and our server never hears about games or results. The list of other people's files and
  their licences is in `static/chessboard/vendor/README.md`.
- `backend/chesshistory/`: history pages. All facts and their sources are in `facts.py`. Check a fact
  before you change it.
- `backend/academies/access.py`: `academy_page(roles)` guards private pages. Use it for new ones.
- `backend/academies/testing.py`: made-up people for permission tests. `backend/pages/testing.py`: finds
  missing files on a page, and runs the JavaScript tests in the `js_tests` folders.
- `backend/pages/`: the frame of every page (`base.html`, `static/pages/style.css`, icons), and sample
  coach, student and parent pages with the made-up people of `sample_data.py`.
- The site is for Chess Hacks Academy, with the owner's real name, logo and photo. The first words on
  it are general, and the owner's bio is empty. Do not invent facts about the owner.
- Look: simple, clutter free and beautiful, on computers and phones. The owner likes the style of
  chessbrainz.com. All colors follow from two per academy (`--main` and `--accent`).

## Current state (2027-01-02)
- Next step: the owner opens "My website" and adds reviews and photos from their Google page. Google
  does not let a program copy them, and only real reviews with permission may be shown.
- Then the owner connects a real Zoom account and tries one class with made-up people, then hosting
  decisions. Zoom and Google Meet were only tested with the pretend service so far.
- The site runs only on the owner's PC, so links in emails do not open for parents yet.
- `main` holds only ticket 1. Later work is on branches stacked on each other, and the newest,
  `new-website`, contains all of it and is on GitHub. The owner has not approved merging to `main`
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
- Never write a review, number or success story yourself. Keep the permission ticks for people, and the
  line that says who chose the reviews.
- Amazon links: keep Amazon's sentence and "(paid link)". Amazon does not accept websites made for
  children, so the shop speaks to parents. Never copy pictures or prices from Amazon.
- Zoom's start link opens the class as its host. Only that coach may get it, never a student.
- Do not add `chessground`, the board code of Lichess: its GPL licence would cover our own code
  too. Stockfish (also GPL) stays a separate program, with the link to its source on the pages.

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
6. ClassSession with time zone and Zoom URL (done; the website makes the links, see H)
7. Assignment, Submission and basic scoring models (done: `Homework`)
8. Coach and student dashboards with test accounts (done: groups page and `my-children`)
9. Chessboard, PGN upload, game and variation navigation (done: "Board analysis")
10. PGN-based homework exercise with recorded completion

### Added by the owner on 2026-12-31 (A to E come before ticket 4)
- A. Free demo booking: public form, private request list, assign a coach (done)
- B. Website editor for academy owners and admins, without code: About text and photos (done)
- C. Website editor: courses and fees (done; the owner has not chosen the fees yet)
- D. Website editor: reviews and student success stories (done). Publish only with permission,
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

### Added by the owner on 2027-01-02
- H. Online classes: a coach schedules and starts Zoom or Google Meet classes on the website, and
  families join from their own page (done; the owner still has to connect the real accounts)
- I. Coach sign-in that opens the coach's own page with all their details (done)
- J. "Chess board" section with "Tactics" and "Board analysis", and a board that looks like the one
  on Lichess (done; puzzle results are not saved for each child yet)
- K. New home page in the style of chessbrainz.com. Everything is editable, so another academy can use
  the website without a programmer (done)
- L. Play against a free computer from every board. It finds the visitor's level (done)
- M. Board editor for teaching: drag pieces, remove them, show files, ranks, diagonals and the moves of
  one piece (done)
- N. More tools: lessons with stars, name the square, clock, puzzles to print, puzzle of the day, and
  "Find mistakes" in a game (done)
- O. History of chess pages (done)
- P. Shop for parents with Amazon links (done; the owner has not given a tracking ID yet)

### Before real visitors use the site
- Limit repeated form posts, and decide how long to keep parents' contact details.
