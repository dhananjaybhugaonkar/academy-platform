from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from academies.models import Academy
from academies.testing import AcademyTestCase

from .models import Course

DATA = {
    'name': 'Endgames', 'slug': 'endgames', 'subject': 'Chess', 'position': 2, 'is_published': 'on',
}


class PublicCourseTests(AcademyTestCase):
    def test_visitors_see_courses_and_an_empty_fee(self):
        response = self.client.get('/courses/knights/')
        self.assertContains(response, 'Beginner')
        self.assertContains(response, 'Ask us about the fee')
        self.assertContains(self.client.get('/courses/knights/beginner/'), 'Ask us about the fee')

    def test_hidden_or_other_academys_course_is_not_found(self):
        Course.objects.create(academy=self.knights, name='Secret', slug='secret', is_published=False)
        self.assertNotContains(self.client.get('/courses/knights/'), 'Secret')
        for url in ('/courses/knights/secret/', '/courses/rooks/beginner/', '/courses/nobody/'):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_fee_text(self):
        for fee, text in (('0', 'Free'), ('3000', '₹3,000 per month'), ('49.50', '₹49.50 per month')):
            course = Course(fee=Decimal(fee), currency='INR', fee_period='month')
            self.assertEqual(course.fee_text, text)


class ManageCourseTests(AcademyTestCase):
    def setUp(self):
        self.list_url = reverse('courses:list', args=[self.knights.pk])
        self.new_url = reverse('courses:new', args=[self.knights.pk])
        self.edit_url = reverse('courses:edit', args=[self.knights.pk, self.course.pk])
        self.client.force_login(self.owner)

    def test_owner_adds_a_course_and_later_a_fee(self):
        self.assertRedirects(self.client.post(self.new_url, DATA), self.list_url)
        course = self.knights.courses.get(slug='endgames')
        self.assertIsNone(course.fee)
        url = reverse('courses:edit', args=[self.knights.pk, course.pk])
        self.client.post(url, {**DATA, 'fee': '3000', 'currency': 'INR', 'fee_period': 'month'})
        self.assertContains(self.client.get('/courses/knights/'), '₹3,000 per month')

    def test_fee_needs_a_currency_and_cannot_be_negative(self):
        response = self.client.post(self.new_url, {**DATA, 'fee': '3000'})
        self.assertEqual(set(response.context['form'].errors), {'currency', 'fee_period'})
        response = self.client.post(
            self.new_url, {**DATA, 'fee': '-5', 'currency': 'INR', 'fee_period': 'month'}
        )
        self.assertIn('fee', response.context['form'].errors)

    def test_same_web_name_twice_is_refused_without_crashing(self):
        response = self.client.post(self.new_url, {**DATA, 'slug': 'beginner'})
        self.assertIn('slug', response.context['form'].errors)

    def test_everyone_else_is_refused(self):
        urls = [self.list_url, self.new_url, self.edit_url]
        self.assert_not_found(self.blocked_people(), urls)
        self.assert_sign_in_needed(urls)
        self.client.force_login(self.other_owner)
        mixed = reverse('courses:edit', args=[self.rooks.pk, self.course.pk])
        self.assertEqual(self.client.get(mixed).status_code, 404)


class ChessCoursesCommandTests(AcademyTestCase):
    def test_adds_five_courses_once_with_empty_fees(self):
        academy = Academy.objects.create(name='Chess', slug='chess-hacks')
        for _ in range(2):
            call_command('add_chess_courses', stdout=StringIO())
        self.assertEqual(academy.courses.count(), 5)
        self.assertFalse(academy.courses.exclude(fee=None).exists())
        with self.assertRaises(CommandError):
            call_command('add_chess_courses', slug='nobody')
