from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager where email is the unique identifier for authentication."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('An email address is required.')
        email = self.normalize_email(email)
        username = extra_fields.pop('username', None) or email.split('@')[0]
        # Ensure username uniqueness if needed
        base_username = username[:140]
        candidate = base_username
        counter = 1
        while self.model.objects.filter(username=candidate).exists():
            candidate = f'{base_username}_{counter}'
            counter += 1
        user = self.model(email=email, username=candidate, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model using email for authentication."""

    email = models.EmailField('email address', unique=True)
    full_name = models.CharField(max_length=150)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    objects = UserManager()

    def __str__(self):
        return f'{self.full_name} ({self.email})'


AVATAR_CHOICES = [
    ('python_wizard', 'Python Wizard'),
    ('code_ninja', 'Code Ninja'),
    ('data_scientist', 'Data Scientist'),
    ('ai_explorer', 'AI Explorer'),
    ('cyber_owl', 'Cyber Owl'),
    ('rocket_dev', 'Rocket Dev'),
    ('quantum_fox', 'Quantum Fox'),
    ('emerald_bot', 'Emerald Bot'),
]

SEMESTER_CHOICES = [(str(i), f'Semester {i}') for i in range(1, 9)]


class StudentProfile(models.Model):
    """Extended profile for student academic details and gamification summary."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    college_university = models.CharField(max_length=200, blank=True, default='')
    semester = models.CharField(max_length=20, choices=SEMESTER_CHOICES, default='1')
    enrollment_number = models.CharField(max_length=64, blank=True, default='')
    avatar_choice = models.CharField(max_length=32, choices=AVATAR_CHOICES, default='python_wizard')
    bio = models.TextField(max_length=300, blank=True, default='')
    total_xp = models.PositiveIntegerField(default=0)
    current_level = models.PositiveIntegerField(default=1)
    email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-total_xp', 'user__full_name']

    def __str__(self):
        return f'{self.user.full_name} - Lv.{self.current_level} ({self.total_xp} XP)'

    @property
    def avatar_emoji(self):
        mapping = {
            'python_wizard': '🧙‍♂️',
            'code_ninja': '🥷',
            'data_scientist': '📊',
            'ai_explorer': '🤖',
            'cyber_owl': '🦉',
            'rocket_dev': '🚀',
            'quantum_fox': '🦊',
            'emerald_bot': '🐍',
        }
        return mapping.get(self.avatar_choice, '🐍')
