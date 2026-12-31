"""A view is a Python function that answers when someone opens a web address."""

from django.http import Http404
from django.shortcuts import render

from academies.models import Academy

from .sample_data import ACADEMY, CLASSES, COACHES, OWNER, STUDENTS

# A chess position written as text. Each row of the board is separated by "/",
# and a number means that many empty squares. White can checkmate in one move.
PUZZLE = 'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR'
PIECES = {'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'}


def board_squares(position):
    """Turns the text position into 64 squares that the page can draw."""
    squares = []
    for row_number, row in enumerate(position.split('/')):
        column = 0
        for letter in row:
            empty = int(letter) if letter.isdigit() else 0
            for _ in range(empty or 1):
                squares.append(
                    {
                        'dark': (row_number + column) % 2 == 1,
                        'piece': '' if empty else PIECES[letter.lower()],
                        'white': letter.isupper(),
                    }
                )
                column += 1
    return squares


def rating_chart(history):
    """Turns a list of ratings into points for a line 600 wide and 160 high."""
    low, high = min(history), max(history)
    spread = (high - low) or 1  # Avoids dividing by zero if the rating never changed.
    step = 560 / max(len(history) - 1, 1)
    return [
        {'x': round(20 + step * place), 'y': round(140 - 120 * (rating - low) / spread)}
        for place, rating in enumerate(history)
    ]


def home(request):
    return render(
        request,
        'pages/home.html',
        {
            'academy': ACADEMY,
            'owner': OWNER,
            'coaches': COACHES,
            'squares': board_squares(PUZZLE),
            # The button appears once this academy exists in the database.
            'can_book': Academy.objects.filter(slug=ACADEMY['slug']).exists(),
        },
    )


def sample_dashboard(request):
    """Shows made-up data only. The real dashboard comes in ticket 8."""
    classes = [
        {**item, 'students': [s for s in STUDENTS if s['group'] == item['group']]}
        for item in CLASSES
    ]
    return render(
        request,
        'pages/sample_dashboard.html',
        {'academy': ACADEMY, 'coach': OWNER, 'classes': classes, 'students': STUDENTS},
    )


def sample_student(request, slug):
    """Shows one made-up student, found by the last part of the web address."""
    for student in STUDENTS:
        if student['slug'] == slug:
            break
    else:
        raise Http404('No sample student has that name.')
    history = student['chess_com']['history']
    return render(
        request,
        'pages/sample_student.html',
        {
            'academy': ACADEMY,
            'student': student,
            'points': rating_chart(history),
            'gain': history[-1] - history[0],
        },
    )
