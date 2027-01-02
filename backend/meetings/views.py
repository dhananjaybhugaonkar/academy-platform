import secrets

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_GET, require_POST

from academies.access import COACHES, OWNERS, academy_page
from academies.models import Membership

from . import google, rooms, zoom
from .calls import MeetingError
from .forms import ZoomForm, ZoomHostForm
from .models import GoogleAccount, ZoomAccount, ZoomHost


def google_return_url(request):
    """Google sends the coach back here. It must be listed in the Google project."""
    return request.build_absolute_uri(reverse('meetings:google_done'))


@academy_page(OWNERS)
def online_classes(request, academy):
    """The owner connects the academy's Zoom account here."""
    account = ZoomAccount.objects.filter(academy=academy).first()
    form = ZoomForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        try:
            zoom.check(**form.cleaned_data)
        except MeetingError as error:
            form.add_error(None, str(error))
        else:
            ZoomAccount.objects.update_or_create(academy=academy, defaults=form.cleaned_data)
            messages.success(request, 'Zoom is connected. Coaches can now make Zoom classes.')
            return redirect('meetings:online_classes', academy_pk=academy.pk)
    coaches = academy.memberships.filter(
        role=Membership.Role.COACH, status=Membership.Status.ACTIVE
    ).select_related('user', 'zoom_host')
    return render(
        request,
        'meetings/online_classes.html',
        {
            'academy': academy,
            'account': account,
            'form': form,
            'scopes': zoom.SCOPES,
            'coaches': [(coach, rooms.zoom_email(coach)) for coach in coaches],
            'google_ready': google.is_set_up(),
            'google_return_url': google_return_url(request),
        },
    )


@require_POST
@academy_page(OWNERS)
def zoom_disconnect(request, academy):
    ZoomAccount.objects.filter(academy=academy).delete()
    messages.success(request, 'Zoom is disconnected. Classes that already have a link keep it.')
    return redirect('meetings:online_classes', academy_pk=academy.pk)


@academy_page(OWNERS)
def zoom_host(request, academy, pk):
    """Only an owner may do this: the host link opens Zoom as the person with this email."""
    coach = get_object_or_404(academy.memberships, pk=pk, role=Membership.Role.COACH)
    host = ZoomHost.objects.filter(membership=coach).first()
    host = host or ZoomHost(membership=coach, email=coach.user.email)
    form = ZoomHostForm(request.POST if request.method == 'POST' else None, instance=host)
    back = reverse('meetings:online_classes', args=[academy.pk])
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return redirect(back)
    return render(
        request,
        'academies/form.html',
        {
            'form': form,
            'title': 'Zoom email',
            'intro': f'The email {coach.user.get_full_name() or coach.user.email} uses to sign in '
            'to Zoom. It must be a user in the academy\'s Zoom account.',
            'back_url': back,
        },
    )


@require_POST
@academy_page(COACHES)
def google_connect(request, academy):
    """Sends the coach to Google to say yes."""
    if not google.is_set_up():
        messages.error(request, 'Google Meet is not set up on this website yet.')
        return redirect('coaches:me', academy_pk=academy.pk)
    coach = academy.memberships.get(user=request.user, role=Membership.Role.COACH)
    state = secrets.token_urlsafe(32)
    request.session['google_connect'] = {'state': state, 'coach': coach.pk}
    return redirect(google.sign_in_url(google_return_url(request), state))


@require_GET
@login_required
def google_done(request):
    """Google sends the coach back here with a one-time code."""
    started = request.session.pop('google_connect', None)
    # The secret "state" proves that this same person started it, in this same browser.
    if not started or not constant_time_compare(started['state'], request.GET.get('state', '')):
        messages.error(request, 'Google Meet was not connected. Please start again.')
        return redirect('academies:start')
    coach = get_object_or_404(
        Membership,
        pk=started['coach'],
        user=request.user,
        role=Membership.Role.COACH,
        status=Membership.Status.ACTIVE,
    )
    code = request.GET.get('code')
    if not code:
        messages.error(request, 'Google Meet was not connected, because you did not allow it.')
    else:
        try:
            google.connect(coach, code, google_return_url(request))
            messages.success(request, 'Google Meet is connected.')
        except MeetingError as error:
            messages.error(request, str(error))
    return redirect('coaches:me', academy_pk=coach.academy_id)


@require_POST
@academy_page(COACHES)
def google_disconnect(request, academy):
    account = GoogleAccount.objects.filter(
        membership__academy=academy, membership__user=request.user
    ).first()
    if account:
        google.disconnect(account)
    messages.success(request, 'Google Meet is disconnected. Classes that have a link keep it.')
    return redirect('coaches:me', academy_pk=academy.pk)
