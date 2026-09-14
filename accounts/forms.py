import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from .models import Profile


class SignUpForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        required=True,
        label="Full Name",
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': 'Rahul Sharma',
            'autocomplete': 'name',
        })
    )
    email = forms.EmailField(
        required=True,
        label="Email Address",
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': 'rahul@example.com',
            'autocomplete': 'email',
        })
    )
    phone_number = forms.CharField(
        max_length=15,
        required=False,
        label="Phone Number",
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': '+91 98765 43210',
            'autocomplete': 'tel',
        })
    )
    password = forms.CharField(
        required=True,
        label="Password",
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': 'At least 8 characters',
            'autocomplete': 'new-password',
        }),
        help_text="Must contain at least 8 characters."
    )
    confirm_password = forms.CharField(
        required=True,
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': 'Re-enter password',
            'autocomplete': 'new-password',
        })
    )

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            raise ValidationError("An account with this email address already exists. Please log in.")
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        if phone:
            clean_digits = re.sub(r'[\s\-\+\(\)]', '', phone)
            if len(clean_digits) < 10 or not clean_digits.isdigit():
                raise ValidationError("Please enter a valid 10-digit mobile number.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password:
            if password != confirm_password:
                self.add_error('confirm_password', "Passwords do not match.")
            else:
                try:
                    validate_password(password)
                except ValidationError as e:
                    self.add_error('password', e)

        return cleaned_data

    def save(self):
        cleaned_data = self.cleaned_data
        email = cleaned_data['email']
        password = cleaned_data['password']
        full_name = cleaned_data.get('full_name', '').strip()
        phone = cleaned_data.get('phone_number', '').strip()

        # Parse first and last names
        parts = full_name.split(maxsplit=1)
        first_name = parts[0] if parts else ''
        last_name = parts[1] if len(parts) > 1 else ''

        # Create user with email as username for consistency
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_active=True
        )

        # Profile is created via post_save signal; update additional fields
        if hasattr(user, 'profile'):
            user.profile.phone_number = phone
            user.profile.email_verified = False
            user.profile.save()

        return user


class LoginForm(forms.Form):
    username_or_email = forms.CharField(
        label="Email or Username",
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': 'name@example.com',
            'autocomplete': 'username',
        })
    )
    password = forms.CharField(
        label="Password",
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-600/20 transition-all outline-none text-slate-800 placeholder-slate-400 text-sm bg-white',
            'placeholder': '••••••••',
            'autocomplete': 'current-password',
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500',
        })
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get('username_or_email', '').strip()
        password = cleaned_data.get('password')

        if identifier and password:
            user_obj = User.objects.filter(
                Q(email__iexact=identifier) | Q(username__iexact=identifier)
            ).first()

            if user_obj:
                self.user_cache = authenticate(
                    self.request,
                    username=user_obj.username,
                    password=password
                )
            else:
                self.user_cache = authenticate(
                    self.request,
                    username=identifier,
                    password=password
                )

            if self.user_cache is None:
                raise ValidationError("Invalid email or password. Please check your credentials.")
            elif not self.user_cache.is_active:
                raise ValidationError("This account is inactive. Please contact support.")

        return cleaned_data

    def get_user(self):
        return self.user_cache
