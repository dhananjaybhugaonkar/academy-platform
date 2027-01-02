from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from courses.starter import add_chess_courses
from website.starter import add_starter_texts

from .access import COACHES, MANAGERS, OWNERS, PARENTS, STAFF, academy_page
from .forms import CoachForm, NewAcademyForm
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
def academy_new(request):
    """Adds a customer: an academy with its own website, and an account for its owner."""
    if not request.user.is_staff:
        raise Http404
    form = NewAcademyForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():  # Saves everything, or nothing if a step fails.
            academy = form.save()
            membership = give_access(
                academy, data['owner_email'], Membership.Role.OWNER, data['owner_name']
            )
            if data['with_courses']:
                add_chess_courses(academy)
            add_starter_texts(academy)
        messages.success(request, f'{academy.name} has its own website now: /academy/{academy.slug}/')
        tell_result(request, membership)
        return redirect('academies:list')
    return render(
        request,
        'academies/form.html',
        {
            'form': form,
            'title': 'Add an academy',
            'intro': 'The academy gets its own website. Its owner can change all words, photos, colors, '
            'courses and coaches without you.',
            'back_url': reverse('academies:list'),
            'button': 'Add academy and send email',
        },
    )


def menu_cards(academy, roles):
    """The private pages of an academy, but only those that somebody with these roles may open."""
    new_demos = academy.demo_requests.filter(status='new').count
    new_messages = academy.messages.filter(is_answered=False).count
    cards = [
        (PARENTS, 'classes:my_children', 'smile', 'My children', 'Classes, homework and progress'),
        (COACHES, 'coaches:me', 'video', 'My coach page', 'Start a class, your groups and your to-do list'),
        (MANAGERS, 'demos:list', 'phone', 'Free demo requests', 'Parents to call, and booked demos', new_demos),
        (MANAGERS, 'families:list', 'users', 'Families and students', 'Add students and send parents their account link'),
        (STAFF, 'classes:groups', 'calendar-days', 'Groups and classes', 'Class times, attendance and homework'),
        (MANAGERS, 'academies:coaches', 'user-round', 'Coaches', 'Add a coach, see their page or pause their access'),
        (MANAGERS, 'courses:list', 'graduation-cap', 'Courses and fees', 'What parents see on the website'),
        (MANAGERS, 'website:editor', 'palette', 'My website', 'Words, photos, reviews, colors and shop'),
        (MANAGERS, 'website:messages', 'mail', 'Messages', 'What visitors wrote on your contact page', new_messages),
        (OWNERS, 'meetings:online_classes', 'laptop', 'Online classes', 'Connect Zoom and Google Meet'),
    ]
    return [
        {
            'url': reverse(page, args=[academy.pk]), 'icon': icon, 'name': name, 'text': text,
            'new': count[0]() if count else 0,
        }
        for allowed, page, icon, name, text, *count in cards
        if not roles.isdisjoint(allowed)
    ]


@login_required
def academy_detail(request, pk):
    # "Not found" is the answer for both a missing academy and somebody else's,
    # so nobody can learn which academies exist by guessing numbers.
    academy = get_object_or_404(Academy.objects.for_user(request.user), pk=pk)
    request.academy = academy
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
        {'academy': academy, 'members': members, 'menu': menu_cards(academy, roles)},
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
