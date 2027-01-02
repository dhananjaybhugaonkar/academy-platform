"""The coach's own page: everything a coach needs after signing in."""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from academies.access import COACHES, MANAGERS, academy_page
from academies.models import Membership
from classes.models import ClassSession, Submission
from demos.models import DemoRequest
from meetings import google, rooms
from meetings.models import GoogleAccount, ZoomAccount

from .forms import ProfileForm
from .models import CoachProfile


def own_membership(request, academy):
    return academy.memberships.select_related('user').get(
        user=request.user, role=Membership.Role.COACH
    )


@academy_page(COACHES)
def me(request, academy):
    return show(request, academy, own_membership(request, academy), is_me=True)


@academy_page(MANAGERS)
def detail(request, academy, pk):
    """An owner or admin looks at one coach. They cannot start classes as that coach."""
    coach = get_object_or_404(
        academy.memberships.select_related('user'), pk=pk, role=Membership.Role.COACH
    )
    return show(request, academy, coach, is_me=coach.user_id == request.user.pk)


def show(request, academy, coach, is_me):
    groups = (
        academy.groups.filter(coach=coach, is_active=True)
        .select_related('course')
        .annotate(size=Count('students', filter=Q(students__is_active=True), distinct=True))
    )
    sessions = ClassSession.objects.filter(group__in=groups).select_related('group', 'meeting')
    upcoming = sessions.coming_up(11)
    return render(
        request,
        'coaches/profile.html',
        {
            'academy': academy,
            'coach': coach,
            'profile': CoachProfile.objects.filter(membership=coach).first(),
            'is_me': is_me,
            'groups': groups,
            'next': upcoming[0] if upcoming else None,
            'later': upcoming[1:],
            'to_mark': sessions.filter(starts_at__lte=timezone.now(), attendance=None).order_by(
                '-starts_at'
            )[:5],
            'to_score': Submission.objects.filter(
                homework__group__in=groups, submitted_at__isnull=False, score=None
            )
            .select_related('homework', 'student')
            .order_by('submitted_at')[:10],
            'demos': academy.demo_requests.filter(
                coach=coach, status=DemoRequest.Status.BOOKED
            ).order_by('demo_time'),
            'zoom_ready': ZoomAccount.objects.filter(academy=academy).exists(),
            'zoom_email': rooms.zoom_email(coach),
            'google_ready': google.is_set_up(),
            'google_account': GoogleAccount.objects.filter(membership=coach).first(),
        },
    )


@academy_page(COACHES)
def edit(request, academy):
    coach = own_membership(request, academy)
    profile = CoachProfile.objects.filter(membership=coach).first()
    profile = profile or CoachProfile(membership=coach)
    old_photo = profile.photo.name
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=profile,
        initial={'name': coach.user.get_full_name()},
    )
    if request.method == 'POST' and form.is_valid():
        profile = form.save()
        if old_photo and profile.photo.name != old_photo:
            profile.photo.storage.delete(old_photo)
        messages.success(request, 'Your profile is saved.')
        return redirect('coaches:me', academy_pk=academy.pk)
    return render(request, 'coaches/edit.html', {'academy': academy, 'form': form})
