from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from club.models import AuditAction, AuditLog, Role, UserProfile


class LoginAuditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', password='SecurePass99!')
        UserProfile.objects.filter(user=self.user).update(role=Role.COACH)
        self.client = Client()

    def test_successful_login_creates_audit_entry(self):
        self.client.post(reverse('club:login'), {'username': 'testuser', 'password': 'SecurePass99!'})
        self.assertTrue(AuditLog.objects.filter(action=AuditAction.LOGIN, actor=self.user).exists())

    def test_failed_login_creates_audit_entry(self):
        self.client.post(reverse('club:login'), {'username': 'testuser', 'password': 'wrong'})
        self.assertTrue(AuditLog.objects.filter(action=AuditAction.LOGIN_FAILED).exists())
