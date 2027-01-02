from datetime import timedelta

from django import forms
from django.db.models import Q
from django.utils import dateformat, timezone

from academies.models import Membership
from demos.forms import CoachChoiceField
from families.models import Student
from meetings.rooms import services_for

from .models import ClassSession, Group, Homework, Submission


class StudentChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, student):
        return f'{student.name} (parent: {student.family.parent_name})'


class GroupForm(forms.ModelForm):
    """The choices come only from the group's own academy."""

    coach = CoachChoiceField(queryset=Membership.objects.none(), required=False)
    students = StudentChoiceField(
        queryset=Student.objects.none(), required=False, widget=forms.CheckboxSelectMultiple
    )
    meeting_url = forms.URLField(
        label='online class link',
        required=False,
        max_length=200,
        assume_scheme='https',
        help_text='Optional. Used for classes that have no link of their own.',
    )

    class Meta:
        model = Group
        fields = ('name', 'course', 'coach', 'meeting_url', 'students', 'is_active')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        academy = self.instance.academy
        self.fields['course'].queryset = academy.courses.all()
        self.fields['coach'].queryset = academy.memberships.filter(
            role=Membership.Role.COACH, status=Membership.Status.ACTIVE
        ).select_related('user')
        already_here = Q(groups=self.instance) if self.instance.pk else Q()
        self.fields['students'].queryset = (
            Student.objects.filter(Q(is_active=True) | already_here, family__academy=academy)
            .select_related('family')
            .distinct()
        )


class SessionForm(forms.ModelForm):
    class Meta:
        model = ClassSession
        fields = ('starts_at', 'minutes', 'topic', 'note')
        widgets = {
            'starts_at': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}
            ),
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['starts_at'].help_text = (
            f'Time zone: {self.instance.group.academy.time_zone}'
        )


OWN_LINK = 'own'


class OnlineChoice:
    """Adds the question "how do people join online?" to a form."""

    def add_online_choice(self, group):
        self.group = group
        services = [
            (service.value, f'{service.label}: make a new link') for service in services_for(group.coach)
        ]
        self.fields['where'] = forms.ChoiceField(
            label='online class',
            choices=[*services, (OWN_LINK, 'Use the link in the box below')],
            initial=services[0][0] if services else OWN_LINK,
            widget=forms.RadioSelect,
        )
        self.fields['link'] = forms.URLField(
            label='class link',
            required=False,
            max_length=1000,
            assume_scheme='https',
            initial=group.meeting_url,
            help_text='Only for your own link, for example one you made in Zoom. '
            'You can also add it later.',
        )

    @property
    def own_link(self):
        """Empty when it is the group's link, so a later change of that link still counts."""
        link = self.cleaned_data['link']
        return '' if link == self.group.meeting_url else link


class OnlineForm(OnlineChoice, forms.Form):
    """Changes how people join one class."""

    def __init__(self, *args, group, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_online_choice(group)


class NewSessionForm(OnlineChoice, SessionForm):
    weeks = forms.IntegerField(
        label='repeat for how many weeks',
        min_value=1,
        max_value=26,
        initial=1,
        help_text='1 adds one class. 8 adds the same class every week for 8 weeks.',
    )

    class Meta(SessionForm.Meta):
        fields = ('starts_at', 'minutes', 'topic')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_online_choice(self.instance.group)

    def clean(self):
        cleaned = super().clean()
        starts_at, weeks, where = (cleaned.get(name) for name in ('starts_at', 'weeks', 'where'))
        if not (starts_at and weeks and where):
            return cleaned
        if where != OWN_LINK and starts_at <= timezone.now():
            self.add_error('starts_at', 'Choose a time in the future to make a new link.')
        # Adds whole weeks on the local clock, so 5 PM stays 5 PM when the clocks change.
        local = timezone.localtime(starts_at).replace(tzinfo=None)
        times = [timezone.make_aware(local + timedelta(weeks=week)) for week in range(weeks)]
        # Saving the same class a second time by accident must not add it again.
        taken = self.group.sessions.filter(starts_at__in=times).first()
        if taken:
            day = dateformat.format(timezone.localtime(taken.starts_at), 'D, M j')
            self.add_error('starts_at', f'This group already has a class at this time on {day}.')
        cleaned['times'] = times
        return cleaned


class HomeworkForm(forms.ModelForm):
    link = forms.URLField(
        label='link to the exercise',
        required=False,
        max_length=200,
        assume_scheme='https',
        help_text='For example a Lichess study. You can leave it empty.',
    )

    class Meta:
        model = Homework
        fields = ('title', 'instructions', 'link', 'due_on')
        widgets = {
            'instructions': forms.Textarea(attrs={'rows': 5}),
            'due_on': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }


class AnswerForm(forms.ModelForm):
    """What the family fills in."""

    answer = forms.CharField(
        label='your answer', max_length=4000, widget=forms.Textarea(attrs={'rows': 6})
    )

    class Meta:
        model = Submission
        fields = ('answer',)


class ScoreForm(forms.ModelForm):
    """What the coach fills in."""

    class Meta:
        model = Submission
        fields = ('score', 'feedback')
        widgets = {'feedback': forms.Textarea(attrs={'rows': 3})}
