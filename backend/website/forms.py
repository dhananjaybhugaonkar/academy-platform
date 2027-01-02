from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import models
from django.utils.html import format_html

from academies.forms import time_zones
from pages.templatetags.look import icon

from .models import ContactMessage, Item, WebsiteContent, color_code
from .parts import FORMS, ICONS, KINDS, PARTS, TITLES
from .photos import safe_photo
from .site import ACCENT, MAIN, safe_color

PHOTO_TYPES = 'image/jpeg,image/png,image/webp'
MOST_PHOTOS = 20  # In one go.


class PhotoInput(forms.ClearableFileInput):
    """Shows the photo that is there now, a tick to remove it, and a button to choose another."""

    def render(self, name, value, attrs=None, renderer=None):
        attrs = self.build_attrs(self.attrs, {**(attrs or {}), 'accept': PHOTO_TYPES})
        attrs.pop('required', None)
        box = forms.FileInput().render(name, None, attrs, renderer)
        if not self.is_initial(value):
            return box
        remove = '' if self.is_required else format_html(
            '<label class="tick"><input type="checkbox" name="{}"> Remove this photo</label>',
            self.clear_checkbox_name(name),
        )
        return format_html('<img class="now" src="{}" alt="The photo now">{}{}', value.url, box, remove)


def box_for(db_field, **options):
    """Makes the form box for one field of the database."""
    if isinstance(db_field, models.ImageField):
        options['widget'] = PhotoInput
    elif isinstance(db_field, models.URLField):
        options['assume_scheme'] = 'https'
    elif isinstance(db_field, models.TextField):
        options['widget'] = forms.Textarea(attrs={'rows': 5})
    return db_field.formfield(**options)


class PhotoForm(forms.ModelForm):
    """Cleans every uploaded photo, and deletes a photo that was replaced or removed."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.photos = [name for name, box in self.fields.items() if isinstance(box, forms.ImageField)]
        self.old_photos = {name: getattr(self.instance, name).name for name in self.photos}

    def clean(self):
        cleaned = super().clean()
        for name in self.photos:
            if isinstance(cleaned.get(name), UploadedFile):
                try:
                    cleaned[name] = safe_photo(cleaned[name])
                except ValidationError as error:
                    self.add_error(name, error)
        return cleaned

    def save(self, commit=True):
        saved = super().save(commit)
        for name, old in self.old_photos.items():
            photo = getattr(saved, name)
            if old and photo.name != old:
                photo.storage.delete(old)  # A replaced photo should not stay online.
        return saved


class ContentForm(PhotoForm):
    """One page of the editor. FORMS in parts.py says which boxes it has."""

    class Meta:
        model = WebsiteContent
        fields = [name for form in FORMS.values() for name in form.boxes]
        formfield_callback = box_for
        help_texts = {
            'badge': 'For example the words of your motto. Leave empty to hide it.',
            'tagline': 'Write ___ (three low lines) where the words below should take turns.',
            'changing_words': 'One word per line.',
            'home_photo': 'A JPG, PNG or WebP photo. A person in the middle looks best, because it gets a round shape.',
            'about': 'Say how the academy started, who you teach and what happens in a class.',
            'owner_role': 'For example: Owner and head coach.',
            'owner_bio': 'One or two lines are enough.',
            'whatsapp': 'With + and the country code. Parents then see a green WhatsApp button.',
            'google_url': 'Parents can then read all your reviews there. On your Google page, click Share and copy the link.',
            'amazon_tag': 'From Amazon Associates. It is added to every Amazon link in your shop.',
        }

    def __init__(self, *args, part, **kwargs):
        super().__init__(*args, **kwargs)
        wanted = self.boxes(part)
        self.fields = {name: self.fields[name] for name in wanted}
        self.photos = [name for name in self.photos if name in wanted]
        for name, box in self.fields.items():
            box.widget.attrs['data-shows'] = name  # The preview changes this while you type.

    def boxes(self, part):
        return FORMS[part].boxes


def readable(color, words, text):
    """Refuses a color on which these words are hard to read. It uses the rule of the WCAG standard."""

    def light(value):
        parts = [int(value[place:place + 2], 16) / 255 for place in (1, 3, 5)]
        red, green, blue = (
            part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
        )
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    low, high = sorted((light(color), light(words)))
    if (high + 0.05) / (low + 0.05) < 4.5:
        raise ValidationError(text)


class ColorField(forms.CharField):
    widget = forms.ColorInput
    default_validators = [color_code]


class LookForm(ContentForm):
    """The name and colors. Some of these belong to the academy itself."""

    name = forms.CharField(label='name of the academy', max_length=200)
    brand_color = ColorField(
        label='main color',
        help_text='For the top of the page, headings and the bottom bar. White words must be readable on it.',
    )
    accent_color = ColorField(
        label='second color', help_text='For buttons and small lines. Dark words must be readable on it.',
    )
    time_zone = forms.ChoiceField(
        label='time zone', help_text='All class times on your website use this.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, part='look', **kwargs)
        academy = self.instance.academy
        self.fields['time_zone'].choices = time_zones(first=academy.time_zone)
        self.initial.update(
            name=academy.name,
            brand_color=safe_color(academy.brand_color, MAIN),
            accent_color=safe_color(self.instance.accent_color, ACCENT),
            time_zone=academy.time_zone,
        )

    def boxes(self, part):
        return ('name', 'logo', 'brand_color', 'accent_color', 'time_zone')

    def clean_brand_color(self):
        color = self.cleaned_data['brand_color']
        readable(color, '#ffffff', 'Choose a darker main color, so white words stay readable on it.')
        return color

    def clean_accent_color(self):
        color = self.cleaned_data['accent_color']
        readable(color, '#1b2036', 'Choose a lighter second color, so dark words stay readable on it.')
        return color

    def save(self, commit=True):
        academy = self.instance.academy
        for name in ('name', 'brand_color', 'time_zone'):
            setattr(academy, name, self.cleaned_data[name])
        academy.save(update_fields=['name', 'brand_color', 'time_zone'])
        return super().save(commit)


class PartsForm(forms.ModelForm):
    """Switches parts of the website on and off."""

    shown = forms.MultipleChoiceField(
        label='show these parts', choices=PARTS, required=False, widget=forms.CheckboxSelectMultiple,
        help_text='A list without anything in it stays hidden until you add something.',
    )

    class Meta:
        model = WebsiteContent
        fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial['shown'] = [part for part, _ in PARTS if part not in self.instance.hidden_parts]

    def save(self, commit=True):
        shown = self.cleaned_data['shown']
        self.instance.hidden_parts = [part for part, _ in PARTS if part not in shown]
        return super().save(commit)


class TitlesForm(forms.ModelForm):
    """The heading above each part of the home page. An empty box brings back the usual words."""

    class Meta:
        model = WebsiteContent
        fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for part, usual in TITLES.items():
            self.fields[part] = forms.CharField(
                label=usual, max_length=80, required=False, initial=self.instance.titles.get(part, usual),
                widget=forms.TextInput(attrs={'data-shows': f'title-{part}'}),
            )

    def save(self, commit=True):
        self.instance.titles = {
            part: self.cleaned_data[part]
            for part, usual in TITLES.items() if self.cleaned_data[part] not in ('', usual)
        }
        return super().save(commit)


class ItemForm(PhotoForm):
    """One review, photo, person and so on. KINDS in parts.py says which boxes it has."""

    class Meta:
        model = Item
        fields = (
            'icon', 'title', 'subtitle', 'text', 'stars', 'link', 'photo', 'has_permission', 'is_shown',
        )
        formfield_callback = box_for

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        kind = KINDS[self.instance.kind]
        boxes = {}
        for name, words in kind.boxes.items():
            boxes[name] = self.fields[name]
            boxes[name].label = words
            boxes[name].help_text = kind.helps.get(name, '')
            boxes[name].required = boxes[name].widget.is_required = name not in kind.optional
        if 'icon' in boxes:
            choices = [(name, format_html('{}<span>{}</span>', icon(name), words)) for name, words in ICONS]
            boxes['icon'] = forms.ChoiceField(
                label=kind.boxes['icon'], choices=choices, initial='star',
                widget=forms.RadioSelect(attrs={'class': 'pictures'}),
            )
        if 'stars' in boxes:
            boxes['stars'] = forms.TypedChoiceField(
                label=kind.boxes['stars'], coerce=int, initial=5,
                choices=[(count, f'{count} star{"s" if count > 1 else ""}') for count in range(5, 0, -1)],
            )
        if kind.permission:
            boxes['has_permission'] = self.fields['has_permission']
            boxes['has_permission'].label = kind.permission
        boxes['is_shown'] = self.fields['is_shown']
        self.fields = boxes
        self.photos = [name for name in self.photos if name in boxes]

    def clean(self):
        cleaned = super().clean()
        if 'has_permission' in self.fields and cleaned.get('is_shown') and not cleaned.get('has_permission'):
            self.add_error(
                'has_permission', 'Visitors can see this only after you tick here. To save it for later, untick "Show on the website".'
            )
        return cleaned


class ManyPhotosInput(forms.FileInput):
    allow_multiple_selected = True


class ManyPhotosField(forms.FileField):
    widget = ManyPhotosInput(attrs={'accept': PHOTO_TYPES, 'multiple': True})

    def clean(self, data, initial=None):
        uploads = data if isinstance(data, (list, tuple)) else [data]
        if len(uploads) > MOST_PHOTOS:
            raise ValidationError(f'Choose at most {MOST_PHOTOS} photos at a time.')
        photos, problems = [], []
        for upload in uploads or [None]:  # No photo at all gives the usual "required" message.
            upload = super().clean(upload, initial)
            try:
                photos.append(safe_photo(upload))
            except ValidationError as error:
                problems.append(f'{upload.name}: {error.messages[0]}')
        if problems:
            raise ValidationError(problems)
        return photos


class ManyPhotosForm(forms.Form):
    photos = ManyPhotosField(
        label='photos', help_text=f'You can choose up to {MOST_PHOTOS} at once. JPG, PNG or WebP, each below 10 MB.',
    )
    has_permission = forms.BooleanField(
        label='Every adult in these photos, and a parent of every child in them, allowed us to show them.',
        error_messages={'required': 'Visitors can see photos only after you tick here.'},
    )


class ContactForm(forms.ModelForm):
    """The public form. It lists only the fields a visitor may fill in."""

    # People never see this box. Spam robots tend to fill in every box they find.
    website = forms.CharField(
        required=False, widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}),
    )

    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'phone', 'text')
        widgets = {
            'name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'phone': forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}),
            'text': forms.Textarea(attrs={'rows': 6}),
        }

    @property
    def is_spam(self):
        return bool(self.data.get('website'))
