from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import AVATAR_CHOICES, SEMESTER_CHOICES, StudentProfile, User


class RegistrationForm(forms.Form):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={
        'placeholder': 'e.g., Aarav Sharma',
        'autocomplete': 'name',
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'placeholder': 'student@university.edu',
        'autocomplete': 'email',
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Minimum 8 characters',
        'autocomplete': 'new-password',
    }))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Re-enter your password',
        'autocomplete': 'new-password',
    }))
    college_university = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'College / University (Optional)',
    }))
    semester = forms.ChoiceField(choices=SEMESTER_CHOICES, initial='1')
    enrollment_number = forms.CharField(max_length=64, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Student ID / Enrollment No. (Optional)',
    }))

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        cpw = cleaned.get('confirm_password')
        if pw and cpw and pw != cpw:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'placeholder': 'student@university.edu',
        'autocomplete': 'email',
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Enter your password',
        'autocomplete': 'current-password',
    }))
    remember_me = forms.BooleanField(required=False, initial=True)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get('email', '').lower().strip()
        password = cleaned.get('password')
        if email and password:
            user = authenticate(username=email, password=password)
            if user is None:
                raise forms.ValidationError('Invalid email or password. Please try again.')
            if not user.is_active:
                raise forms.ValidationError('This account is disabled.')
            cleaned['user'] = user
        return cleaned


class ProfileUpdateForm(forms.Form):
    full_name = forms.CharField(max_length=150)
    college_university = forms.CharField(max_length=200, required=False)
    semester = forms.ChoiceField(choices=SEMESTER_CHOICES)
    enrollment_number = forms.CharField(max_length=64, required=False)
    avatar_choice = forms.ChoiceField(choices=AVATAR_CHOICES)
    bio = forms.CharField(max_length=300, required=False, widget=forms.Textarea(attrs={'rows': 3}))
