from django.db import models

from academies.models import Academy, Membership

from .encryption import SecretField


class ZoomAccount(models.Model):
    """The academy's own Zoom account. Only an owner can connect it."""

    academy = models.OneToOneField(Academy, on_delete=models.CASCADE, related_name='zoom_account')
    account_id = models.CharField(max_length=100)
    client_id = models.CharField(max_length=100)
    client_secret = SecretField()
    connected_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Zoom account of {self.academy}'


class ZoomHost(models.Model):
    """The email a coach has in the academy's Zoom account, if it is not their sign-in email.

    Only an owner may set this: the host link of a meeting opens Zoom as this person.
    """

    membership = models.OneToOneField(
        Membership, on_delete=models.CASCADE, related_name='zoom_host'
    )
    email = models.EmailField('email in Zoom')

    def __str__(self):
        return f'Zoom email of {self.membership.user}'


class GoogleAccount(models.Model):
    """One coach's own Google account, used only to make Google Meet links."""

    membership = models.OneToOneField(
        Membership, on_delete=models.CASCADE, related_name='google_account'
    )
    access_token = SecretField()
    refresh_token = SecretField()
    expires_at = models.DateTimeField()
    calendar_id = models.CharField(max_length=255, blank=True)
    needs_reconnect = models.BooleanField(default=False)
    connected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Google account of {self.membership.user}'


class OnlineMeeting(models.Model):
    """A Zoom meeting or Google Meet link that this website made for a coach.

    Weekly classes that were added together share one meeting, called a series.
    """

    class Service(models.TextChoices):
        ZOOM = 'zoom', 'Zoom'
        GOOGLE = 'google', 'Google Meet'

    service = models.CharField(max_length=10, choices=Service.choices)
    host = models.ForeignKey(
        Membership, on_delete=models.SET_NULL, null=True, related_name='online_meetings'
    )
    external_id = models.CharField(max_length=255)  # The meeting's number at Zoom or Google.
    join_url = models.URLField(max_length=1000)
    is_series = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_service_display()} meeting {self.pk}'
