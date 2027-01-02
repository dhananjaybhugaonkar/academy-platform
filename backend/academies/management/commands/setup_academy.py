from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from academies.models import Academy, Membership
from website.starter import add_starter_texts

User = get_user_model()


class Command(BaseCommand):
    help = 'Creates your account and Chess Hacks Academy, and makes you its owner.'

    def add_arguments(self, parser):
        parser.add_argument('--name', default='Chess Hacks Academy')
        parser.add_argument('--slug', default='chess-hacks')
        parser.add_argument('--time-zone', default='America/New_York')

    def handle(self, *args, **options):
        if Academy.objects.filter(slug=options['slug']).exists():
            raise CommandError(f'The academy "{options["slug"]}" already exists. Nothing changed.')

        email = User.clean_email(input('Your email: '))
        user = User.objects.filter(email=email).first()
        password = None
        try:
            if user is None:
                user = User(email=email, is_staff=True, is_superuser=True)
                user.clean_fields(exclude=['password'])
                password = getpass('New password (it stays invisible while you type): ')
                if password != getpass('Same password again: '):
                    raise CommandError('The two passwords are different. Nothing changed.')
                validate_password(password, user)
                user.set_password(password)
            academy = Academy(
                name=options['name'], slug=options['slug'], time_zone=options['time_zone']
            )
            academy.full_clean()
        except ValidationError as error:
            raise CommandError(' '.join(error.messages) + ' Nothing changed.') from error

        with transaction.atomic():  # Saves everything, or nothing if a step fails.
            if password is not None:
                user.save()
            academy.save()
            for role in (Membership.Role.OWNER, Membership.Role.COACH):
                Membership.objects.create(
                    user=user, academy=academy, role=role, status=Membership.Status.ACTIVE
                )
            add_starter_texts(academy)
        self.stdout.write(
            self.style.SUCCESS(f'Done. {email} is now the owner and a coach of {academy.name}.')
        )
