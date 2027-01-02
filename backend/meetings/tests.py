"""Connecting Zoom and Google. Tests about the classes themselves are in classes/tests_online.py."""

from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import requests
from django.db import connection
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from academies.testing import AcademyTestCase, Status

from . import google, zoom
from .calls import MeetingError, call
from .models import GoogleAccount, ZoomAccount, ZoomHost
from .rooms import services_for, zoom_email
from .testing import OnlineMixin

CODES = {'account_id': ' acc ', 'client_id': 'id', 'client_secret': 'zoom-secret'}


def saved_text(model, column):
    """What is really written in the database file."""
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT {column} FROM {model._meta.db_table}')
        return cursor.fetchone()[0]


class ZoomPageTests(OnlineMixin, AcademyTestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse('meetings:online_classes', args=[self.knights.pk])
        self.disconnect_url = reverse('meetings:zoom_disconnect', args=[self.knights.pk])
        self.host_url = reverse('meetings:zoom_host', args=[self.knights.pk, self.coach.pk])
        self.client.force_login(self.owner)

    def test_owner_connects_zoom_and_the_secret_is_locked(self):
        response = self.client.post(self.url, CODES, follow=True)
        self.assertContains(response, 'Zoom is connected')
        self.assertNotContains(response, 'zoom-secret')
        account = ZoomAccount.objects.get(academy=self.knights)
        self.assertEqual((account.account_id, account.client_secret), ('acc', 'zoom-secret'))
        self.assertNotIn('zoom-secret', saved_text(ZoomAccount, 'client_secret'))
        request = self.web.asked[0][2]
        self.assertEqual(request['auth'], ('id', 'zoom-secret'))
        self.assertEqual(request['data'], {'grant_type': 'account_credentials', 'account_id': 'acc'})

    def test_problems_are_explained_and_nothing_is_saved(self):
        for answer, words in (
            ((400, {'error': 'invalid_client'}), 'did not accept these codes'),
            ((429, {}), 'too many requests'),
            (requests.ConnectionError('zoom-secret'), 'Zoom did not answer'),
        ):
            with self.subTest(words=words):
                self.web.on('POST', zoom.TOKEN_URL, answer)
                with self.assertLogs('meetings.calls', 'WARNING') as logs:
                    response = self.client.post(self.url, CODES)
                self.assertIn(words, str(response.context['form'].errors))
                self.assertNotContains(response, 'zoom-secret')
                self.assertNotIn('zoom-secret', str(logs.output))
        self.assertFalse(ZoomAccount.objects.exists())

    def test_missing_scopes_are_named(self):
        self.web.on('POST', zoom.TOKEN_URL, (200, {'access_token': 'x', 'scope': zoom.SCOPES[0]}))
        errors = str(self.client.post(self.url, CODES).context['form'].errors)
        self.assertNotIn(zoom.SCOPES[0], errors)
        for scope in zoom.SCOPES[1:]:
            self.assertIn(scope, errors)
        self.assertFalse(ZoomAccount.objects.exists())

    def test_only_the_owner_opens_these_pages(self):
        self.connect_zoom(self.knights)
        self.post_only = (self.disconnect_url,)
        urls = [self.url, self.host_url, self.disconnect_url]
        self.assert_not_found([self.admin, *self.blocked_people()], urls)
        self.assert_sign_in_needed(urls)
        self.assertTrue(ZoomAccount.objects.exists())
        self.assertFalse(ZoomHost.objects.exists())

    def test_owner_sets_the_zoom_email_of_their_own_coaches_only(self):
        self.assertEqual(zoom_email(self.coach), 'coach@knights.example')
        self.client.post(self.host_url, {'email': 'zoom@knights.example'})
        self.coach.refresh_from_db()
        self.assertEqual(zoom_email(self.coach), 'zoom@knights.example')
        for person in (self.other_coach, self.family.membership):
            url = reverse('meetings:zoom_host', args=[self.knights.pk, person.pk])
            self.assertEqual(self.client.post(url, {'email': 'x@example.com'}).status_code, 404)

    def test_disconnect_forgets_the_codes(self):
        self.connect_zoom(self.knights)
        self.connect_zoom(self.rooks)
        self.client.post(self.disconnect_url)
        self.assertEqual(ZoomAccount.objects.get().academy, self.rooks)

    def test_a_changed_secret_key_does_not_crash(self):
        self.connect_zoom(self.knights)
        with override_settings(SECRET_KEY='another-key'):
            self.assertEqual(ZoomAccount.objects.get().client_secret, '')


class ServicesTests(OnlineMixin, AcademyTestCase):
    def test_a_coach_is_offered_only_what_is_connected_for_them(self):
        self.assertEqual(services_for(self.coach), [])
        self.connect_zoom(self.knights)
        self.assertEqual(services_for(self.coach), ['zoom'])
        self.connect_google(self.coach)
        self.assertEqual(services_for(self.coach), ['zoom', 'google'])
        self.assertEqual(services_for(self.second_coach), ['zoom'])
        self.assertEqual(services_for(self.other_coach), [])
        with override_settings(GOOGLE_CLIENT_ID=''):
            self.assertEqual(services_for(self.coach), ['zoom'])
        self.coach.status = Status.SUSPENDED
        self.assertEqual(services_for(self.coach), [])
        self.assertEqual(services_for(None), [])


class GoogleConnectTests(OnlineMixin, AcademyTestCase):
    def setUp(self):
        super().setUp()
        self.connect_url = reverse('meetings:google_connect', args=[self.knights.pk])
        self.disconnect_url = reverse('meetings:google_disconnect', args=[self.knights.pk])
        self.done_url = reverse('meetings:google_done')
        self.home = reverse('coaches:me', args=[self.knights.pk])
        self.tokens = {
            'access_token': 'short-pass', 'refresh_token': 'long-pass', 'expires_in': 3599,
            'scope': google.SCOPE,
        }
        self.web.on('POST', google.TOKEN_URL, (200, self.tokens))
        self.client.force_login(self.coach.user)

    def start(self):
        """Presses "Connect" and returns what our website asks Google for."""
        link = urlsplit(self.client.post(self.connect_url).url)
        self.assertEqual(link.netloc, 'accounts.google.com')
        return {name: values[0] for name, values in parse_qs(link.query).items()}

    def finish(self, **answer):
        return self.client.get(self.done_url, answer, follow=True)

    def test_coach_connects_their_google_account(self):
        asked = self.start()
        self.assertEqual(asked['scope'], google.SCOPE)
        self.assertEqual((asked['access_type'], asked['prompt']), ('offline', 'consent'))
        self.assertEqual(asked['redirect_uri'], 'http://testserver/google/done/')
        response = self.finish(state=asked['state'], code='one-time')
        self.assertRedirects(response, self.home)
        self.assertContains(response, 'Google Meet is connected.')
        account = GoogleAccount.objects.get()
        self.assertEqual((account.membership, account.refresh_token), (self.coach, 'long-pass'))
        for column, secret in (('access_token', 'short-pass'), ('refresh_token', 'long-pass')):
            self.assertNotIn(secret, saved_text(GoogleAccount, column))
            self.assertNotContains(response, secret)
        sent = self.web.asked[0][2]['data']
        self.assertEqual((sent['code'], sent['redirect_uri']), ('one-time', asked['redirect_uri']))

    def test_wrong_or_used_state_is_refused_without_asking_google(self):
        self.assertContains(self.finish(state='x', code='one-time'), 'was not connected')
        state = self.start()['state']
        self.assertContains(self.finish(state='x', code='one-time'), 'was not connected')
        self.assertContains(self.finish(state=state, code='one-time'), 'was not connected')
        self.assertEqual(self.web.asked, [])

    def test_somebody_elses_start_cannot_be_finished(self):
        state = self.start()['state']
        session = self.client.session
        started = session['google_connect']
        self.client.force_login(self.second_coach.user)
        session = self.client.session
        session['google_connect'] = started
        session.save()
        self.assertEqual(self.finish(state=state, code='one-time').status_code, 404)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_paused_coach_cannot_finish(self):
        state = self.start()['state']
        self.coach.status = Status.SUSPENDED
        self.coach.save()
        self.assertEqual(self.finish(state=state, code='one-time').status_code, 404)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_saying_no_to_google_is_fine(self):
        response = self.finish(state=self.start()['state'], error='access_denied')
        self.assertContains(response, 'you did not allow it')
        self.assertEqual(self.web.asked, [])

    def test_missing_permission_or_pass_is_explained(self):
        for answer, words in (
            ({**self.tokens, 'scope': 'openid'}, 'needs the calendar permission'),
            ({**self.tokens, 'refresh_token': ''}, 'did not finish connecting'),
        ):
            self.web.on('POST', google.TOKEN_URL, (200, answer))
            self.assertContains(self.finish(state=self.start()['state'], code='x'), words)
        self.assertFalse(GoogleAccount.objects.exists())

    def test_disconnect_also_tells_google_and_works_when_google_does_not_answer(self):
        for answer in ((200, {}), requests.Timeout()):
            account = self.connect_google(self.coach)
            others = self.connect_google(self.second_coach)
            self.web.on('POST', google.REVOKE_URL, answer)
            self.client.post(self.disconnect_url)
            self.assertEqual(self.web.asked[-1][2]['data'], {'token': 'long-pass'})
            self.assertEqual(list(GoogleAccount.objects.all()), [others])
            others.delete()
            self.assertFalse(GoogleAccount.objects.filter(pk=account.pk).exists())

    def test_only_a_coach_of_this_academy_can_connect(self):
        self.post_only = (self.connect_url, self.disconnect_url)
        people = [user for user in self.blocked_people() if user != self.coach.user]
        self.assert_not_found([self.owner, self.admin, *people], self.post_only)
        self.assert_sign_in_needed(self.post_only)
        self.assertIn(reverse('accounts:sign_in'), self.client.get(self.done_url).url)

    def test_not_set_up_on_this_website(self):
        with override_settings(GOOGLE_CLIENT_ID=''):
            response = self.client.post(self.connect_url, follow=True)
        self.assertContains(response, 'Google Meet is not set up on this website yet')


class GooglePassTests(OnlineMixin, AcademyTestCase):
    def test_short_pass_is_used_until_it_is_nearly_over(self):
        account = self.connect_google(self.coach)
        self.assertEqual(google.fresh_token(account), 'short-pass')
        account.expires_at = timezone.now() + timedelta(seconds=30)
        self.web.on('POST', google.TOKEN_URL, (200, {'access_token': 'new', 'expires_in': 3599}))
        self.assertEqual(google.fresh_token(account), 'new')
        account.refresh_from_db()
        self.assertEqual((account.access_token, account.refresh_token), ('new', 'long-pass'))
        self.assertGreater(account.expires_at, timezone.now() + timedelta(minutes=50))

    def test_ended_permission_asks_the_coach_to_connect_again(self):
        account = self.connect_google(self.coach, expires_at=timezone.now())
        self.web.on('POST', google.TOKEN_URL, (400, {'error': 'invalid_grant'}))
        with self.assertRaisesMessage(MeetingError, 'connected again'), self.assertLogs():
            google.fresh_token(account)
        self.assertEqual(services_for(self.coach), [])
        self.client.force_login(self.coach.user)
        page = self.client.get(reverse('coaches:me', args=[self.knights.pk]))
        self.assertContains(page, 'Google asks you to connect again')

    def test_short_google_problem_does_not_disconnect_the_coach(self):
        account = self.connect_google(self.coach, expires_at=timezone.now())
        self.web.on('POST', google.TOKEN_URL, (503, {}))
        with self.assertRaises(MeetingError), self.assertLogs():
            google.fresh_token(account)
        account.refresh_from_db()
        self.assertFalse(account.needs_reconnect)


class CallTests(OnlineMixin, AcademyTestCase):
    def test_strange_answers_never_crash(self):
        for data in (['a', 'list'], b'<html>not data</html>', b''):
            self.web.on('GET', 'https://zoom.example/', (200, data))
            self.assertEqual(call('Zoom', 'GET', 'https://zoom.example/'), {})
        options = self.web.asked[0][2]
        self.assertEqual((options['timeout'], options['allow_redirects']), (15, False))

    def test_a_redirect_is_a_problem_and_is_not_followed(self):
        self.web.on('GET', 'https://zoom.example/', (302, b''))
        with self.assertRaises(MeetingError), self.assertLogs():
            call('Zoom', 'GET', 'https://zoom.example/', token='secret')
        self.assertEqual(len(self.web.asked), 1)
