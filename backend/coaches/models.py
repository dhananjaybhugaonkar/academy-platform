from django.db import models

from academies.models import Membership


class CoachProfile(models.Model):
    """What a coach tells about themselves. Their name is on their user account."""

    membership = models.OneToOneField(
        Membership, on_delete=models.CASCADE, related_name='coach_profile'
    )
    about = models.TextField('about me', max_length=600, blank=True)
    photo = models.ImageField('my photo', upload_to='coaches/', blank=True)

    def __str__(self):
        return f'Profile of {self.membership.user}'
