import tempfile
from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from academies.models import Academy
from academies.testing import AcademyTestCase, Role, add_member
from pages.sample_data import COACHES

WORDS = {
    'tagline': 'Good moves', 'about': 'First line\n\nSecond line', 'owner_name': 'Test Owner',
    'owner_bio': 'Plays daily', 'email': 'hello@example.com', 'phone': '555-0100',
}


def picture(size=(2000, 1000), kind='JPEG', **extra):
    data = BytesIO()
    Image.new('RGB', size, 'red').save(data, kind, **extra)
    return data.getvalue()


class EditorTests(AcademyTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.chess = Academy.objects.create(name='Chess Hacks Academy', slug='chess-hacks')
        add_member('owner@knights.example', self.chess, Role.OWNER)
        self.url = reverse('website:edit', args=[self.chess.pk])
        self.client.force_login(self.owner)

    def files(self):
        return [path for path in self.folder.rglob('*') if path.is_file()]

    def test_saved_words_appear_on_the_public_page_and_samples_go_away(self):
        self.assertContains(self.client.get('/'), COACHES[0]['name'])
        self.assertRedirects(self.client.post(self.url, WORDS), self.url)
        self.client.logout()
        response = self.client.get('/')
        for text in ('Good moves', 'Second line', 'Test Owner', 'Plays daily', '555-0100'):
            self.assertContains(response, text)
        for text in (COACHES[0]['name'], 'Coach view', 'made up', 'Placeholder'):
            self.assertNotContains(response, text)

    def test_words_cannot_add_code_to_the_public_page(self):
        self.client.post(self.url, {**WORDS, 'about': '<script>alert(1)</script>'})
        self.assertNotContains(self.client.get('/'), '<script>alert(1)')

    def test_photo_is_shrunk_and_hidden_details_are_removed(self):
        exif = Image.Exif()
        exif[0x010E] = 'secret place'
        upload = SimpleUploadedFile('home.jpg', picture(exif=exif), 'image/jpeg')
        self.client.post(self.url, {**WORDS, 'home_photo': upload})
        content = self.chess.website
        with Image.open(content.home_photo.path) as saved:
            self.assertEqual(saved.size, (1600, 800))
            self.assertFalse(saved.getexif())
        self.assertNotIn('home', Path(content.home_photo.name).name)
        self.assertContains(self.client.get('/'), content.home_photo.url)

    def test_replaced_photo_is_deleted_and_an_empty_box_keeps_the_photo(self):
        for color_size in ((50, 50), (60, 60)):
            upload = SimpleUploadedFile('me.png', picture(color_size, 'PNG'), 'image/png')
            self.client.post(self.url, {**WORDS, 'owner_photo': upload})
        self.assertEqual(len(self.files()), 1)
        self.client.post(self.url, WORDS)
        self.assertEqual(len(self.files()), 1)
        self.assertTrue(self.chess.website.owner_photo)

    def test_files_that_are_not_allowed_photos_are_refused(self):
        for name, data in (
            ('page.jpg', b'<script>alert(1)</script>'), ('moving.gif', picture((9, 9), 'GIF')),
        ):
            with self.subTest(name=name):
                response = self.client.post(
                    self.url, {**WORDS, 'home_photo': SimpleUploadedFile(name, data, 'image/jpeg')}
                )
                self.assertIn('home_photo', response.context['form'].errors)
        self.assertEqual(self.files(), [])

    def test_everyone_else_is_refused(self):
        url = reverse('website:edit', args=[self.knights.pk])
        self.assert_not_found(self.blocked_people(), [url])
        self.assert_sign_in_needed([url])
