# اضافه شد: تست‌های پایه برای باگ‌هایی که اصلاح شدند (قبلاً این فایل خالی بود)
# اجرا: python manage.py test
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Account, Post


class PostModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('author', password='S3cure-pass!')

    def test_duplicate_titles_get_unique_slugs(self):
        p1 = Post.objects.create(title='عنوان تکراری', content='<p>a</p>', author=self.user)
        p2 = Post.objects.create(title='عنوان تکراری', content='<p>b</p>', author=self.user)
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
        post = Post.objects.create(title='t', content='<p>c</p>', author=self.user)
        response = self.client.get(reverse('blog:delete_post', args=[post.slug]))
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
        response = self.client.get(reverse('blog:post_search'), {'q': 'strong'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['posts']), 0)
