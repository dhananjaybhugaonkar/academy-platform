from django.test import TestCase
from django.urls import reverse

from .views import PUZZLE, board_squares


class PageTests(TestCase):
    def test_home_page_opens_without_signing_in(self):
        self.assertContains(self.client.get('/'), 'Academy Platform')

    def test_sample_dashboard_says_its_data_is_made_up(self):
        response = self.client.get(reverse('pages:sample_dashboard'))
        self.assertContains(response, 'Everything here is made up')

    def test_board_has_64_squares_and_a_light_bottom_right_corner(self):
        squares = board_squares(PUZZLE)
        self.assertEqual(len(squares), 64)
        self.assertFalse(squares[-1]['dark'])
