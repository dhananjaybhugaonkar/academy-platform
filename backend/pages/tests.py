import re

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .sample_data import ACADEMY, CLASSES, OWNER, PARENT, STUDENTS
from .testing import missing_files, names_in
from .views import find_student, hours_and_minutes, rating_chart

SAMPLE_NOTICE = 'The people and numbers on it are made up.'


class PageTests(TestCase):
    def test_every_file_on_the_sample_pages_exists(self):
        for page in ('sample_dashboard', 'sample_parent'):
            self.assertEqual(missing_files(self.client.get(reverse(f'pages:{page}'))), [])

    def test_dashboard_links_to_every_student(self):
        response = self.client.get(reverse('pages:sample_dashboard'))
        self.assertContains(response, SAMPLE_NOTICE)
        for student in STUDENTS:
            self.assertContains(response, reverse('pages:sample_student', args=[student['slug']]))

    def test_every_student_profile_opens(self):
        for student in STUDENTS:
            with self.subTest(student=student['slug']):
                response = self.client.get(reverse('pages:sample_student', args=[student['slug']]))
                self.assertContains(response, student['name'])
                self.assertContains(response, SAMPLE_NOTICE)

    def test_parent_page_shows_progress_and_where_numbers_come_from(self):
        response = self.client.get(reverse('pages:sample_parent'))
        self.assertContains(response, SAMPLE_NOTICE)
        for text in ('7 of 8', '7 h', '5 of 6', '17 h 20 min', 'Not shared', 'Updated Dec 1, 2026'):
            self.assertContains(response, text)

    def test_parent_page_shows_only_their_own_child(self):
        response = self.client.get(reverse('pages:sample_parent'))
        for student in STUDENTS:
            if student['slug'] != PARENT['child']:
                self.assertNotContains(response, student['name'])

    def test_unknown_student_is_not_found(self):
        response = self.client.get(reverse('pages:sample_student', args=['nobody']))
        self.assertEqual(response.status_code, 404)


class SampleDataTests(SimpleTestCase):
    """Catches typing mistakes when someone edits sample_data.py."""

    def test_numbers_make_sense(self):
        groups = {item['group'] for item in CLASSES}
        for student in STUDENTS:
            with self.subTest(student=student['slug']):
                self.assertIn(student['group'], groups)
                self.assertLessEqual(student['attended'], 8)
                self.assertLessEqual(student['homework'], 10)
                self.assertEqual(student['chess_com']['history'][-1], student['chess_com']['rapid'])

    def test_parent_numbers_match_the_child(self):
        child = find_student(PARENT['child'])
        scores = [item['score'] for item in PARENT['homework'] if item['score'] is not None]
        self.assertEqual(sum(scores) / len(scores), child['homework'])
        chess_com = [row for row in PARENT['ratings'] if row['source'] == 'Chess.com']
        self.assertEqual(chess_com[0]['rating'], child['chess_com']['rapid'])

    def test_every_picture_file_exists(self):
        for picture in (ACADEMY['logo'], ACADEMY['photo'], OWNER['photo']):
            with self.subTest(picture=picture):
                self.assertIsNotNone(finders.find(picture))

    def test_chess_com_names_cannot_be_real_accounts(self):
        for student in STUDENTS:
            self.assertIn('.', student['chess_com']['username'])


class AddOnTests(SimpleTestCase):
    """Add-ons of a browser can put their own style on every page, and it changes parts with the same name."""

    # The names in the well-known ready-made on/off switch that many add-ons use.
    TAKEN = {'switch', 'slider'}

    def test_no_part_of_a_page_has_the_name_of_an_add_on_part(self):
        for file in settings.BASE_DIR.glob('*/templates/**/*.html'):
            with self.subTest(file=file.name):
                names = ' '.join(re.findall(r'class="([^"]*)"', file.read_text('utf-8'))).split()
                self.assertEqual(self.TAKEN.intersection(names), set())
        for file in settings.BASE_DIR.glob('*/static/**/*.css'):
            with self.subTest(file=file.name):
                names = re.findall(r'\.([a-z][\w-]*)', file.read_text('utf-8'))
                self.assertEqual(self.TAKEN.intersection(names), set())


class DrawingTests(SimpleTestCase):
    def test_every_icon_in_the_templates_exists(self):
        for template in settings.BASE_DIR.glob('*/templates/**/*.html'):
            for name in re.findall(r"{% icon '([^']+)' %}", template.read_text('utf-8')):
                with self.subTest(template=template.name, name=name):
                    self.assertIn(name, names_in('pages/icons.svg'))

    def test_minutes_become_hours(self):
        self.assertEqual(hours_and_minutes(200), '3 h 20 min')
        self.assertEqual(hours_and_minutes(420), '7 h')

    def test_chart_rises_with_the_rating_and_handles_no_change(self):
        first, last = rating_chart([100, 200])
        self.assertGreater(first['y'], last['y'])  # On screen, a smaller y is higher up.
        self.assertEqual(len(rating_chart([500, 500, 500])), 3)
