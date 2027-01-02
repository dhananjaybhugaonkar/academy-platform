"""The public pages of an academy. Anyone may open them."""

from django.conf import settings
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin

from academies.access import visit_academy
from academies.models import Academy

from .emails import email_managers
from .forms import ContactForm
from .shop import is_amazon, with_tag
from .site import Site


# An owner without any reviews sees this card in a box that only they can see.
EXAMPLE_REVIEW = {
    'title': 'Name of the parent', 'subtitle': 'Google review, month and year', 'stars': 5,
    'text': 'This is only an example. Here visitors will read the real words of a parent.',
}


def can_edit(request, academy):
    """Owners and admins see small "Edit" links on their own website."""
    return Academy.objects.managed_by(request.user).filter(pk=academy.pk).exists()


@xframe_options_sameorigin  # The editor shows this page next to the form.
def home(request):
    """The website of the main academy, at the address without anything after it."""
    if not Academy.objects.filter(slug=settings.MAIN_ACADEMY).exists():
        return render(request, 'website/not_ready.html')
    return show_home(request, settings.MAIN_ACADEMY)


@xframe_options_sameorigin
def academy_home(request, slug):
    if slug == settings.MAIN_ACADEMY:
        return redirect('website:home')
    return show_home(request, slug)


def show_home(request, slug):
    academy = visit_academy(request, slug)
    return render(
        request,
        'website/home.html',
        {
            'academy': academy, 'can_edit': can_edit(request, academy), 'example_review': EXAMPLE_REVIEW,
        },
    )


def photos(request, slug):
    academy = visit_academy(request, slug)
    if not Site(academy).show['photos']:
        raise Http404
    return render(
        request, 'website/photos.html', {'academy': academy, 'can_edit': can_edit(request, academy)}
    )


def shop(request, slug):
    academy = visit_academy(request, slug)
    site = Site(academy)
    if not site.show['shop']:
        raise Http404
    products = [
        (item, with_tag(item.link, site.content.amazon_tag)) for item in site.items['product']
    ]
    return render(
        request,
        'website/shop.html',
        {
            'academy': academy,
            'can_edit': can_edit(request, academy),
            'products': products,
            # Amazon asks for this sentence when the academy can earn from the links.
            'earns': any(is_amazon(link) and 'tag=' in link for _, link in products),
        },
    )


def contact(request, slug):
    academy = visit_academy(request, slug)
    form = ContactForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        if form.is_spam:
            return redirect('website:contact_thanks', slug=slug)  # Save nothing, and do not say why.
        if form.is_valid():
            form.instance.academy = academy
            email_managers(request, form.save())
            return redirect('website:contact_thanks', slug=slug)
    return render(
        request,
        'website/contact.html',
        {'academy': academy, 'form': form, 'can_edit': can_edit(request, academy)},
    )


def contact_thanks(request, slug):
    return render(request, 'website/thanks.html', {'academy': visit_academy(request, slug)})
