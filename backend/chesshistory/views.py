"""The "History of chess" pages. Anyone may open them, and they use no database.

All words are in facts.py. The boards come from the chessboard app.
"""

import math

from django.shortcuts import render

from . import facts

# The part of the earth on the map (static/chesshistory/map.svg), in degrees, and its size.
WEST, EAST, SOUTH, NORTH = -14, 96, 6, 64
MAP_WIDTH, MAP_HEIGHT = 1000, 709


def on_map(longitude, latitude):
    """Where a town lies on the map, counted from its top left corner. The map uses Mercator's way."""

    def high(degrees):
        return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(degrees) / 2)))

    scale = MAP_WIDTH / (EAST - WEST)
    return round((longitude - WEST) * scale), round((high(NORTH) - high(latitude)) * scale)


def chapter(request, page, **context):
    """Shows one chapter, with the tabs for all chapters and a link to the next one."""
    chapters = [
        {'page': key, 'short': short, 'title': title, 'icon': icon, 'text': text}
        for key, short, title, icon, text in facts.CHAPTERS
    ]
    place = [item['page'] for item in chapters].index(page)
    return render(request, f'chesshistory/{page}.html', {
        'chapters': chapters,
        'chapter': chapters[place],
        'next_chapter': chapters[place + 1] if place + 1 < len(chapters) else None,
        'sources': facts.SOURCES[page],
        **context,
    })


def start(request):
    return chapter(request, 'start', army=facts.ARMY)


def curve(start, end):
    """The way from one stop to another, as an SVG path that bends a little to the north."""
    (x1, y1), (x2, y2) = start, end
    bend = math.hypot(x2 - x1, y2 - y1) * 0.18
    return f'M{x1} {y1}Q{(x1 + x2) // 2} {round((y1 + y2) / 2 - bend)} {x2} {y2}'


def journey(request):
    places = [on_map(longitude, latitude) for _, _, longitude, latitude, *_ in facts.JOURNEY]
    stops = []
    for place, (when, where, _, _, came_from, title, text) in zip(places, facts.JOURNEY):
        stops.append({
            'when': when, 'where': where, 'title': title, 'text': text,
            'way': '' if came_from is None else curve(places[came_from], place),
            'left': place[0] * 100 / MAP_WIDTH, 'top': place[1] * 100 / MAP_HEIGHT,
        })
    return chapter(request, 'journey', stops=stops, width=MAP_WIDTH, height=MAP_HEIGHT)


def rules(request):
    names = ('kind', 'old', 'now', 'then', 'today', 'text')
    return chapter(request, 'rules', pieces=[dict(zip(names, piece)) for piece in facts.PIECES])


def champions(request):
    def rows(people):
        return [
            {'first': first, 'last': last, 'name': name, 'country': country, 'text': text}
            for first, last, name, country, text in people
        ]

    lists = [('open', 'World champions', rows(facts.CHAMPIONS)),
             ('women', "Women's world champions", rows(facts.WOMEN_CHAMPIONS))]
    return chapter(request, 'champions', lists=lists, first_year=facts.CHAMPIONS[0][0])


def games(request):
    return chapter(request, 'games', games=facts.GAMES)


def grains(request):
    return chapter(request, 'grains')


def computers(request):
    return chapter(request, 'computers', steps=facts.COMPUTERS)


def quiz(request):
    questions = [
        {'question': question, 'right': right, 'wrong': wrong, 'text': text}
        for question, right, wrong, text in facts.QUESTIONS
    ]
    return chapter(request, 'quiz', questions=questions)
