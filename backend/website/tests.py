import tempfile
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from PIL import Image

from academies.testing import AcademyTestCase
from pages.testing import missing_files

from .models import ContactMessage, Item, WebsiteContent
from .parts import FORMS, KINDS, NEED_PERMISSION, PARTS, TITLES
from .shop import is_amazon, with_tag
from .site import Site
from .starter import add_starter_texts
from .views import COLOR_PAIRS

# What an owner types for each kind of list.
ITEMS = {
    'number': {'title': '12', 'subtitle': 'made-up things'},
    'reason': {'icon': 'rocket', 'title': 'Made-up reason', 'text': 'Words'},
    'person': {'title': 'Cleo Example', 'subtitle': 'Chess coach', 'has_permission': 'on'},
    'review': {'title': 'Pat Example', 'text': 'Made-up words', 'stars': '5', 'has_permission': 'on'},
    'story': {'title': 'Sam', 'subtitle': 'First tournament', 'has_permission': 'on'},
    'question': {'title': 'When?', 'text': 'On Monday'},
    'product': {'title': 'Chess set', 'link': 'https://www.amazon.com/dp/EXAMPLE'},
}
MESSAGE = {'name': 'Vera Example', 'email': 'vera@example.com', 'text': 'When are the classes?'}


def picture(size=(40, 30), kind='JPEG', **extra):
    data = BytesIO()
    Image.new('RGB', size, 'red').save(data, kind, **extra)
    return data.getvalue()


def upload(name='photo.jpg', data=None):
    return SimpleUploadedFile(name, data or picture(), 'image/jpeg')


@override_settings(MAIN_ACADEMY='knights')
class WebsiteTestCase(AcademyTestCase):
    """Knight School is the academy at the start of the website. Photos go to an empty folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def files(self):
        return [path for path in self.folder.rglob('*') if path.is_file()]

    def url(self, page, *args):
        return reverse(f'website:{page}', args=[self.knights.pk, *args])

    def add(self, kind, academy=None, **values):
        values = {'has_permission': True, **values}
        return Item.objects.create(academy=academy or self.knights, kind=kind, **values)

    def as_visitor(self, url='/'):
        self.client.logout()
        return self.client.get(url)


class PublicPageTests(WebsiteTestCase):
    def test_every_page_opens_for_visitors_and_for_the_owner(self):
        add_starter_texts(self.knights)
        for kind, values in ITEMS.items():
            self.add(kind, title=values['title'])
        self.add('photo', photo='website/photo.jpg')
        pages = ['/', *(reverse(f'website:{page}', args=['knights']) for page in ('contact', 'contact_thanks', 'photos', 'shop'))]
        for user in (None, self.owner):
            if user:
                self.client.force_login(user)
            for page in pages:
                with self.subTest(page=page, user=user):
                    response = self.client.get(page)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(missing_files(response), [])

    def test_an_empty_website_also_opens(self):
        self.add('photo', title='The picture is missing')
        for url, name in (('/', 'Knight School'), ('/academy/rooks/', 'Rook Academy')):
            self.assertContains(self.client.get(url), name)
        with override_settings(MAIN_ACADEMY='nobody'):
            self.assertContains(self.client.get('/'), 'almost ready')

    def test_visitors_never_see_what_is_hidden_or_has_no_permission(self):
        for kind in KINDS:
            self.add(kind, title=f'hidden {kind}', photo='website/hidden.jpg', is_shown=False)
            if kind in NEED_PERMISSION:
                self.add(kind, title=f'refused {kind}', photo='website/refused.jpg', has_permission=False)
        for url in ('/', '/photos/knights/', '/shop/knights/'):
            for word in ('hidden ', 'refused ', 'hidden.jpg', 'refused.jpg'):
                self.assertNotContains(self.client.get(url), word)

    def test_parts_that_are_switched_off_disappear_everywhere(self):
        add_starter_texts(self.knights)
        for kind in ('person', 'review', 'story', 'photo'):
            self.add(kind, title='Something', photo='website/photo.jpg')
        response = self.client.get('/')
        for part in TITLES:
            self.assertContains(response, f'id="{part}"')
        self.knights.website.hidden_parts = [part for part, _ in PARTS]
        self.knights.website.save()
        response = self.client.get('/')
        for part in TITLES:
            if part != 'end':
                self.assertNotContains(response, f'id="{part}"')
        pages = ['/shop/knights/', '/photos/knights/', '/courses/knights/', '/courses/knights/beginner/']
        for page in pages:
            self.assertEqual(self.client.get(page).status_code, 404, page)
        for page in (*pages, reverse('chessboard:hub'), reverse('chesshistory:start')):
            self.assertNotContains(response, f'href="{page}')

    def test_only_owners_and_admins_see_edit_links(self):
        add_starter_texts(self.knights)
        edit = f'/academies/{self.knights.pk}/website/'
        self.assertNotContains(self.client.get('/'), edit)
        for user, sees in (
            (self.owner, True), (self.admin, True), (self.coach.user, False), (self.parent, False), (self.other_owner, False),
        ):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                self.assertEqual(edit in self.client.get('/').content.decode(), sees)

    def test_an_example_review_is_only_for_the_owner_until_a_real_one_is_there(self):
        words = 'This is only an example'
        self.assertNotContains(self.client.get('/'), words)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get('/'), words)
        self.add('review', title='Pat Example', text='Made-up words', stars=5)
        self.assertNotContains(self.client.get('/'), words)
        self.assertContains(self.as_visitor(), 'Made-up words')

    def test_without_reviews_visitors_get_the_link_to_google(self):
        words, link = 'Read our reviews on Google', 'https://example.com/our-google-page'
        content = WebsiteContent.objects.create(academy=self.knights)
        self.assertNotContains(self.client.get('/'), 'id="reviews"')
        content.google_url = link
        content.save()
        self.assertContains(self.client.get('/'), words)
        self.assertContains(self.client.get('/'), link)
        self.add('review', title='Refused', text='No permission', has_permission=False)
        self.assertContains(self.client.get('/'), words)
        self.add('review', title='Pat Example', text='Made-up words', stars=5)
        response = self.client.get('/')
        self.assertNotContains(response, words)
        self.assertContains(response, 'data-pause')

    def test_words_cannot_add_code(self):
        code = '<script>alert(1)</script>'
        WebsiteContent.objects.create(
            academy=self.knights, badge=code, headline=code, tagline=f'{code}___{code}', changing_words=f'"{code}',
            about=code, owner_name=code, owner_bio=code, photo_name=code, address=code, titles={'about': code},
        )
        for kind in KINDS:
            self.add(kind, title=code, subtitle=code, text=code, photo='website/photo.jpg')
        for url in ('/', '/contact/knights/', '/photos/knights/', '/shop/knights/'):
            response = self.client.get(url)
            self.assertNotContains(response, code)
            self.assertContains(response, '&lt;script&gt;')

    def test_every_academy_has_its_own_website(self):
        for academy, color in ((self.knights, '#14532d'), (self.rooks, '#6b21a8')):
            academy.brand_color = color
            academy.save()
        self.add('review', self.rooks, title='Rook review')
        response = self.client.get('/academy/rooks/')
        for text in ('Rook Academy', '--main: #6b21a8', 'Rook review', '/free-demo/rooks/'):
            self.assertContains(response, text)
        self.assertNotContains(response, 'Knight School')
        # Shared pages keep the academy whose website the visitor came from.
        for page in (reverse('chessboard:play'), reverse('chesshistory:start'), reverse('accounts:sign_in')):
            self.assertContains(self.client.get(page), 'Rook Academy')
            self.assertContains(self.client.get(page), 'href="/academy/rooks/"')
        self.assertNotContains(self.client.get('/'), 'Rook')
        self.assertContains(self.client.get(reverse('chessboard:play')), 'Knight School')
        self.assertRedirects(self.client.get('/academy/knights/'), '/')
        self.assertEqual(self.client.get('/academy/nobody/').status_code, 404)

    def test_the_line_under_the_headline(self):
        WebsiteContent.objects.create(academy=self.knights, tagline='Classes that are ___.', changing_words='fun\n\n good ')
        self.assertEqual(Site(self.knights).line, {'before': 'Classes that are ', 'words': ['fun', 'good'], 'after': '.'})
        self.knights.website.tagline = 'No place for other words'
        self.knights.website.save()
        self.assertEqual(Site(self.knights).line['words'], [])


class EditorTests(WebsiteTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def save(self, part, **values):
        """Saves one page of the editor, and returns what was wrong."""
        url = self.url('form', part)
        response = self.client.post(url, values)
        if response.status_code == 200:
            return response.context['form'].errors
        self.assertRedirects(response, url)
        self.knights.refresh_from_db()
        return {}

    def test_every_page_opens(self):
        pages = [self.url('editor'), self.url('photos_add'), self.url('messages')]
        pages += [self.url('form', part) for part in FORMS]
        for kind in KINDS:
            pages += [self.url('items', kind), self.url('item_new', kind), self.url('item', kind, self.add(kind).pk)]
        for user in (self.owner, self.admin):
            self.client.force_login(user)
            for page in pages:
                with self.subTest(page=page, user=user.email):
                    response = self.client.get(page)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(missing_files(response), [])
        for page in (self.url('form', 'nothing'), self.url('items', 'nothing'), self.url('item_new', 'nothing')):
            self.assertEqual(self.client.get(page).status_code, 404)

    def test_everyone_else_is_refused(self):
        item, message = self.add('review', photo='website/a.jpg'), ContactMessage.objects.create(academy=self.knights, **MESSAGE)
        self.post_only = [
            self.url('starter_texts'), self.url('item_move', 'review', item.pk),
            self.url('item_delete', 'review', item.pk), self.url('message', message.pk),
        ]
        pages = [
            self.url('editor'), self.url('photos_add'), self.url('messages'), self.url('items', 'review'),
            self.url('item_new', 'review'), self.url('item', 'review', item.pk),
            *(self.url('form', part) for part in FORMS), *self.post_only,
        ]
        self.assert_not_found(self.blocked_people(), pages)
        self.assert_sign_in_needed(pages)
        self.assertEqual((Item.objects.count(), ContactMessage.objects.count()), (1, 1))

    def test_saved_words_are_on_the_website(self):
        self.assertEqual(self.save('top', headline='Think ahead', tagline='Good moves'), {})
        self.assertEqual(self.save('about', about='First line\n\nSecond line', owner_name='Test Owner', owner_bio='Plays daily'), {})
        self.assertEqual(self.save('contact', email='hello@example.com', whatsapp='+1 555 010 0000'), {})
        response = self.as_visitor()
        for text in ('Think ahead', 'Good moves', 'Second line', 'Test Owner', 'Plays daily', 'https://wa.me/15550100000'):
            self.assertContains(response, text)
        self.assertContains(self.client.get('/contact/knights/'), 'hello@example.com')

    def test_links_and_numbers_must_be_safe(self):
        self.assertEqual(set(self.save('contact', google_url='javascript:alert(1)', whatsapp='call me')), {'google_url', 'whatsapp'})
        self.assertEqual(set(self.save('amazon', amazon_tag='tag&x=1')), {'amazon_tag'})

    def test_name_colors_and_time_zone(self):
        look = {'name': 'New Name', 'brand_color': '#14532d', 'accent_color': '#f5b83d', 'time_zone': 'Asia/Kolkata'}
        self.assertEqual(self.save('look', **look), {})
        self.assertEqual((self.knights.name, self.knights.time_zone), ('New Name', 'Asia/Kolkata'))
        for text in ('New Name', '--main: #14532d; --accent: #f5b83d'):
            self.assertContains(self.as_visitor(), text)
        self.client.force_login(self.owner)
        for name, wrong in (
            ('brand_color', ('red', '#zzzzzz', '', '#14532', '#ffe066')), ('accent_color', ('red', '#zzzzzz', '', '#14532d')),
            ('time_zone', ('Mars/Base', '')), ('name', ('',)),
        ):
            for value in wrong:
                with self.subTest(name=name, value=value):
                    self.assertEqual(set(self.save('look', **{**look, name: value})), {name})

    def test_all_ready_made_colors_are_easy_to_read(self):
        look = {'name': 'Name', 'time_zone': 'Asia/Kolkata'}
        for main, accent, name in COLOR_PAIRS:
            with self.subTest(name=name):
                self.assertEqual(self.save('look', **look, brand_color=main, accent_color=accent), {})

    def test_own_headings(self):
        add_starter_texts(self.knights)
        self.assertEqual(self.save('titles', about='Our story', courses=TITLES['courses'], questions=''), {})
        self.assertEqual(self.knights.website.titles, {'about': 'Our story'})
        self.assertContains(self.as_visitor(), 'Our story')
        self.client.force_login(self.owner)
        self.save('titles', about='')
        self.assertContains(self.as_visitor(), TITLES['about'])

    def test_switching_parts(self):
        self.assertEqual(self.save('parts', shown=['about', 'chess']), {})
        self.assertNotIn('chess', self.knights.website.hidden_parts)
        self.assertIn('history', self.knights.website.hidden_parts)
        self.assertEqual(set(self.save('parts', shown=['nothing'])), {'shown'})

    def test_photo_is_shrunk_and_hidden_details_are_removed(self):
        exif = Image.Exif()
        exif[0x010E] = 'secret place'
        self.save('top', home_photo=upload('home.jpg', picture((2000, 1000), exif=exif)))
        content = self.knights.website
        with Image.open(content.home_photo.path) as saved:
            self.assertEqual(saved.size, (1600, 800))
            self.assertFalse(saved.getexif())
        self.assertNotIn('home', Path(content.home_photo.name).name)
        self.assertContains(self.as_visitor(), content.home_photo.url)

    def test_replaced_or_removed_photo_is_deleted_and_an_empty_box_keeps_it(self):
        for size in ((50, 50), (60, 60)):
            self.save('about', owner_photo=upload('me.png', picture(size, 'PNG')))
        self.assertEqual(len(self.files()), 1)
        self.save('about', owner_name='Somebody')
        self.assertTrue(self.knights.website.owner_photo)
        self.assertEqual(len(self.files()), 1)
        self.save('about', **{'owner_photo-clear': 'on'})
        self.assertFalse(WebsiteContent.objects.get(academy=self.knights).owner_photo)
        self.assertEqual(self.files(), [])

    def test_files_that_are_not_allowed_photos_are_refused(self):
        wrong = (('page.jpg', b'<script>alert(1)</script>'), ('moving.gif', picture((9, 9), 'GIF')), ('empty.jpg', b' '))
        for name, data in wrong:
            with self.subTest(name=name):
                self.assertEqual(set(self.save('top', home_photo=upload(name, data))), {'home_photo'})
        self.assertEqual(self.files(), [])


class ListTests(WebsiteTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def names(self, kind):
        return [item.title for item in self.knights.website_items.filter(kind=kind)]

    def test_each_list_can_be_filled(self):
        for kind, values in ITEMS.items():
            with self.subTest(kind=kind):
                response = self.client.post(self.url('item_new', kind), {**values, 'is_shown': 'on'})
                self.assertRedirects(response, self.url('items', kind))
                self.assertEqual(self.names(kind), [values['title']])
        response = self.as_visitor()
        for kind in set(ITEMS) - {'product'}:
            self.assertContains(response, ITEMS[kind]['title'])
        self.assertContains(response, 'aria-label="5 of 5 stars"')
        self.assertContains(self.client.get('/shop/knights/'), 'Chess set')

    def test_people_appear_only_after_the_permission_tick(self):
        for kind in ('person', 'review', 'story'):
            values = {**ITEMS[kind], 'has_permission': ''}
            response = self.client.post(self.url('item_new', kind), {**values, 'is_shown': 'on'})
            self.assertIn('has_permission', response.context['form'].errors)
            self.client.post(self.url('item_new', kind), values)  # Saving it for later is fine.
            self.assertEqual(self.names(kind), [values['title']])
            self.assertNotContains(self.as_visitor(), values['title'])
            self.client.force_login(self.owner)

    def test_wrong_values_are_refused(self):
        for kind, name, value in (
            ('review', 'stars', '6'), ('review', 'stars', '0'), ('review', 'text', ''), ('reason', 'icon', 'nothing'),
            ('product', 'link', 'javascript:alert(1)'), ('product', 'link', ''), ('photo', 'photo', ''),
        ):
            with self.subTest(kind=kind, value=value):
                values = {**ITEMS.get(kind, {'has_permission': 'on'}), 'is_shown': 'on', name: value}
                response = self.client.post(self.url('item_new', kind), values)
                self.assertEqual(set(response.context['form'].errors), {name})
        self.assertFalse(Item.objects.exists())

    def test_save_and_add_another(self):
        url = self.url('item_new', 'question')
        response = self.client.post(url, {**ITEMS['question'], 'is_shown': 'on', 'next': 'another'}, follow=True)
        self.assertRedirects(response, url)
        self.assertContains(response, 'Visitors can see it now')

    def test_changing_the_order(self):
        for place, name in enumerate('abc', 1):
            self.add('question', title=name, position=place)
        item = self.knights.website_items.get(title='c')
        for way, order in (('up', 'acb'), ('up', 'cab'), ('up', 'cab'), ('down', 'acb')):
            self.client.post(self.url('item_move', 'question', item.pk), {'way': way})
            self.assertEqual(''.join(self.names('question')), order)

    def test_deleting_also_deletes_the_photo(self):
        self.client.post(self.url('item_new', 'person'), {**ITEMS['person'], 'photo': upload()})
        self.assertEqual(len(self.files()), 1)
        self.client.post(self.url('item_delete', 'person', Item.objects.get().pk))
        self.assertEqual((Item.objects.count(), self.files()), (0, []))

    def test_many_photos_at_once(self):
        self.add('photo', position=4)
        self.client.post(self.url('photos_add'), {'photos': [upload(), upload()], 'has_permission': 'on'})
        self.assertEqual([item.position for item in self.knights.website_items.all()], [4, 5, 6])
        self.assertEqual(len(self.files()), 2)

    def test_photos_are_refused_without_permission_or_when_something_is_wrong(self):
        for values, wrong in (
            ({'photos': [upload()]}, 'has_permission'), ({'has_permission': 'on'}, 'photos'),
            ({'photos': [upload(), upload('bad.jpg', b'no picture')], 'has_permission': 'on'}, 'photos'),
            ({'photos': [upload() for _ in range(21)], 'has_permission': 'on'}, 'photos'),
        ):
            response = self.client.post(self.url('photos_add'), values)
            self.assertEqual(set(response.context['form'].errors), {wrong})
        self.assertEqual((Item.objects.count(), self.files()), (0, []))

    def test_other_lists_and_academies_stay_out_of_reach(self):
        theirs, photo = self.add('review', self.rooks, title='theirs'), self.add('photo', title='photo')
        for pk in (theirs.pk, photo.pk):
            for page in ('item', 'item_delete', 'item_move'):
                with self.subTest(page=page, pk=pk):
                    response = self.client.post(self.url(page, 'review', pk), {**ITEMS['review'], 'way': 'up'})
                    self.assertEqual(response.status_code, 404)
        self.assertEqual(set(Item.objects.values_list('title', flat=True)), {'theirs', 'photo'})


class ContactTests(WebsiteTestCase):
    page = '/contact/knights/'

    def test_a_message_reaches_the_owner_and_admins(self):
        self.assertRedirects(self.client.post(self.page, MESSAGE), f'{self.page}thanks/')
        self.assertEqual(self.knights.messages.get().text, MESSAGE['text'])
        email = mail.outbox[0]
        self.assertEqual(email.to, [self.admin.email, self.owner.email])
        for private in (MESSAGE['email'], MESSAGE['text']):
            self.assertNotIn(private, email.subject + email.body)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url('messages')), MESSAGE['text'])

    def test_an_email_problem_does_not_lose_the_message(self):
        with patch('website.emails.send_mail', side_effect=OSError), self.assertLogs('website.emails', 'ERROR'):
            self.assertRedirects(self.client.post(self.page, MESSAGE), f'{self.page}thanks/')
        self.assertEqual(self.knights.messages.count(), 1)

    def test_wrong_details_and_robots(self):
        response = self.client.post(self.page, {'name': '', 'email': 'vera', 'phone': 'call me', 'text': ''})
        self.assertEqual(set(response.context['form'].errors), {'name', 'email', 'phone', 'text'})
        self.assertRedirects(self.client.post(self.page, {**MESSAGE, 'website': 'x'}), f'{self.page}thanks/')
        self.assertFalse(ContactMessage.objects.exists())
        self.assertEqual(self.client.get('/contact/nobody/').status_code, 404)

    def test_a_visitor_cannot_choose_the_academy_or_mark_it_answered(self):
        self.client.post(self.page, {**MESSAGE, 'academy': self.rooks.pk, 'is_answered': 'on'})
        message = ContactMessage.objects.get()
        self.assertEqual((message.academy, message.is_answered), (self.knights, False))

    def test_answering_and_deleting(self):
        first, theirs = (ContactMessage.objects.create(academy=academy, **MESSAGE) for academy in (self.knights, self.rooks))
        self.client.force_login(self.owner)
        for answered in (True, False):
            self.client.post(self.url('message', first.pk))
            first.refresh_from_db()
            self.assertEqual(first.is_answered, answered)
        self.assertEqual(self.client.post(self.url('message', theirs.pk), {'action': 'delete'}).status_code, 404)
        self.client.post(self.url('message', first.pk), {'action': 'delete'})
        self.assertEqual(ContactMessage.objects.get(), theirs)


class ShopTests(WebsiteTestCase):
    sentence = 'As an Amazon Associate I earn from qualifying purchases.'

    def test_which_links_go_to_amazon(self):
        for link in ('https://www.amazon.com/dp/1', 'https://amazon.in/dp/1', 'https://WWW.AMAZON.CO.UK/x'):
            self.assertTrue(is_amazon(link), link)
        for link in ('https://notamazon.com/', 'https://amazon.com.evil.example/', 'https://evil.example/amazon.com', ''):
            self.assertFalse(is_amazon(link), link)

    def test_the_tracking_id_is_added_to_amazon_links_only(self):
        for link, tag, result in (
            ('https://www.amazon.com/dp/1', 'my-20', 'https://www.amazon.com/dp/1?tag=my-20'),
            ('https://www.amazon.com/s?k=chess+set&tag=old-20', 'my-20', 'https://www.amazon.com/s?k=chess+set&tag=my-20'),
            ('https://www.amazon.com/dp/1', '', 'https://www.amazon.com/dp/1'),
            ('https://shop.example/set?a=1', 'my-20', 'https://shop.example/set?a=1'),
        ):
            self.assertEqual(with_tag(link, tag), result)

    def test_visitors_hear_that_the_links_are_paid(self):
        self.add('product', title='Set', link='https://www.amazon.com/dp/1')
        content = WebsiteContent.objects.create(academy=self.knights)
        self.assertNotContains(self.client.get('/shop/knights/'), self.sentence)
        content.amazon_tag = 'my-20'
        content.save()
        response = self.client.get('/shop/knights/')
        for text in (self.sentence, '(paid link)', 'rel="sponsored nofollow noopener noreferrer"', 'tag=my-20'):
            self.assertContains(response, text)


class StarterTests(WebsiteTestCase):
    def test_first_words_fill_only_what_is_empty(self):
        WebsiteContent.objects.create(academy=self.knights, headline='My own words')
        self.add('question', title='My own question')
        self.client.force_login(self.owner)
        for _ in range(2):
            self.client.post(self.url('starter_texts'))
        self.assertEqual(WebsiteContent.objects.get().headline, 'My own words')
        self.assertTrue(WebsiteContent.objects.get().about)
        self.assertEqual(self.knights.website_items.filter(kind='question').count(), 1)
        self.assertEqual(self.knights.website_items.filter(kind='reason').count(), 6)

    def test_nothing_is_invented_about_people(self):
        add_starter_texts(self.knights)
        self.assertEqual({item.kind for item in Item.objects.all()}, {'number', 'reason', 'question', 'product'})
        self.assertEqual(self.knights.website.owner_bio, '')

    def test_the_command_and_the_pictures_of_the_first_academy(self):
        self.rooks.slug = 'chess-hacks'
        self.rooks.save()
        call_command('add_website_texts', stdout=StringIO())
        self.assertTrue(self.rooks.website.logo and self.rooks.website.owner_photo)
        self.assertEqual(len(self.files()), 3)
        with self.assertRaises(CommandError):
            call_command('add_website_texts', slug='nobody')


class PartsTests(SimpleTestCase):
    def test_lists_use_only_boxes_that_exist(self):
        boxes = {'icon', 'title', 'subtitle', 'text', 'stars', 'link', 'photo'}
        for kind in KINDS.values():
            self.assertLessEqual({*kind.boxes, *kind.helps, *kind.optional}, boxes)
            self.assertLessEqual({*kind.helps, *kind.optional}, set(kind.boxes))
