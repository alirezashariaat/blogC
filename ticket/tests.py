# اضافه شد: تست‌های پایه برای باگ‌های اصلاح‌شده اپ ticket (قبلاً این فایل خالی بود)
from django.contrib.auth.models import User, Permission
from django.test import TestCase
from django.urls import reverse

from .models import Ticket


class TicketTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('u', password='S3cure-pass!')

    def _post(self, **extra):
        data = {'message': 'متن', 'subject': 'help', 'phone': '09121234567'}
        data.update(extra)
        return self.client.post(reverse('ticket:ticket'), data)

    def test_submit_ticket_saves_phone_and_redirects(self):
        response = self._post()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Ticket.objects.get().phone, '09121234567')

    def test_ticket_linked_to_logged_in_user_and_listed(self):
        self.client.login(username='u', password='S3cure-pass!')
        self._post()
        self.assertEqual(Ticket.objects.get().user, self.user)
        response = self.client.get(reverse('ticket:my_tickets'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tickets']), 1)


class ChatTests(TestCase):
    headers = {'X-Requested-With': 'XMLHttpRequest'}

    def setUp(self):
        self.owner = User.objects.create_user('owner')
        self.agent = User.objects.create_user('agent')
        self.agent.user_permissions.add(Permission.objects.get(
            content_type__app_label='ticket', codename='change_ticket'))
        self.ticket = Ticket.objects.create(user=self.owner, subject='help', phone='09121234567')
        self.url = reverse('ticket:ticket_detail', args=[self.ticket.pk])
        self.close = reverse('ticket:close_ticket', args=[self.ticket.pk])
        self.client.force_login(self.owner)

    def test_chat_round_trip(self):
        page = self.client.get(self.url)
        self.assertContains(page, self.ticket.updated_at.isoformat())
        self.assertContains(page, 'js/ticket_chat.js')
        version = {'version': self.ticket.updated_at.isoformat()}
        self.assertNotIn('html', self.client.get(self.url, version, headers=self.headers).json())
        self.client.force_login(self.agent)
        reply = self.client.post(self.url, {'message': '<b>hi</b>'}, headers=self.headers).json()
        self.assertEqual(reply['status'], Ticket.Status.RESPONDED)
        self.assertIn('&lt;b&gt;hi&lt;/b&gt;', reply['html'])
        self.client.force_login(self.owner)
        poll = self.client.get(self.url, version, headers=self.headers).json()
        self.assertIn('tk-support', poll['html'])
        response = self.client.post(self.url, {'message': 'ok', 'sender_type': 'SUP'}, headers=self.headers)
        self.assertEqual(response.json()['status'], Ticket.Status.UNRESPONDED)
        self.assertEqual(list(self.ticket.messages.values_list('sender_type', flat=True)), ['SUP', 'USR'])

    def test_invalid_and_closed(self):
        invalid = self.client.post(self.url, {'message': '  '}, headers=self.headers)
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('message', invalid.json()['errors'])
        self.assertTrue(self.client.post(self.close, headers=self.headers).json()['closed'])
        self.client.force_login(self.agent)
        self.assertTrue(self.client.get(self.url, headers=self.headers).json()['closed'])
        self.assertEqual(self.client.post(self.url, {'message': 'late'}, headers=self.headers).status_code, 409)
        self.assertFalse(self.ticket.messages.exists())

    def test_other_user_cannot_access_chat(self):
        self.client.force_login(User.objects.create_user('other'))
        self.assertEqual(self.client.get(self.url, headers=self.headers).status_code, 404)
        for url in (self.url, self.close):
            self.assertEqual(self.client.post(url, {'message': 'test'}, headers=self.headers).status_code, 404)

    def test_without_javascript(self):
        self.assertRedirects(self.client.post(self.url, {'message': 'ok'}), self.url)
        self.assertRedirects(self.client.post(self.close), self.url)
        self.assertNotContains(self.client.get(self.url), 'class="tk-compose"')
