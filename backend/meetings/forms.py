from django import forms

from .models import ZoomHost


class ZoomForm(forms.Form):
    """The three codes from the owner's own Zoom app."""

    account_id = forms.CharField(label='account ID', max_length=100)
    client_id = forms.CharField(label='client ID', max_length=100)
    client_secret = forms.CharField(
        label='client secret',
        max_length=200,
        widget=forms.PasswordInput(attrs={'autocomplete': 'off'}),
        help_text='We lock this before saving it, and never show it again.',
    )


class ZoomHostForm(forms.ModelForm):
    class Meta:
        model = ZoomHost
        fields = ('email',)
