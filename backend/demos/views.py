from zoneinfo import ZoneInfo

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from academies.access import visit_academy
from academies.models import Academy

from .emails import email_managers
from .forms import BookingForm, ManageForm
from .models import DemoRequest


def book(request, slug):
    """Public page: anyone can ask for a free demo class."""
    academy = visit_academy(request, slug)
    form = BookingForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        if form.is_spam:
            return redirect('demos:thanks', slug=slug)  # Save nothing, and do not say why.
        if form.is_valid():
            form.instance.academy = academy
            email_managers(request, form.save())
            return redirect('demos:thanks', slug=slug)
    return render(request, 'demos/book.html', {'academy': academy, 'form': form})


def thanks(request, slug):
    return render(request, 'demos/thanks.html', {'academy': visit_academy(request, slug)})


@login_required
def request_list(request, academy_pk):
    """Private page: only this academy's owner and admins can open it."""
    academy = get_object_or_404(Academy.objects.managed_by(request.user), pk=academy_pk)
    request.academy = academy
    demo_requests = academy.demo_requests.select_related('coach__user')
    with timezone.override(ZoneInfo(academy.time_zone)):
        return render(
            request, 'demos/list.html', {'academy': academy, 'demo_requests': demo_requests}
        )


@login_required
def request_detail(request, academy_pk, pk):
    demo = get_object_or_404(
        DemoRequest.objects.managed_by(request.user).select_related('academy'),
        pk=pk,
        academy_id=academy_pk,
    )
    request.academy = demo.academy
    # Dates typed and shown on this page use the academy's own time zone.
    with timezone.override(ZoneInfo(demo.academy.time_zone)):
        form = ManageForm(
            request.POST if request.method == 'POST' else None, instance=demo
        )
        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, 'Saved.')
            return redirect('demos:detail', academy_pk=academy_pk, pk=pk)
        return render(request, 'demos/detail.html', {'demo': demo, 'form': form})
