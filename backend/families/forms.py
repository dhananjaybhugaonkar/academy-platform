from django import forms
from django.contrib.auth import get_user_model

from .models import Family, Student


class FamilyForm(forms.ModelForm):
    class Meta:
        model = Family
        fields = ('parent_name', 'email', 'phone', 'notes')
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.membership_id:
            # This email is now how they sign in, so it cannot change here.
            self.fields['email'].disabled = True
            self.fields['email'].help_text = 'The family signs in with this email.'

    def clean_email(self):
        email = get_user_model().clean_email(self.cleaned_data['email'])
        others = Family.objects.filter(academy=self.instance.academy, email=email)
        if others.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another family here already uses this email.')
        return email


class NewFamilyForm(FamilyForm):
    child_name = forms.CharField(
        label="child's name", max_length=100, help_text='You can add more children afterwards.'
    )

    field_order = ('parent_name', 'child_name', 'email', 'phone', 'notes')


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ('name', 'notes', 'is_active')
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}
