"""The parts of an academy's website, in the words that the owner sees in the editor.

KINDS are lists that the owner fills in, such as reviews. Each one uses only some of the boxes
of the Item model. FORMS are the things an academy has only once, such as its headline.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Kind:
    name: str  # "Reviews from parents"
    one: str  # "review"
    icon: str
    intro: str
    boxes: dict  # The boxes of the form in their order, with the words above them.
    helps: dict = field(default_factory=dict)
    optional: tuple = ()  # Every other box must be filled in.
    permission: str = ''  # Needed before visitors may see it.


KINDS = {
    'number': Kind(
        'Numbers',
        'number',
        'hash',
        'Two to four big numbers under the headline. Use only numbers that are true.',
        {'title': 'The number', 'subtitle': 'What it counts'},
        {'title': 'For example 50, 200+ or 4.9.', 'subtitle': 'For example: students.'},
    ),
    'reason': Kind(
        'Why choose us',
        'reason',
        'award',
        'Cards that tell parents what is good about your academy.',
        {'icon': 'Picture', 'title': 'Short title', 'text': 'One or two sentences'},
    ),
    'person': Kind(
        'Team',
        'person',
        'users',
        'Your coaches and helpers. You come first in the list: your own details are under "About".',
        {'title': 'Name', 'subtitle': 'Role', 'text': 'About this person', 'photo': 'Photo'},
        {'subtitle': 'For example: Chess coach.'},
        optional=('text', 'photo'),
        permission='This person agreed to be on the website.',
    ),
    'review': Kind(
        'Reviews from parents',
        'review',
        'quote',
        'Real words from real parents. Copy them from your Google page, or ask a parent to write to you.',
        {
            'title': "Parent's name", 'subtitle': 'Line under the name', 'text': 'Their words',
            'stars': 'Stars', 'photo': 'Photo',
        },
        {
            'subtitle': 'For example: Google review, May 2026.',
            'text': 'Copy the words exactly as the parent wrote them.',
        },
        optional=('subtitle', 'photo'),
        permission='This is a real review, and the parent allowed us to show it here.',
    ),
    'story': Kind(
        'Student success stories',
        'story',
        'trophy',
        'Be proud of your students: a first tournament, a prize or a big step forward.',
        {
            'title': "Student's first name", 'subtitle': 'What they achieved', 'text': 'The story',
            'photo': 'Photo',
        },
        {'title': 'The first name is enough, because everyone can see this page.'},
        optional=('text', 'photo'),
        permission="The child's parent allowed us to show this name, story and photo.",
    ),
    'photo': Kind(
        'Photos',
        'photo',
        'images',
        'Pictures of your classes, tournaments and events.',
        {'photo': 'Photo', 'title': 'What we see in it'},
        {'title': 'For example: Saturday class. People who cannot see the photo hear these words.'},
        optional=('title',),
        permission='Every adult in this photo, and a parent of every child in it, allowed us to show it.',
    ),
    'question': Kind(
        'Questions and answers',
        'question',
        'circle-question-mark',
        'What parents often ask you on the phone.',
        {'title': 'Question', 'text': 'Answer'},
    ),
    'product': Kind(
        'Shop',
        'product',
        'shopping-bag',
        'Boards, books and clocks that you recommend, with a link to buy them.',
        {
            'title': 'Name', 'text': 'Why it is useful', 'link': 'Link to buy it', 'photo': 'Your own photo of it',
        },
        {
            'link': 'For example the address of the product on Amazon.',
            'photo': "Use a photo that you took. Amazon does not allow copies of its pictures.",
        },
        optional=('text', 'photo'),
    ),
}
NEED_PERMISSION = [key for key, kind in KINDS.items() if kind.permission]

# The pictures an owner can choose for a card.
ICONS = [
    ('trophy', 'Trophy'), ('star', 'Star'), ('medal', 'Medal'), ('target', 'Target'),
    ('rocket', 'Rocket'), ('lightbulb', 'Idea'), ('brain', 'Thinking'), ('puzzle', 'Puzzle'),
    ('book-open', 'Book'), ('graduation-cap', 'Learning'), ('users', 'Group'), ('heart', 'Heart'),
    ('smile', 'Smile'), ('video', 'Online class'), ('calendar-days', 'Calendar'), ('clock', 'Clock'),
    ('shield-check', 'Safe'), ('message-circle', 'Talking'), ('globe', 'World'), ('sparkles', 'Special'),
]


@dataclass(frozen=True)
class Form:
    name: str
    icon: str
    intro: str
    boxes: tuple
    preview: str = ''  # The part of the home page to look at while typing.


FORMS = {
    'look': Form(
        'Name and colors', 'palette', 'Your name, logo and two colors, used on every page.',
        ('logo', 'accent_color'), 'top',
    ),
    'top': Form(
        'Top of the home page', 'type', 'The first thing that parents see.',
        ('badge', 'headline', 'headline_end', 'tagline', 'changing_words', 'home_photo', 'photo_name', 'photo_line'),
        'top',
    ),
    'about': Form(
        'About', 'user-round', 'Your story and your own details.',
        ('about', 'owner_name', 'owner_role', 'owner_bio', 'owner_photo'), 'about',
    ),
    'contact': Form(
        'Contact and links', 'phone', 'How parents can reach you. Everyone can see these. Empty boxes stay hidden.',
        ('email', 'phone', 'whatsapp', 'address', 'google_url', 'instagram_url', 'youtube_url', 'facebook_url'),
        'contact',
    ),
    'amazon': Form(
        'Amazon links', 'shopping-bag', 'Earn a little when somebody buys through a link in your shop.',
        ('amazon_tag',),
    ),
    'parts': Form(
        'Parts of the website', 'layout-dashboard', 'Switch parts on or off. Nothing is deleted.', (),
    ),
    'titles': Form(
        'Headings', 'pencil', 'The heading above each part of the home page.', (), 'reasons',
    ),
}

# What the owner can switch off. Lists that are empty are always hidden.
PARTS = [
    ('reasons', 'Why choose us'),
    ('courses', 'Courses'),
    ('about', 'About'),
    ('team', 'Team'),
    ('chess', 'Chess board pages, and the puzzle of the day on the home page'),
    ('history', 'History of chess pages'),
    ('reviews', 'Reviews from parents'),
    ('stories', 'Student success stories'),
    ('photos', 'Photos'),
    ('questions', 'Questions and answers'),
    ('shop', 'Shop'),
]

# The usual headings on the home page. The owner can write their own.
TITLES = {
    'reasons': 'Why families choose us',
    'courses': 'Our courses',
    'about': 'About the academy',
    'team': 'Meet the team',
    'chess': 'Puzzle of the day',
    'reviews': 'What parents say about us',
    'stories': 'Our students, our pride',
    'photos': 'Moments from our classes',
    'questions': 'Questions and answers',
    'end': 'Ready for the first move?',
}
