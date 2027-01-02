import json
from pathlib import Path

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from pages.testing import javascript_problems, missing_files, needs_node

from . import facts
from .views import MAP_HEIGHT, MAP_WIDTH, on_map

PAGES = [page for page, *_ in facts.CHAPTERS]


class PageTests(TestCase):
    def test_anyone_can_read_every_chapter(self):
        for page in PAGES:
            with self.subTest(page=page):
                response = self.client.get(reverse(f'chesshistory:{page}'))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(missing_files(response), [])
                for name, url in facts.SOURCES[page]:
                    self.assertContains(response, url)
                for other in PAGES:
                    self.assertContains(response, f'href="{reverse(f"chesshistory:{other}")}"')

    def test_each_chapter_leads_to_the_next_one(self):
        for page, following in zip(PAGES[1:], PAGES[2:]):
            response = self.client.get(reverse(f'chesshistory:{page}'))
            self.assertEqual(response.context['next_chapter']['page'], following)
        self.assertIsNone(self.client.get(reverse('chesshistory:quiz')).context['next_chapter'])


class FactTests(SimpleTestCase):
    """Catches mistakes when somebody changes facts.py."""

    def test_every_stop_is_on_the_map(self):
        self.assertEqual(on_map(-14, 64), (0, 0))
        self.assertEqual(on_map(96, 6), (MAP_WIDTH, MAP_HEIGHT))
        for place, (when, where, longitude, latitude, came_from, *_) in enumerate(facts.JOURNEY):
            with self.subTest(where=where):
                left, top = on_map(longitude, latitude)
                self.assertTrue(20 < left < MAP_WIDTH - 20 and 20 < top < MAP_HEIGHT - 20)
                self.assertTrue(came_from is None or came_from < place)

    def test_champions_follow_each_other(self):
        for people in (facts.CHAMPIONS, facts.WOMEN_CHAMPIONS):
            self.assertEqual([last for _, last, *_ in people].index(None), len(people) - 1)
            for (first, last, name, *_), (following, *_) in zip(people, people[1:]):
                with self.subTest(name=name):
                    self.assertLess(first, last)
                    self.assertLessEqual(last, following)

    def test_every_quiz_question_has_one_right_answer(self):
        questions = [question for question, *_ in facts.QUESTIONS]
        self.assertGreater(len(questions), 10)
        self.assertEqual(len(set(questions)), len(questions))
        for question, right, wrong, text in facts.QUESTIONS:
            with self.subTest(question=question):
                self.assertEqual(len({right, *wrong}), 4)
                self.assertTrue(text)


@needs_node
class JavaScriptTests(SimpleTestCase):
    def test_old_moves_and_famous_games(self):
        folder = Path(__file__).parent / 'js_tests'
        self.assertEqual(javascript_problems(folder, FAMOUS_GAMES=json.dumps(facts.GAMES)), '')
