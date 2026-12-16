# اضافه شد: تست‌های پایه برای باگ‌های اصلاح‌شده اپ ticket (قبلاً این فایل خالی بود)
from django.contrib.auth.models import User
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

    def test_admin_can_set_responded_status(self):
        t = Ticket.objects.create(message='m', subject='help', phone='09121234567')
        t.response = 'پاسخ'
        t.save()
        self.assertEqual(t.status, Ticket.Status.INPROGRESS)
        t.status = Ticket.Status.RESPONDED
        t.save()
        self.assertEqual(t.status, Ticket.Status.RESPONDED)
