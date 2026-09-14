from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    def _make_hash_value(self, user, timestamp):
        email_verified = user.profile.email_verified if hasattr(user, 'profile') else False
        return f"{user.pk}{timestamp}{email_verified}{user.is_active}"


email_verification_token = EmailVerificationTokenGenerator()
