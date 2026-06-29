from datetime import date

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from club.models import Artist, Role, Team, TeamMembership, UserProfile


class AccessControlTests(TestCase):
    def setUp(self):
        self.director = User.objects.create_user('dir', password='TestPass123!')
        UserProfile.objects.filter(user=self.director).update(role=Role.DIRECTOR)

        self.coach = User.objects.create_user('coach', password='TestPass123!')
        UserProfile.objects.filter(user=self.coach).update(role=Role.COACH)

        self.team_a = Team.objects.create(name='Team A')
        self.team_b = Team.objects.create(name='Team B')
        TeamMembership.objects.create(user=self.coach, team=self.team_a)

        self.artist_a = Artist.objects.create(
            legal_first_name='A', legal_last_name='One',
            date_of_birth=date(2012, 1, 1),
            emergency_contact_name='P', emergency_contact_phone='1',
            data_consent=True, created_by=self.director,
        )
        self.artist_a.teams.add(self.team_a)

        self.artist_b = Artist.objects.create(
            legal_first_name='B', legal_last_name='Two',
            date_of_birth=date(2011, 1, 1),
            emergency_contact_name='P', emergency_contact_phone='2',
            data_consent=True, created_by=self.director,
        )
        self.artist_b.teams.add(self.team_b)

        self.client = Client()

    def test_coach_cannot_view_other_team_artist(self):
        self.client.login(username='coach', password='TestPass123!')
        response = self.client.get(reverse('club:artist_detail', args=[self.artist_b.pk]))
        self.assertEqual(response.status_code, 403)

    def test_director_can_view_all_artists(self):
        self.client.login(username='dir', password='TestPass123!')
        response = self.client.get(reverse('club:artist_detail', args=[self.artist_b.pk]))
        self.assertEqual(response.status_code, 200)

    def test_audit_log_requires_director(self):
        self.client.login(username='coach', password='TestPass123!')
        response = self.client.get(reverse('club:audit_list'))
        self.assertEqual(response.status_code, 403)

    def test_login_requires_authentication_for_dashboard(self):
        response = self.client.get(reverse('club:dashboard'))
        self.assertEqual(response.status_code, 302)
