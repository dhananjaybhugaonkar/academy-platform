"""Google Meet. Each coach connects their own Google account once.

A Meet link is made by adding the class to a separate calendar in the coach's Google
Calendar. The website asks only for the "calendar.app.created" permission, so it can use
the calendar it made itself and never sees the coach's private events. How Google works:
https://developers.google.com/identity/protocols/oauth2/web-server
https://developers.google.com/workspace/calendar/api/guides/create-events
"""

import time
from datetime import timedelta
from urllib.parse import quote, urlencode
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .calls import MeetingError, Refused, Room, call, web_link
from .models import GoogleAccount

NAME = 'Google Meet'
SIGN_IN_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'
REVOKE_URL = 'https://oauth2.googleapis.com/revoke'
API_URL = 'https://www.googleapis.com/calendar/v3'
SCOPE = 'https://www.googleapis.com/auth/calendar.app.created'
GONE = (404, 410)


def is_set_up():
    """True when the website has its own two Google codes in .env."""
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


def sign_in_url(redirect_uri, state):
    """Where the coach goes to say yes. Google then sends them back to redirect_uri."""
    return f'{SIGN_IN_URL}?' + urlencode(
        {
            'client_id': settings.GOOGLE_CLIENT_ID,
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': SCOPE,
            'state': state,
            'access_type': 'offline',  # Also give a long-lasting pass,
            'prompt': 'consent',  # even when the coach connects a second time.
        }
    )


def ask_token(**details):
    return call(
        NAME,
        'POST',
        TOKEN_URL,
        data={
            'client_id': settings.GOOGLE_CLIENT_ID,
            'client_secret': settings.GOOGLE_CLIENT_SECRET,
            **details,
        },
    )


def connect(coach, code, redirect_uri):
    """Swaps the one-time code from Google for the passes we keep, and saves them."""
    answer = ask_token(grant_type='authorization_code', code=code, redirect_uri=redirect_uri)
    if SCOPE not in answer.get('scope', '').split():
        raise MeetingError('Google Meet needs the calendar permission. Please try again and allow it.')
    if not answer.get('access_token') or not answer.get('refresh_token'):
        raise MeetingError('Google did not finish connecting. Please try again.')
    GoogleAccount.objects.update_or_create(
        membership=coach,
        defaults={
            'access_token': answer['access_token'],
            'refresh_token': answer['refresh_token'],
            'expires_at': expiry(answer),
            'needs_reconnect': False,
        },
    )


def disconnect(account):
    """Gives the permission back to Google, then forgets it here."""
    try:
        call(NAME, 'POST', REVOKE_URL, data={'token': account.refresh_token})
    except MeetingError:
        pass  # It may have ended already. We still forget it.
    account.delete()


def expiry(answer):
    return timezone.now() + timedelta(seconds=int(answer.get('expires_in', 0)))


def fresh_token(account):
    """The short pass lasts about an hour. This gets a new one when it is nearly over."""
    if account.access_token and account.expires_at > timezone.now() + timedelta(minutes=1):
        return account.access_token
    if not account.refresh_token:
        raise ended(account)
    try:
        answer = ask_token(grant_type='refresh_token', refresh_token=account.refresh_token)
    except Refused as error:
        if error.reason != 'invalid_grant':
            raise
        raise ended(account) from error
    account.access_token = answer.get('access_token', '')
    account.refresh_token = answer.get('refresh_token') or account.refresh_token
    account.expires_at = expiry(answer)
    account.save(update_fields=['access_token', 'refresh_token', 'expires_at'])
    return account.access_token


def ended(account):
    """Google or the coach ended the permission, so the coach must say yes again."""
    account.needs_reconnect = True
    account.save(update_fields=['needs_reconnect'])
    return MeetingError(
        'Google Meet needs to be connected again. The coach can do it on their coach page.'
    )


def send(account, method, path, **options):
    url = f'{API_URL}{path}'
    try:
        return call(NAME, method, url, token=fresh_token(account), **options)
    except Refused as error:
        if error.status != 401:
            raise
    # The short pass ended early. Ask for a new one and try once more.
    account.expires_at = timezone.now()
    return call(NAME, method, url, token=fresh_token(account), **options)


def events_path(account, event_id=''):
    path = f'/calendars/{quote(account.calendar_id, safe="")}/events'
    return f'{path}/{quote(event_id, safe="")}' if event_id else path


def class_times(starts_at, minutes, time_zone):
    zone = ZoneInfo(time_zone)
    return {
        'start': {'dateTime': starts_at.astimezone(zone).isoformat(), 'timeZone': time_zone},
        'end': {
            'dateTime': (starts_at + timedelta(minutes=minutes)).astimezone(zone).isoformat(),
            'timeZone': time_zone,
        },
    }


def make(account, topic, times, minutes, time_zone):
    """Adds one class, or one weekly series, with a Meet link."""
    event = {
        'summary': topic,
        **class_times(times[0], minutes, time_zone),
        'conferenceData': {
            'createRequest': {
                'requestId': uuid4().hex,
                'conferenceSolutionKey': {'type': 'hangoutsMeet'},
            }
        },
    }
    if len(times) > 1:
        event['recurrence'] = [f'RRULE:FREQ=WEEKLY;COUNT={len(times)}']
    answer = wait_for_link(account, add_event(account, event))
    occurrences = {}
    if len(times) > 1:
        weeks = send(account, 'GET', f'{events_path(account, answer["id"])}/instances')
        occurrences = {
            parse_datetime(item['originalStartTime']['dateTime']): item['id']
            for item in weeks.get('items', [])
            if 'dateTime' in item.get('originalStartTime', {})
        }
    return Room(
        external_id=answer['id'], join_url=web_link(NAME, find_link(answer)), occurrences=occurrences
    )


def add_event(account, event):
    options = {'params': {'conferenceDataVersion': 1}, 'json': event}
    if account.calendar_id:
        try:
            return send(account, 'POST', events_path(account), **options)
        except Refused as error:
            if error.status not in GONE:
                raise
            # The coach deleted our calendar, or connected a different Google account.
    name = f'{account.membership.academy.name} classes'
    account.calendar_id = send(account, 'POST', '/calendars', json={'summary': name})['id']
    account.save(update_fields=['calendar_id'])
    return send(account, 'POST', events_path(account), **options)


def find_link(event):
    for entry in event.get('conferenceData', {}).get('entryPoints', []):
        if entry.get('entryPointType') == 'video':
            return entry.get('uri')
    return event.get('hangoutLink')


def wait_for_link(account, event):
    """Google sometimes needs a moment to make the link, so we look again a few times."""
    for pause in (0.3, 0.7, 1, 2):
        if find_link(event):
            return event
        time.sleep(pause)
        event = send(account, 'GET', events_path(account, event['id']))
    if find_link(event):
        return event
    cancel(account, event['id'], '')
    raise MeetingError('Google is taking too long to make the link. Please try again.')


def move(account, event_id, occurrence_id, starts_at, minutes, time_zone):
    send(
        account,
        'PATCH',
        events_path(account, occurrence_id or event_id),
        json=class_times(starts_at, minutes, time_zone),
    )


def cancel(account, event_id, occurrence_id):
    try:
        send(account, 'DELETE', events_path(account, occurrence_id or event_id))
    except Refused as error:
        if error.status not in GONE:  # Already gone is fine.
            raise
