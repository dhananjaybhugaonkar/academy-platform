"""Pages for owners, admins and coaches. Parent pages are in parent_views.py."""

from datetime import timedelta

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from academies.access import MANAGERS, STAFF, academy_page
from academies.models import Academy, Membership
from demos.models import DemoRequest
from families.models import Student

from .forms import GroupForm, HomeworkForm, NewSessionForm, ScoreForm, SessionForm
from .models import Attendance, ClassSession, Group, Homework, Submission


def find_group(request, academy, pk):
    """A coach gets "not found" for a group that another coach teaches."""
    groups = Group.objects.run_by(request.user).filter(academy=academy)
    return get_object_or_404(groups.select_related('academy', 'course', 'coach__user'), pk=pk)


def find_in_group(request, academy, model, pk):
    """Finds a class or homework, but only inside a group this person runs."""
    groups = Group.objects.run_by(request.user).filter(academy=academy)
    items = model.objects.filter(group__in=groups).select_related('group__academy')
    return get_object_or_404(items, pk=pk)


def form_page(request, form, title, back_url, **extra):
    return render(
        request, 'academies/form.html', {'form': form, 'title': title, 'back_url': back_url, **extra}
    )


@academy_page(STAFF)
def group_list(request, academy):
    groups = (
        Group.objects.run_by(request.user)
        .filter(academy=academy)
        .select_related('course', 'coach__user')
        .annotate(size=Count('students', filter=Q(students__is_active=True), distinct=True))
    )
    my_demos = academy.demo_requests.filter(
        coach__user=request.user,
        coach__role=Membership.Role.COACH,
        coach__status=Membership.Status.ACTIVE,
        status=DemoRequest.Status.BOOKED,
    ).order_by('demo_time')
    return render(
        request,
        'classes/groups.html',
        {
            'academy': academy,
            'groups': groups,
            'my_demos': my_demos,
            'can_manage': Academy.objects.managed_by(request.user).filter(pk=academy.pk).exists(),
        },
    )


@academy_page(MANAGERS)
def group_edit(request, academy, pk=None):
    group = get_object_or_404(academy.groups, pk=pk) if pk else Group(academy=academy)
    form = GroupForm(request.POST if request.method == 'POST' else None, instance=group)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{group.name} is saved.')
        return redirect('classes:group', academy_pk=academy.pk, pk=group.pk)
    back = reverse('classes:group', args=[academy.pk, pk]) if pk else reverse('classes:groups', args=[academy.pk])
    return form_page(request, form, 'Change this group' if pk else 'Add a group', back)


@academy_page(STAFF)
def group_detail(request, academy, pk):
    group = find_group(request, academy, pk)
    now = timezone.now()
    return render(
        request,
        'classes/group.html',
        {
            'academy': academy,
            'group': group,
            'students': group.students.filter(is_active=True),
            'upcoming': group.sessions.filter(starts_at__gt=now)[:20],
            'past': group.sessions.filter(starts_at__lte=now)
            .annotate(marked=Count('attendance'))
            .order_by('-starts_at')[:20],
            'homework': group.homework.all()[:30],
            'can_manage': Academy.objects.managed_by(request.user).filter(pk=academy.pk).exists(),
        },
    )


@academy_page(STAFF)
def session_new(request, academy, group_pk):
    group = find_group(request, academy, group_pk)
    form = NewSessionForm(
        request.POST if request.method == 'POST' else None, instance=ClassSession(group=group)
    )
    back = reverse('classes:group', args=[academy.pk, group.pk])
    if request.method == 'POST' and form.is_valid():
        first = form.instance
        # Adds whole weeks on the local clock, so 5 PM stays 5 PM when the clocks change.
        local = timezone.localtime(first.starts_at).replace(tzinfo=None)
        weeks = form.cleaned_data['weeks']
        ClassSession.objects.bulk_create(
            ClassSession(
                group=group,
                starts_at=timezone.make_aware(local + timedelta(weeks=week)),
                minutes=first.minutes,
                topic=first.topic,
            )
            for week in range(weeks)
        )
        messages.success(request, 'Class added.' if weeks == 1 else f'{weeks} weekly classes added.')
        return redirect(back)
    return form_page(request, form, f'Add a class for {group.name}', back)


@academy_page(STAFF)
def session_detail(request, academy, pk):
    session = find_in_group(request, academy, ClassSession, pk)
    form = SessionForm(request.POST if request.method == 'POST' else None, instance=session)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return redirect('classes:session', academy_pk=academy.pk, pk=pk)
    session.refresh_from_db(fields=['starts_at'])  # A mistake in the form must not open attendance.
    marks = dict(session.attendance.values_list('student_id', 'present'))
    return render(
        request,
        'classes/session.html',
        {
            'academy': academy,
            'session': session,
            'form': form,
            'marked': bool(marks),
            'rows': [(student, marks.get(student.pk, False)) for student in class_students(session)],
        },
    )


def class_students(session):
    """Students in the group now, and any who were already marked for this class."""
    return Student.objects.filter(
        Q(groups=session.group_id, is_active=True) | Q(attendance__session=session)
    ).distinct()


@require_POST
@academy_page(STAFF)
def session_attendance(request, academy, pk):
    session = find_in_group(request, academy, ClassSession, pk)
    if not session.has_started:
        messages.error(request, 'You can mark attendance once the class has started.')
    else:
        present = set(request.POST.getlist('present'))
        with transaction.atomic():
            for student in class_students(session):
                Attendance.objects.update_or_create(
                    session=session,
                    student=student,
                    defaults={'present': str(student.pk) in present},
                )
        messages.success(request, 'Attendance saved.')
    return redirect('classes:session', academy_pk=academy.pk, pk=pk)


@require_POST
@academy_page(STAFF)
def session_cancel(request, academy, pk):
    session = find_in_group(request, academy, ClassSession, pk)
    if session.has_started or session.attendance.exists():
        messages.error(request, 'This class has already started, so it stays in the records.')
        return redirect('classes:session', academy_pk=academy.pk, pk=pk)
    group_pk = session.group_id
    session.delete()
    messages.success(request, 'Class cancelled. Please tell the families yourself: no email is sent.')
    return redirect('classes:group', academy_pk=academy.pk, pk=group_pk)


@academy_page(STAFF)
def homework_new(request, academy, group_pk):
    group = find_group(request, academy, group_pk)
    form = HomeworkForm(
        request.POST if request.method == 'POST' else None, instance=Homework(group=group)
    )
    if request.method == 'POST' and form.is_valid():
        homework = form.save()
        messages.success(request, 'Homework added. The families can see it now.')
        return redirect('classes:homework', academy_pk=academy.pk, pk=homework.pk)
    back = reverse('classes:group', args=[academy.pk, group.pk])
    return form_page(request, form, f'Add homework for {group.name}', back)


@academy_page(STAFF)
def homework_edit(request, academy, pk):
    homework = find_in_group(request, academy, Homework, pk)
    form = HomeworkForm(request.POST if request.method == 'POST' else None, instance=homework)
    back = reverse('classes:homework', args=[academy.pk, pk])
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return redirect(back)
    return form_page(request, form, 'Change this homework', back)


def homework_students(homework):
    """Students in the group now, and any who already answered."""
    return Student.objects.filter(
        Q(groups=homework.group_id, is_active=True) | Q(submissions__homework=homework)
    ).distinct()


@academy_page(STAFF)
def homework_detail(request, academy, pk):
    homework = find_in_group(request, academy, Homework, pk)
    answers = {item.student_id: item for item in homework.submissions.all()}
    rows = [
        (student, answers.get(student.pk, Submission()).status)
        for student in homework_students(homework)
    ]
    return render(
        request, 'classes/homework.html', {'academy': academy, 'homework': homework, 'rows': rows}
    )


@academy_page(STAFF)
def homework_score(request, academy, pk, student_pk):
    homework = find_in_group(request, academy, Homework, pk)
    student = homework_students(homework).filter(pk=student_pk).first()
    if student is None:
        raise Http404('This student is not in the group.')
    submission = Submission.objects.filter(homework=homework, student=student).first()
    submission = submission or Submission(homework=homework, student=student)
    form = ScoreForm(request.POST if request.method == 'POST' else None, instance=submission)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Score for {student.name} is saved.')
        return redirect('classes:homework', academy_pk=academy.pk, pk=pk)
    return render(
        request,
        'classes/score.html',
        {
            'academy': academy, 'homework': homework, 'student': student,
            'submission': submission, 'form': form,
        },
    )
