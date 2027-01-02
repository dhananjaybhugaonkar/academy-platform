from django.core.management.base import BaseCommand, CommandError

from academies.models import Academy
from website.starter import add_starter_texts


class Command(BaseCommand):
    help = 'Gives the website of an academy its first words. Words that are already there stay.'

    def add_arguments(self, parser):
        parser.add_argument('--slug', default='chess-hacks')

    def handle(self, *args, **options):
        academy = Academy.objects.filter(slug=options['slug']).first()
        if academy is None:
            raise CommandError(f'There is no academy called "{options["slug"]}".')
        add_starter_texts(academy)
        self.stdout.write(f'The website of {academy.name} has its first words.')
