from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from .sample_data import ACADEMY, CLASSES, COACHES, OWNER, PARENT, STUDENTS
from .views import PUZZLE, board_squares, find_student, hours_and_minutes, rating_chart

SAMPLE_NOTICE = 'coaches, students, contact details and numbers are made up'


class PageTests(TestCase):
    def test_home_page_shows_the_academy_owner_and_coaches(self):
        response = self.client.get('/')
        for text in (ACADEMY['name'], 'About the academy', OWNER['name'], SAMPLE_NOTICE):
            self.assertContains(response, text)
        for coach in COACHES:
            self.assertContains(response, coach['name'])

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


class SampleDataTests(TestCase):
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
        people = [OWNER, *COACHES, *STUDENTS]
        pictures = [ACADEMY['logo'], ACADEMY['photo']]
        pictures += [person['photo'] for person in people if 'photo' in person]
        for picture in pictures:
            with self.subTest(picture=picture):
                self.assertIsNotNone(finders.find(picture))

    def test_chess_com_names_cannot_be_real_accounts(self):
        for student in STUDENTS:
            self.assertIn('.', student['chess_com']['username'])


class DrawingTests(TestCase):
    def test_minutes_become_hours(self):
        self.assertEqual(hours_and_minutes(200), '3 h 20 min')
        self.assertEqual(hours_and_minutes(420), '7 h')

    def test_board_has_64_squares_and_a_light_bottom_right_corner(self):
        squares = board_squares(PUZZLE)
        self.assertEqual(len(squares), 64)
        self.assertFalse(squares[-1]['dark'])

    def test_chart_rises_with_the_rating_and_handles_no_change(self):
        first, last = rating_chart([100, 200])
        self.assertGreater(first['y'], last['y'])  # On screen, a smaller y is higher up.
        self.assertEqual(len(rating_chart([500, 500, 500])), 3)
