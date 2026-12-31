from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from academies.models import Academy, Membership

from .models import DemoRequest

User = get_user_model()
Role = Membership.Role
Status = Membership.Status

PARENT = {
    'parent_name': 'Pat Example',
    'email': 'pat@example.com',
    'phone': '+1 555-0100-22',
    'level': 'new',
    'preferred_times': 'Saturday morning',
}


class DemoTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.knights = Academy.objects.create(
            name='Knight School', slug='knights', time_zone='America/New_York'
        )
        cls.rooks = Academy.objects.create(name='Rook Academy', slug='rooks')
        cls.owner = cls.add('owner@knights.example', cls.knights, Role.OWNER).user
        cls.coach = cls.add('coach@knights.example', cls.knights, Role.COACH)
        cls.other_owner = cls.add('owner@rooks.example', cls.rooks, Role.OWNER).user
        cls.other_coach = cls.add('coach@rooks.example', cls.rooks, Role.COACH)
        cls.demo = DemoRequest.objects.create(academy=cls.knights, **PARENT)
        cls.list_url = reverse('demos:list', args=[cls.knights.pk])
        cls.detail_url = reverse('demos:detail', args=[cls.knights.pk, cls.demo.pk])

    @staticmethod
    def add(email, academy, role, status=Status.ACTIVE):
        user, _ = User.objects.get_or_create(email=email)
        return Membership.objects.create(user=user, academy=academy, role=role, status=status)


class BookingTests(DemoTestCase):
    url = '/free-demo/rooks/'

    def test_parent_can_book_without_signing_in(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertRedirects(self.client.post(self.url, PARENT), f'{self.url}thanks/')
        demo = self.rooks.demo_requests.get()
        self.assertEqual((demo.parent_name, demo.status), ('Pat Example', 'new'))

    def test_parent_is_not_offered_sign_in(self):
        for url in (self.url, f'{self.url}thanks/'):
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), '/accounts/sign-in/')
        self.assertContains(self.client.get('/'), '/accounts/sign-in/')  # Admins still need it.

    def test_every_box_is_needed(self):
        response = self.client.post(self.url, {})
        self.assertEqual(set(response.context['form'].errors), set(PARENT))
        self.assertFalse(self.rooks.demo_requests.exists())

    def test_bad_email_and_phone_are_rejected(self):
        response = self.client.post(self.url, {**PARENT, 'email': 'pat', 'phone': 'call me'})
        self.assertEqual(set(response.context['form'].errors), {'email', 'phone'})

    def test_parent_cannot_change_owner_fields_or_academy(self):
        extra = {'status': 'done', 'coach': self.other_coach.pk, 'notes': 'x', 'academy': self.knights.pk}
        self.client.post(self.url, {**PARENT, **extra})
        demo = self.rooks.demo_requests.get()
        self.assertEqual((demo.status, demo.coach, demo.notes), ('new', None, ''))

    def test_spam_robot_is_ignored(self):
        self.client.post(self.url, {**PARENT, 'website': 'https://spam.example'})
        self.assertFalse(self.rooks.demo_requests.exists())

    def test_unknown_or_hidden_academy_has_no_booking_page(self):
        Academy.objects.create(name='No public page')
        for slug in ('nobody', 'None'):
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(f'/free-demo/{slug}/').status_code, 404)

    def test_home_page_button_appears_once_the_academy_exists(self):
        self.assertNotContains(self.client.get('/'), 'Book a free demo class')
        Academy.objects.create(name='Chess Hacks Academy', slug='chess-hacks')
        self.assertContains(self.client.get('/'), '/free-demo/chess-hacks/')


class ManagerEmailTests(DemoTestCase):
    url = '/free-demo/knights/'

    def test_owner_gets_what_they_need_to_call_the_parent(self):
        self.client.post(self.url, {**PARENT, 'preferred_times': "After Pat's school"})
        demo = self.knights.demo_requests.latest('pk')
        email = mail.outbox[0]
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(email.to, ['owner@knights.example'])
        self.assertEqual(email.subject, 'New free demo request for Knight School')
        self.assertIn(f'http://testserver/academies/{self.knights.pk}/demos/{demo.pk}/', email.body)
        for detail in ('Pat Example', PARENT['phone'], "After Pat's school"):
            self.assertIn(detail, email.body)
        # The subject can show on a locked phone, so it holds no private details.
        self.assertNotIn('Pat Example', email.subject)
        self.assertNotIn(PARENT['email'], email.body)

    def test_only_active_owners_and_admins_are_emailed_once(self):
        self.add('admin@knights.example', self.knights, Role.ADMIN)
        self.add('owner@knights.example', self.knights, Role.ADMIN)  # Has both roles.
        self.add('invited@knights.example', self.knights, Role.OWNER, Status.INVITED)
        self.add('suspended@knights.example', self.knights, Role.OWNER, Status.SUSPENDED)
        closed = self.add('closed@knights.example', self.knights, Role.OWNER).user
        closed.is_active = False
        closed.save()
        self.client.post(self.url, PARENT)
        self.assertEqual(
            mail.outbox[0].to, ['admin@knights.example', 'owner@knights.example']
        )

    def test_spam_and_mistakes_send_nothing(self):
        self.client.post(self.url, {**PARENT, 'website': 'https://spam.example'})
        self.client.post(self.url, {**PARENT, 'phone': 'call me'})
        self.assertEqual(mail.outbox, [])

    def test_request_is_kept_when_email_fails(self):
        with patch('demos.emails.send_mail', side_effect=OSError), self.assertLogs('demos.emails', 'ERROR'):
            response = self.client.post(self.url, PARENT)
        self.assertRedirects(response, f'{self.url}thanks/')
        self.assertEqual(self.knights.demo_requests.count(), 2)

    def test_request_is_kept_when_academy_has_no_owner(self):
        Academy.objects.create(name='Empty', slug='empty')
        with self.assertLogs('demos.emails', 'WARNING'):
            response = self.client.post('/free-demo/empty/', PARENT)
        self.assertRedirects(response, '/free-demo/empty/thanks/')
        self.assertEqual(mail.outbox, [])


class PrivacyTests(DemoTestCase):
    def test_owner_and_admin_can_read_requests(self):
        admin = self.add('admin@knights.example', self.knights, Role.ADMIN).user
        for user in (self.owner, admin):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                self.assertContains(self.client.get(self.list_url), 'Pat Example')
                self.assertContains(self.client.get(self.detail_url), 'pat@example.com')

    def test_everyone_else_is_refused(self):
        people = [self.other_owner, self.coach.user]
        for role in (Role.STUDENT, Role.GUARDIAN):
            people.append(self.add(f'{role}@knights.example', self.knights, role).user)
        for status in (Status.INVITED, Status.SUSPENDED):
            people.append(self.add(f'{status}@knights.example', self.knights, Role.OWNER, status).user)
        for user in people:
            for url in (self.list_url, self.detail_url):
                with self.subTest(user=user.email, url=url):
                    self.client.force_login(user)
                    self.assertEqual(self.client.get(url).status_code, 404)
                    self.assertEqual(self.client.post(url, {'status': 'closed'}).status_code, 404)
        self.demo.refresh_from_db()
        self.assertEqual(self.demo.status, 'new')

    def test_request_cannot_be_opened_through_another_academy(self):
        self.client.force_login(self.other_owner)
        url = reverse('demos:detail', args=[self.rooks.pk, self.demo.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_visitor_must_sign_in(self):
        for url in (self.list_url, self.detail_url):
            self.assertRedirects(self.client.get(url), f'/accounts/sign-in/?next={url}')

    def test_only_managers_see_the_requests_button(self):
        page = reverse('academies:detail', args=[self.knights.pk])
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(page), self.list_url)
        self.client.force_login(self.coach.user)
        self.assertNotContains(self.client.get(page), self.list_url)


class ArrangeTests(DemoTestCase):
    def setUp(self):
        self.client.force_login(self.owner)

    def save(self, **data):
        return self.client.post(self.detail_url, {'status': 'booked', **data})

    def test_owner_books_a_coach_in_the_academy_time_zone(self):
        response = self.save(coach=self.coach.pk, demo_time='2027-01-09T10:00', notes='Bring a set')
        self.assertRedirects(response, self.detail_url, fetch_redirect_response=False)
        self.demo.refresh_from_db()
        self.assertEqual(self.demo.coach, self.coach)
        # 10 AM in New York in January is 3 PM in UTC.
        self.assertEqual(self.demo.demo_time.isoformat(), '2027-01-09T15:00:00+00:00')
        page = self.client.get(self.detail_url)
        self.assertContains(page, 'value="2027-01-09T10:00"')
        self.assertContains(page, 'Saved.')
        self.assertContains(self.client.get(self.list_url), 'Jan 9, 10:00 AM')

    def test_booked_needs_a_coach_and_a_time(self):
        self.assertEqual(set(self.save().context['form'].errors), {'coach', 'demo_time'})

    def test_only_active_coaches_from_this_academy_can_be_chosen(self):
        suspended = self.add('old@knights.example', self.knights, Role.COACH, Status.SUSPENDED)
        student = self.add('kid@knights.example', self.knights, Role.STUDENT)
        for person in (self.other_coach, suspended, student):
            with self.subTest(person=str(person)):
                response = self.save(coach=person.pk, demo_time='2027-01-09T10:00')
                self.assertIn('coach', response.context['form'].errors)
