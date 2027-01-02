"""One careful way to talk to Zoom and Google over the internet."""

import logging
from dataclasses import dataclass, field

import requests

logger = logging.getLogger(__name__)


class MeetingError(Exception):
    """A problem, explained in words that a coach or owner can use."""


class Refused(MeetingError):
    """The service answered, but said no."""

    def __init__(self, service, status, reason):
        if status == 429:
            text = f'{service} says there were too many requests. Wait a minute and try again.'
        else:
            text = f'{service} could not do this (answer {status}, {reason or "no reason"}).'
        super().__init__(text)
        self.status = status
        self.reason = reason


@dataclass
class Room:
    """What Zoom or Google gives back after making a meeting."""

    external_id: str
    join_url: str
    occurrences: dict = field(default_factory=dict)  # Class time -> that week's number.


def call(service, method, url, *, token=None, **options):
    """Sends one request and returns the answer. Secrets are never written to the log."""
    try:
        response = requests.request(
            method,
            url,
            headers={'Authorization': f'Bearer {token}'} if token else None,
            timeout=15,
            allow_redirects=False,  # A redirect could carry the secret to another website.
            **options,
        )
    except requests.RequestException as error:
        logger.warning('%s did not answer: %s', service, type(error).__name__)
        raise MeetingError(f'{service} did not answer. Please try again in a minute.') from error
    try:
        data = response.json() if response.content else {}
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    if not 200 <= response.status_code < 300:
        reason = find_reason(data)
        logger.warning('%s said no: %s %s', service, response.status_code, reason)
        raise Refused(service, response.status_code, reason)
    return data


def find_reason(data):
    """The short error code. The longer message may hold an email, so it is not used."""
    error = data.get('error')
    if isinstance(error, dict):  # Google Calendar
        return str(error.get('status') or error.get('code') or '')
    return str(error or data.get('code') or '')


def web_link(service, link):
    """Accepts only a normal secure web link, because people will click it."""
    if not isinstance(link, str) or not link.startswith('https://'):
        raise MeetingError(f'{service} did not send a link. Please try again.')
    return link
