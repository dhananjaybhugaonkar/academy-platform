"""A view is a Python function that answers when someone opens a web address."""

from django.shortcuts import render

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


def home(request):
    return render(request, 'pages/home.html', {'squares': board_squares(PUZZLE)})


def sample_dashboard(request):
    """Shows made-up data only. The real dashboard comes in ticket 8."""
    classes = [
        {'time': '4:00 PM', 'name': 'Beginners', 'topic': 'Forks and pins', 'students': 6},
        {'time': '5:15 PM', 'name': 'Intermediate', 'topic': 'Rook endgames', 'students': 5},
        {'time': '6:30 PM', 'name': 'Tournament group', 'topic': 'Game review', 'students': 4},
    ]
    homework = [
        {'student': 'Sample Student A', 'task': 'Mate in one, set 3'},
        {'student': 'Sample Student C', 'task': 'Rook endgame practice'},
    ]
    students = [
        {'name': 'Sample Student A', 'group': 'Beginners', 'attended': 7, 'score': 8},
        {'name': 'Sample Student B', 'group': 'Beginners', 'attended': 5, 'score': 6},
        {'name': 'Sample Student C', 'group': 'Intermediate', 'attended': 8, 'score': 9},
        {'name': 'Sample Student D', 'group': 'Tournament group', 'attended': 6, 'score': 7},
    ]
    for student in students:
        student['score_percent'] = student['score'] * 10  # Scores are out of 10.
    return render(
        request,
        'pages/sample_dashboard.html',
        {'classes': classes, 'homework': homework, 'students': students},
    )
