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


def send_verification_email(request, user):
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
            # Send verification link
            try:
                send_verification_email(request, user)
                messages.success(
                    request,
                    f"Account created successfully! We sent a verification link to {user.email}."
                )
            except Exception as e:
                messages.warning(
                    request,
                    f"Account created, but verification email could not be sent: {e}"
                )

            # Log user in
            login(request, user)
            return redirect('dashboard')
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
    else:
        try:
            send_verification_email(request, request.user)
            messages.success(request, f"A fresh verification email has been sent to {request.user.email}.")
        except Exception as e:
            messages.error(request, f"Failed to send email: {e}")

    return redirect('dashboard')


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
