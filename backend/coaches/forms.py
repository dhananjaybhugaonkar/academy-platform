from django import forms
from django.core.files.uploadedfile import UploadedFile

from website.photos import safe_photo

from .models import CoachProfile


class ProfileForm(forms.ModelForm):
    name = forms.CharField(label='my name', max_length=150)

    class Meta:
        model = CoachProfile
        fields = ('name', 'about', 'photo')
        widgets = {
            'about': forms.Textarea(attrs={'rows': 4}),
            'photo': forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
        }
        help_texts = {
            'about': 'For example how long you have taught, and what you like to teach.',
            'photo': 'A JPG, PNG or WebP photo. Leave empty to keep the one you have.',
        }

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        return safe_photo(photo) if isinstance(photo, UploadedFile) else photo

    def save(self, commit=True):
        user = self.instance.membership.user
        user.first_name, user.last_name = self.cleaned_data['name'], ''
        user.save(update_fields=['first_name', 'last_name'])
        return super().save(commit)
