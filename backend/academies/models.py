from zoneinfo import available_timezones

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


def validate_time_zone(value):
    if value not in available_timezones():
        raise ValidationError(
            '"%(value)s" is not a known time zone. Example: America/New_York.',
            params={'value': value},
        )


class AcademyQuerySet(models.QuerySet):
    def for_user(self, user):
        """Only the academies where this person is an active member.

        Every page that shows an academy must start from this method.
        """
        if not user.is_authenticated:
            return self.none()
        return self.filter(
            memberships__user=user, memberships__status=Membership.Status.ACTIVE
        ).distinct()

    def with_role(self, user, roles):
        """Only the academies where this person is active in one of these roles."""
        if not user.is_authenticated:
            return self.none()
        return self.filter(
            memberships__in=Membership.objects.filter(
                user=user, status=Membership.Status.ACTIVE, role__in=roles
            )
        ).distinct()

    def managed_by(self, user):
        """Only the academies where this person is an active owner or admin."""
        return self.with_role(user, Membership.MANAGER_ROLES)


class Academy(models.Model):
    """One customer of the platform. Its private records will all point back here."""

    class Plan(models.TextChoices):
        STARTER = 'starter', 'Starter'
        ACADEMY = 'academy', 'Academy'
        PRO = 'pro', 'Pro'

    name = models.CharField(max_length=200)
    slug = models.SlugField(
        'web name',
        unique=True,
        null=True,
        blank=True,
        help_text='Used in public web addresses, for example chess-hacks. '
        'Leave empty to keep the academy off the public website.',
    )
    plan = models.CharField(max_length=20, choices=Plan.choices, default=Plan.STARTER)
    brand_color = models.CharField(
        max_length=7,
        blank=True,
        validators=[RegexValidator(r'^#[0-9A-Fa-f]{6}\Z', 'Enter a color like #1A73E8.')],
        help_text='Optional. A color code such as #1A73E8.',
    )
    time_zone = models.CharField(
        max_length=64,
        default='UTC',
        validators=[validate_time_zone],
        help_text='For example America/New_York or Asia/Kolkata.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through='Membership', related_name='academies'
    )

    objects = AcademyQuerySet.as_manager()

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'academies'

    def __str__(self):
        return self.name


class MembershipQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Owners and academy admins see everyone in their own academy.

        Everybody else sees only their own memberships, so students and parents
        cannot browse a list of other families.
        """
        if not user.is_authenticated:
            return self.none()
        own = self.model.objects.filter(user=user, status=self.model.Status.ACTIVE)
        managed = own.filter(role__in=self.model.MANAGER_ROLES).values('academy')
        return self.filter(
            models.Q(academy__in=managed) | models.Q(pk__in=own.values('pk'))
        )


class Membership(models.Model):
    """Gives one user one role in one academy.

    A person with two roles, such as a coach who is also a parent, has two rows.
    """

    class Role(models.TextChoices):
        OWNER = 'owner', 'Owner'
        ADMIN = 'admin', 'Academy admin'
        COACH = 'coach', 'Coach / teacher'
        STUDENT = 'student', 'Student'
        GUARDIAN = 'guardian', 'Parent / guardian'

    class Status(models.TextChoices):
        INVITED = 'invited', 'Invited'
        ACTIVE = 'active', 'Active'
        SUSPENDED = 'suspended', 'Suspended'

    # Roles that may see everyone in their academy.
    MANAGER_ROLES = (Role.OWNER, Role.ADMIN)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships'
    )
    # PROTECT: an academy cannot be deleted by accident while it still has members.
    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='memberships')
    # No default role: whoever adds a member must choose one.
    role = models.CharField(max_length=20, choices=Role.choices)
    # New memberships give no access until someone makes them active.
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INVITED)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = MembershipQuerySet.as_manager()

    class Meta:
        ordering = ['academy__name', 'user__email', 'role']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'academy', 'role'],
                name='unique_role_per_user_and_academy',
                violation_error_message='This person already has that role in this academy.',
            ),
        ]

    def __str__(self):
        return f'{self.user} - {self.get_role_display()} at {self.academy}'
