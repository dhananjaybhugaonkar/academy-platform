from datetime import timedelta

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from academies.models import Academy, Membership
from courses.models import Course
from families.models import Student
from meetings.models import OnlineMeeting


class GroupQuerySet(models.QuerySet):
    def run_by(self, user):
        """Owners and admins see every group of their academy. Coaches see only their own."""
        if not user.is_authenticated:
            return self.none()
        coaching = Membership.objects.filter(
            user=user, role=Membership.Role.COACH, status=Membership.Status.ACTIVE
        )
        return self.filter(
            models.Q(academy__in=Academy.objects.managed_by(user)) | models.Q(coach__in=coaching)
        )


class Group(models.Model):
    """Students who learn together with one coach. Some academies call this a batch."""

    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='groups')
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='groups')
    name = models.CharField('group name', max_length=100)
    coach = models.ForeignKey(
        Membership, on_delete=models.SET_NULL, null=True, blank=True, related_name='groups'
    )
    meeting_url = models.URLField('online class link', blank=True)
    students = models.ManyToManyField(Student, blank=True, related_name='groups')
    is_active = models.BooleanField('running now', default=True)

    objects = GroupQuerySet.as_manager()

    class Meta:
        ordering = ['-is_active', 'name']

    def __str__(self):
        return self.name


LONGEST_CLASS = 480  # Minutes


class ClassSessionQuerySet(models.QuerySet):
    def coming_up(self, limit):
        """The next classes. A class stays here until it ends, so latecomers can still join."""
        now = timezone.now()
        recent = self.filter(starts_at__gt=now - timedelta(minutes=LONGEST_CLASS))
        return [item for item in recent.order_by('starts_at') if item.ends_at > now][:limit]


class ClassSession(models.Model):
    """One class on one day."""

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='sessions')
    starts_at = models.DateTimeField('date and time')
    minutes = models.PositiveSmallIntegerField(
        'length in minutes',
        default=60,
        validators=[MinValueValidator(10), MaxValueValidator(LONGEST_CLASS)],
    )
    topic = models.CharField(max_length=150, blank=True)
    note = models.TextField(
        'note for the families in this group',
        max_length=1000,
        blank=True,
        help_text='Every family in the group sees this, so do not write about one child.',
    )
    # How people join online: a meeting this website made, or a link the coach pasted.
    meeting = models.ForeignKey(
        OnlineMeeting, on_delete=models.SET_NULL, null=True, blank=True, related_name='sessions'
    )
    occurrence_id = models.CharField(max_length=255, blank=True)  # This week in a series.
    link = models.URLField('class link', max_length=1000, blank=True)

    objects = ClassSessionQuerySet.as_manager()

    class Meta:
        ordering = ['starts_at']

    def __str__(self):
        return f'{self.group} class {self.pk}'

    @property
    def ends_at(self):
        return self.starts_at + timedelta(minutes=self.minutes)

    @property
    def has_started(self):
        return self.starts_at <= timezone.now()

    @property
    def has_ended(self):
        return self.ends_at <= timezone.now()

    @property
    def join_url(self):
        """The link students use. Empty when nobody has added one yet."""
        return self.meeting.join_url if self.meeting else self.link or self.group.meeting_url

    @property
    def place(self):
        if self.meeting:
            return self.meeting.get_service_display()
        return 'Online link' if self.join_url else 'No link yet'


class Attendance(models.Model):
    session = models.ForeignKey(ClassSession, on_delete=models.CASCADE, related_name='attendance')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance')
    present = models.BooleanField()

    class Meta:
        verbose_name_plural = 'attendance'
        constraints = [
            models.UniqueConstraint(
                fields=['session', 'student'], name='one_attendance_per_student_and_class'
            )
        ]


class Homework(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='homework')
    title = models.CharField(max_length=150)
    instructions = models.TextField(max_length=3000, blank=True)
    link = models.URLField('link to the exercise', blank=True)
    due_on = models.DateField('finish by', null=True, blank=True)

    class Meta:
        ordering = ['-pk']
        verbose_name_plural = 'homework'

    def __str__(self):
        return self.title


class Submission(models.Model):
    """One student's answer to one homework, and the coach's score."""

    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='submissions')
    answer = models.TextField('your answer', max_length=4000, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(
        'score out of 10', null=True, blank=True, validators=[MaxValueValidator(10)]
    )
    feedback = models.TextField('message to the student', max_length=1000, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['homework', 'student'], name='one_submission_per_student_and_homework'
            )
        ]

    @property
    def status(self):
        if self.score is not None:
            return f'{self.score} / 10'
        return 'Waiting for the coach' if self.submitted_at else 'To do'
