"""The chess board pages. Anyone may open them.

All the work happens in the visitor's own browser: see static/chessboard/. Our server
never hears which games or puzzles somebody plays, so there is nothing private here.
"""

from django.shortcuts import render

# Every tool of the "Chess board" section, in the order people see them. "page" is the name of its
# address and its template, and "short" is the word on its tab. The start page shows a small
# board ("fen", with "marks" on some squares) or a picture ("icon") for each of them.
TOOLS = [
    {
        'page': 'play', 'short': 'Play', 'name': 'Play the computer',
        'text': 'The computer finds your level and plays as strong as you. Or play a friend.',
        'fen': 'r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R', 'marks': 'f1:last b5:last',
    },
    {
        'page': 'tactics', 'short': 'Tactics', 'name': 'Tactics',
        'text': 'Find the best move in puzzles from real games, from easy to hard.',
        'fen': 'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR', 'marks': 'f7:hint',
    },
    {
        'page': 'analysis', 'short': 'Analysis', 'name': 'Board analysis',
        'text': 'Play through a game, and let the computer find the mistakes and the best moves.',
        'fen': 'r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2PBPN2/PP1N1PPP/R1BQ1RK1', 'marks': 'e8:last g8:last',
    },
    {
        'page': 'editor', 'short': 'Editor', 'name': 'Board editor',
        'text': 'Put any pieces on the board, draw on it, and teach files, ranks and diagonals.',
        'fen': '8/8/8/8/3R4/8/8/8',
        'marks': ' '.join(f'{name}:reach' for name in 'd1 d2 d3 d5 d6 d7 d8 a4 b4 c4 e4 f4 g4 h4'.split()),
    },
    {
        'page': 'learn', 'short': 'Learn', 'name': 'Learn the pieces',
        'text': 'For beginners: collect the stars with each piece, then learn check and checkmate.',
        'fen': '8/8/8/8/3N4/8/8/8', 'marks': 'e6:star f5:star c2:star b3:star',
    },
    {
        'page': 'squares', 'short': 'Squares', 'name': 'Name the square',
        'text': 'Where is e4? Find as many squares as you can in 30 seconds.',
        'fen': '8/8/8/8/8/8/8/8', 'marks': 'e4:right',
    },
    {
        'page': 'clock', 'short': 'Clock', 'name': 'Chess clock',
        'text': 'Turn your phone or tablet into a chess clock for a game on a real board.',
        'icon': 'timer',
    },
    {
        'page': 'worksheet', 'short': 'Print', 'name': 'Print puzzles',
        'text': 'Make a sheet of puzzles for your class, with the answers on another page.',
        'icon': 'printer',
    },
]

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

# Usual times for a game: minutes for each player, and extra seconds after each move.
TIMES = [(3, 2), (5, 0), (10, 0), (10, 5), (15, 10), (30, 0)]

# Positions that White can always win, to practise against the computer.
ENDINGS = [
    ('8/8/8/3k4/8/8/8/Q3K3 w - - 0 1', 'Checkmate with a queen'),
    ('8/8/8/3k4/8/8/8/R3K2R w - - 0 1', 'Checkmate with two rooks'),
    ('8/8/8/3k4/8/8/8/R3K3 w - - 0 1', 'Checkmate with one rook'),
    ('8/8/8/3k4/8/8/8/2B1KB2 w - - 0 1', 'Checkmate with two bishops'),
    ('4k3/8/4K3/4P3/8/8/8/8 w - - 0 1', 'Turn a pawn into a queen'),
]

# The list on the "Learn the pieces" page: each name comes with a chess piece or another picture.
# The lessons themselves are in static/chessboard/lessons.js.
LESSONS = [
    ('rook', 'Rook', 'wr', ''),
    ('bishop', 'Bishop', 'wb', ''),
    ('queen', 'Queen', 'wq', ''),
    ('king', 'King', 'wk', ''),
    ('knight', 'Knight', 'wn', ''),
    ('pawn', 'Pawn', 'wp', ''),
    ('capture', 'Free pieces', '', 'target'),
    ('check', 'Check', '', 'swords'),
    ('mate', 'Checkmate', '', 'crown'),
    ('castling', 'Castling', '', 'shield-check'),
    ('special', 'Special pawn moves', '', 'sparkles'),
]


def chess_page(request, page, **context):
    return render(request, f'chessboard/{page}.html', {'tools': TOOLS, 'page': page, **context})


def hub(request):
    return chess_page(request, 'hub')


def play(request):
    return chess_page(request, 'play', endings=ENDINGS)


def tactics(request):
    return chess_page(request, 'tactics', kinds=KINDS, levels=LEVELS)


def analysis(request):
    return chess_page(request, 'analysis')


def editor(request):
    return chess_page(request, 'editor')


def learn(request):
    return chess_page(request, 'learn', lessons=LESSONS)


def squares(request):
    return chess_page(request, 'squares')


def clock(request):
    return chess_page(request, 'clock', times=TIMES)


def worksheet(request):
    return chess_page(request, 'worksheet', kinds=KINDS, levels=LEVELS)
