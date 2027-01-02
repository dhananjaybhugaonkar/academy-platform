"""Online classes, whichever service is used. Other parts of the website use only this file.

A "session" here is one class: see ClassSession in classes/models.py.
"""

from academies.models import Membership

from . import google, zoom
from .calls import MeetingError
from .models import GoogleAccount, OnlineMeeting, ZoomAccount

ZOOM, GOOGLE = OnlineMeeting.Service.ZOOM, OnlineMeeting.Service.GOOGLE


def services_for(coach):
    """The services this coach can use right now."""
    if coach is None or coach.status != Membership.Status.ACTIVE:
        return []
    services = []
    if ZoomAccount.objects.filter(academy=coach.academy_id).exists():
        services.append(ZOOM)
    if google.is_set_up() and GoogleAccount.objects.filter(
        membership=coach, needs_reconnect=False
    ).exists():
        services.append(GOOGLE)
    return services


def zoom_email(coach):
    host = getattr(coach, 'zoom_host', None)
    return host.email if host else coach.user.email


def zoom_account(coach):
    account = ZoomAccount.objects.filter(academy=coach.academy_id).first() if coach else None
    if account is None:
        raise MeetingError('Zoom is not connected any more. The owner can connect it again.')
    return account


def google_account(coach):
    account = (
        GoogleAccount.objects.filter(membership=coach).select_related('membership__academy').first()
    )
    if account is None:
        raise MeetingError('Google Meet is not connected any more. The coach can connect it again.')
    return account


def book(service, coach, topic, sessions):
    """Makes one meeting for these classes and ties each class to it.

    The classes themselves are not saved here. Nothing is saved if the service says no.
    """
    times = [session.starts_at for session in sessions]
    minutes, time_zone = sessions[0].minutes, coach.academy.time_zone
    if service == ZOOM:
        room = zoom.make(zoom_account(coach), zoom_email(coach), topic, times, minutes, time_zone)
    else:
        room = google.make(google_account(coach), topic, times, minutes, time_zone)
    meeting = OnlineMeeting.objects.create(
        service=service,
        host=coach,
        external_id=room.external_id,
        join_url=room.join_url,
        is_series=len(sessions) > 1,
    )
    for session in sessions:
        session.meeting = meeting
        session.occurrence_id = room.occurrences.get(session.starts_at, '')


def check_week(session):
    """Without the number of this week, a change would hit the whole series."""
    if session.meeting.is_series and not session.occurrence_id:
        raise MeetingError('This week could not be found in the series.')


def move(session):
    """Tells the service about a new time or length."""
    meeting = session.meeting
    if meeting is None:
        return
    check_week(session)
    details = (meeting.external_id, session.occurrence_id, session.starts_at, session.minutes)
    if meeting.service == ZOOM:
        zoom.move(zoom_account(meeting.host), *details)
    else:
        account = google_account(meeting.host)
        google.move(account, *details, account.membership.academy.time_zone)


def cancel(session):
    """Removes this class from the service. The other weeks of a series stay."""
    meeting = session.meeting
    if meeting is None:
        return
    check_week(session)
    if meeting.service == ZOOM:
        zoom.cancel(zoom_account(meeting.host), meeting.external_id, session.occurrence_id)
    else:
        google.cancel(google_account(meeting.host), meeting.external_id, session.occurrence_id)


def is_host(session, user):
    meeting = session.meeting
    return bool(meeting and meeting.host and meeting.host.user_id == user.pk)


def open_link(session, user):
    """The link for a coach or owner who opens the class.

    Zoom's host link signs a person in as the host, so only the host ever gets it.
    """
    if is_host(session, user) and session.meeting.service == ZOOM:
        return zoom.start_link(zoom_account(session.meeting.host), session.meeting.external_id)
    return session.join_url
