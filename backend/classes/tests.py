from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from academies.testing import AcademyTestCase, Status
from demos.models import DemoRequest
from families.models import Student

from .models import Attendance, ClassSession, Group, Homework, Submission


class ClassTestCase(AcademyTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.group = Group.objects.create(
            academy=cls.knights, course=cls.course, name='Monday group', coach=cls.coach,
            meeting_url='https://meet.example/monday',
        )
        cls.group.students.add(cls.child)
        cls.group2 = Group.objects.create(
            academy=cls.knights, course=cls.course, name='Friday group', coach=cls.second_coach,
            meeting_url='https://meet.example/friday',
        )
        cls.group2.students.add(cls.child2)
        now = timezone.now()
        cls.past = ClassSession.objects.create(
            group=cls.group, starts_at=now - timedelta(days=1), note='Practice forks'
        )
        cls.soon = ClassSession.objects.create(
            group=cls.group, starts_at=now + timedelta(days=1), topic='Pins'
        )
        cls.homework = Homework.objects.create(group=cls.group, title='Mate in one')
        cls.homework2 = Homework.objects.create(group=cls.group2, title='Rook endings')

    def url(self, name, *args):
        return reverse(f'classes:{name}', args=[self.knights.pk, *args])


class AccessTests(ClassTestCase):
    def staff_urls(self):
        self.post_only = (
            self.url('attendance', self.past.pk), self.url('session_cancel', self.soon.pk),
            self.url('session_open', self.soon.pk),
        )
        return [
            self.url('group', self.group.pk), self.url('session_new', self.group.pk),
            self.url('homework_new', self.group.pk), self.url('session', self.past.pk),
            self.url('session', self.soon.pk), self.url('session_online', self.soon.pk),
            self.url('homework', self.homework.pk), self.url('homework_edit', self.homework.pk),
            self.url('score', self.homework.pk, self.child.pk), *self.post_only,
        ]

    def test_owner_admin_and_own_coach_can_open_everything(self):
        urls = [url for url in self.staff_urls() if url not in self.post_only]
        for user in (self.owner, self.admin, self.coach.user):
            self.client.force_login(user)
            for url in urls:
                with self.subTest(user=user.email, url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_everyone_else_is_refused(self):
        people = [user for user in self.blocked_people() if user != self.coach.user]
        people += [self.second_coach.user, self.other_coach.user]
        urls = self.staff_urls()
        self.assert_not_found(people, urls)
        self.assert_sign_in_needed(urls)
        self.assertTrue(ClassSession.objects.filter(pk=self.soon.pk).exists())
        self.assertFalse(Attendance.objects.exists())

    def test_coach_loses_their_groups_when_paused(self):
        self.coach.status = Status.SUSPENDED
        self.coach.save()
        self.assert_not_found([self.coach.user], self.staff_urls())

    def test_coach_sees_only_their_own_groups_and_cannot_change_them(self):
        self.client.force_login(self.coach.user)
        response = self.client.get(self.url('groups'))
        self.assertContains(response, 'Monday group')
        self.assertNotContains(response, 'Friday group')
        for url in (self.url('group_new'), self.url('group_edit', self.group.pk)):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_coach_does_not_see_parent_contact_details(self):
        self.client.force_login(self.coach.user)
        for url in self.staff_urls():
            self.assertNotContains_if_ok(self.client.get(url), 'pat@example.com')

    def assertNotContains_if_ok(self, response, text):
        if response.status_code == 200:
            self.assertNotContains(response, text)

    def test_coach_sees_booked_demos_given_to_them(self):
        details = {
            'academy': self.knights, 'email': 'd@example.com', 'phone': '555-010000', 'level': 'new',
            'preferred_times': 'Any', 'demo_time': timezone.now(), 'status': 'booked',
        }
        DemoRequest.objects.create(parent_name='Mine', coach=self.coach, **details)
        DemoRequest.objects.create(parent_name='Theirs', coach=self.second_coach, **details)
        self.client.force_login(self.coach.user)
        response = self.client.get(self.url('groups'))
        self.assertContains(response, 'Mine')
        self.assertNotContains(response, 'Theirs')
        self.assertNotContains(response, 'd@example.com')


class GroupTests(ClassTestCase):
    def setUp(self):
        self.client.force_login(self.owner)
        self.data = {'name': 'New group', 'course': self.course.pk, 'is_active': 'on'}

    def test_owner_makes_a_group(self):
        self.client.post(
            self.url('group_new'),
            {**self.data, 'coach': self.coach.pk, 'students': [self.child.pk, self.child2.pk]},
        )
        self.assertEqual(Group.objects.get(name='New group').students.count(), 2)

    def test_choices_from_another_academy_are_refused(self):
        _, stranger = self.add_family('far@example.com', self.rooks, 'Far Child')
        response = self.client.post(
            self.url('group_new'),
            {**self.data, 'coach': self.other_coach.pk, 'students': [stranger.pk]},
        )
        self.assertEqual(set(response.context['form'].errors), {'coach', 'students'})

    def test_dangerous_link_is_refused(self):
        response = self.client.post(
            self.url('group_new'), {**self.data, 'meeting_url': 'javascript:alert(1)'}
        )
        self.assertIn('meeting_url', response.context['form'].errors)


class SessionTests(ClassTestCase):
    def setUp(self):
        self.client.force_login(self.coach.user)

    def test_weekly_classes_keep_the_same_local_time_when_clocks_change(self):
        self.client.post(
            self.url('session_new', self.group.pk),
            {
                'starts_at': '2027-03-10T17:00', 'minutes': 45, 'topic': 'Plans', 'weeks': 2,
                'where': 'own',
            },
        )
        times = [item.starts_at.isoformat() for item in ClassSession.objects.filter(topic='Plans')]
        # New York moves its clocks on March 14, 2027, so the UTC hour changes.
        self.assertEqual(times, ['2027-03-10T22:00:00+00:00', '2027-03-17T21:00:00+00:00'])

    def test_attendance_is_saved_for_group_students_only(self):
        url = self.url('attendance', self.past.pk)
        self.client.post(url, {'present': [self.child.pk, self.child2.pk]})
        mark = Attendance.objects.get()
        self.assertEqual((mark.student, mark.present), (self.child, True))
        self.client.post(url, {})
        self.assertFalse(Attendance.objects.get().present)

    def test_no_attendance_before_the_class_starts(self):
        self.client.post(self.url('attendance', self.soon.pk), {'present': [self.child.pk]})
        self.assertFalse(Attendance.objects.exists())

    def test_only_a_future_class_can_be_cancelled(self):
        for session in (self.past, self.soon):
            self.client.post(self.url('session_cancel', session.pk))
        self.assertEqual(list(ClassSession.objects.all()), [self.past])

    def test_mistake_in_the_form_does_not_crash(self):
        response = self.client.post(self.url('session', self.soon.pk), {'starts_at': '', 'minutes': 1})
        self.assertEqual(set(response.context['form'].errors), {'starts_at', 'minutes'})


class ParentTests(ClassTestCase):
    def setUp(self):
        self.client.force_login(self.parent)
        self.page = self.url('my_children')
        self.answer_url = self.url('my_homework', self.child.pk, self.homework.pk)

    def test_parent_sees_their_child_and_nobody_else(self):
        Attendance.objects.create(session=self.past, student=self.child, present=True)
        response = self.client.get(self.page)
        for text in ('Sam Example', '1 of 1', 'Pins', 'https://meet.example/monday', 'Mate in one', 'Practice forks'):
            self.assertContains(response, text)
        for text in ('Kim Example', 'https://meet.example/friday', 'Rook endings'):
            self.assertNotContains(response, text)

    def test_private_notes_stay_private(self):
        Student.objects.filter(pk=self.child.pk).update(notes='staff only words')
        self.assertNotContains(self.client.get(self.page), 'staff only words')

    def test_homework_goes_to_the_coach_and_the_score_comes_back(self):
        self.client.post(self.answer_url, {'answer': 'Queen to f7', 'score': 10})
        submission = Submission.objects.get()
        self.assertIsNone(submission.score)
        self.client.force_login(self.coach.user)
        score_url = self.url('score', self.homework.pk, self.child.pk)
        self.assertContains(self.client.get(score_url), 'Queen to f7')
        self.assertIn('score', self.client.post(score_url, {'score': 11}).context['form'].errors)
        self.client.post(score_url, {'score': 9, 'feedback': 'Well seen'})
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(self.page), '9 / 10')
        self.client.post(self.answer_url, {'answer': 'changed later'})
        submission.refresh_from_db()
        self.assertEqual((submission.answer, submission.score), ('Queen to f7', 9))
        self.assertContains(self.client.get(self.answer_url), 'Well seen')

    def test_parent_cannot_reach_another_childs_homework(self):
        for student, homework in (
            (self.child2, self.homework2), (self.child2, self.homework), (self.child, self.homework2),
        ):
            url = self.url('my_homework', student.pk, homework.pk)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {'answer': 'x'}).status_code, 404)
        self.assertFalse(Submission.objects.exists())

    def test_only_parents_open_this_page(self):
        self.assert_not_found([self.owner, self.coach.user, self.other_owner], [self.page, self.answer_url])
        self.assert_sign_in_needed([self.page, self.answer_url])
