from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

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
