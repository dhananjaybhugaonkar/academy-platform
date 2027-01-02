from django import forms
from django.db.models import Q

from academies.models import Membership
from demos.forms import CoachChoiceField
from families.models import Student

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
        help_text='For example your Zoom or Google Meet link. Only this group sees it.',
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


class NewSessionForm(SessionForm):
    weeks = forms.IntegerField(
        label='repeat for how many weeks',
        min_value=1,
        max_value=26,
        initial=1,
        help_text='1 adds one class. 8 adds the same class every week for 8 weeks.',
    )

    class Meta(SessionForm.Meta):
        fields = ('starts_at', 'minutes', 'topic')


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
