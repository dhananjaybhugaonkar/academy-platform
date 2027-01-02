"""A pretend Zoom and Google for the tests, so no test ever uses the internet."""

import json
from datetime import timedelta
from unittest.mock import patch

import requests
from django.test import override_settings
from django.utils import timezone

from . import google, zoom
from .models import GoogleAccount, ZoomAccount

ZOOM_API = f'{zoom.API_URL}/v2'
EVENTS = f'{google.API_URL}/calendars/our-calendar/events'


class PretendInternet:
    """Answers each request with what the test prepared, and remembers what was asked."""

    def __init__(self):
        self.answers = {}
        self.asked = []

    def on(self, method, url, *answers):
        """Each answer is (status, data) or an error. Bytes are sent as they are.

        The last answer repeats.
        """
        self.answers[method, url] = list(answers)

    def __call__(self, method, url, **options):
        self.asked.append((method, url, options))
        answers = self.answers[method, url]  # A KeyError means: no test expected this.
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        response = requests.Response()
        response.status_code, data = answer
        response._content = data if isinstance(data, bytes) else json.dumps(data).encode()
        return response

    def sent(self, method, url):
        """Everything that was sent to one address."""
        return [options for how, where, options in self.asked if (how, where) == (method, url)]


class OnlineMixin:
    """For tests about Zoom and Google. Use it together with AcademyTestCase."""

    def setUp(self):
        super().setUp()
        self.web = PretendInternet()
        for pretend in (
            patch('meetings.calls.requests.request', self.web),
            patch('meetings.google.time.sleep'),
        ):
            pretend.start()
            self.addCleanup(pretend.stop)
        codes = override_settings(GOOGLE_CLIENT_ID='site-id', GOOGLE_CLIENT_SECRET='site-secret')
        codes.enable()
        self.addCleanup(codes.disable)
        self.web.on(
            'POST', zoom.TOKEN_URL, (200, {'access_token': 'pass', 'scope': ' '.join(zoom.SCOPES)})
        )

    def connect_zoom(self, academy):
        return ZoomAccount.objects.create(
            academy=academy, account_id='acc', client_id='id', client_secret='zoom-secret'
        )

    def connect_google(self, coach, **details):
        return GoogleAccount.objects.create(
            membership=coach,
            **{
                'access_token': 'short-pass',
                'refresh_token': 'long-pass',
                'expires_at': timezone.now() + timedelta(hours=1),
                'calendar_id': 'our-calendar',
                **details,
            },
        )
