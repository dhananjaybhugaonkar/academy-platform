from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .access import MANAGERS, academy_page
from .forms import CoachForm
from .invites import give_access, send_welcome
from .models import Academy, Membership


@login_required
def start(request):
    """After sign-in: goes straight to the right page when there is only one choice."""
    memberships = Membership.objects.filter(user=request.user, status=Membership.Status.ACTIVE)
    if request.GET.get('as') == 'coach':
        coaching = memberships.filter(role=Membership.Role.COACH)
        if len(coaching) == 1:
            return redirect('coaches:me', academy_pk=coaching[0].academy_id)
        if not coaching:
            messages.error(request, 'This account is not a coach account, so here are your own pages.')
    academies = {item.academy_id for item in memberships}
    roles = {item.role for item in memberships}
    if len(academies) != 1:
        return redirect('academies:list')
    if roles == {Membership.Role.GUARDIAN}:
        return redirect('classes:my_children', academy_pk=academies.pop())
    if roles == {Membership.Role.COACH}:
        return redirect('coaches:me', academy_pk=academies.pop())
    return redirect('academies:detail', pk=academies.pop())


@login_required
def academy_list(request):
    academies = Academy.objects.for_user(request.user)
    return render(request, 'academies/list.html', {'academies': academies})


@login_required
def academy_detail(request, pk):
    # "Not found" is the answer for both a missing academy and somebody else's,
    # so nobody can learn which academies exist by guessing numbers.
    academy = get_object_or_404(Academy.objects.for_user(request.user), pk=pk)
    members = (
        Membership.objects.visible_to(request.user)
        .filter(academy=academy)
        .select_related('user')
    )
    roles = set(
        academy.memberships.filter(
            user=request.user, status=Membership.Status.ACTIVE
        ).values_list('role', flat=True)
    )
    return render(
        request,
        'academies/detail.html',
        {
            'academy': academy,
            'members': members,
            'can_manage': not roles.isdisjoint(Membership.MANAGER_ROLES),
            'is_owner': Membership.Role.OWNER in roles,
            'is_coach': Membership.Role.COACH in roles,
            'is_parent': Membership.Role.GUARDIAN in roles,
        },
    )


@academy_page(MANAGERS)
def coaches(request, academy):
    form = CoachForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        membership = give_access(
            academy, form.cleaned_data['email'], Membership.Role.COACH, form.cleaned_data['name']
        )
        tell_result(request, membership)
        return redirect('academies:coaches', academy_pk=academy.pk)
    people = academy.memberships.filter(role=Membership.Role.COACH).select_related('user')
    return render(
        request, 'academies/coaches.html', {'academy': academy, 'coaches': people, 'form': form}
    )


@require_POST
@academy_page(MANAGERS)
def coach_access(request, academy, pk):
    membership = get_object_or_404(academy.memberships, pk=pk, role=Membership.Role.COACH)
    if request.POST.get('action') == 'pause':
        membership.status = Membership.Status.SUSPENDED
        membership.save(update_fields=['status'])
        messages.success(request, 'Access paused. This coach cannot open their groups now.')
    else:
        tell_result(request, give_access(academy, membership.user.email, membership.role))
    return redirect('academies:coaches', academy_pk=academy.pk)


def tell_result(request, membership):
    if send_welcome(request, membership):
        messages.success(request, f'We emailed the account link to {membership.user.email}.')
    else:
        messages.error(request, 'Access is open, but the email could not be sent. Please try again.')
