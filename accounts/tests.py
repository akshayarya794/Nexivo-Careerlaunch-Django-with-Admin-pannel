import re
from datetime import timedelta
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse
from django.utils import timezone
from accounts.models import Profile, EmailOTP
from accounts.tokens import email_verification_token
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes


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

    def test_signup_and_6_digit_otp_verification_flow(self):
        """Full end-to-end test of signup -> 6-digit OTP email -> verify OTP -> dashboard."""
        resp = self.client.post(reverse('signup'), {
            'full_name': 'Aarav Patel',
            'email': 'aarav@example.com',
            'phone_number': '+91 9876543210',
            'password': 'Password@12345',
            'confirm_password': 'Password@12345',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('verify_otp'))

        # Check DB user
        user = User.objects.get(email='aarav@example.com')
        self.assertEqual(user.first_name, 'Aarav')
        self.assertEqual(user.last_name, 'Patel')
        self.assertEqual(user.profile.phone_number, '+91 9876543210')
        self.assertFalse(user.profile.email_verified)

        # Check Email OTP record
        active_otp = EmailOTP.objects.filter(user=user, is_used=False).first()
        self.assertIsNotNone(active_otp)
        self.assertEqual(len(active_otp.otp_code), 6)
        self.assertTrue(active_otp.otp_code.isdigit())

        # Check Outbox
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('aarav@example.com', email.to)
        self.assertIn(active_otp.otp_code, email.subject)
        self.assertIn(active_otp.otp_code, email.body)

        # Visit verify-otp page (session is active)
        resp = self.client.get(reverse('verify_otp'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Verify Your Email')
        self.assertContains(resp, 'a***v@example.com')

        # Submit the correct 6-digit OTP
        resp = self.client.post(reverse('verify_otp'), {
            'otp_code': active_otp.otp_code,
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('dashboard'))

        # Check DB state
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.email_verified)
        active_otp.refresh_from_db()
        self.assertTrue(active_otp.is_used)

    def test_verify_otp_invalid_code_and_attempts_counter(self):
        user = User.objects.create_user(username='test_otp@example.com', email='test_otp@example.com', password='Password123')
        otp = EmailOTP.generate_otp_for_user(user)

        session = self.client.session
        session['otp_user_id'] = user.id
        session.save()

        # Submit wrong OTP
        wrong_code = '000000' if otp.otp_code != '000000' else '111111'
        resp = self.client.post(reverse('verify_otp'), {'otp_code': wrong_code})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid OTP code')
        self.assertContains(resp, '4 attempt(s) remaining')

        otp.refresh_from_db()
        self.assertEqual(otp.attempts, 1)
        self.assertFalse(otp.is_used)

    def test_verify_otp_max_attempts_lockout(self):
        user = User.objects.create_user(username='lockout@example.com', email='lockout@example.com', password='Password123')
        otp = EmailOTP.generate_otp_for_user(user)

        session = self.client.session
        session['otp_user_id'] = user.id
        session.save()

        # Fail 5 times
        wrong_code = '999999' if otp.otp_code != '999999' else '888888'
        for _ in range(5):
            self.client.post(reverse('verify_otp'), {'otp_code': wrong_code})

        otp.refresh_from_db()
        self.assertEqual(otp.attempts, 5)

        # Even if correct code is entered after 5 failures, it must be rejected!
        resp = self.client.post(reverse('verify_otp'), {'otp_code': otp.otp_code})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Maximum verification attempts exceeded')

        user.profile.refresh_from_db()
        self.assertFalse(user.profile.email_verified)

    def test_verify_otp_expired(self):
        user = User.objects.create_user(username='expired@example.com', email='expired@example.com', password='Password123')
        otp = EmailOTP.generate_otp_for_user(user)
        # Set expiry in the past
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save()

        session = self.client.session
        session['otp_user_id'] = user.id
        session.save()

        resp = self.client.post(reverse('verify_otp'), {'otp_code': otp.otp_code})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'expired')

        user.profile.refresh_from_db()
        self.assertFalse(user.profile.email_verified)

    def test_resend_otp_rate_limiting_cooldown(self):
        user = User.objects.create_user(username='resend@example.com', email='resend@example.com', password='Password123')
        initial_otp = EmailOTP.generate_otp_for_user(user)

        session = self.client.session
        session['otp_user_id'] = user.id
        session.save()

        # Attempt resend immediately (< 60s)
        resp = self.client.post(reverse('resend_otp'), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Please wait')

        # Fast-forward time for initial OTP by 65 seconds
        initial_otp.created_at = timezone.now() - timedelta(seconds=65)
        initial_otp.save()

        mail.outbox.clear()
        resp = self.client.post(reverse('resend_otp'), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'fresh 6-digit verification code')

        # Previous OTP is invalidated
        initial_otp.refresh_from_db()
        self.assertTrue(initial_otp.is_used)

        # New OTP was generated and emailed
        self.assertEqual(len(mail.outbox), 1)
        new_otp = EmailOTP.objects.filter(user=user, is_used=False).first()
        self.assertIsNotNone(new_otp)
        self.assertIn(new_otp.otp_code, mail.outbox[0].body)

    def test_legacy_token_link_verification(self):
        """Confirm legacy email verification links still work seamlessly."""
        user = User.objects.create_user(username='legacy@example.com', email='legacy@example.com', password='Password123')
        token = email_verification_token.make_token(user)
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))

        verify_url = reverse('verify_email', kwargs={'uidb64': uidb64, 'token': token})
        resp = self.client.get(verify_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'verified successfully')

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
