"""Pages for a family's shared account: only their own children, never other families."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from academies.access import PARENTS, academy_page
from families.models import Student

from .forms import AnswerForm
from .models import ClassSession, Homework, Submission


def progress(child):
    """Everything the page shows about one child."""
    now = timezone.now()
    groups = child.groups.filter(is_active=True)
    sessions = ClassSession.objects.filter(group__in=groups).select_related(
        'group__coach__user', 'meeting'
    )
    upcoming = sessions.coming_up(6)
    marks = list(child.attendance.values_list('present', flat=True))
    answers = {item.homework_id: item for item in child.submissions.all()}
    scores = [item.score for item in answers.values() if item.score is not None]
    return {
        'child': child,
        'next': upcoming[0] if upcoming else None,
        'later': upcoming[1:],
        'attended': sum(marks),
        'classes': len(marks),
        'average': round(sum(scores) / len(scores), 1) if scores else None,
        'homework': [
            (item, answers.get(item.pk, Submission()))
            for item in Homework.objects.filter(group__in=groups)[:20]
        ],
        'notes': sessions.filter(starts_at__lte=now).exclude(note='').order_by('-starts_at')[:3],
    }


@academy_page(PARENTS)
def my_children(request, academy):
    children = Student.objects.of_parent(request.user).filter(family__academy=academy)
    return render(
        request,
        'classes/my_children.html',
        {'academy': academy, 'children': [progress(child) for child in children]},
    )


@academy_page(PARENTS)
def my_homework(request, academy, student_pk, pk):
    children = Student.objects.of_parent(request.user).filter(family__academy=academy)
    child = get_object_or_404(children, pk=student_pk)
    homework = get_object_or_404(
        Homework.objects.filter(group__in=child.groups.filter(is_active=True)), pk=pk
    )
    submission = Submission.objects.filter(homework=homework, student=child).first()
    submission = submission or Submission(homework=homework, student=child)
    # After the coach gives a score, the answer stays as it was.
    form = None
    if submission.score is None:
        form = AnswerForm(request.POST if request.method == 'POST' else None, instance=submission)
        if request.method == 'POST' and form.is_valid():
            form.instance.submitted_at = timezone.now()
            form.save()
            messages.success(request, 'Sent to your coach.')
            return redirect('classes:my_children', academy_pk=academy.pk)
    return render(
        request,
        'classes/my_homework.html',
        {
            'academy': academy, 'child': child, 'homework': homework,
            'submission': submission, 'form': form,
        },
    )
