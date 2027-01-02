"""The five chess courses that most academies start with."""

from .models import Course

# Starting words only. The owner can change them on the "Courses and fees" page.
COURSES = [
    ('beginner', 'Beginner course', 'For students who are new to chess.'),
    ('advanced-beginner', 'Advanced beginner course', 'For students who know the rules and play simple games.'),
    ('intermediate', 'Intermediate course', 'For students who play regularly and want to plan better.'),
    ('master-level', 'Master level course', 'For strong students who want deeper training.'),
    ('expert-level', 'Expert level course', 'For students at the highest level we teach.'),
]


def add_chess_courses(academy):
    """Adds the courses with empty fees. Courses that already exist stay as they are."""
    results = []
    for position, (slug, name, summary) in enumerate(COURSES, start=1):
        _, created = Course.objects.get_or_create(
            academy=academy,
            slug=slug,
            defaults={'name': name, 'summary': summary, 'position': position},
        )
        results.append((name, created))
    return results
