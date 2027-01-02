"""Collects what the public pages show about one academy."""

import re
from functools import cached_property

from django.conf import settings
from django.urls import reverse

from academies.models import Academy

from .models import WebsiteContent
from .parts import KINDS, PARTS, TITLES

MAIN, ACCENT = '#2b3990', '#f2a72e'  # The colors of an academy that has not chosen any.
PIECES = ('wp', 'wn', 'wb', 'wr', 'wq', 'wk')  # Each next course gets a stronger chess piece.


def academy_of(request):
    """Whose name and colors belong on this page."""
    academy = getattr(request, 'academy', None)
    if academy is not None:
        return academy
    # Shared pages, such as the chess board, keep the academy whose website you came from.
    slug = request.session.get('site', settings.MAIN_ACADEMY)
    return Academy.objects.filter(slug=slug).first()


def safe_color(value, usual):
    return value if re.fullmatch(r'#[0-9A-Fa-f]{6}', value or '') else usual


class Site:
    """Works without an academy too, for a website that is not set up yet."""

    def __init__(self, academy=None):
        self.academy = academy
        content = WebsiteContent.objects.filter(academy=academy).first() if academy else None
        self.content = content or WebsiteContent()
        self.name = academy.name if academy else 'Academy Platform'
        self.slug = academy.slug if academy else None
        self.main = safe_color(academy.brand_color if academy else '', MAIN)
        self.accent = safe_color(self.content.accent_color, ACCENT)
        self.show = {part: part not in self.content.hidden_parts for part, _ in PARTS}
        self.titles = {**TITLES, **self.content.titles}

    @property
    def home_url(self):
        if self.slug and self.slug != settings.MAIN_ACADEMY:
            return reverse('website:academy_home', args=[self.slug])
        return reverse('website:home')

    @cached_property
    def has_shop(self):
        if not self.slug or not self.show['shop']:
            return False
        return self.academy.website_items.public().filter(kind='product').exists()

    @cached_property
    def courses(self):
        """The courses on the website, each with its picture."""
        if not self.slug or not self.show['courses']:
            return []
        return [
            (course, PIECES[min(place, 5)] if course.subject.lower() == 'chess' else '')
            for place, course in enumerate(self.academy.courses.filter(is_published=True))
        ]

    @cached_property
    def items(self):
        """Everything from the lists that visitors may see, such as items['review']."""
        lists = {kind: [] for kind in KINDS}
        if self.academy:
            for item in self.academy.website_items.public():
                lists[item.kind].append(item)
        return lists

    @property
    def line(self):
        """The line under the headline. Its "___" is the place for the words that take turns."""
        before, *after = re.split(r'_{2,}', self.content.tagline, maxsplit=1)
        words = [word.strip() for word in self.content.changing_words.splitlines() if word.strip()]
        return {'before': before, 'words': words if after else [], 'after': ''.join(after)}

    @property
    def whatsapp_url(self):
        digits = re.sub(r'\D', '', self.content.whatsapp)
        return f'https://wa.me/{digits}' if digits else ''

    @property
    def phone_url(self):
        return 'tel:' + re.sub(r'[^\d+]', '', self.content.phone)

    @property
    def social(self):
        links = [
            ('google', 'Google', self.content.google_url),
            ('instagram', 'Instagram', self.content.instagram_url),
            ('youtube', 'YouTube', self.content.youtube_url),
            ('facebook', 'Facebook', self.content.facebook_url),
        ]
        return [(icon, name, url) for icon, name, url in links if url]
