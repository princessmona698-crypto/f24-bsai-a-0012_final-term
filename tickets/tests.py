from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Ticket


class TicketTests(TestCase):
    """These tests use a temporary database, not db.sqlite3."""

    def setUp(self):
        self.student = User.objects.create_user('student1', password='Test@12345')
        self.staff = User.objects.create_user('staff1', password='Test@12345')
        self.category = Category.objects.create(name='Network')
        self.ticket = Ticket.objects.create(
            title='WiFi not working',
            description='WiFi is down in Lab 2',
            priority='High',
            category=self.category,
            reporter=self.student,
        )
        self.edit_url = reverse('ticket_edit', kwargs={'pk': self.ticket.pk})

    def form_data(self, **changes):
        data = {
            'title': 'Slow internet',
            'description': 'Internet is slow in library',
            'priority': 'Low',
            'category': self.category.pk,
        }
        data.update(changes)
        return data

    def test_all_ticket_pages_require_login(self):
        urls = [
            reverse('ticket_list'),
            reverse('ticket_create'),
            self.ticket.get_absolute_url(),
            self.edit_url,
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_login_and_logout(self):
        response = self.client.post(
            reverse('login'), {'username': 'student1', 'password': 'Test@12345'}
        )
        self.assertRedirects(response, reverse('ticket_list'))
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))

    def test_list_shows_newest_ticket_first(self):
        # Make the first ticket one day old so the two times are never equal.
        Ticket.objects.filter(pk=self.ticket.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )
        newer = Ticket.objects.create(
            title='Printer problem', description='Not printing',
            category=self.category, reporter=self.staff,
        )
        self.client.force_login(self.student)
        response = self.client.get(reverse('ticket_list'))
        self.assertEqual(list(response.context['tickets']), [newer, self.ticket])

    def test_empty_list_message(self):
        Ticket.objects.all().delete()
        self.client.force_login(self.student)
        response = self.client.get(reverse('ticket_list'))
        self.assertContains(response, 'No tickets yet.')

    def test_reporter_is_always_the_logged_in_user(self):
        self.client.force_login(self.student)
        # Try to send a different reporter; it must be ignored.
        response = self.client.post(
            reverse('ticket_create'), self.form_data(reporter=self.staff.pk)
        )
        ticket = Ticket.objects.get(title='Slow internet')
        self.assertEqual(ticket.reporter, self.student)
        self.assertRedirects(response, ticket.get_absolute_url())

    def test_short_title_is_rejected(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse('ticket_create'), self.form_data(title='WiFi')
        )
        self.assertContains(response, 'Title must be at least 5 characters long.')
        self.assertEqual(Ticket.objects.count(), 1)

    def test_reporter_can_edit_own_ticket(self):
        self.client.force_login(self.student)
        response = self.client.post(self.edit_url, self.form_data(title='WiFi fixed now'))
        self.assertRedirects(response, self.ticket.get_absolute_url())
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.title, 'WiFi fixed now')

    def test_other_user_gets_403_on_edit(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.edit_url).status_code, 403)
        self.assertEqual(
            self.client.post(self.edit_url, self.form_data()).status_code, 403
        )
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.title, 'WiFi not working')

    def test_edit_link_only_shown_to_reporter(self):
        url = self.ticket.get_absolute_url()
        self.client.force_login(self.student)
        self.assertContains(self.client.get(url), self.edit_url)
        self.client.force_login(self.staff)
        self.assertNotContains(self.client.get(url), self.edit_url)
