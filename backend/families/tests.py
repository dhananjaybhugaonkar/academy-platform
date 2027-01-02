from django.core import mail
from django.urls import reverse

from academies.models import Membership
from academies.testing import AcademyTestCase, Role, Status
from demos.models import DemoRequest

from .models import Family, Student

NEW = {'parent_name': 'Alex Example', 'child_name': 'Jo Example', 'email': 'Alex@Example.com'}


class FamilyTests(AcademyTestCase):
    def setUp(self):
        self.client.force_login(self.owner)

    def url(self, name, *args, academy=None):
        return reverse(f'families:{name}', args=[(academy or self.knights).pk, *args])

    def test_family_gets_no_account_until_the_admin_approves(self):
        self.client.post(self.url('new'), NEW)
        family = Family.objects.get(email='alex@example.com')
        self.assertEqual([child.name for child in family.students.all()], ['Jo Example'])
        self.assertIsNone(family.membership)
        self.assertEqual(mail.outbox, [])

        self.client.post(self.url('approve', family.pk))
        family.refresh_from_db()
        self.assertEqual(family.membership.role, Role.GUARDIAN)
        self.assertEqual(family.membership.status, Status.ACTIVE)
        self.assertEqual(mail.outbox[0].to, ['alex@example.com'])
        self.assertIn('/accounts/choose-password/', mail.outbox[0].body)
        self.assertEqual(family.account_status, 'Link sent, no password chosen yet')

    def test_sending_again_does_not_make_a_second_account(self):
        for _ in range(2):
            self.client.post(self.url('approve', self.family.pk))
        self.assertEqual(Membership.objects.filter(user=self.parent).count(), 1)
        self.assertEqual(len(mail.outbox), 2)

    def test_pause_and_give_access_again(self):
        page = reverse('classes:my_children', args=[self.knights.pk])
        for name, status in (('pause', 404), ('approve', 200)):
            self.client.force_login(self.owner)
            self.client.post(self.url(name, self.family.pk))
            self.client.force_login(self.parent)
            self.assertEqual(self.client.get(page).status_code, status)

    def test_form_is_filled_from_a_demo_request_of_this_academy_only(self):
        details = {
            'parent_name': 'Demo Parent', 'email': 'demo@example.com', 'phone': '555-010000',
            'level': 'new', 'preferred_times': 'Any',
        }
        own = DemoRequest.objects.create(academy=self.knights, **details)
        other = DemoRequest.objects.create(academy=self.rooks, **details)
        self.assertContains(self.client.get(f"{self.url('new')}?demo={own.pk}"), 'demo@example.com')
        for number in (other.pk, 'abc', '-1', '²'):
            self.assertNotContains(
                self.client.get(self.url('new'), {'demo': number}), 'demo@example.com'
            )

    def test_same_email_twice_is_refused_without_crashing(self):
        response = self.client.post(self.url('new'), {**NEW, 'email': 'PAT@example.com'})
        self.assertIn('email', response.context['form'].errors)

    def test_email_cannot_change_once_it_is_the_sign_in(self):
        self.client.post(
            self.url('detail', self.family.pk), {'parent_name': 'New Name', 'email': 'x@example.com'}
        )
        self.family.refresh_from_db()
        self.assertEqual((self.family.parent_name, self.family.email), ('New Name', 'pat@example.com'))

    def test_owner_adds_and_changes_a_child(self):
        self.client.post(self.url('student_new', self.family.pk), {'name': 'Max', 'is_active': 'on'})
        child = self.family.students.get(name='Max')
        self.client.post(self.url('student', self.family.pk, child.pk), {'name': 'Maxine'})
        child.refresh_from_db()
        self.assertEqual((child.name, child.is_active), ('Maxine', False))

    def test_everyone_else_is_refused(self):
        self.post_only = (
            self.url('approve', self.family.pk), self.url('pause', self.family.pk),
        )
        urls = [
            self.url('list'), self.url('new'), self.url('detail', self.family.pk),
            self.url('student_new', self.family.pk),
            self.url('student', self.family.pk, self.child.pk), *self.post_only,
        ]
        self.assert_not_found(self.blocked_people(), urls)
        self.assert_sign_in_needed(urls)
        self.family.membership.refresh_from_db()
        self.assertEqual(self.family.membership.status, Status.ACTIVE)

    def test_records_cannot_be_opened_through_another_academy_or_family(self):
        self.client.force_login(self.other_owner)
        for name in ('detail', 'student_new'):
            self.assertEqual(
                self.client.get(self.url(name, self.family.pk, academy=self.rooks)).status_code, 404
            )
        self.client.force_login(self.owner)
        wrong = self.url('student', self.family2.pk, self.child.pk)
        self.assertEqual(self.client.get(wrong).status_code, 404)


class OfParentTests(AcademyTestCase):
    def test_parent_gets_only_their_own_active_children(self):
        self.assertEqual(list(Student.objects.of_parent(self.parent)), [self.child])
        self.assertFalse(Student.objects.of_parent(self.owner).exists())
        Student.objects.filter(pk=self.child.pk).update(is_active=False)
        self.assertFalse(Student.objects.of_parent(self.parent).exists())
