from django import forms

from academies.models import Membership

from .models import DemoRequest


class BookingForm(forms.ModelForm):
    """The public form. It lists only the fields a parent may fill in."""

    # People never see this box. Spam robots tend to fill in every box they find.
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}),
    )

    class Meta:
        model = DemoRequest
        fields = ('parent_name', 'email', 'phone', 'level', 'preferred_times')
        widgets = {
            'parent_name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'phone': forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}),
        }

    @property
    def is_spam(self):
        return bool(self.data.get('website'))


class CoachChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, membership):
        return membership.user.get_full_name() or membership.user.email


class ManageForm(forms.ModelForm):
    """The owner's form for one request."""

    coach = CoachChoiceField(queryset=Membership.objects.none(), required=False)

    class Meta:
        model = DemoRequest
        fields = ('status', 'coach', 'demo_time', 'notes')
        widgets = {
            'demo_time': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}
            ),
            'notes': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only active coaches from this same academy can be chosen.
        self.fields['coach'].queryset = Membership.objects.filter(
            academy=self.instance.academy,
            role=Membership.Role.COACH,
            status=Membership.Status.ACTIVE,
        ).select_related('user')
        self.fields['demo_time'].help_text = f'Time zone: {self.instance.academy.time_zone}'

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('status') == DemoRequest.Status.BOOKED:
            for field, message in (
                ('coach', 'Choose a coach before marking the demo as booked.'),
                ('demo_time', 'Choose a date and time before marking the demo as booked.'),
            ):
                if not cleaned.get(field) and field not in self.errors:
                    self.add_error(field, message)
        return cleaned
