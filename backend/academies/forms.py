from django import forms


class CoachForm(forms.Form):
    name = forms.CharField(label="coach's name", max_length=150)
    email = forms.EmailField(label="coach's email address")
