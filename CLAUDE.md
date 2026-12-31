# Academy Platform: guidance for Claude

The owner is a beginner who is learning while building. Explain changes in plain words.

## Product
Multi-academy, multi-subject SaaS. Chess first, then math, science and others.
Keep it a modular Django monolith; subject modules stay separate from shared code.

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
- Run: `.venv\Scripts\python.exe backend\manage.py runserver`
- Test: `.venv\Scripts\python.exe backend\manage.py test backend`
- Migrate: `.venv\Scripts\python.exe backend\manage.py migrate`

## Tickets
1. Django project, requirements, .gitignore, README, environment example (done)
2. Custom user model (email sign-in), Academy and Membership models, admin views (done)
3. Sign-in, private academy pages, tests proving cross-academy access is denied (done)
4. Teacher, Student and Guardian relationships
5. Subject, Course, Batch and Enrollment models
6. ClassSession with time zone and Zoom URL
7. Assignment, Submission and basic scoring models
8. Coach and student dashboards with test accounts
9. Chessboard, PGN upload, game and variation navigation
10. PGN-based homework exercise with recorded completion

### Added by the owner on 2026-12-31 (do these before ticket 4)
- A. Free demo booking: public form, private request list, assign a coach (done)
- B. Website editor for academy owners and admins, without code: About text and photos
- C. Website editor: fees
- D. Website editor: reviews and student success stories. Publish only with permission,
  and with a parent's permission for any child's name or photo.
- E. Email the owner about new demo requests, and show coaches their assigned demos
- F. Parent dashboard: homework, FIDE, Chess.com and Lichess ratings, classes and hours,
  playing time. The sample page is done. Real numbers need tickets 4 to 7 and the rating
  connections. Always show the source and update time, and never guess missing time.
- Before real visitors use the site: limit repeated form posts, and decide how long to
  keep parents' contact details.
