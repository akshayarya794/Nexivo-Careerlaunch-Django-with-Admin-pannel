from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from .forms import SignUpForm, LoginForm
from .tokens import email_verification_token
from .models import EmailOTP
from django.utils import timezone


def mask_email(email):
    """Returns a masked version of email, e.g. a***v@example.com"""
    if not email or '@' not in email:
        return email
    user_part, domain_part = email.split('@', 1)
    if len(user_part) <= 2:
        masked_user = user_part[0] + '*'
    else:
        masked_user = user_part[0] + ('*' * (len(user_part) - 2)) + user_part[-1]
    return f"{masked_user}@{domain_part}"


def send_otp_email(request, user, otp_instance):
    """Dispatches branded 6-digit OTP verification email."""
    context = {
        'user': user,
        'otp_code': otp_instance.otp_code,
        'validity_minutes': 10,
        'website_name': 'Naxivo Technology',
    }
    subject = f"{otp_instance.otp_code} is your Naxivo verification code"
    message_text = render_to_string('accounts/emails/otp_email.txt', context)
    message_html = render_to_string('accounts/emails/otp_email.html', context)

    send_mail(
        subject=subject,
        message=message_text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=message_html,
        fail_silently=False,
    )


def send_verification_email(request, user):
    """Legacy token link verification email dispatch."""
    token = email_verification_token.make_token(user)
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    verification_url = request.build_absolute_uri(
        reverse('verify_email', kwargs={'uidb64': uidb64, 'token': token})
    )

    context = {
        'user': user,
        'verification_url': verification_url,
        'website_name': 'Naxivo Technology',
    }
    subject = 'Verify your email — Naxivo Technology'
    message_text = render_to_string('accounts/emails/verification_email.txt', context)
    message_html = render_to_string('accounts/emails/verification_email.html', context)

    send_mail(
        subject=subject,
        message=message_text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=message_html,
        fail_silently=False,
    )


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Generate cryptographically secure 6-digit OTP
            otp = EmailOTP.generate_otp_for_user(user, validity_minutes=10)
            try:
                send_otp_email(request, user, otp)
                messages.success(
                    request,
                    f"Account created! We sent a 6-digit verification code to {user.email}."
                )
            except Exception as e:
                messages.warning(
                    request,
                    f"Account created, but verification email could not be sent: {e}"
                )

            # Store user ID in session for unauthenticated OTP verification step
            request.session['otp_user_id'] = user.id
            return redirect('verify_otp')
    else:
        form = SignUpForm()

    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)

            name = user.first_name or user.username
            messages.success(request, f"Welcome back, {name}!")

            next_url = request.POST.get('next') or request.GET.get('next') or 'dashboard'
            return redirect(next_url)
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('login')


def verify_otp_view(request):
    """
    Secure 6-digit OTP verification view:
    - Verifies numeric 6-digit code against latest unused active OTP.
    - Limits attempts to maximum 5 guesses to prevent brute force.
    - Enforces 10-minute expiry window.
    - Marks email_verified=True, single-use invalidation, and logs student in.
    """
    user = None
    if request.user.is_authenticated:
        user = request.user
    elif 'otp_user_id' in request.session:
        try:
            user = User.objects.get(pk=request.session['otp_user_id'])
        except User.DoesNotExist:
            user = None

    if not user:
        messages.error(request, "Session expired or invalid. Please sign in or register.")
        return redirect('login')

    if hasattr(user, 'profile') and user.profile.email_verified:
        messages.info(request, "Your email is already verified.")
        return redirect('dashboard')

    # Calculate remaining cooldown seconds for resend button
    latest_otp = EmailOTP.objects.filter(user=user).order_by('-created_at').first()
    cooldown_remaining = 0
    if latest_otp:
        elapsed = (timezone.now() - latest_otp.created_at).total_seconds()
        if elapsed < 60:
            cooldown_remaining = int(60 - elapsed)

    if request.method == 'POST':
        otp_code = request.POST.get('otp_code', '').strip()
        if not otp_code:
            # Fallback if submitted as 6 distinct inputs
            otp_parts = [request.POST.get(f'otp_{i}', '') for i in range(1, 7)]
            otp_code = ''.join(otp_parts).strip()

        # Remove spaces or hyphens
        otp_code = otp_code.replace(' ', '').replace('-', '')

        if not otp_code or len(otp_code) != 6 or not otp_code.isdigit():
            messages.error(request, "Please enter a valid 6-digit verification code.")
            return render(request, 'accounts/verify_otp.html', {
                'user': user,
                'masked_email': mask_email(user.email),
                'cooldown_remaining': cooldown_remaining,
            })

        active_otp = EmailOTP.objects.filter(user=user, is_used=False).order_by('-created_at').first()

        if not active_otp:
            messages.error(request, "No active verification code found. Please request a new code.")
            return render(request, 'accounts/verify_otp.html', {
                'user': user,
                'masked_email': mask_email(user.email),
                'cooldown_remaining': cooldown_remaining,
            })

        # Check expiry
        if timezone.now() > active_otp.expires_at:
            messages.error(request, "This verification code has expired (10 minutes). Please request a new code.")
            return render(request, 'accounts/verify_otp.html', {
                'user': user,
                'masked_email': mask_email(user.email),
                'cooldown_remaining': cooldown_remaining,
            })

        # Check maximum attempts (brute-force defense)
        if active_otp.attempts >= 5:
            messages.error(request, "Maximum verification attempts exceeded. Please request a new code.")
            return render(request, 'accounts/verify_otp.html', {
                'user': user,
                'masked_email': mask_email(user.email),
                'cooldown_remaining': cooldown_remaining,
            })

        # Check OTP match
        if active_otp.otp_code != otp_code:
            active_otp.attempts += 1
            active_otp.save(update_fields=['attempts'])
            remaining = 5 - active_otp.attempts
            if remaining <= 0:
                messages.error(request, "Invalid OTP. You have exceeded maximum attempts. Please request a new code.")
            else:
                messages.error(request, f"Invalid OTP code. You have {remaining} attempt(s) remaining.")
            return render(request, 'accounts/verify_otp.html', {
                'user': user,
                'masked_email': mask_email(user.email),
                'cooldown_remaining': cooldown_remaining,
            })

        # Valid OTP! Single-use consume
        active_otp.is_used = True
        active_otp.save(update_fields=['is_used'])

        # Mark user profile verified
        if hasattr(user, 'profile'):
            user.profile.email_verified = True
            user.profile.save(update_fields=['email_verified'])

        # Authenticate user if not already logged in
        if not request.user.is_authenticated:
            login(request, user)

        # Clear session key
        if 'otp_user_id' in request.session:
            del request.session['otp_user_id']

        messages.success(request, "Your email has been verified successfully! Welcome to Naxivo Technology.")
        return redirect('dashboard')

    return render(request, 'accounts/verify_otp.html', {
        'user': user,
        'masked_email': mask_email(user.email),
        'cooldown_remaining': cooldown_remaining,
    })


def resend_otp_view(request):
    """
    Enforces 60-second cooldown rate limit, invalidates previous OTP,
    generates fresh 6-digit code and dispatches email.
    """
    if request.method != 'POST':
        return redirect('verify_otp')

    user = None
    if request.user.is_authenticated:
        user = request.user
    elif 'otp_user_id' in request.session:
        try:
            user = User.objects.get(pk=request.session['otp_user_id'])
        except User.DoesNotExist:
            user = None

    if not user:
        messages.error(request, "Session expired. Please sign in or register.")
        return redirect('login')

    if hasattr(user, 'profile') and user.profile.email_verified:
        messages.info(request, "Your email is already verified.")
        return redirect('dashboard')

    # Rate limiting: 60-second cooldown
    latest_otp = EmailOTP.objects.filter(user=user).order_by('-created_at').first()
    if latest_otp:
        elapsed = (timezone.now() - latest_otp.created_at).total_seconds()
        if elapsed < 60:
            wait_seconds = int(60 - elapsed)
            messages.warning(request, f"Please wait {wait_seconds} seconds before requesting another code.")
            return redirect('verify_otp')

    # Generate new OTP & dispatch
    new_otp = EmailOTP.generate_otp_for_user(user, validity_minutes=10)
    try:
        send_otp_email(request, user, new_otp)
        messages.success(request, f"A fresh 6-digit verification code has been sent to {user.email}.")
    except Exception as e:
        messages.error(request, f"Failed to send verification code: {e}")

    return redirect('verify_otp')


def verify_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and email_verification_token.check_token(user, token):
        if hasattr(user, 'profile'):
            user.profile.email_verified = True
            user.profile.save()
        messages.success(request, "Your email has been verified successfully! Welcome to Naxivo Technology.")
        return render(request, 'accounts/verify_email.html', {'success': True, 'user': user})
    else:
        return render(request, 'accounts/verify_email.html', {'success': False})


@login_required
def resend_verification_email(request):
    if hasattr(request.user, 'profile') and request.user.profile.email_verified:
        messages.info(request, "Your email is already verified.")
        return redirect('dashboard')
    else:
        # Generate new OTP, send email, and redirect to verify_otp
        new_otp = EmailOTP.generate_otp_for_user(request.user, validity_minutes=10)
        try:
            send_otp_email(request, request.user, new_otp)
            messages.success(request, f"A fresh 6-digit verification code has been sent to {request.user.email}.")
        except Exception as e:
            messages.error(request, f"Failed to send email: {e}")
        return redirect('verify_otp')


from django.utils import timezone
from payments.models import Enrollment, Plan
from domains.models import Course, LessonProgress
from domains.permissions import get_user_enrolled_domains


@login_required
def dashboard_view(request):
    user = request.user
    profile = getattr(user, 'profile', None)

    active_enrollments = Enrollment.objects.filter(
        student=user,
        is_active=True,
        expiry_date__gt=timezone.now()
    ).select_related('plan', 'domain')

    has_enrollments = active_enrollments.exists() or user.is_staff or user.is_superuser

    enrolled_courses_data = []
    total_lessons = 0
    completed_lessons = 0
    next_lesson = None
    featured_plans = []

    if has_enrollments:
        enrolled_domains = get_user_enrolled_domains(user)
        courses = Course.objects.filter(
            domain__in=enrolled_domains,
            is_active=True
        ).select_related('domain').prefetch_related('modules__lessons').order_by('domain__name', 'order', 'title')

        user_progress_lesson_ids = set(
            LessonProgress.objects.filter(
                student=user,
                is_completed=True
            ).values_list('lesson_id', flat=True)
        )

        for course in courses:
            all_course_lessons = []
            for module in course.modules.all():
                for lesson in module.lessons.all():
                    all_course_lessons.append(lesson)

            course_lesson_count = len(all_course_lessons)
            course_completed_count = sum(1 for l in all_course_lessons if l.id in user_progress_lesson_ids)

            pct = round((course_completed_count / course_lesson_count * 100)) if course_lesson_count > 0 else 0

            total_lessons += course_lesson_count
            completed_lessons += course_completed_count

            # Find resume lesson for this course
            resume_lesson = None
            for l in all_course_lessons:
                if l.id not in user_progress_lesson_ids:
                    resume_lesson = l
                    break
            if not resume_lesson and all_course_lessons:
                resume_lesson = all_course_lessons[0]

            if not next_lesson and resume_lesson and pct < 100:
                next_lesson = resume_lesson

            enrolled_courses_data.append({
                'course': course,
                'domain': course.domain,
                'total_lessons': course_lesson_count,
                'completed_lessons': course_completed_count,
                'percentage': pct,
                'resume_lesson': resume_lesson,
                'is_complete': pct == 100 and course_lesson_count > 0,
            })
    else:
        featured_plans = Plan.objects.filter(is_active=True).order_by('price')[:3]

    overall_percentage = (
        round((completed_lessons / total_lessons * 100))
        if total_lessons > 0 else 0
    )

    context = {
        'user': user,
        'profile': profile,
        'active_enrollments': active_enrollments,
        'has_enrollments': has_enrollments,
        'enrolled_courses': enrolled_courses_data,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'overall_percentage': overall_percentage,
        'next_lesson': next_lesson,
        'featured_plans': featured_plans,
    }
    return render(request, 'accounts/dashboard.html', context)



# Password Reset Views with custom templates
class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/emails/password_reset_email.html'
    subject_template_name = 'accounts/emails/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'
