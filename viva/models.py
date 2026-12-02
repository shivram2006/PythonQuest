from django.conf import settings
from django.db import models

from curriculum.models import Unit


class VivaQuestion(models.Model):
    """Interview / Viva question bank item."""

    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='viva_questions')
    topic_name = models.CharField(max_length=200)
    question_text = models.TextField()
    ideal_answer = models.TextField()
    keywords = models.JSONField(default=list, blank=True)
    important_concepts = models.JSONField(default=list, blank=True)
    maximum_marks = models.PositiveSmallIntegerField(default=10)
    difficulty = models.CharField(max_length=12, choices=DIFFICULTY_CHOICES, default='easy')
    follow_up_question = models.TextField(blank=True, default='')
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['unit__number', 'difficulty', 'id']

    def __str__(self):
        return f'[U{self.unit.number} - {self.difficulty}] {self.question_text[:60]}'


class VivaSession(models.Model):
    """A student's AI Viva interview session."""

    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    DIFFICULTY_MODE = [
        ('progressive', 'Progressive (Easy → Hard)'),
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='viva_sessions')
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True, related_name='viva_sessions')
    difficulty_mode = models.CharField(max_length=16, choices=DIFFICULTY_MODE, default='progressive')
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='in_progress')
    question_ids = models.JSONField(default=list)
    current_index = models.PositiveSmallIntegerField(default=0)
    total_marks = models.FloatField(default=0)
    marks_obtained = models.FloatField(default=0)
    overall_percentage = models.FloatField(default=0)
    total_speaking_seconds = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        scope = f'Unit {self.unit.number}' if self.unit else 'Full Syllabus'
        return f'{self.user.email} - {scope} ({self.status})'


class VivaResponse(models.Model):
    """Student's spoken/transcribed response for one question in a VivaSession."""

    session = models.ForeignKey(VivaSession, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(VivaQuestion, on_delete=models.CASCADE, related_name='responses')
    transcript = models.TextField(blank=True, default='')
    audio_file = models.FileField(upload_to='viva_audio/%Y/%m/', blank=True, null=True)
    speaking_duration_seconds = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'Session #{self.session_id} -> Q#{self.question_id}'


class VivaEvaluation(models.Model):
    """Detailed AI evaluation for a single VivaResponse."""

    response = models.OneToOneField(VivaResponse, on_delete=models.CASCADE, related_name='evaluation')
    marks_obtained = models.FloatField(default=0)
    max_marks = models.FloatField(default=10)
    percentage = models.FloatField(default=0)
    matched_keywords = models.JSONField(default=list, blank=True)
    matched_concepts = models.JSONField(default=list, blank=True)
    missing_concepts = models.JSONField(default=list, blank=True)
    contradictions = models.JSONField(default=list, blank=True)
    answer_quality = models.CharField(max_length=32, default='Fair')
    feedback_summary = models.TextField(blank=True, default='')
    suggestions = models.TextField(blank=True, default='')

    def __str__(self):
        return f'Eval #{self.id}: {self.marks_obtained}/{self.max_marks}'
