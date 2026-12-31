from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase

from .models import Academy, Membership

User = get_user_model()
COMMAND = 'academies.management.commands.setup_academy'


class SetupTests(TestCase):
    def run_setup(self, email='Owner@example.com', passwords=('a-long-test-pass',) * 2):
        with (
            patch('builtins.input', return_value=email),
            patch(f'{COMMAND}.getpass', side_effect=passwords),
        ):
            call_command('setup_academy', stdout=StringIO())

    def test_creates_account_academy_and_roles(self):
        self.run_setup()
        user = User.objects.get(email='owner@example.com')
        self.assertTrue(user.check_password('a-long-test-pass'))
        academy = Academy.objects.managed_by(user).get()
        self.assertEqual(academy.slug, 'chess-hacks')
        self.assertEqual(
            set(user.memberships.values_list('role', flat=True)),
            {Membership.Role.OWNER, Membership.Role.COACH},
        )

    def test_uses_an_existing_account_without_changing_it(self):
        user = User.objects.create_user('owner@example.com', 'the-old-password')
        self.run_setup(passwords=())
        user.refresh_from_db()
        self.assertTrue(user.check_password('the-old-password'))
        self.assertFalse(user.is_superuser)

    def test_mistakes_change_nothing(self):
        for case in (
            {'passwords': ('a-long-test-pass', 'different')},
            {'passwords': ('123', '123')},
            {'email': 'not-an-email'},
            {'email': ''},
        ):
            with self.subTest(case=case), self.assertRaises(CommandError):
                self.run_setup(**case)
            self.assertFalse(User.objects.exists())
            self.assertFalse(Academy.objects.exists())

    def test_running_twice_is_safe(self):
        self.run_setup()
        with self.assertRaises(CommandError):
            self.run_setup()
        self.assertEqual(Academy.objects.count(), 1)
