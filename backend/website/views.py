"""The website editor. Only the owner and admins of an academy can open it."""

from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from academies.access import MANAGERS, academy_page

from .forms import ContentForm, ItemForm, LookForm, ManyPhotosForm, PartsForm, TitlesForm
from .models import Item, WebsiteContent
from .parts import FORMS, KINDS
from .starter import add_starter_texts

OWN_FORMS = {'look': LookForm, 'parts': PartsForm, 'titles': TitlesForm}
COLOR_PAIRS = [
    ('#2b3990', '#f2a72e', 'Blue and gold'),
    ('#14532d', '#f5b83d', 'Green and gold'),
    ('#6b21a8', '#f59e0b', 'Purple and orange'),
    ('#9f1239', '#fbbf24', 'Red and yellow'),
    ('#0f5f73', '#ff9f6b', 'Teal and coral'),
    ('#1f2937', '#e3aa24', 'Black and gold'),
    ('#7c3a12', '#f0c05a', 'Brown and sand'),
]


@academy_page(MANAGERS)
def start(request, academy):
    """Every part of the website that can be changed, as cards."""
    counts = {kind: [0, 0] for kind in KINDS}
    for item in academy.website_items.all():
        counts[item.kind][0] += 1
    for item in academy.website_items.public():
        counts[item.kind][1] += 1
    return render(
        request,
        'website/start.html',
        {
            'academy': academy,
            'forms': FORMS,
            'lists': [(key, kind, *counts[key]) for key, kind in KINDS.items()],
            'new_messages': academy.messages.filter(is_answered=False).count(),
            'is_empty': not WebsiteContent.objects.filter(academy=academy).exists()
            and not academy.website_items.exists(),
        },
    )


@require_POST
@academy_page(MANAGERS)
def starter_texts(request, academy):
    add_starter_texts(academy)
    messages.success(request, 'Your website has its first words now. Change them to fit your academy.')
    return redirect('website:editor', academy_pk=academy.pk)


@academy_page(MANAGERS)
def form_page(request, academy, part):
    if part not in FORMS:
        raise Http404
    content = WebsiteContent.objects.filter(academy=academy).first() or WebsiteContent(academy=academy)
    options = {} if part in OWN_FORMS else {'part': part}
    form = OWN_FORMS.get(part, ContentForm)(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=content,
        **options,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved. Your public website shows the changes now.')
        return redirect('website:form', academy_pk=academy.pk, part=part)
    return render(
        request,
        'website/form.html',
        {
            'academy': academy, 'form': form, 'part': FORMS[part], 'key': part,
            'color_pairs': COLOR_PAIRS,
        },
    )


# ----------------------------------------------------------------------------- Lists


def kind_or_404(key):
    if key not in KINDS:
        raise Http404
    return KINDS[key]


@academy_page(MANAGERS)
def item_list(request, academy, kind):
    return render(
        request,
        'website/items.html',
        {
            'academy': academy, 'key': kind, 'kind': kind_or_404(kind),
            'items': academy.website_items.filter(kind=kind),
        },
    )


@academy_page(MANAGERS)
def item_edit(request, academy, kind, pk=None):
    words = kind_or_404(kind)
    if pk is None:
        last = academy.website_items.filter(kind=kind).last()
        item = Item(academy=academy, kind=kind, position=last.position + 1 if last else 1)
    else:
        item = get_object_or_404(academy.website_items, kind=kind, pk=pk)
    form = ItemForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=item,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request, 'Saved. Visitors can see it now.' if item.is_shown else 'Saved. Visitors cannot see it yet.'
        )
        if request.POST.get('next') == 'another':
            return redirect('website:item_new', academy_pk=academy.pk, kind=kind)
        return redirect('website:items', academy_pk=academy.pk, kind=kind)
    return render(
        request,
        'website/item.html',
        {'academy': academy, 'key': kind, 'kind': words, 'item': item, 'form': form},
    )


@academy_page(MANAGERS)
def photos_add(request, academy):
    """Adds many photos in one go."""
    form = ManyPhotosForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
    )
    if request.method == 'POST' and form.is_valid():
        last = academy.website_items.filter(kind='photo').last()
        start = last.position if last else 0
        photos = form.cleaned_data['photos']
        for place, photo in enumerate(photos, start=start + 1):
            Item.objects.create(
                academy=academy, kind='photo', photo=photo, has_permission=True, position=place
            )
        messages.success(request, f'{len(photos)} photo{"s are" if len(photos) != 1 else " is"} on your website now.')
        return redirect('website:items', academy_pk=academy.pk, kind='photo')
    return render(
        request,
        'website/photos_add.html',
        {'academy': academy, 'form': form},
    )


@require_POST
@academy_page(MANAGERS)
def item_move(request, academy, kind, pk):
    """Changes places with the one before or after it."""
    with transaction.atomic():
        items = list(academy.website_items.select_for_update().filter(kind=kind))
        place = next((place for place, item in enumerate(items) if item.pk == pk), None)
        if place is None:
            raise Http404
        other = place - 1 if request.POST.get('way') == 'up' else place + 1
        if 0 <= other < len(items):
            items[place], items[other] = items[other], items[place]
        for position, item in enumerate(items, start=1):
            item.position = position
        Item.objects.bulk_update(items, ['position'])
    return redirect(reverse('website:items', args=[academy.pk, kind]) + f'#item-{pk}')


@require_POST
@academy_page(MANAGERS)
def item_delete(request, academy, kind, pk):
    item = get_object_or_404(academy.website_items, kind=kind, pk=pk)
    photo, storage = item.photo.name, item.photo.storage
    item.delete()
    if photo:
        storage.delete(photo)  # A deleted photo should not stay online.
    messages.success(request, f'The {KINDS[kind].one} is deleted.')
    return redirect('website:items', academy_pk=academy.pk, kind=kind)


# ----------------------------------------------------------------------------- Messages


@academy_page(MANAGERS)
def message_list(request, academy):
    return render(
        request, 'website/messages.html', {'academy': academy, 'people': academy.messages.all()[:200]}
    )


@require_POST
@academy_page(MANAGERS)
def message_change(request, academy, pk):
    message = get_object_or_404(academy.messages, pk=pk)
    if request.POST.get('action') == 'delete':
        message.delete()
        messages.success(request, 'The message is deleted.')
    else:
        message.is_answered = not message.is_answered
        message.save(update_fields=['is_answered'])
    return redirect('website:messages', academy_pk=academy.pk)
