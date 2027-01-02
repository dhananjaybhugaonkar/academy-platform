"""Scheduling, starting and joining online classes, with a pretend Zoom and Google."""

from zoneinfo import ZoneInfo

from django.test import override_settings
from django.utils import timezone

from academies.testing import Status
from meetings import google
from meetings.models import GoogleAccount, OnlineMeeting, ZoomHost
from meetings.testing import EVENTS, ZOOM_API, OnlineMixin

from .models import ClassSession, Group
from .tests import ClassTestCase

COACH_MEETINGS = f'{ZOOM_API}/users/coach%40knights.example/meetings'
JOIN, START = 'https://zoom.example/j/77?pwd=x', 'https://zoom.example/s/77?zak=host-only'
MEET = 'https://meet.google.example/abc-defg-hij'

# Two Wednesdays at 5 PM in New York. The clocks change between them, so the UTC hour differs.
WEEKS = ('2099-03-04T22:00:00Z', '2099-03-11T21:00:00Z')


class OnlineTestCase(OnlineMixin, ClassTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.coach.user)

    def schedule(self, where, **changes):
        data = {
            'starts_at': '2099-03-04T17:00', 'minutes': 45, 'topic': 'Plans', 'weeks': 1,
            'where': where, 'link': '', **changes,
        }
        return self.client.post(self.url('session_new', self.group.pk), data, follow=True)

    def planned(self):
        return list(ClassSession.objects.filter(topic='Plans'))

    def change(self, session, **changes):
        """Saves the class details, with these changes."""
        local = timezone.localtime(session.starts_at, ZoneInfo(self.knights.time_zone))
        data = {
            'starts_at': local.strftime('%Y-%m-%dT%H:%M'), 'minutes': session.minutes,
            'topic': session.topic,
        }
        return self.client.post(self.url('session', session.pk), {**data, **changes}, follow=True)


class ZoomClassTests(OnlineTestCase):
    def setUp(self):
        super().setUp()
        self.connect_zoom(self.knights)
        self.web.on('POST', COACH_MEETINGS, (201, {'id': 77, 'join_url': JOIN}))
        self.meeting_url = f'{ZOOM_API}/meetings/77'
        self.web.on('GET', self.meeting_url, (200, {'start_url': START, 'join_url': JOIN}))
        self.web.on('PATCH', self.meeting_url, (204, b''))
        self.web.on('DELETE', self.meeting_url, (204, b''))

    def weekly(self):
        """Schedules two weekly classes and returns them."""
        occurrences = [
            {'occurrence_id': f'week-{number}', 'start_time': time}
            for number, time in enumerate(WEEKS, 1)
        ]
        answer = {'id': 77, 'join_url': JOIN, 'occurrences': occurrences}
        self.web.on('POST', COACH_MEETINGS, (201, answer))
        self.schedule('zoom', weeks=2)
        return self.planned()

    def test_one_class_makes_one_zoom_meeting_that_is_safe_for_children(self):
        self.assertContains(self.schedule('zoom'), 'Class added.')
        (session,) = self.planned()
        self.assertEqual((session.place, session.join_url), ('Zoom', JOIN))
        self.assertEqual(session.meeting.host, self.coach)
        (sent,) = self.web.sent('POST', COACH_MEETINGS)
        self.assertEqual(sent['headers'], {'Authorization': 'Bearer pass'})
        details = sent['json']
        self.assertEqual(
            (details['type'], details['start_time'], details['timezone'], details['duration']),
            (2, '2099-03-04T17:00:00', 'America/New_York', 45),
        )
        self.assertEqual(details['topic'], 'Monday group')
        self.assertTrue(details['settings']['waiting_room'])
        self.assertFalse(details['settings']['join_before_host'])
        self.assertEqual(details['settings']['auto_recording'], 'none')

    def test_weekly_classes_share_one_series_and_each_knows_its_own_week(self):
        first, second = self.weekly()
        (sent,) = self.web.sent('POST', COACH_MEETINGS)
        self.assertEqual(sent['json']['type'], 8)
        self.assertEqual(
            sent['json']['recurrence'],
            {'type': 2, 'repeat_interval': 1, 'weekly_days': '4', 'end_times': 2},
        )
        self.assertEqual(first.meeting, second.meeting)
        self.assertEqual((first.occurrence_id, second.occurrence_id), ('week-1', 'week-2'))

    def test_only_the_host_gets_the_host_link(self):
        self.schedule('zoom')
        (session,) = self.planned()
        url = self.url('session_open', session.pk)
        self.assertEqual(self.client.post(url).url, START)
        for user in (self.owner, self.admin):
            self.client.force_login(user)
            self.assertEqual(self.client.post(url).url, JOIN)
        self.assertEqual(len(self.web.sent('GET', self.meeting_url)), 1)
        for user in (self.parent, self.second_coach.user, self.other_owner):
            self.client.force_login(user)
            self.assertEqual(self.client.post(url).status_code, 404)

    def test_child_joins_and_coach_starts_from_their_own_pages(self):
        ClassSession.objects.all().delete()
        self.schedule('zoom')
        (session,) = self.planned()
        coach_page = self.client.get(f'/academies/{self.knights.pk}/coach/')
        self.assertContains(coach_page, 'Start class')
        self.assertContains(coach_page, self.url('session_open', session.pk))
        self.client.force_login(self.parent)
        page = self.client.get(self.url('my_children'))
        self.assertContains(page, f'href="{JOIN}"')
        self.assertContains(page, 'Join class')
        self.assertNotContains(page, START)
        self.client.force_login(self.parent2)
        self.assertNotContains(self.client.get(self.url('my_children')), JOIN)

    def test_owner_can_schedule_and_the_coach_is_still_the_host(self):
        ZoomHost.objects.create(membership=self.coach, email='zoom+coach@knights.example')
        address = f'{ZOOM_API}/users/zoom%2Bcoach%40knights.example/meetings'
        self.web.on('POST', address, (201, {'id': 77, 'join_url': JOIN}))
        self.client.force_login(self.owner)
        self.schedule('zoom')
        self.assertEqual(self.planned()[0].meeting.host, self.coach)

    def test_nothing_is_saved_when_zoom_says_no(self):
        for answer, words in (
            ((404, {'code': 1001, 'message': 'User does not exist'}), 'is not a user in the academy'),
            ((400, {'code': 300}), 'Zoom could not do this (answer 400, 300)'),
            ((201, {'join_url': JOIN}), 'did not send the meeting number'),
            ((201, {'id': 1, 'join_url': 'javascript:alert(1)'}), 'did not send a link'),
        ):
            with self.subTest(words=words):
                self.web.on('POST', COACH_MEETINGS, answer)
                if answer[0] == 201:
                    response = self.schedule('zoom')
                else:
                    with self.assertLogs('meetings.calls', 'WARNING'):
                        response = self.schedule('zoom')
                self.assertIn(words, str(response.context['form'].errors.as_text()))
                self.assertEqual(response.context['form'].data['topic'], 'Plans')
        self.assertEqual(self.planned(), [])
        self.assertFalse(OnlineMeeting.objects.exists())

    def test_saved_codes_that_stopped_working_are_explained(self):
        self.web.on('POST', 'https://zoom.us/oauth/token', (401, {'error': 'invalid_client'}))
        with self.assertLogs():
            response = self.schedule('zoom')
        self.assertContains(response, 'does not accept the saved codes any more')

    def test_new_time_is_sent_for_that_week_only(self):
        first, second = self.weekly()
        self.change(second, topic='New topic only')
        self.assertEqual(self.web.sent('PATCH', self.meeting_url), [])
        self.assertContains(self.change(second, starts_at='2099-03-12T18:30'), 'Saved.')
        (sent,) = self.web.sent('PATCH', self.meeting_url)
        self.assertEqual(sent['params'], {'occurrence_id': 'week-2'})
        self.assertEqual(sent['json'], {'start_time': '2099-03-12T22:30:00Z', 'duration': 45})

    def test_cancel_removes_that_week_only(self):
        first, second = self.weekly()
        self.client.post(self.url('session_cancel', first.pk))
        (sent,) = self.web.sent('DELETE', self.meeting_url)
        self.assertEqual(sent['params'], {'occurrence_id': 'week-1'})
        self.assertEqual(self.planned(), [second])

    def test_a_week_zoom_did_not_name_never_changes_the_whole_series(self):
        first, second = self.weekly()
        ClassSession.objects.filter(pk=first.pk).update(occurrence_id='')
        response = self.client.post(self.url('session_cancel', first.pk), follow=True)
        self.assertContains(response, 'Zoom still shows this class.')
        self.assertEqual(self.web.sent('DELETE', self.meeting_url), [])
        self.assertEqual(self.planned(), [second])

    def test_our_website_stays_right_when_zoom_cannot_be_told(self):
        self.schedule('zoom')
        (session,) = self.planned()
        self.web.on('PATCH', self.meeting_url, (500, {}))
        with self.assertLogs():
            response = self.change(session, minutes=30)
        self.assertContains(response, 'Zoom still shows the old time.')
        session.refresh_from_db()
        self.assertEqual(session.minutes, 30)
        # A meeting that somebody already deleted in Zoom is fine.
        self.web.on('DELETE', self.meeting_url, (404, {'code': 3001}))
        with self.assertLogs():
            response = self.client.post(self.url('session_cancel', session.pk), follow=True)
        self.assertNotContains(response, 'still shows')
        self.assertEqual(self.planned(), [])

    def test_start_explains_a_meeting_that_was_deleted_in_zoom(self):
        self.schedule('zoom')
        (session,) = self.planned()
        self.web.on('GET', self.meeting_url, (404, {'code': 3001}))
        with self.assertLogs():
            response = self.client.post(self.url('session_open', session.pk), follow=True)
        self.assertContains(response, 'no longer exists in Zoom')
        self.assertContains(response, 'Change the link')

    def test_changing_to_an_own_link_removes_the_zoom_meeting(self):
        self.schedule('zoom')
        (session,) = self.planned()
        url = self.url('session_online', session.pk)
        self.client.post(url, {'where': 'own', 'link': 'https://own.example/room'})
        session = ClassSession.objects.get(pk=session.pk)
        self.assertEqual((session.meeting, session.join_url), (None, 'https://own.example/room'))
        self.assertEqual(len(self.web.sent('DELETE', self.meeting_url)), 1)
        self.client.post(url, {'where': 'zoom'})
        session = ClassSession.objects.get(pk=session.pk)
        self.assertEqual((session.join_url, session.link), (JOIN, ''))

    def test_the_same_time_cannot_be_added_twice(self):
        """For example when a coach goes back and clicks "Save" again."""
        self.schedule('own', starts_at='2099-03-11T17:00')
        response = self.schedule('zoom', weeks=2)
        self.assertContains(response, 'already has a class at this time on Wed, Mar 11.')
        self.assertEqual(self.web.asked, [])
        self.assertEqual(len(self.planned()), 1)
        # Another group can have a class at that time.
        self.group = Group.objects.create(
            academy=self.knights, course=self.group.course, name='Second group', coach=self.coach
        )
        self.assertContains(self.schedule('zoom', starts_at='2099-03-11T17:00'), 'Class added.')

    def test_a_new_link_needs_a_time_in_the_future(self):
        response = self.schedule('zoom', starts_at='2020-01-01T10:00')
        self.assertIn('starts_at', response.context['form'].errors)
        self.assertEqual(self.web.asked, [])
        response = self.client.post(self.url('session_online', self.past.pk), {'where': 'zoom'}, follow=True)
        self.assertContains(response, 'This class is over')
        self.assertEqual(self.web.asked, [])


class OwnLinkTests(OnlineTestCase):
    def test_a_service_that_is_not_connected_is_not_offered_or_accepted(self):
        self.connect_zoom(self.rooks)
        self.connect_google(self.second_coach)
        page = self.client.get(self.url('session_new', self.group.pk))
        self.assertEqual(
            [value for value, _ in page.context['form'].fields['where'].choices], ['own']
        )
        for where in ('zoom', 'google', 'else', ''):
            self.assertIn('where', self.schedule(where).context['form'].errors)
        self.assertEqual(self.planned(), [])

    def test_own_link_works_without_any_service(self):
        self.schedule('own', link='zoom.example/j/5')
        (session,) = self.planned()
        self.assertEqual((session.place, session.join_url), ('Online link', 'https://zoom.example/j/5'))
        opened = self.client.post(self.url('session_open', session.pk))
        self.assertEqual(opened.url, 'https://zoom.example/j/5')

    def test_dangerous_own_link_is_refused(self):
        response = self.schedule('own', link='javascript:alert(1)')
        self.assertIn('link', response.context['form'].errors)

    def test_group_link_is_followed_when_it_changes_later(self):
        self.schedule('own', link=self.group.meeting_url)
        self.group.meeting_url = 'https://meet.example/new'
        self.group.save()
        (session,) = self.planned()
        self.assertEqual(session.join_url, 'https://meet.example/new')

    def test_a_class_without_any_link_says_so(self):
        self.group.meeting_url = ''
        self.group.save()
        self.schedule('own')
        (session,) = self.planned()
        self.assertEqual(session.place, 'No link yet')
        response = self.client.post(self.url('session_open', session.pk), follow=True)
        self.assertContains(response, 'This class has no link yet')
        ClassSession.objects.exclude(pk=session.pk).delete()
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(self.url('my_children')), 'button will appear here')


class GoogleClassTests(OnlineTestCase):
    def setUp(self):
        super().setUp()
        self.account = self.connect_google(self.coach)
        self.event = {
            'id': 'event1',
            'conferenceData': {'entryPoints': [{'entryPointType': 'video', 'uri': MEET}]},
        }
        self.web.on('POST', EVENTS, (200, self.event))
        self.web.on('PATCH', f'{EVENTS}/event1', (200, {}))
        self.web.on('DELETE', f'{EVENTS}/event1', (204, b''))

    def test_one_class_gets_a_meet_link(self):
        self.schedule('google')
        (session,) = self.planned()
        self.assertEqual((session.place, session.join_url), ('Google Meet', MEET))
        (sent,) = self.web.sent('POST', EVENTS)
        self.assertEqual(sent['params'], {'conferenceDataVersion': 1})
        self.assertEqual(sent['headers'], {'Authorization': 'Bearer short-pass'})
        self.assertEqual(
            sent['json']['start'],
            {'dateTime': '2099-03-04T17:00:00-05:00', 'timeZone': 'America/New_York'},
        )
        self.assertEqual(sent['json']['end']['dateTime'], '2099-03-04T17:45:00-05:00')
        self.assertNotIn('recurrence', sent['json'])
        self.assertEqual(self.client.post(self.url('session_open', session.pk)).url, MEET)

    def test_weekly_classes_are_moved_and_cancelled_one_by_one(self):
        weeks = [
            {'id': f'event1_{number}', 'originalStartTime': {'dateTime': time}}
            for number, time in enumerate(WEEKS, 1)
        ]
        self.web.on('GET', f'{EVENTS}/event1/instances', (200, {'items': weeks}))
        self.web.on('PATCH', f'{EVENTS}/event1_1', (200, {}))
        self.web.on('DELETE', f'{EVENTS}/event1_2', (204, b''))
        self.schedule('google', weeks=2)
        (sent,) = self.web.sent('POST', EVENTS)
        self.assertEqual(sent['json']['recurrence'], ['RRULE:FREQ=WEEKLY;COUNT=2'])
        first, second = self.planned()
        self.change(first, minutes=30)
        (sent,) = self.web.sent('PATCH', f'{EVENTS}/event1_1')
        self.assertEqual(sent['json']['end']['dateTime'], '2099-03-04T17:30:00-05:00')
        self.client.post(self.url('session_cancel', second.pk))
        self.assertEqual(len(self.web.sent('DELETE', f'{EVENTS}/event1_2')), 1)

    def test_our_own_calendar_is_made_once_and_again_if_the_coach_deleted_it(self):
        GoogleAccount.objects.update(calendar_id='deleted one')
        calendars = f'{google.API_URL}/calendars'
        self.web.on('POST', f'{calendars}/deleted%20one/events', (404, {'error': {'code': 404}}))
        self.web.on('POST', calendars, (200, {'id': 'our-calendar'}))
        with self.assertLogs():
            self.schedule('google')
        self.schedule('google', starts_at='2099-03-05T17:00')
        (sent,) = self.web.sent('POST', calendars)
        self.assertEqual(sent['json'], {'summary': 'Knight School classes'})
        self.assertEqual(len(self.planned()), 2)

    def test_pass_that_ended_early_is_renewed_once(self):
        self.web.on('POST', EVENTS, (401, {'error': {'code': 401}}), (200, self.event))
        self.web.on('POST', google.TOKEN_URL, (200, {'access_token': 'new', 'expires_in': 3599}))
        with self.assertLogs():
            self.schedule('google')
        used = [sent['headers']['Authorization'] for sent in self.web.sent('POST', EVENTS)]
        self.assertEqual(used, ['Bearer short-pass', 'Bearer new'])
        self.assertEqual(len(self.planned()), 1)

    def test_a_link_that_needs_a_moment(self):
        waiting = {'id': 'event1', 'conferenceData': {}}
        self.web.on('POST', EVENTS, (200, waiting))
        self.web.on('GET', f'{EVENTS}/event1', (200, waiting), (200, self.event))
        self.schedule('google')
        self.assertEqual(self.planned()[0].join_url, MEET)

    def test_a_link_that_never_comes_leaves_nothing_behind(self):
        waiting = {'id': 'event1', 'conferenceData': {}}
        self.web.on('POST', EVENTS, (200, waiting))
        self.web.on('GET', f'{EVENTS}/event1', (200, waiting))
        self.assertContains(self.schedule('google'), 'taking too long')
        self.assertEqual(len(self.web.sent('DELETE', f'{EVENTS}/event1')), 1)
        self.assertEqual(self.planned(), [])

    def test_class_keeps_its_link_after_the_coach_disconnects_or_leaves(self):
        self.schedule('google')
        (session,) = self.planned()
        self.account.delete()
        self.assertContains(self.change(session, minutes=30), 'Google Meet is not connected any more')
        self.coach.status = Status.SUSPENDED
        self.coach.save()
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.url('session_open', session.pk)).url, MEET)

    def test_not_offered_when_the_website_has_no_google_codes(self):
        with override_settings(GOOGLE_CLIENT_SECRET=''):
            self.assertIn('where', self.schedule('google').context['form'].errors)
