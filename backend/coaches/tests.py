import tempfile
from datetime import timedelta
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from academies.testing import Status
from classes.models import Submission
from classes.tests import ClassTestCase
from demos.models import DemoRequest
from website.tests import picture

from .models import CoachProfile


class CoachPageTests(ClassTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.me = reverse('coaches:me', args=[self.knights.pk])
        self.edit = reverse('coaches:edit', args=[self.knights.pk])
        self.detail = reverse('coaches:detail', args=[self.knights.pk, self.coach.pk])
        self.client.force_login(self.coach.user)

    def test_coach_sees_their_own_work_and_nobody_elses(self):
        demo = {
            'academy': self.knights, 'email': 'd@example.com', 'phone': '555-010000', 'level': 'new',
            'preferred_times': 'Any', 'demo_time': timezone.now(), 'status': 'booked',
        }
        DemoRequest.objects.create(parent_name='My demo', coach=self.coach, **demo)
        DemoRequest.objects.create(parent_name='Other demo', coach=self.second_coach, **demo)
        now = timezone.now()
        Submission.objects.create(homework=self.homework, student=self.child, submitted_at=now)
        Submission.objects.create(homework=self.homework2, student=self.child2, submitted_at=now)
        self.group2.sessions.create(starts_at=now + timedelta(hours=1), topic='Other topic')
        response = self.client.get(self.me)
        for text in ('Monday group', '1 student', 'Pins', 'Start class', 'My demo', 'Mark attendance', 'Mate in one'):
            self.assertContains(response, text)
        for text in ('Friday group', 'Other topic', 'Other demo', 'Kim', 'Rook endings', 'd@example.com', 'pat@'):
            self.assertNotContains(response, text)

    def test_marked_and_scored_work_leaves_the_to_do_list(self):
        self.past.attendance.create(student=self.child, present=True)
        Submission.objects.create(
            homework=self.homework, student=self.child, submitted_at=timezone.now(), score=8
        )
        self.assertContains(self.client.get(self.me), 'Nothing to do')

    def test_a_class_stays_on_the_page_until_it_ends(self):
        self.soon.starts_at = timezone.now() - timedelta(minutes=30)
        self.soon.save()
        self.assertEqual(self.client.get(self.me).context['next'], self.soon)
        self.soon.starts_at = timezone.now() - timedelta(minutes=61)
        self.soon.save()
        self.assertIsNone(self.client.get(self.me).context['next'])

    def test_page_works_for_a_new_coach(self):
        self.group.sessions.all().delete()
        self.group.delete()
        response = self.client.get(self.me)
        self.assertContains(response, 'No groups yet')
        self.assertContains(response, 'No classes planned')

    def test_owner_and_admin_see_a_coach_but_cannot_start_their_class(self):
        for user in (self.owner, self.admin):
            self.client.force_login(user)
            response = self.client.get(self.detail)
            self.assertContains(response, 'Monday group')
            self.assertNotContains(response, 'Start class')
            self.assertNotContains(response, 'Edit my profile')
        for person in (self.other_coach, self.family.membership):
            url = reverse('coaches:detail', args=[self.knights.pk, person.pk])
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_everyone_else_is_refused(self):
        people = [user for user in self.blocked_people() if user != self.coach.user]
        urls = [self.me, self.edit, self.detail]
        self.assert_not_found([*people, self.other_coach.user], urls)
        self.assert_not_found([self.owner, self.admin], [self.me, self.edit])
        self.assert_not_found([self.coach.user, self.second_coach.user], [self.detail])
        self.assert_sign_in_needed(urls)

    def test_paused_coach_is_refused(self):
        self.coach.status = Status.SUSPENDED
        self.coach.save()
        self.assert_not_found([self.coach.user], [self.me, self.edit])

    def save(self, **changes):
        return self.client.post(self.edit, {'name': 'Robin Example', 'about': 'I love endings', **changes})

    def test_coach_changes_their_own_profile(self):
        photo = SimpleUploadedFile('me.png', picture((60, 60), 'PNG'), 'image/png')
        self.assertRedirects(self.save(photo=photo), self.me)
        profile = CoachProfile.objects.get()
        self.assertEqual(profile.membership, self.coach)
        response = self.client.get(self.me)
        for text in ('Robin Example', 'I love endings', profile.photo.url):
            self.assertContains(response, text)
        self.second_coach.user.refresh_from_db()
        self.assertEqual(self.second_coach.user.get_full_name(), '')
        self.save(name='')
        self.coach.user.refresh_from_db()
        self.assertEqual(self.coach.user.get_full_name(), 'Robin Example')

    def test_old_photo_is_deleted_and_an_empty_box_keeps_the_photo(self):
        for size in ((50, 50), (60, 60)):
            self.save(photo=SimpleUploadedFile('me.png', picture(size, 'PNG'), 'image/png'))
        self.save()
        self.assertEqual(len([path for path in self.folder.rglob('*') if path.is_file()]), 1)
        self.assertTrue(CoachProfile.objects.get().photo)

    def test_a_file_that_is_not_a_photo_is_refused(self):
        response = self.save(photo=SimpleUploadedFile('me.jpg', b'<script>', 'image/jpeg'))
        self.assertIn('photo', response.context['form'].errors)
        self.assertFalse(CoachProfile.objects.exists())
