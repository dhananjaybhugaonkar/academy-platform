from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from academies.access import MANAGERS, academy_page
from academies.models import Academy

from .forms import CourseForm
from .models import Course


def public_list(request, slug):
    """Public page: every course the academy chose to show."""
    academy = get_object_or_404(Academy, slug=slug)
    courses = academy.courses.filter(is_published=True)
    return render(request, 'courses/public_list.html', {'academy': academy, 'courses': courses})


def public_detail(request, slug, course_slug):
    course = get_object_or_404(
        Course.objects.select_related('academy'),
        academy__slug=slug,
        slug=course_slug,
        is_published=True,
    )
    return render(request, 'courses/public_detail.html', {'academy': course.academy, 'course': course})


@academy_page(MANAGERS)
def course_list(request, academy):
    return render(
        request, 'courses/list.html', {'academy': academy, 'courses': academy.courses.all()}
    )


@academy_page(MANAGERS)
def course_edit(request, academy, pk=None):
    if pk is None:
        course = Course(academy=academy, position=academy.courses.count() + 1)
    else:
        course = get_object_or_404(academy.courses, pk=pk)
    form = CourseForm(request.POST if request.method == 'POST' else None, instance=course)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{course.name} is saved.')
        return redirect('courses:list', academy_pk=academy.pk)
    return render(
        request,
        'academies/form.html',
        {
            'form': form,
            'title': 'Change this course' if pk else 'Add a course',
            'back_url': reverse('courses:list', args=[academy.pk]),
        },
    )
