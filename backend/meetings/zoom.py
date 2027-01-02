"""Zoom. Meetings are made in the academy's own Zoom account, with the coach as host.

The owner makes a "Server-to-Server OAuth" app in the Zoom Marketplace and pastes its
three codes on the "Online classes" page. How Zoom works:
https://developers.zoom.us/docs/internal-apps/s2s-oauth/
https://developers.zoom.us/docs/api/meetings/
"""

from datetime import timezone as utc_zone
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

from django.utils.dateparse import parse_datetime

from .calls import MeetingError, Refused, Room, call, web_link

NAME = 'Zoom'
TOKEN_URL = 'https://zoom.us/oauth/token'
API_URL = 'https://api.zoom.us'

# The permissions the owner adds to the Zoom app: make, read, change and delete meetings.
SCOPES = (
    'meeting:write:meeting:admin',
    'meeting:read:meeting:admin',
    'meeting:update:meeting:admin',
    'meeting:delete:meeting:admin',
)
USER_NOT_FOUND, MEETING_NOT_FOUND = '1001', '3001'


def check(account_id, client_id, client_secret):
    """Tries the three codes. Raises an error that says what to fix."""
    try:
        answer = ask_token(account_id, client_id, client_secret)
    except Refused as error:
        if error.status == 429:
            raise
        raise MeetingError(
            'Zoom did not accept these codes. Check that you copied all three, '
            'and that the app is activated in Zoom.'
        ) from error
    granted = answer.get('scope', '').replace(',', ' ').split()
    missing = [scope for scope in SCOPES if scope not in granted]
    if granted and missing:
        raise MeetingError(
            'Zoom accepted the codes, but the app still needs these scopes: ' + ', '.join(missing)
        )


def ask_token(account_id, client_id, client_secret):
    """Zoom gives a pass that works for one hour. We ask for a new one each time."""
    return call(
        NAME,
        'POST',
        TOKEN_URL,
        auth=(client_id, client_secret),
        data={'grant_type': 'account_credentials', 'account_id': account_id},
    )


def send(account, method, path, **options):
    try:
        answer = ask_token(account.account_id, account.client_id, account.client_secret)
    except Refused as error:
        if error.status == 429:
            raise
        raise MeetingError(
            'Zoom does not accept the saved codes any more. '
            'The owner can connect Zoom again on the "Online classes" page.'
        ) from error
    base = answer.get('api_url') or API_URL
    if not f'.{urlsplit(base).hostname}'.endswith('.zoom.us') or not base.startswith('https://'):
        base = API_URL
    return call(NAME, method, f'{base}/v2{path}', token=answer.get('access_token'), **options)


def make(account, host_email, topic, times, minutes, time_zone):
    """Makes one meeting, or one weekly series when there are several times."""
    first = times[0].astimezone(ZoneInfo(time_zone))
    details = {
        'topic': topic,
        'type': 8 if len(times) > 1 else 2,  # 8 is a series, 2 is a single meeting.
        'start_time': first.strftime('%Y-%m-%dT%H:%M:%S'),
        'timezone': time_zone,
        'duration': minutes,
        # Our students are children: they wait until the coach lets them in.
        'settings': {
            'waiting_room': True,
            'join_before_host': False,
            'mute_upon_entry': True,
            'participant_video': False,
            'host_video': True,
            'auto_recording': 'none',
        },
    }
    if len(times) > 1:
        details['recurrence'] = {
            'type': 2,  # Every week.
            'repeat_interval': 1,
            'weekly_days': str(first.isoweekday() % 7 + 1),  # Zoom counts from Sunday = 1.
            'end_times': len(times),
        }
    try:
        answer = send(account, 'POST', f'/users/{quote(host_email)}/meetings', json=details)
    except Refused as error:
        if error.reason == USER_NOT_FOUND:
            raise MeetingError(
                f'{host_email} is not a user in the academy\'s Zoom account. '
                'The owner can fix this on the "Online classes" page.'
            ) from error
        raise
    if not answer.get('id'):
        raise MeetingError('Zoom did not send the meeting number. Please try again.')
    return Room(
        external_id=str(answer['id']),
        join_url=web_link(NAME, answer.get('join_url')),
        occurrences={
            parse_datetime(item['start_time']): str(item['occurrence_id'])
            for item in answer.get('occurrences', [])
        },
    )


def start_link(account, meeting_id):
    """A fresh link that opens the meeting as the host. Never show it to anyone else."""
    try:
        answer = send(account, 'GET', f'/meetings/{quote(meeting_id)}')
    except Refused as error:
        if error.reason == MEETING_NOT_FOUND:
            raise MeetingError(
                'This meeting no longer exists in Zoom. Make a new link for this class.'
            ) from error
        raise
    return web_link(NAME, answer.get('start_url'))


def move(account, meeting_id, occurrence_id, starts_at, minutes):
    send(
        account,
        'PATCH',
        f'/meetings/{quote(meeting_id)}',
        params={'occurrence_id': occurrence_id} if occurrence_id else None,
        json={
            'start_time': starts_at.astimezone(utc_zone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'duration': minutes,
        },
    )


def cancel(account, meeting_id, occurrence_id):
    try:
        send(
            account,
            'DELETE',
            f'/meetings/{quote(meeting_id)}',
            params={'occurrence_id': occurrence_id} if occurrence_id else None,
        )
    except Refused as error:
        if error.reason != MEETING_NOT_FOUND:  # Already gone is fine.
            raise
