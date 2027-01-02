import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from unittest import skipUnless

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .views import KINDS, LEVELS

HERE = Path(__file__).parent
FILES = HERE / 'static' / 'chessboard'


def has_node():
    """True when Node 22.7 or newer is installed. Older versions cannot read these files."""
    if not shutil.which('node'):
        return False
    version = subprocess.run(['node', '--version'], capture_output=True, text=True).stdout
    return tuple(int(part) for part in re.findall(r'\d+', version)[:2]) >= (22, 7)


class PageTests(TestCase):
    def setUp(self):
        self.pages = [reverse(f'chessboard:{name}') for name in ('hub', 'tactics', 'analysis')]

    def test_anyone_can_open_the_pages(self):
        for page in self.pages:
            with self.subTest(page=page):
                self.assertEqual(self.client.get(page).status_code, 200)

    def test_start_page_and_top_bar_lead_to_the_choices(self):
        hub, tactics, analysis = self.pages
        self.assertContains(self.client.get('/'), f'href="{hub}"')
        response = self.client.get(hub)
        for page in (tactics, analysis):
            self.assertContains(response, f'href="{page}"')

    def test_every_file_on_the_pages_exists(self):
        for page in self.pages:
            html = self.client.get(page).content.decode()
            names = re.findall(r'"/static/([^"]+)"', html)
            self.assertGreater(len(names), 3)
            for name in names:
                with self.subTest(page=page, name=name):
                    self.assertTrue(finders.find(name))

    def test_credits_and_the_engines_source_code_are_on_every_page(self):
        # The licence of the engine asks for this. See static/chessboard/vendor/README.md.
        for page in self.pages:
            response = self.client.get(page)
            self.assertContains(response, 'https://github.com/nmrugg/stockfish.js/tree/v19.0.2')
            self.assertContains(response, 'Colin M.L. Burnett')


class FileTests(SimpleTestCase):
    def test_code_and_colors_name_only_files_that_exist(self):
        for file in [*FILES.glob('*.js'), *FILES.glob('*.css')]:
            for name in re.findall(r"from '\./([^']+)'|url\(\"([^\"]+)\"\)", file.read_text('utf-8')):
                with self.subTest(file=file.name, name=name):
                    self.assertTrue((FILES / (name[0] or name[1])).is_file())

    def test_licences_stay_next_to_the_files_they_belong_to(self):
        for name in ('vendor/stockfish-LICENSE.txt', 'vendor/chess.js-LICENSE.txt', 'pieces/LICENSE.txt'):
            self.assertTrue((FILES / name).is_file(), name)

    def test_puzzles_fit_the_choices_on_the_page(self):
        levels = defaultdict(set)
        for _, _, _, rating, kinds in json.loads((FILES / 'puzzles.json').read_text('utf-8')):
            for kind in kinds:
                levels[kind].add(sum(rating >= end for end in (900, 1200, 1500, 1800)) + 1)
        self.assertEqual(set(levels), {kind for kind, _ in KINDS})
        for kind, found in levels.items():
            # Only "trapped piece" has no easy puzzles. The page then asks for another level.
            self.assertGreaterEqual(len(found), len(LEVELS) - 1, kind)


@skipUnless(has_node(), 'Node 22.7 or newer is needed for the JavaScript tests.')
class JavaScriptTests(SimpleTestCase):
    def test_the_javascript_tests_pass(self):
        files = sorted(str(file) for file in (HERE / 'js_tests').glob('*.test.mjs'))
        self.assertEqual(len(files), 3)
        result = subprocess.run(
            ['node', '--test', *files], capture_output=True, text=True, encoding='utf-8', timeout=120
        )
        self.assertEqual(result.returncode, 0, result.stdout[-4000:])
