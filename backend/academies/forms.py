from zoneinfo import available_timezones

from django import forms

from .models import Academy


def time_zones(first=''):
    """The choices for a list of time zones, such as "America/New York"."""
    zones = sorted(zone for zone in available_timezones() if '/' in zone and not zone.startswith('Etc/'))
    return [(zone, zone.replace('_', ' ')) for zone in dict.fromkeys([first, *zones]) if zone]


class CoachForm(forms.Form):
    name = forms.CharField(label="coach's name", max_length=150)
    email = forms.EmailField(label="coach's email address")


class NewAcademyForm(forms.ModelForm):
    """For the people who run this platform: a new customer with their own website."""

    owner_name = forms.CharField(label="owner's name", max_length=150)
    owner_email = forms.EmailField(
        label="owner's email address", help_text='They get an email with a link to choose their own password.'
    )
    time_zone = forms.ChoiceField(label='time zone')
    with_courses = forms.BooleanField(
        label='Add five chess courses with empty fees. The owner can change them.', required=False, initial=True
    )

    class Meta:
        model = Academy
        fields = ('name', 'slug', 'owner_name', 'owner_email', 'time_zone', 'with_courses')
        labels = {'name': 'name of the academy'}
        help_texts = {'slug': 'The last part of their web address, for example knight-school. Small letters and dashes.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = True
        self.fields['time_zone'].choices = [('', 'Choose one'), *time_zones()]

    def clean_slug(self):
        return self.cleaned_data['slug'].lower()
