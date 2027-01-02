from django.db import models

from academies.models import Academy, Membership


class FamilyQuerySet(models.QuerySet):
    def managed_by(self, user):
        """Only families of an academy that this person owns or manages."""
        return self.filter(academy__in=Academy.objects.managed_by(user))


class Family(models.Model):
    """A parent and their children. They share one account with the parent's email."""

    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='families')
    parent_name = models.CharField("parent's name", max_length=100)
    email = models.EmailField("parent's email address")
    phone = models.CharField('phone number', max_length=20, blank=True)
    notes = models.TextField('private notes', max_length=1000, blank=True)
    # Empty until the admin approves the family and sends the account link.
    membership = models.OneToOneField(
        Membership, on_delete=models.SET_NULL, null=True, blank=True, related_name='family'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = FamilyQuerySet.as_manager()

    class Meta:
        ordering = ['parent_name']
        verbose_name_plural = 'families'
        constraints = [
            models.UniqueConstraint(fields=['academy', 'email'], name='unique_family_per_academy')
        ]

    def __str__(self):
        return self.parent_name

    @property
    def account_status(self):
        if self.membership is None:
            return 'Waiting for your approval'
        if self.membership.status != Membership.Status.ACTIVE:
            return 'Access paused'
        if not self.membership.user.has_usable_password():
            return 'Link sent, no password chosen yet'
        return 'Account is active'


class StudentQuerySet(models.QuerySet):
    def of_parent(self, user):
        """Only this parent's own children, and only while their access is active."""
        if not user.is_authenticated:
            return self.none()
        return self.filter(
            is_active=True,
            family__membership__user=user,
            family__membership__role=Membership.Role.GUARDIAN,
            family__membership__status=Membership.Status.ACTIVE,
        )


class Student(models.Model):
    """One child. Keep only what classes need: these are children's details."""

    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='students')
    name = models.CharField("child's name", max_length=100)
    notes = models.TextField(
        'private notes', max_length=1000, blank=True, help_text='Only owners and admins see this.'
    )
    is_active = models.BooleanField('taking classes now', default=True)

    objects = StudentQuerySet.as_manager()

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
