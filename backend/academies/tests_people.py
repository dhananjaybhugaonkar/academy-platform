"""Coaches, account links and where people land after sign-in."""

import re
from unittest.mock import patch

from django.core import mail
from django.urls import reverse, reverse_lazy

from .invites import give_access
from .models import Academy, Membership
from .testing import AcademyTestCase, Role, Status, User, add_member


def link_in(email):
    return re.search(r'http://testserver(\S+)', email.body).group(1)


class CoachTests(AcademyTestCase):
    def setUp(self):
        self.url = reverse('academies:coaches', args=[self.knights.pk])
        self.pause_url = reverse('academies:coach_access', args=[self.knights.pk, self.coach.pk])
        self.post_only = (self.pause_url,)
        self.client.force_login(self.owner)

    def test_new_coach_chooses_a_password_from_the_email_and_signs_in(self):
        self.client.post(self.url, {'name': 'Robin Example', 'email': 'Robin@Example.com'})
        coach = User.objects.get(email='robin@example.com')
        self.assertFalse(coach.has_usable_password())
        self.assertFalse(coach.is_staff)
        self.assertEqual(mail.outbox[0].to, ['robin@example.com'])
        link = link_in(mail.outbox[0])
        self.client.logout()
        form_url = self.client.get(link).url
        password = {'new_password1': 'quiet-river-stone-9', 'new_password2': 'quiet-river-stone-9'}
        self.assertRedirects(self.client.post(form_url, password), reverse('accounts:password_reset_complete'))
        self.assertTrue(self.client.login(username='robin@example.com', password='quiet-river-stone-9'))
        self.client.logout()
        self.assertContains(self.client.get(link), 'This link no longer works')

    def test_person_with_a_password_keeps_it(self):
        user = User.objects.create_user('robin@example.com', 'quiet-river-stone-9')
        self.client.post(self.url, {'name': 'Robin', 'email': 'robin@example.com'})
        self.assertEqual(link_in(mail.outbox[0]), reverse('accounts:sign_in'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('quiet-river-stone-9'))

    def test_pause_and_give_access_again(self):
        self.client.post(self.pause_url, {'action': 'pause'})
        self.coach.refresh_from_db()
        self.assertEqual(self.coach.status, Status.SUSPENDED)
        self.client.post(self.pause_url, {'action': 'send'})
        self.coach.refresh_from_db()
        self.assertEqual(self.coach.status, Status.ACTIVE)

    def test_this_page_cannot_pause_an_owner_or_another_academys_coach(self):
        owner = Membership.objects.get(user=self.owner)
        for person in (owner, self.other_coach):
            url = reverse('academies:coach_access', args=[self.knights.pk, person.pk])
            self.assertEqual(self.client.post(url, {'action': 'pause'}).status_code, 404)
            person.refresh_from_db()
            self.assertEqual(person.status, Status.ACTIVE)

    def test_email_problem_is_shown_and_access_is_kept(self):
        with patch('academies.invites.send_mail', side_effect=OSError), self.assertLogs('academies.invites', 'ERROR'):
            response = self.client.post(self.url, {'name': 'Robin', 'email': 'robin@example.com'}, follow=True)
        self.assertContains(response, 'the email could not be sent')
        self.assertTrue(Membership.objects.filter(user__email='robin@example.com').exists())

    def test_everyone_else_is_refused(self):
        self.assert_not_found(self.blocked_people(), [self.url, self.pause_url])
        self.assert_sign_in_needed([self.url])


class StartTests(AcademyTestCase):
    def go(self, user, **choice):
        self.client.force_login(user)
        return self.client.get(reverse('academies:start'), choice).url

    def test_each_person_lands_on_their_own_page(self):
        home = reverse('academies:detail', args=[self.knights.pk])
        self.assertEqual(self.go(self.owner), home)
        self.assertEqual(self.go(self.coach.user), reverse('coaches:me', args=[self.knights.pk]))
        self.assertEqual(self.go(self.parent), reverse('classes:my_children', args=[self.knights.pk]))
        add_member('owner@knights.example', self.rooks, Role.COACH)
        self.assertEqual(self.go(self.owner), reverse('academies:list'))

    def test_coach_choice_opens_the_coach_page(self):
        coach_page = reverse('coaches:me', args=[self.knights.pk])
        add_member('owner@knights.example', self.knights, Role.COACH)
        for person in (self.coach.user, self.owner):
            self.assertEqual(self.go(person, **{'as': 'coach'}), coach_page)
        self.assertEqual(self.go(self.owner), reverse('academies:detail', args=[self.knights.pk]))

    def test_coach_choice_gives_nobody_extra_rights(self):
        self.coach.status = Status.SUSPENDED
        self.coach.save()
        for person, page in (
            (self.parent, reverse('classes:my_children', args=[self.knights.pk])),
            (self.admin, reverse('academies:detail', args=[self.knights.pk])),
            (self.coach.user, reverse('academies:list')),
        ):
            with self.subTest(person=person.email):
                self.assertEqual(self.go(person, **{'as': 'coach'}), page)
                self.assertContains(self.client.get(page), 'This account is not a coach account')

    def test_coach_of_two_academies_chooses_one(self):
        add_member('coach@knights.example', self.rooks, Role.COACH)
        self.assertEqual(self.go(self.coach.user, **{'as': 'coach'}), reverse('academies:list'))

    def test_private_pages_do_not_say_the_records_are_made_up(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse('pages:sample_parent')), 'made up')
        page = reverse('families:list', args=[self.knights.pk])
        self.assertNotContains(self.client.get(page), 'made up')

    def test_menu_shows_only_what_each_role_may_open(self):
        page = reverse('academies:detail', args=[self.knights.pk])
        families = reverse('families:list', args=[self.knights.pk])
        groups = reverse('classes:groups', args=[self.knights.pk])
        online = reverse('meetings:online_classes', args=[self.knights.pk])
        coach = reverse('coaches:me', args=[self.knights.pk])
        for user, allowed in (
            (self.owner, [families, groups, online]), (self.admin, [families, groups]),
            (self.coach.user, [groups, coach]), (self.parent, []),
        ):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                html = self.client.get(page).content.decode()
                shown = [url for url in (families, groups, online, coach) if f'"{url}"' in html]
                self.assertEqual(shown, allowed)

    def test_menu_counts_only_new_things_of_this_academy(self):
        details = {'parent_name': 'Pat', 'email': 'pat@example.com', 'phone': '555-010000', 'level': 'new', 'preferred_times': 'Any'}
        for academy, status in ((self.knights, 'new'), (self.knights, 'done'), (self.rooks, 'new'), (self.rooks, 'new')):
            academy.demo_requests.create(**details, status=status)
            academy.messages.create(name='Vera', email='vera@example.com', text='Hello', is_answered=status == 'done')
        for user, academy, new in ((self.owner, self.knights, {1}), (self.other_owner, self.rooks, {2}), (self.coach.user, self.knights, set())):
            self.client.force_login(user)
            menu = self.client.get(reverse('academies:detail', args=[academy.pk])).context['menu']
            self.assertEqual({card['new'] for card in menu if card['new']}, new)


class NewAcademyTests(AcademyTestCase):
    url = reverse_lazy('academies:new')
    values = {
        'name': 'Bishop Club', 'slug': 'bishops', 'owner_name': 'Bo Example', 'owner_email': 'Bo@Example.com',
        'time_zone': 'Asia/Kolkata', 'with_courses': 'on',
    }

    def test_only_the_people_who_run_the_platform_can_add_an_academy(self):
        self.assert_not_found([self.owner, self.admin, *self.blocked_people()], [str(self.url)])
        self.assert_sign_in_needed([str(self.url)])
        self.assertEqual(Academy.objects.count(), 2)

    def test_it_gets_its_own_website_courses_and_owner(self):
        self.client.force_login(User.objects.create_superuser('staff@example.com', 'x'))
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertRedirects(self.client.post(self.url, self.values), reverse('academies:list'))
        academy = Academy.objects.get(slug='bishops')
        owner = academy.memberships.get()
        self.assertEqual((owner.user.email, owner.role, owner.status), ('bo@example.com', Role.OWNER, Status.ACTIVE))
        self.assertFalse(owner.user.is_staff)
        self.assertEqual(mail.outbox[0].to, ['bo@example.com'])
        self.assertEqual(academy.courses.count(), 5)
        response = self.client.get('/academy/bishops/')
        self.assertContains(response, 'Bishop Club teaches chess')
        self.assertNotContains(response, 'Knight School')

    def test_wrong_details_are_refused(self):
        self.client.force_login(User.objects.create_superuser('staff@example.com', 'x'))
        for name, value in (('slug', 'KNIGHTS'), ('slug', ''), ('slug', 'two words'), ('time_zone', ''), ('owner_email', 'bo')):
            with self.subTest(name=name, value=value):
                response = self.client.post(self.url, {**self.values, name: value})
                self.assertEqual(set(response.context['form'].errors), {name})
        self.assertEqual((Academy.objects.count(), mail.outbox), (2, []))

    def test_nothing_is_saved_when_a_step_fails(self):
        self.client.force_login(User.objects.create_superuser('staff@example.com', 'x'))
        with patch('academies.views.add_starter_texts', side_effect=OSError), self.assertRaises(OSError):
            self.client.post(self.url, self.values)
        self.assertEqual((Academy.objects.count(), User.objects.filter(email='bo@example.com').count(), mail.outbox), (2, 0, []))


class GiveAccessTests(AcademyTestCase):
    def test_role_is_given_only_in_this_academy(self):
        give_access(self.knights, 'owner@rooks.example', Role.GUARDIAN)
        self.assertFalse(Academy.objects.managed_by(self.other_owner).filter(pk=self.knights.pk).exists())


class ForgotPasswordTests(AcademyTestCase):
    def test_link_is_sent_only_to_real_accounts_but_the_page_looks_the_same(self):
        User.objects.create_user('robin@example.com', 'quiet-river-stone-9')
        url = reverse('accounts:password_reset')
        self.assertContains(self.client.get(url), 'Forgot your password?')
        pages = [
            self.client.post(url, {'email': email}, follow=True).content
            for email in ('robin@example.com', 'nobody@example.com')
        ]
        self.assertEqual(pages[0], pages[1])
        self.assertEqual([email.to for email in mail.outbox], [['robin@example.com']])
        self.assertEqual(self.client.get(link_in(mail.outbox[0]), follow=True).status_code, 200)
