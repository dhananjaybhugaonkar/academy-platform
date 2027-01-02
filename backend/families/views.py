from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from academies.access import MANAGERS, academy_page
from academies.invites import give_access, send_welcome
from academies.models import Membership

from .forms import FamilyForm, NewFamilyForm, StudentForm
from .models import Family, Student


@academy_page(MANAGERS)
def family_list(request, academy):
    families = academy.families.select_related('membership__user').prefetch_related('students')
    return render(request, 'families/list.html', {'academy': academy, 'families': families})


@academy_page(MANAGERS)
def family_new(request, academy):
    initial = {}
    demo_number = request.GET.get('demo', '')
    if demo_number.isdecimal():
        # Copies the parent's details from a free demo request of this same academy.
        demo = academy.demo_requests.filter(pk=demo_number).first()
        if demo:
            initial = {'parent_name': demo.parent_name, 'email': demo.email, 'phone': demo.phone}
    form = NewFamilyForm(
        request.POST if request.method == 'POST' else None,
        initial=initial,
        instance=Family(academy=academy),
    )
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            family = form.save()
            Student.objects.create(family=family, name=form.cleaned_data['child_name'])
        messages.success(request, 'Family added. They have no account until you approve them below.')
        return redirect('families:detail', academy_pk=academy.pk, pk=family.pk)
    return render(
        request,
        'academies/form.html',
        {
            'form': form,
            'title': 'Add a family',
            'intro': 'Nothing is sent to the parent yet.',
            'back_url': reverse('families:list', args=[academy.pk]),
        },
    )


@academy_page(MANAGERS)
def family_detail(request, academy, pk):
    family = get_object_or_404(academy.families.select_related('membership__user'), pk=pk)
    form = FamilyForm(request.POST if request.method == 'POST' else None, instance=family)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return redirect('families:detail', academy_pk=academy.pk, pk=pk)
    return render(
        request, 'families/detail.html', {'academy': academy, 'family': family, 'form': form}
    )


@require_POST
@academy_page(MANAGERS)
def family_approve(request, academy, pk):
    """The parent has paid: open their account and email them the link."""
    family = get_object_or_404(academy.families, pk=pk)
    with transaction.atomic():
        family.membership = give_access(
            academy, family.email, Membership.Role.GUARDIAN, family.parent_name
        )
        family.save(update_fields=['membership'])
    if send_welcome(request, family.membership):
        messages.success(request, f'Approved. We emailed the account link to {family.email}.')
    else:
        messages.error(request, 'Approved, but the email could not be sent. Please try again.')
    return redirect('families:detail', academy_pk=academy.pk, pk=pk)


@require_POST
@academy_page(MANAGERS)
def family_pause(request, academy, pk):
    family = get_object_or_404(academy.families.exclude(membership=None), pk=pk)
    family.membership.status = Membership.Status.SUSPENDED
    family.membership.save(update_fields=['status'])
    messages.success(request, 'Access paused. They cannot see classes or homework now.')
    return redirect('families:detail', academy_pk=academy.pk, pk=pk)


@academy_page(MANAGERS)
def student_edit(request, academy, family_pk, pk=None):
    family = get_object_or_404(academy.families, pk=family_pk)
    student = get_object_or_404(family.students, pk=pk) if pk else Student(family=family)
    form = StudentForm(request.POST if request.method == 'POST' else None, instance=student)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{student.name} is saved.')
        return redirect('families:detail', academy_pk=academy.pk, pk=family.pk)
    return render(
        request,
        'academies/form.html',
        {
            'form': form,
            'title': student.name if pk else 'Add a child',
            'back_url': reverse('families:detail', args=[academy.pk, family.pk]),
        },
    )
