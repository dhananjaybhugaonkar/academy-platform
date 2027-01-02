from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from academies.models import Academy

from .parts import ICONS, KINDS, NEED_PERMISSION


color_code = RegexValidator(r'^#[0-9A-Fa-f]{6}\Z', 'Enter a color like #F2A72E.')


def kind_choices():
    return [(key, kind.name) for key, kind in KINDS.items()]


def icon_choices():
    return ICONS


class WebsiteContent(models.Model):
    """The words, photos and links that an academy has once on its public website.

    The name, the web name, the main color and the time zone are on the academy itself.
    """

    academy = models.OneToOneField(Academy, on_delete=models.CASCADE, related_name='website')
    # Name and colors
    logo = models.ImageField('logo', upload_to='website/', blank=True)
    accent_color = models.CharField('second color', max_length=7, blank=True, validators=[color_code])
    # Top of the home page
    badge = models.CharField('small line above the headline', max_length=80, blank=True)
    headline = models.CharField('headline', max_length=60, blank=True)
    headline_end = models.CharField('end of the headline, in gold', max_length=60, blank=True)
    tagline = models.CharField('line under the headline', max_length=160, blank=True)
    changing_words = models.TextField('words that take turns', max_length=200, blank=True)
    home_photo = models.ImageField('big photo', upload_to='website/', blank=True)
    photo_name = models.CharField('name on the photo', max_length=80, blank=True)
    photo_line = models.CharField('line under that name', max_length=120, blank=True)
    # About the academy and its owner
    about = models.TextField('about the academy', max_length=2000, blank=True)
    owner_name = models.CharField('your name', max_length=100, blank=True)
    owner_role = models.CharField('your role', max_length=100, blank=True)
    owner_bio = models.TextField('about you', max_length=600, blank=True)
    owner_photo = models.ImageField('your photo', upload_to='website/', blank=True)
    # Contact
    email = models.EmailField('public email address', blank=True)
    phone = models.CharField('public phone number', max_length=30, blank=True)
    whatsapp = models.CharField(
        'WhatsApp number',
        max_length=20,
        blank=True,
        validators=[RegexValidator(r'^\+[0-9][0-9 ()\-]{6,18}\Z', 'Start with + and the country code.')],
    )
    address = models.CharField('address', max_length=200, blank=True)
    google_url = models.URLField('your page on Google', max_length=500, blank=True)
    instagram_url = models.URLField('Instagram', max_length=300, blank=True)
    youtube_url = models.URLField('YouTube', max_length=300, blank=True)
    facebook_url = models.URLField('Facebook', max_length=300, blank=True)
    # Shop
    amazon_tag = models.CharField(
        'Amazon tracking ID',
        max_length=40,
        blank=True,
        validators=[RegexValidator(r'^[A-Za-z0-9_\-]+\Z', 'Copy the ID exactly, for example myacademy-20.')],
    )
    # Only what differs from the usual: see PARTS and TITLES in parts.py.
    hidden_parts = models.JSONField('parts that are switched off', default=list, blank=True)
    titles = models.JSONField('own headings', default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'website content'

    def __str__(self):
        return f'Website of {self.academy}'


class ItemQuerySet(models.QuerySet):
    def public(self):
        """Only what visitors may see: switched on, and with permission where it is needed."""
        allowed = self.filter(is_shown=True).exclude(kind__in=NEED_PERMISSION, has_permission=False)
        return allowed.exclude(kind='photo', photo='')


class Item(models.Model):
    """One thing in a list on the website: a review, a photo, a person, a question and so on.

    parts.py says which boxes each kind uses, and what they are called for the owner.
    """

    academy = models.ForeignKey(Academy, on_delete=models.CASCADE, related_name='website_items')
    kind = models.CharField(max_length=20, choices=kind_choices)
    icon = models.CharField(max_length=30, choices=icon_choices, blank=True)
    title = models.CharField(max_length=150, blank=True)
    subtitle = models.CharField(max_length=150, blank=True)
    text = models.TextField(max_length=2000, blank=True)
    stars = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    link = models.URLField(max_length=600, blank=True)
    photo = models.ImageField(upload_to='website/', blank=True)
    has_permission = models.BooleanField(default=False)
    is_shown = models.BooleanField('show on the website', default=True)
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ItemQuerySet.as_manager()

    class Meta:
        ordering = ['position', 'pk']
        verbose_name = 'website item'

    def __str__(self):
        return f'{KINDS[self.kind].one} {self.pk}: {self.title}'


class ContactMessage(models.Model):
    """A visitor wrote to an academy. This holds private contact details."""

    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='messages')
    name = models.CharField('your name', max_length=100)
    email = models.EmailField('email address')
    phone = models.CharField(
        'phone number',
        max_length=20,
        blank=True,
        validators=[RegexValidator(r'^\+?[0-9][0-9 ()\-]{6,18}\Z', 'Enter a valid phone number.')],
    )
    text = models.TextField('your message', max_length=1500)
    is_answered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_answered', '-created_at']

    def __str__(self):
        return f'Message {self.pk} to {self.academy}'
