"""Collects what the public website shows: the owner's saved words, or the sample ones."""

from django.templatetags.static import static

from academies.models import Academy
from website.models import WebsiteContent

from .sample_data import ACADEMY, OWNER


def get_site():
    site = {
        **ACADEMY,
        'is_sample': True,
        'photo_url': static(ACADEMY['photo']),
        'owner': {**OWNER, 'photo_url': static(OWNER['photo'])},
        'has_courses': False,
    }
    academy = Academy.objects.filter(slug=ACADEMY['slug']).first()
    if academy is None:
        return site
    site['has_courses'] = academy.courses.filter(is_published=True).exists()
    content = WebsiteContent.objects.filter(academy=academy).first()
    if content is None:
        return site
    # The owner has saved real words, so nothing made up is mixed in any more.
    site.update(
        is_sample=False,
        name=academy.name,
        tagline=content.tagline,
        about=[line for line in content.about.splitlines() if line.strip()],
        email=content.email,
        phone=content.phone,
    )
    site['owner'].update(name=content.owner_name, bio=content.owner_bio)
    if content.home_photo:
        site['photo_url'] = content.home_photo.url
    if content.owner_photo:
        site['owner']['photo_url'] = content.owner_photo.url
    return site
