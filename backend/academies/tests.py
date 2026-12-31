from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Academy, Membership

User = get_user_model()
Role = Membership.Role


class AcademyTests(TestCase):
    def test_valid_academy(self):
        Academy(name='Knight School', time_zone='Asia/Kolkata', brand_color='#1A73E8').full_clean()

    def test_bad_time_zone_and_color_are_rejected(self):
        with self.assertRaises(ValidationError) as caught:
            Academy(name='X', time_zone='Mars/Base', brand_color='blue').full_clean()
        self.assertEqual(set(caught.exception.message_dict), {'time_zone', 'brand_color'})


class MembershipTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('coach@example.com')
        self.knights = Academy.objects.create(name='Knight School')
        self.rooks = Academy.objects.create(name='Rook Academy')

    def add(self, academy, role):
        return Membership.objects.create(user=self.user, academy=academy, role=role)

    def test_one_person_can_join_two_academies_and_hold_two_roles(self):
        self.add(self.knights, Role.COACH)
        self.add(self.knights, Role.GUARDIAN)
        self.add(self.rooks, Role.COACH)
        self.assertEqual(self.user.memberships.count(), 3)
        self.assertEqual(set(self.user.academies.all()), {self.knights, self.rooks})

    def test_same_role_twice_in_one_academy_is_rejected(self):
        self.add(self.knights, Role.COACH)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.add(self.knights, Role.COACH)

    def test_new_membership_starts_as_invited(self):
        self.assertEqual(self.add(self.knights, Role.COACH).status, Membership.Status.INVITED)

    def test_role_must_be_chosen_and_known(self):
        for role in ('', 'king'):
            with self.subTest(role=role), self.assertRaises(ValidationError) as caught:
                Membership(user=self.user, academy=self.knights, role=role).full_clean()
            self.assertIn('role', caught.exception.message_dict)

    def test_academy_with_members_cannot_be_deleted(self):
        self.add(self.knights, Role.OWNER)
        with self.assertRaises(ProtectedError):
            self.knights.delete()


class AcademyAdminTests(TestCase):
    pages = ('admin:academies_academy_changelist', 'admin:academies_membership_changelist')

    def test_platform_admin_can_open_every_page(self):
        self.client.force_login(User.objects.create_superuser('boss@example.com', 'x'))
        academy = Academy.objects.create(name='Knight School')
        for page in (*self.pages, 'admin:academies_academy_add', 'admin:academies_membership_add'):
            with self.subTest(page=page):
                self.assertEqual(self.client.get(reverse(page)).status_code, 200)
        page = reverse('admin:academies_academy_change', args=[academy.pk])
        self.assertContains(self.client.get(page), 'Knight School')

    def test_academy_owner_cannot_open_the_platform_admin(self):
        owner = User.objects.create_user('owner@example.com')
        academy = Academy.objects.create(name='Knight School')
        Membership.objects.create(
            user=owner, academy=academy, role=Role.OWNER, status=Membership.Status.ACTIVE
        )
        self.client.force_login(owner)
        for page in self.pages:
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('admin:login'), response.url)
