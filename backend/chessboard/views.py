"""The chess board pages. Anyone may open them.

All the work happens in the visitor's own browser: see static/chessboard/. Our server
never hears which games or puzzles somebody plays, so there is nothing private here.
"""

from django.shortcuts import render

# The kinds of puzzles in puzzles.json, in the words that people see.
KINDS = [
    ('mateIn1', 'Checkmate in 1'),
    ('mateIn2', 'Checkmate in 2'),
    ('mateIn3', 'Checkmate in 3'),
    ('backRankMate', 'Back row checkmate'),
    ('hangingPiece', 'Unprotected piece'),
    ('trappedPiece', 'Trapped piece'),
    ('fork', 'Fork'),
    ('pin', 'Pin'),
    ('skewer', 'Skewer'),
    ('discoveredAttack', 'Discovered attack'),
    ('deflection', 'Deflection'),
    ('sacrifice', 'Sacrifice'),
    ('promotion', 'Promotion'),
    ('endgame', 'Endgame'),
]
LEVELS = [(1, 'Level 1 (easiest)'), (2, 'Level 2'), (3, 'Level 3'), (4, 'Level 4'), (5, 'Level 5 (hardest)')]


def hub(request):
    return render(request, 'chessboard/hub.html')


def tactics(request):
    return render(request, 'chessboard/tactics.html', {'kinds': KINDS, 'levels': LEVELS})


def analysis(request):
    return render(request, 'chessboard/analysis.html')
