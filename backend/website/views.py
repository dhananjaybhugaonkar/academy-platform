from django.contrib import messages
from django.shortcuts import redirect, render
from django.templatetags.static import static

from academies.access import MANAGERS, academy_page
from pages.sample_data import ACADEMY, OWNER

from .forms import WebsiteForm
from .models import WebsiteContent

PHOTO_FIELDS = ('home_photo', 'owner_photo')


@academy_page(MANAGERS)
def edit(request, academy):
    content = WebsiteContent.objects.filter(academy=academy).first()
    if content is None:
        content = WebsiteContent(academy=academy)
        if academy.slug == ACADEMY['slug']:
            content.tagline, content.owner_name = ACADEMY['tagline'], OWNER['name']
    photos = {
        'home_photo': content.home_photo.url if content.home_photo else static(ACADEMY['photo']),
        'owner_photo': content.owner_photo.url if content.owner_photo else static(OWNER['photo']),
    }
    old_files = {name: getattr(content, name).name for name in PHOTO_FIELDS}

    if request.method == 'POST':
        form = WebsiteForm(request.POST, request.FILES, instance=content)
        if form.is_valid():
            content = form.save()
            for name, old in old_files.items():
                photo = getattr(content, name)
                if old and photo.name != old:
                    photo.storage.delete(old)  # A replaced photo should not stay online.
            messages.success(request, 'Saved. Your public website shows the changes now.')
            return redirect('website:edit', academy_pk=academy.pk)
    else:
        form = WebsiteForm(instance=content)
    return render(
        request, 'website/edit.html', {'academy': academy, 'form': form, 'photos': photos}
    )
