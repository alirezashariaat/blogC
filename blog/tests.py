# اضافه شد: تست‌های پایه برای باگ‌هایی که اصلاح شدند (قبلاً این فایل خالی بود)
# اجرا: python manage.py test
from django.contrib.auth.models import User
from django.test import TestCase, SimpleTestCase
from django.urls import reverse

from .forms import UserEditForm, UserRegForm, CreatePostForm
from .models import Account, Post


class EmailValidationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username='owner', email='owner@example.com')
        User.objects.create(username='other', email='other@example.com')

    def test_edit_accepts_own_new_and_blank_email(self):
        for email in ('owner@example.com', 'new@example.com', ''):
            with self.subTest(email=email):
                form = UserEditForm({'email': email}, instance=self.user)
                self.assertTrue(form.is_valid(), form.errors)

    def test_edit_rejects_another_accounts_email(self):
        for email in ('other@example.com', 'OTHER@example.com'):
            with self.subTest(email=email):
                form = UserEditForm({'email': email}, instance=self.user)
                self.assertIn('email', form.errors)

    def test_registration_rejects_duplicate_ignoring_case(self):
        form = UserRegForm({'username': 'new', 'email': 'OWNER@example.com'})
        self.assertIn('email', form.errors)


class PostModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('author', password='S3cure-pass!')

    def test_duplicate_titles_get_unique_slugs(self):
        p1 = Post.objects.create(title='عنوان تکراری',
                                 content='<p>a</p>', author=self.user)
        p2 = Post.objects.create(title='عنوان تکراری',
                                 content='<p>b</p>', author=self.user)
        self.assertNotEqual(p1.slug, p2.slug)

    def test_content_is_sanitized(self):
        post = Post.objects.create(
            title='xss', author=self.user,
            content='<p onclick="x()">ok</p><script>alert(1)</script><img src="a.png" onerror="alert(1)">')
        self.assertNotIn('<script', post.content)
        self.assertNotIn('onerror', post.content)
        self.assertNotIn('onclick', post.content)
        self.assertIn('<p>ok</p>', post.content)

    def test_published_at_cleared_when_not_accepted(self):
        post = Post.objects.create(title='t', content='<p>c</p>', author=self.user,
                                   status=Post.Status.ACCEPTED)
        self.assertIsNotNone(post.published_at)
        post.status = Post.Status.DRAFT
        post.save()
        self.assertIsNone(post.published_at)


class ViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('author', password='S3cure-pass!')
        self.client.login(username='author', password='S3cure-pass!')

    def test_delete_post_get_shows_confirmation(self):
        post = Post.objects.create(
            title='t', content='<p>c</p>', author=self.user)
        response = self.client.get(
            reverse('blog:delete_post', args=[post.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Post.objects.filter(pk=post.pk).exists())

    def test_register_invalid_post_rerenders_form(self):
        self.client.logout()
        response = self.client.post(reverse('blog:register'), {
            'username': 'new', 'password': '1', 'password2': '2'})
        self.assertEqual(response.status_code, 200)

    def test_register_rejects_weak_password(self):
        self.client.logout()
        response = self.client.post(reverse('blog:register'), {
            'username': 'new', 'email': 'n@example.com', 'password': '123', 'password2': '123'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='new').exists())

    def test_edit_account_without_account_object(self):
        self.assertFalse(Account.objects.filter(user=self.user).exists())
        response = self.client.get(reverse('blog:edit_account'))
        self.assertEqual(response.status_code, 200)

    def test_view_count_once_per_session(self):
        post = Post.objects.create(title='t', content='<p>c</p>', author=self.user,
                                   status=Post.Status.ACCEPTED)
        url = reverse('blog:post_detail', args=[post.slug])
        self.client.get(url)
        self.client.get(url)
        post.refresh_from_db()
        self.assertEqual(post.view_counts, 1)

    def test_search_ignores_html_tags(self):
        Post.objects.create(title='سلام', content='<p><strong>متن</strong></p>', author=self.user,
                            status=Post.Status.ACCEPTED)
        response = self.client.get(
            reverse('blog:post_search'), {'q': 'strong'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['posts']), 0)


# اضافه شد: تست‌های تمپلیت‌ها (رندر شدن صفحه‌ها و اصلاحات انجام‌شده)
class EditorFormTests(TestCase):
    def test_empty_content(self):
        form = CreatePostForm({'title': 'تایتل میو', 'content': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('content', form.errors)

    def test_empty_html_content(self):
        form = CreatePostForm(
            {'title': 'تایتل میو', 'content': '<p>&nbsp;</p>'})
        self.assertFalse(form.is_valid())
        self.assertIn('content', form.errors)

    def test_valid_content(self):
        form = CreatePostForm(
            {'title': 'تایتل میو', 'content': '<p>سلام من متن میو هستم</p>'})
        self.assertTrue(form.is_valid())

    def test_image_only_content(self):
        form = CreatePostForm(
            {'title': 'تایتل میو', 'content': '<p><img src="/media/image.webp"></p>'})
        self.assertTrue(form.is_valid(), form.errors)


class EditorImageTests(SimpleTestCase):
    first = 'uploads/editor_images/'+'a'*32+'.webp'
    second = 'uploads/editor_images/'+'b'*32+'.webp'

    def test_extract_images_in_order(self):
        post = Post(content=f'''
            <img src="/media/{self.first}">
            <img src="/media/{self.second}">
        ''')

        self.assertEqual(
            post.get_editor_images(),
            [self.first, self.second]
        )

    # بررسی انتخاب اولین تصویر معتبر
    def test_first_valid_image(self):
        post = Post(content=f'''
            <img src="https://example.com/a.jpg">
            <img src="/media/{self.second}">
        ''')

        self.assertEqual(
            post.get_first_image(),
            self.second
        )

    # بررسی تصویر با نام نامعتبر
    def test_no_valid_image(self):
        post = Post(content='''
            <img src="/media/uploads/editor_images/test.webp">
        ''')

        self.assertEqual(post.get_editor_images(), [])
        self.assertIsNone(post.get_first_image())
