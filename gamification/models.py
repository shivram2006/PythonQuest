from django.conf import settings
from django.db import models

from curriculum.models import Unit


class StudentLevel(models.Model):
    """Configurable student level thresholds."""

    level_number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=80)
    min_xp = models.PositiveIntegerField(default=0)
    badge_icon = models.CharField(max_length=16, default='🐍')
    color_hex = models.CharField(max_length=16, default='#6366f1')

    class Meta:
        ordering = ['level_number']

    def __str__(self):
        return f'Level {self.level_number}: {self.name} ({self.min_xp}+ XP)'


class XPTransaction(models.Model):
    """Immutable XP ledger preventing duplicate rewards and score manipulation."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='xp_transactions')
    amount = models.IntegerField()
    source_type = models.CharField(max_length=40)
    source_id = models.CharField(max_length=100, blank=True, default='')
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'source_type', 'source_id']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.user.email} +{self.amount} XP ({self.source_type})'


class Achievement(models.Model):
    """Unlockable badges and achievements."""

    slug = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    icon = models.CharField(max_length=16, default='🏆')
    xp_reward = models.PositiveSmallIntegerField(default=15)
    category = models.CharField(max_length=32, default='milestone')

    def __str__(self):
        return f'{self.icon} {self.name}'


class StudentAchievement(models.Model):
    """Tracks badges unlocked by each student."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='earners')
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'achievement')
        ordering = ['-unlocked_at']

    def __str__(self):
        return f'{self.user.email} unlocked {self.achievement.name}'


class LearningStreak(models.Model):
    """Tracks consecutive learning days (requires meaningful activity)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='streak')
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'{self.user.email} - {self.current_streak}d streak'


class DailyActivityLog(models.Model):
    """Per-day activity record powering the calendar heatmap and streaks."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_logs')
    activity_date = models.DateField()
    actions_count = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('user', 'activity_date')
        ordering = ['-activity_date']


class DailyMission(models.Model):
    """Daily learning mission templates."""

    MISSION_TYPES = [
        ('theory_questions', 'Answer Theory Questions'),
        ('complete_topic', 'Complete a Topic'),
        ('solve_coding', 'Solve a Coding Challenge'),
        ('complete_viva', 'Complete an AI Viva Session'),
    ]

    code = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=150)
    description = models.CharField(max_length=255)
    mission_type = models.CharField(max_length=32, choices=MISSION_TYPES)
    target_count = models.PositiveSmallIntegerField(default=1)
    xp_reward = models.PositiveSmallIntegerField(default=25)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.title} (+{self.xp_reward} XP)'


class StudentDailyMission(models.Model):
    """Per-student daily progress on a mission."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='daily_missions')
    mission = models.ForeignKey(DailyMission, on_delete=models.CASCADE)
    mission_date = models.DateField()
    progress_count = models.PositiveSmallIntegerField(default=0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'mission', 'mission_date')


class MockExam(models.Model):
    """Full-syllabus mock examination configuration."""

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    questions_per_unit = models.PositiveSmallIntegerField(default=3)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class MockExamAttempt(models.Model):
    """Stores a student's mock exam attempt and unit-wise breakdown."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mock_attempts')
    exam = models.ForeignKey(MockExam, on_delete=models.CASCADE, related_name='attempts')
    question_ids = models.JSONField(default=list)
    answers_map = models.JSONField(default=dict, blank=True)
    unit_breakdown = models.JSONField(default=dict, blank=True)
    total_marks = models.FloatField(default=0)
    marks_obtained = models.FloatField(default=0)
    percentage = models.FloatField(default=0)
    status = models.CharField(max_length=16, default='in_progress')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']
