"""Proves that people in one academy cannot see another academy."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.urls import reverse

from .models import Academy, Membership

User = get_user_model()
Role = Membership.Role
Status = Membership.Status


class PrivacyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.knights = Academy.objects.create(name='Knight School')
        cls.rooks = Academy.objects.create(name='Rook Academy')
        cls.knight_owner = cls.add('owner@knights.example', cls.knights, Role.OWNER)
        cls.knight_student = cls.add('student@knights.example', cls.knights, Role.STUDENT)
        cls.rook_owner = cls.add('owner@rooks.example', cls.rooks, Role.OWNER)
        cls.rook_student = cls.add('student@rooks.example', cls.rooks, Role.STUDENT)

    @staticmethod
    def add(email, academy, role, status=Status.ACTIVE):
        user, _ = User.objects.get_or_create(email=email)
        Membership.objects.create(user=user, academy=academy, role=role, status=status)
        return user

    def open(self, user, academy):
        self.client.force_login(user)
        return self.client.get(reverse('academies:detail', args=[academy.pk]))

    def test_owner_sees_everyone_in_their_own_academy_only(self):
        response = self.open(self.knight_owner, self.knights)
        self.assertContains(response, 'student@knights.example')
        self.assertNotContains(response, 'rooks.example')

    def test_nobody_can_open_another_academy(self):
        for user in (self.knight_owner, self.knight_student):
            with self.subTest(user=user.email):
                response = self.open(user, self.rooks)
                self.assertNotContains(response, 'Rook Academy', status_code=404)

    def test_other_academy_and_missing_academy_look_the_same(self):
        self.client.force_login(self.knight_owner)
        missing = self.client.get(reverse('academies:detail', args=[999999]))
        self.assertEqual(missing.status_code, self.open(self.knight_owner, self.rooks).status_code)

    def test_list_shows_only_my_academies(self):
        self.client.force_login(self.knight_owner)
        response = self.client.get(reverse('academies:list'))
        self.assertContains(response, 'Knight School')
        self.assertNotContains(response, 'Rook Academy')

    def test_students_coaches_and_guardians_see_only_themselves(self):
        for role in (Role.STUDENT, Role.COACH, Role.GUARDIAN):
            with self.subTest(role=role):
                user = self.add(f'{role}-only@knights.example', self.knights, role)
                response = self.open(user, self.knights)
                self.assertContains(response, user.email)
                self.assertNotContains(response, 'owner@knights.example')
                self.assertNotContains(response, 'student@knights.example')

    def test_invited_and_suspended_people_have_no_access(self):
        for status in (Status.INVITED, Status.SUSPENDED):
            with self.subTest(status=status):
                user = self.add(f'{status}@knights.example', self.knights, Role.OWNER, status)
                self.assertEqual(self.open(user, self.knights).status_code, 404)
                self.assertFalse(Membership.objects.visible_to(user).exists())

    def test_owner_of_one_academy_gets_no_owner_powers_in_another(self):
        self.add('owner@knights.example', self.rooks, Role.COACH)
        response = self.open(self.knight_owner, self.rooks)
        self.assertContains(response, 'owner@knights.example')
        self.assertNotContains(response, 'student@rooks.example')

    def test_suspended_owner_role_does_not_add_powers_to_an_active_role(self):
        user = self.add('mixed@knights.example', self.knights, Role.OWNER, Status.SUSPENDED)
        self.add('mixed@knights.example', self.knights, Role.COACH)
        self.assertNotContains(self.open(user, self.knights), 'student@knights.example')

    def test_person_with_two_roles_sees_the_academy_once(self):
        self.add('owner@knights.example', self.knights, Role.COACH)
        self.assertEqual(Academy.objects.for_user(self.knight_owner).count(), 1)

    def test_visitor_must_sign_in(self):
        for url in (reverse('academies:list'), reverse('academies:detail', args=[self.knights.pk])):
            with self.subTest(url=url):
                self.assertRedirects(
                    self.client.get(url), f"{reverse('accounts:sign_in')}?next={url}"
                )
        self.assertFalse(Academy.objects.for_user(AnonymousUser()).exists())
        self.assertFalse(Membership.objects.visible_to(AnonymousUser()).exists())
