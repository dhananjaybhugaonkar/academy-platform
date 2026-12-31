"""All the names, words and numbers on the website live in this one file.

Change the words between the quotes, save, and refresh the browser.
The academy and owner names are real. Coaches, students, contact details and
numbers are made up. Never type real student details here: this file is public
on GitHub. Real academies will add their data through the database later.
"""

ACADEMY = {
    # The academy's "web name" in the database. The booking button uses it.
    'slug': 'chess-hacks',
    'name': 'Chess Hacks Academy',
    'tagline': 'Learn chess, one good move at a time.',
    # Placeholder text: replace both lines with your own story.
    'about': [
        'Placeholder: say how and why Chess Hacks Academy started.',
        'Placeholder: say who you teach and what happens in a class.',
    ],
    # To change a picture, put the new file in static/pages/images and write its name here.
    'logo': 'pages/images/logo.webp',
    'photo': 'pages/images/owner-at-board.jpg',
    'email': 'hello@example.com',
    'phone': '555-0100',
}

# "look" describes the drawn portrait.
# style can be: short, long, bun or curly. A person with a "photo" needs no look.
OWNER = {
    'name': 'Dhananjay Bhugaonkar',
    'role': 'Owner',
    'bio': 'Placeholder: write one or two lines about yourself.',
    'photo': 'pages/images/owner.jpg',
}

COACHES = [
    {
        'name': 'Daniel Reyes',
        'role': 'Intermediate coach',
        'bio': 'Loves endgames and makes them simple.',
        'look': {'style': 'short', 'hair': '#3a2418', 'skin': '#d9a27a', 'shirt': '#2f5d62',
                 'background': '#f6e3c5', 'glasses': False},
    },
    {
        'name': 'Grace Okafor',
        'role': 'Tournament coach',
        'bio': 'Helps students stay calm on big days.',
        'look': {'style': 'curly', 'hair': '#1f1416', 'skin': '#8a5a3c', 'shirt': '#c4814f',
                 'background': '#f3cfd3', 'glasses': False},
    },
]

# attended is out of 8 classes and homework is out of 10.
# The dot in each chess.com name is on purpose: real names there cannot have one,
# so these can never belong to a real player.
STUDENTS = [
    {
        'slug': 'aarav', 'name': 'Aarav Mehta', 'group': 'Beginners',
        'attended': 7, 'homework': 8, 'note': 'Great at spotting forks. Next: slow down before moving.',
        'chess_com': {'username': 'sample.aarav', 'rapid': 742, 'blitz': 655, 'puzzles': 980,
                      'history': [610, 640, 655, 690, 715, 742], 'results': ['Win', 'Loss', 'Win']},
        'look': {'style': 'short', 'hair': '#21161a', 'skin': '#c68a60', 'shirt': '#f2b84b',
                 'background': '#cfe3e2', 'glasses': False},
    },
    {
        'slug': 'lily', 'name': 'Lily Carter', 'group': 'Beginners',
        'attended': 6, 'homework': 7, 'note': 'Asks good questions. Next: castle earlier.',
        'chess_com': {'username': 'sample.lily', 'rapid': 688, 'blitz': 610, 'puzzles': 905,
                      'history': [590, 602, 640, 633, 661, 688], 'results': ['Win', 'Win', 'Loss']},
        'look': {'style': 'long', 'hair': '#b5652b', 'skin': '#f0c4a2', 'shirt': '#5a1230',
                 'background': '#f6e3c5', 'glasses': False},
    },
    {
        'slug': 'mateo', 'name': 'Mateo Silva', 'group': 'Intermediate',
        'attended': 8, 'homework': 9, 'note': 'Strong rook endgames. Next: opening plans.',
        'chess_com': {'username': 'sample.mateo', 'rapid': 1124, 'blitz': 1035, 'puzzles': 1510,
                      'history': [980, 1015, 1040, 1062, 1098, 1124], 'results': ['Win', 'Draw', 'Win']},
        'look': {'style': 'curly', 'hair': '#3b2219', 'skin': '#d6a076', 'shirt': '#2f5d62',
                 'background': '#f3cfd3', 'glasses': True},
    },
    {
        'slug': 'hana', 'name': 'Hana Sato', 'group': 'Intermediate',
        'attended': 5, 'homework': 8, 'note': 'Creative attacker. Next: check for safe squares.',
        'chess_com': {'username': 'sample.hana', 'rapid': 1056, 'blitz': 1102, 'puzzles': 1445,
                      'history': [990, 1020, 1008, 1031, 1040, 1056], 'results': ['Loss', 'Win', 'Win']},
        'look': {'style': 'long', 'hair': '#1d1518', 'skin': '#efc9a4', 'shirt': '#c4814f',
                 'background': '#f8d98f', 'glasses': False},
    },
    {
        'slug': 'noah', 'name': 'Noah Bennett', 'group': 'Tournament group',
        'attended': 7, 'homework': 9, 'note': 'Calm under time pressure. Next: review lost games.',
        'chess_com': {'username': 'sample.noah', 'rapid': 1482, 'blitz': 1420, 'puzzles': 1990,
                      'history': [1350, 1362, 1401, 1433, 1450, 1482], 'results': ['Win', 'Win', 'Draw']},
        'look': {'style': 'short', 'hair': '#7a4a24', 'skin': '#8f5e40', 'shirt': '#5a1230',
                 'background': '#cfe3e2', 'glasses': False},
    },
    {
        'slug': 'zara', 'name': 'Zara Khan', 'group': 'Tournament group',
        'attended': 8, 'homework': 10, 'note': 'Ready for a first tournament. Next: rest between rounds.',
        'chess_com': {'username': 'sample.zara', 'rapid': 1535, 'blitz': 1468, 'puzzles': 2075,
                      'history': [1390, 1428, 1445, 1490, 1512, 1535], 'results': ['Win', 'Draw', 'Win']},
        'look': {'style': 'bun', 'hair': '#2a1a14', 'skin': '#d19c72', 'shirt': '#f2b84b',
                 'background': '#f3cfd3', 'glasses': True},
    },
]

CLASSES = [
    {'time': '4:00 PM', 'group': 'Beginners', 'topic': 'Forks and pins'},
    {'time': '5:15 PM', 'group': 'Intermediate', 'topic': 'Rook endgames'},
    {'time': '6:30 PM', 'group': 'Tournament group', 'topic': 'Game review'},
]

# The sample parent page follows one student from the list above.
PARENT = {
    'name': 'Laura Bennett',
    'child': 'noah',  # The student's "slug".
    'class_minutes': 60,
    'next_class': 'Tuesday at 6:30 PM (Game review)',
    # score is out of 10. None means the homework is not done yet.
    'homework': [
        {'task': 'Mate in two, set 4', 'score': None},
        {'task': 'Review your last lost game', 'score': 9},
        {'task': 'Rook and pawn endings', 'score': 8},
        {'task': 'Knight forks, set 2', 'score': 10},
        {'task': 'Opening plan as white', 'score': 9},
        {'task': 'Mate in two, set 3', 'score': 9},
    ],
    'ratings': [
        {'source': 'FIDE', 'type': 'Standard', 'rating': 1428, 'updated': 'Dec 1, 2026'},
        {'source': 'Chess.com', 'type': 'Rapid', 'rating': 1482, 'updated': 'Dec 31, 2026'},
        {'source': 'Lichess', 'type': 'Rapid', 'rating': 1690, 'updated': 'Dec 31, 2026'},
    ],
    # None means the source does not tell us, so the page says so instead of guessing.
    'playing_time': [
        {'source': 'Practice on this website', 'minutes': 200},
        {'source': 'Lichess', 'minutes': 840},
        {'source': 'Chess.com', 'minutes': None},
    ],
}
