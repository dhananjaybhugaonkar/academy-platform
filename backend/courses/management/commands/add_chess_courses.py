from django.core.management.base import BaseCommand, CommandError

from academies.models import Academy
from courses.starter import add_chess_courses


class Command(BaseCommand):
    help = 'Adds the five chess courses with empty fees. Courses that already exist stay as they are.'

    def add_arguments(self, parser):
        parser.add_argument('--slug', default='chess-hacks')

    def handle(self, *args, **options):
        academy = Academy.objects.filter(slug=options['slug']).first()
        if academy is None:
            raise CommandError(f'There is no academy called "{options["slug"]}".')
        for name, created in add_chess_courses(academy):
            self.stdout.write(f'{name}: {"added" if created else "already there"}')
