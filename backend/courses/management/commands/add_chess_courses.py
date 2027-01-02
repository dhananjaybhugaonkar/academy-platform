from django.core.management.base import BaseCommand, CommandError

from academies.models import Academy
from courses.models import Course

# Starting words only. The owner can change them on the "Courses and fees" page.
COURSES = [
    ('beginner', 'Beginner course', 'For students who are new to chess.'),
    ('advanced-beginner', 'Advanced beginner course', 'For students who know the rules and play simple games.'),
    ('intermediate', 'Intermediate course', 'For students who play regularly and want to plan better.'),
    ('master-level', 'Master level course', 'For strong students who want deeper training.'),
    ('expert-level', 'Expert level course', 'For students at the highest level we teach.'),
]


class Command(BaseCommand):
    help = 'Adds the five chess courses with empty fees. Courses that already exist stay as they are.'

    def add_arguments(self, parser):
        parser.add_argument('--slug', default='chess-hacks')

    def handle(self, *args, **options):
        academy = Academy.objects.filter(slug=options['slug']).first()
        if academy is None:
            raise CommandError(f'There is no academy called "{options["slug"]}".')
        for position, (slug, name, summary) in enumerate(COURSES, start=1):
            _, created = Course.objects.get_or_create(
                academy=academy,
                slug=slug,
                defaults={'name': name, 'summary': summary, 'position': position},
            )
            self.stdout.write(f'{name}: {"added" if created else "already there"}')
