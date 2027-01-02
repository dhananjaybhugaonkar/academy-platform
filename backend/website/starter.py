"""The first words of a new website, so the owner changes words instead of filling in empty boxes.

Only sentences that are true for every academy on this platform belong here. Never add numbers of
students, prizes or reviews: those must come from the academy itself.
"""

from django.contrib.staticfiles import finders
from django.core.files import File
from django.db import transaction

from academies.models import Membership
from pages.sample_data import ACADEMY, OWNER

from .models import Item, WebsiteContent
from .photos import safe_photo

WORDS = {
    'badge': 'Free demo class, no account needed',
    'headline': 'Learn chess,',
    'headline_end': 'one good move at a time.',
    'tagline': 'Online chess classes that are ___.',
    'changing_words': 'live and friendly\nfun for kids\neasy to join',
}

REASONS = [
    ('video', 'Live online classes', 'Your child meets the coach in a live class on Zoom or Google Meet. One click on this website opens it.'),
    ('book-open', 'Homework after class', 'The coach gives homework on this website, and you see the score when it is done.'),
    ('target', 'Parents see the progress', 'Your own page shows the classes your child attended, the homework and notes from the coach.'),
    ('puzzle', 'Free practice at home', 'Solve puzzles, play against the computer and study your games on the chess board of this website.'),
    ('graduation-cap', 'Courses step by step', 'Each course has its own level, so your child learns new things without getting lost.'),
    ('smile', 'Try it first', 'The first class is a free demo. You do not need an account to book it.'),
]

QUESTIONS = [
    ('How do the online classes work?', 'Your coach plans the class on this website. You sign in, click "Join class" on your own page, and the class opens in Zoom or Google Meet.'),
    ('What does my child need?', 'A computer or tablet with internet, a camera and a microphone. A real chess board is nice to have, but you do not need one.'),
    ('Which course is right for my child?', 'Book a free demo class. The coach then sees what your child knows already and helps you choose.'),
    ('Do I need an account to book the free demo?', 'No. Tell us your name, your phone number and the times that suit you, and we will contact you. You get an account when your child joins a course.'),
    ('Can I see how my child is doing?', 'Yes. Your own page shows the classes, the homework with its scores, and notes from the coach.'),
]

# Links to a search, so they never point to one product that may be sold out.
PRODUCTS = [
    ('Roll-up chess set', 'Light, easy to carry and easy to store. Good for classes and tournaments.', 'roll up tournament chess set'),
    ('Wooden chess board', 'A board that can stay on the table, always ready for the next game.', 'wooden chess set'),
    ('Magnetic travel set', 'The pieces stay in place in a car, a train or a plane.', 'magnetic travel chess set'),
    ('Chess clock', 'For games with a time limit, and to practise before a first tournament.', 'digital chess clock'),
    ('Score book', 'Write down your moves, and study the game later with your coach.', 'chess score book'),
    ('Chess books for children', 'Puzzles and lessons to read at home.', 'chess books for kids'),
]


@transaction.atomic
def add_starter_texts(academy):
    """Fills only what is still empty. Words that the owner saved stay as they are."""
    content, _ = WebsiteContent.objects.get_or_create(academy=academy)
    owner = academy.memberships.filter(
        role=Membership.Role.OWNER, status=Membership.Status.ACTIVE
    ).select_related('user').first()
    name = owner.user.get_full_name() if owner else ''
    role = 'Owner'
    if owner and academy.memberships.filter(
        user=owner.user, role=Membership.Role.COACH, status=Membership.Status.ACTIVE
    ).exists():
        role = 'Owner and coach'
    pictures = {}
    if academy.slug == ACADEMY['slug']:  # The first academy has its pictures in this project.
        name = OWNER['name']
        pictures = {
            'logo': ACADEMY['logo'], 'home_photo': ACADEMY['photo'], 'owner_photo': OWNER['photo'],
        }
    words = {
        **WORDS,
        'about': f'{academy.name} teaches chess in live online classes. Students learn something new in '
        'class, practise it at home and get homework that their coach looks at.',
        'owner_name': name,
        'owner_role': role if name else '',
        'photo_name': name if pictures else '',
        'photo_line': f'{role}, {academy.name}' if pictures else '',
    }
    for field, text in words.items():
        if not getattr(content, field):
            setattr(content, field, text)
    for field, path in pictures.items():
        if not getattr(content, field):
            with open(finders.find(path), 'rb') as file:
                setattr(content, field, safe_photo(File(file)))
    content.save()

    courses = academy.courses.filter(is_published=True).count()
    lists = {
        'number': [
            *([{'title': str(courses), 'subtitle': 'courses, step by step'}] if courses > 1 else []),
            {'title': '700+', 'subtitle': 'free chess puzzles'},
            {'title': 'Free', 'subtitle': 'first demo class'},
        ],
        'reason': [{'icon': icon, 'title': title, 'text': text} for icon, title, text in REASONS],
        'question': [{'title': title, 'text': text} for title, text in QUESTIONS],
        'product': [
            {'title': title, 'text': text, 'link': f'https://www.amazon.com/s?k={words.replace(" ", "+")}'}
            for title, text, words in PRODUCTS
        ],
    }
    for kind, rows in lists.items():
        if not academy.website_items.filter(kind=kind).exists():
            Item.objects.bulk_create(
                Item(academy=academy, kind=kind, position=place, **row)
                for place, row in enumerate(rows, start=1)
            )
