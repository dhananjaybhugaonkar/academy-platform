from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from academies.models import Academy

User = get_user_model()


class UserTests(TestCase):
    def test_user_signs_in_with_email_in_any_letter_case(self):
        user = User.objects.create_user('Coach@Example.com', 'a-long-test-pass')
        self.assertEqual(user.email, 'coach@example.com')
        self.assertEqual(
            authenticate(username='COACH@example.com', password='a-long-test-pass'), user
        )
        self.assertIsNone(authenticate(username='coach@example.com', password='wrong'))

    def test_password_is_stored_as_a_hash(self):
        user = User.objects.create_user('coach@example.com', 'a-long-test-pass')
        self.assertNotIn('a-long-test-pass', user.password)

    def test_same_email_in_other_letter_case_is_rejected(self):
        User.objects.create_user('coach@example.com')
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user('COACH@example.com')

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user('')

    def test_new_user_has_no_platform_access(self):
        user = User.objects.create_user('coach@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class UserAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('boss@example.com', 'x'))

    def test_admin_can_add_a_user_by_email(self):
        response = self.client.post(
            reverse('admin:accounts_user_add'),
            {
                'email': 'New.Coach@example.com',
                'usable_password': 'true',
                'password1': 'a-long-test-pass',
                'password2': 'a-long-test-pass',
            },
        )
        user = User.objects.get(email='new.coach@example.com')
        self.assertRedirects(response, reverse('admin:accounts_user_change', args=[user.pk]))

    def test_admin_form_rejects_duplicate_email_without_crashing(self):
        response = self.client.post(
            reverse('admin:accounts_user_add'),
            {
                'email': 'BOSS@example.com',
                'usable_password': 'true',
                'password1': 'a-long-test-pass',
                'password2': 'a-long-test-pass',
            },
        )
        self.assertContains(response, 'A user with that email already exists.')

    def test_user_list_opens_and_searches(self):
        response = self.client.get(reverse('admin:accounts_user_changelist'), {'q': 'boss'})
        self.assertContains(response, 'boss@example.com')


class SignInTests(TestCase):
    def setUp(self):
        User.objects.create_user('coach@example.com', 'a-long-test-pass')
        self.url = reverse('accounts:sign_in')

    def sign_in(self, password='a-long-test-pass', **extra):
        return self.client.post(
            self.url, {'username': 'Coach@example.com', 'password': password, **extra}
        )

    def test_page_shows_the_name_of_the_academy(self):
        self.assertNotContains(self.client.get(self.url), 'Chess Hacks Academy')
        Academy.objects.create(name='Chess Hacks Academy', slug='chess-hacks')
        self.assertContains(self.client.get(self.url), 'Chess Hacks Academy')

    def test_sign_in_then_sign_out(self):
        self.assertRedirects(self.sign_in(), reverse('academies:start'), target_status_code=302)
        self.assertRedirects(self.client.post(reverse('accounts:sign_out')), '/')
        self.assertEqual(self.client.get(reverse('academies:list')).status_code, 302)

    def test_coach_choice_is_kept_while_signing_in(self):
        page = self.client.get(self.url)
        self.assertContains(page, f'{self.url}?as=coach')
        self.assertNotContains(page, 'Coach sign in')
        details = {'username': 'Coach@example.com', 'password': 'wrong'}
        self.assertContains(self.client.post(f'{self.url}?as=coach', details), 'Coach sign in')
        response = self.client.post(f'{self.url}?as=coach', {**details, 'password': 'a-long-test-pass'})
        self.assertEqual(response.url, reverse('academies:start') + '?as=coach')

    def test_a_private_page_still_opens_after_signing_in_as_a_coach(self):
        response = self.client.post(
            f'{self.url}?as=coach',
            {'username': 'coach@example.com', 'password': 'a-long-test-pass', 'next': '/academies/'},
        )
        self.assertEqual(response.url, '/academies/')

    def test_wrong_password_shows_a_message(self):
        self.assertContains(self.sign_in('wrong'), 'Please enter a correct email address')

    def test_sign_in_never_sends_people_to_another_website(self):
        response = self.sign_in(next='https://evil.example/')
        self.assertRedirects(response, reverse('academies:start'), target_status_code=302)
