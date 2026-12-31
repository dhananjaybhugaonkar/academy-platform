from django.core.validators import RegexValidator
from django.db import models

from academies.models import Academy, Membership


class DemoRequestQuerySet(models.QuerySet):
    def managed_by(self, user):
        """Only requests sent to an academy that this person owns or manages."""
        return self.filter(academy__in=Academy.objects.managed_by(user))


class DemoRequest(models.Model):
    """A parent asks for a free demo class. This holds private contact details."""

    class Level(models.TextChoices):
        NEW = 'new', 'Completely new to chess'
        RULES = 'rules', 'Knows how the pieces move'
        PLAYS = 'plays', 'Plays games regularly'
        TOURNAMENT = 'tournament', 'Plays in tournaments'

    class Status(models.TextChoices):
        NEW = 'new', 'New'
        CONTACTED = 'contacted', 'Talked to parent'
        BOOKED = 'booked', 'Demo booked'
        DONE = 'done', 'Demo done'
        CLOSED = 'closed', 'Closed'

    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='demo_requests')

    # What the parent fills in
    parent_name = models.CharField('your name', max_length=100)
    email = models.EmailField('email address')
    phone = models.CharField(
        'phone number',
        max_length=20,
        validators=[RegexValidator(r'^\+?[0-9][0-9 ()\-]{6,18}\Z', 'Enter a valid phone number.')],
        help_text='Include the country code if you are outside the academy\'s country.',
    )
    level = models.CharField("your child's chess level", max_length=20, choices=Level.choices)
    preferred_times = models.CharField(
        'days and times that suit you',
        max_length=200,
        help_text='For example: weekdays after 5 PM, or Saturday morning.',
    )

    # What the owner fills in
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    coach = models.ForeignKey(
        Membership, on_delete=models.SET_NULL, null=True, blank=True, related_name='demo_classes'
    )
    demo_time = models.DateTimeField('demo date and time', null=True, blank=True)
    notes = models.TextField('private notes', max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = DemoRequestQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Demo request {self.pk} for {self.academy}'
