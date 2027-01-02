from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from academies.access import MANAGERS, academy_page, visit_academy
from website.site import Site

from .forms import CourseForm
from .models import Course


def visit_courses(request, slug):
    """The website of this academy, if it shows courses to visitors."""
    site = Site(visit_academy(request, slug))
    if not site.show['courses']:
        raise Http404
    return site


def public_list(request, slug):
    """Public page: every course the academy chose to show."""
    site = visit_courses(request, slug)
    return render(
        request, 'courses/public_list.html', {'academy': site.academy, 'courses': site.courses}
    )


def public_detail(request, slug, course_slug):
    site = visit_courses(request, slug)
    for course, piece in site.courses:
        if course.slug == course_slug:
            return render(
                request,
                'courses/public_detail.html',
                {'academy': site.academy, 'course': course, 'piece': piece},
            )
    raise Http404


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
