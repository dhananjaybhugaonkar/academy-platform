"""Made-up people and academies shared by the tests."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from courses.models import Course
from families.models import Family, Student

from .models import Academy, Membership

User = get_user_model()
Role = Membership.Role
Status = Membership.Status


def add_member(email, academy, role, status=Status.ACTIVE):
    user, _ = User.objects.get_or_create(email=email)
    return Membership.objects.create(user=user, academy=academy, role=role, status=status)


class AcademyTestCase(TestCase):
    """Two academies. Knights has two coaches and two families."""

    @classmethod
    def setUpTestData(cls):
        cls.knights = Academy.objects.create(
            name='Knight School', slug='knights', time_zone='America/New_York'
        )
        cls.rooks = Academy.objects.create(name='Rook Academy', slug='rooks')
        cls.owner = add_member('owner@knights.example', cls.knights, Role.OWNER).user
        cls.admin = add_member('admin@knights.example', cls.knights, Role.ADMIN).user
        cls.coach = add_member('coach@knights.example', cls.knights, Role.COACH)
        cls.second_coach = add_member('coach2@knights.example', cls.knights, Role.COACH)
        cls.other_owner = add_member('owner@rooks.example', cls.rooks, Role.OWNER).user
        cls.other_coach = add_member('coach@rooks.example', cls.rooks, Role.COACH)
        cls.course = Course.objects.create(academy=cls.knights, name='Beginner', slug='beginner')
        cls.family, cls.child = cls.add_family('pat@example.com', cls.knights, 'Sam Example')
        cls.family2, cls.child2 = cls.add_family('lee@example.com', cls.knights, 'Kim Example')
        cls.parent, cls.parent2 = cls.family.membership.user, cls.family2.membership.user

    @staticmethod
    def add_family(email, academy, child):
        family = Family.objects.create(
            academy=academy,
            parent_name=f'Parent of {child}',
            email=email,
            membership=add_member(email, academy, Role.GUARDIAN),
        )
        return family, Student.objects.create(family=family, name=child)

    def blocked_people(self):
        """Nobody here may open an owner page of Knight School."""
        return [
            self.other_owner,
            self.coach.user,
            self.parent,
            add_member('kid@knights.example', self.knights, Role.STUDENT).user,
            add_member('new@knights.example', self.knights, Role.OWNER, Status.INVITED).user,
            add_member('old@knights.example', self.knights, Role.OWNER, Status.SUSPENDED).user,
        ]

    def assert_not_found(self, users, urls):
        for user in users:
            self.client.force_login(user)
            for url in urls:
                with self.subTest(user=user.email, url=url):
                    self.assertEqual(self.client.get(url).status_code, 404 if url not in self.post_only else 405)
                    self.assertEqual(self.client.post(url, {}).status_code, 404)

    post_only = ()

    def assert_sign_in_needed(self, urls):
        self.client.logout()
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, {}).url, f'/accounts/sign-in/?next={url}')
