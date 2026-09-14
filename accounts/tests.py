import re
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse
from accounts.models import Profile


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_signup_validation_mismatched_passwords(self):
        resp = self.client.post(reverse('signup'), {
            'full_name': 'Test Student',
            'email': 'student@example.com',
            'phone_number': '+91 9876543210',
            'password': 'StrongPassword123!',
            'confirm_password': 'DifferentPassword123!',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Passwords do not match')

    def test_signup_success_and_email_verification(self):
        resp = self.client.post(reverse('signup'), {
            'full_name': 'Aarav Patel',
            'email': 'aarav@example.com',
            'phone_number': '+91 9876543210',
            'password': 'Password@12345',
            'confirm_password': 'Password@12345',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('dashboard'))

        # Check DB
        user = User.objects.get(email='aarav@example.com')
        self.assertEqual(user.first_name, 'Aarav')
        self.assertEqual(user.last_name, 'Patel')
        self.assertEqual(user.profile.phone_number, '+91 9876543210')
        self.assertFalse(user.profile.email_verified)

        # Check Outbox
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('aarav@example.com', email.to)
        self.assertIn('Verify your email', email.subject)

        # Extract token
        match = re.search(r'/verify-email/([A-Za-z0-9_\-]+)/([A-Za-z0-9_\-]+)/', email.body)
        self.assertIsNotNone(match)
        uidb64, token = match.groups()

        # Visit verification link
        verify_url = reverse('verify_email', kwargs={'uidb64': uidb64, 'token': token})
        resp = self.client.get(verify_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Email verified!')

        user.profile.refresh_from_db()
        self.assertTrue(user.profile.email_verified)

    def test_duplicate_email_signup_rejected(self):
        User.objects.create_user(username='existing@example.com', email='existing@example.com', password='Password@123')
        resp = self.client.post(reverse('signup'), {
            'full_name': 'Another User',
            'email': 'existing@example.com',
            'phone_number': '+91 9876543210',
            'password': 'Password@12345',
            'confirm_password': 'Password@12345',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'already exists')

    def test_login_logout_flow(self):
        user = User.objects.create_user(username='login_user@example.com', email='login_user@example.com', password='MySecretPassword123')

        # Invalid password
        resp = self.client.post(reverse('login'), {
            'username_or_email': 'login_user@example.com',
            'password': 'WrongPassword!',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid email or password')

        # Valid login
        resp = self.client.post(reverse('login'), {
            'username_or_email': 'login_user@example.com',
            'password': 'MySecretPassword123',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('dashboard'))

        # Logout
        resp = self.client.get(reverse('logout'), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('login'))

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse('login'), resp['Location'])

    def test_password_reset_flow(self):
        user = User.objects.create_user(username='reset_user@example.com', email='reset_user@example.com', password='OldPassword@123')

        # Request reset
        resp = self.client.post(reverse('password_reset'), {'email': 'reset_user@example.com'}, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('password_reset_done'))

        self.assertEqual(len(mail.outbox), 1)
        reset_email = mail.outbox[0]

        # Extract reset link
        match = re.search(r'/password-reset-confirm/([A-Za-z0-9_\-]+)/([A-Za-z0-9_\-]+)/', reset_email.body)
        if not match:
            for alt in reset_email.alternatives:
                if alt[1] == 'text/html':
                    match = re.search(r'/password-reset-confirm/([A-Za-z0-9_\-]+)/([A-Za-z0-9_\-]+)/', alt[0])
                    if match:
                        break

        self.assertIsNotNone(match)
        r_uid, r_token = match.groups()

        confirm_url = reverse('password_reset_confirm', kwargs={'uidb64': r_uid, 'token': r_token})
        resp = self.client.get(confirm_url, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Set new password')

        # Submit new password
        set_pwd_url = resp.redirect_chain[-1][0] if resp.redirect_chain else confirm_url
        resp = self.client.post(set_pwd_url, {
            'new_password1': 'BrandNewPassword@999',
            'new_password2': 'BrandNewPassword@999',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('password_reset_complete'))

        # Login with new password
        resp = self.client.post(reverse('login'), {
            'username_or_email': 'reset_user@example.com',
            'password': 'BrandNewPassword@999',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('dashboard'))
