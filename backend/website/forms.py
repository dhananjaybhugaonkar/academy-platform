from django import forms
from django.core.files.uploadedfile import UploadedFile

from .models import WebsiteContent
from .photos import safe_photo

PHOTO = forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'})


class WebsiteForm(forms.ModelForm):
    class Meta:
        model = WebsiteContent
        fields = (
            'tagline', 'about', 'owner_name', 'owner_bio', 'home_photo', 'owner_photo',
            'email', 'phone',
        )
        widgets = {
            'about': forms.Textarea(attrs={'rows': 6}),
            'owner_bio': forms.Textarea(attrs={'rows': 3}),
            'home_photo': PHOTO,
            'owner_photo': PHOTO,
        }
        help_texts = {
            'about': 'Say how the academy started, who you teach and what happens in a class.',
            'owner_bio': 'One or two lines are enough.',
            'home_photo': 'A JPG, PNG or WebP photo. Leave empty to keep the one you have.',
            'owner_photo': 'Leave empty to keep the one you have.',
            'email': 'Everyone can see this at the bottom of the website.',
            'phone': 'Everyone can see this at the bottom of the website.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            # The preview on the page uses this name to know which part to change.
            field.widget.attrs['data-shows'] = f'preview-{name}'

    def clean_photo(self, name):
        photo = self.cleaned_data.get(name)
        return safe_photo(photo) if isinstance(photo, UploadedFile) else photo

    def clean_home_photo(self):
        return self.clean_photo('home_photo')

    def clean_owner_photo(self):
        return self.clean_photo('owner_photo')
