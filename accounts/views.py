import os
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .forms import LoginForm, ProfileUpdateForm, RegistrationForm
from .models import StudentProfile, User


def _send_verification_email(request, user):
    """Send verification email if email infrastructure is configured (or console in dev)."""
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    verify_url = request.build_absolute_uri(
        reverse('accounts:verify_email', kwargs={'uidb64': uid, 'token': token})
    )
    subject = 'Verify your PythonQuest Email'
    body = (
        f'Hi {user.full_name},\n\n'
        f'Welcome to PythonQuest! Please verify your email address by clicking below:\n'
        f'{verify_url}\n\nHappy learning!'
    )
    try:
        send_mail(subject, body, None, [user.email], fail_silently=True)
    except Exception:
        pass


def _ensure_first_login_reward(user):
    """Award First Login badge via gamification service if available."""
    try:
        from gamification.services import unlock_achievement
        unlock_achievement(user, 'first_login')
    except Exception:
        pass


def register_view(request):
    if request.user.is_authenticated:
        return redirect('gamification:dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = User.objects.create_user(
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                full_name=form.cleaned_data['full_name'],
            )
            StudentProfile.objects.create(
                user=user,
                college_university=form.cleaned_data.get('college_university', ''),
                semester=form.cleaned_data.get('semester', '1'),
                enrollment_number=form.cleaned_data.get('enrollment_number', ''),
            )
        _send_verification_email(request, user)
        login(request, user)
        _ensure_first_login_reward(user)
        messages.success(request, f'Welcome to PythonQuest, {user.full_name}! Your journey begins now.')
        return redirect('gamification:dashboard')

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('gamification:dashboard')

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.cleaned_data['user']
        login(request, user)
        if not form.cleaned_data.get('remember_me'):
            request.session.set_expiry(0)
        StudentProfile.objects.get_or_create(user=user)
        _ensure_first_login_reward(user)
        next_url = request.GET.get('next') or 'gamification:dashboard'
        return redirect(next_url)

    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out securely.')
    return redirect('accounts:login')


def verify_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user and default_token_generator.check_token(user, token):
        profile, _ = StudentProfile.objects.get_or_create(user=user)
        profile.email_verified = True
        profile.save(update_fields=['email_verified'])
        messages.success(request, 'Your email has been verified!')
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
    return redirect('accounts:login' if not request.user.is_authenticated else 'accounts:profile')


@login_required
def profile_view(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    initial = {
        'full_name': request.user.full_name,
        'college_university': profile.college_university,
        'semester': profile.semester,
        'enrollment_number': profile.enrollment_number,
        'avatar_choice': profile.avatar_choice,
        'bio': profile.bio,
    }
    form = ProfileUpdateForm(request.POST or None, initial=initial)
    pw_form = PasswordChangeForm(request.user)

    if request.method == 'POST':
        action = request.POST.get('action', 'update_profile')
        if action == 'update_profile' and form.is_valid():
            request.user.full_name = form.cleaned_data['full_name']
            request.user.save(update_fields=['full_name'])
            profile.college_university = form.cleaned_data['college_university']
            profile.semester = form.cleaned_data['semester']
            profile.enrollment_number = form.cleaned_data['enrollment_number']
            profile.avatar_choice = form.cleaned_data['avatar_choice']
            profile.bio = form.cleaned_data['bio']
            profile.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
        elif action == 'change_password':
            pw_form = PasswordChangeForm(request.user, request.POST)
            if pw_form.is_valid():
                user = pw_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully!')
                return redirect('accounts:profile')
        elif action == 'resend_verification':
            _send_verification_email(request, request.user)
            messages.info(request, 'Verification email sent! Check your inbox (or console in dev mode).')
            return redirect('accounts:profile')

    email_configured = bool(os.environ.get('EMAIL_HOST'))
    return render(request, 'accounts/profile.html', {
        'form': form,
        'pw_form': pw_form,
        'profile': profile,
        'email_configured': email_configured,
    })
