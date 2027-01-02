"""The sample pages. They show what coaches and parents see, with made-up people."""

from django.http import Http404
from django.shortcuts import render

from .sample_data import CLASSES, OWNER, PARENT, STUDENTS


def rating_chart(history):
    """Turns a list of ratings into points for a line 600 wide and 160 high."""
    low, high = min(history), max(history)
    spread = (high - low) or 1  # Avoids dividing by zero if the rating never changed.
    step = 560 / max(len(history) - 1, 1)
    return [
        {'x': round(20 + step * place), 'y': round(140 - 120 * (rating - low) / spread)}
        for place, rating in enumerate(history)
    ]


def sample_dashboard(request):
    """What a coach sees, with made-up data only."""
    classes = [
        {**item, 'students': [s for s in STUDENTS if s['group'] == item['group']]}
        for item in CLASSES
    ]
    return render(
        request,
        'pages/sample_dashboard.html',
        {'coach': OWNER, 'classes': classes, 'students': STUDENTS, 'sample_page': True},
    )


def find_student(slug):
    for student in STUDENTS:
        if student['slug'] == slug:
            return student
    raise Http404('No sample student has that name.')


def hours_and_minutes(minutes):
    """Turns 200 into "3 h 20 min"."""
    hours, rest = divmod(minutes, 60)
    return f'{hours} h {rest} min' if rest else f'{hours} h'


def sample_parent(request):
    """What a parent sees about their own child, with made-up data only."""
    child = find_student(PARENT['child'])
    history = child['chess_com']['history']
    known_minutes = [row['minutes'] for row in PARENT['playing_time'] if row['minutes'] is not None]
    return render(
        request,
        'pages/sample_parent.html',
        {
            'sample_page': True,
            'parent': PARENT,
            'child': child,
            'class_time': hours_and_minutes(child['attended'] * PARENT['class_minutes']),
            'homework_done': sum(item['score'] is not None for item in PARENT['homework']),
            'playing_time': [
                {
                    'source': row['source'],
                    'time': None if row['minutes'] is None else hours_and_minutes(row['minutes']),
                }
                for row in PARENT['playing_time']
            ],
            'known_time': hours_and_minutes(sum(known_minutes)),
            'points': rating_chart(history),
            'gain': history[-1] - history[0],
        },
    )


def sample_student(request, slug):
    """Shows one made-up student, found by the last part of the web address."""
    student = find_student(slug)
    history = student['chess_com']['history']
    return render(
        request,
        'pages/sample_student.html',
        {
            'sample_page': True,
            'student': student,
            'points': rating_chart(history),
            'gain': history[-1] - history[0],
        },
    )
