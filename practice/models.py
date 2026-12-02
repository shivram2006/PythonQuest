from django.conf import settings
from django.db import models

from curriculum.models import Topic, Unit


class Question(models.Model):
    """Theory and objective practice questions."""

    QUESTION_TYPES = [
        ('mcq', 'Multiple Choice (MCQ)'),
        ('true_false', 'True / False'),
        ('short_answer', 'Short Answer'),
        ('descriptive', 'Descriptive'),
        ('definition', 'Definition-Based'),
        ('explain_concept', 'Explain the Concept'),
        ('difference_between', 'Difference Between'),
        ('output_based', 'Output-Based'),
        ('find_error', 'Find the Error'),
        ('coding', 'Coding Question'),
    ]

    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    OBJECTIVE_TYPES = {'mcq', 'true_false'}

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='questions')
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name='questions')
    question_type = models.CharField(max_length=24, choices=QUESTION_TYPES, default='short_answer')
    question_text = models.TextField()
    code_snippet = models.TextField(blank=True, default='')
    difficulty = models.CharField(max_length=12, choices=DIFFICULTY_CHOICES, default='easy')
    max_marks = models.PositiveSmallIntegerField(default=5)
    explanation = models.TextField(blank=True, default='')
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['unit__number', 'id']

    def __str__(self):
        return f'[U{self.unit.number} - {self.get_question_type_display()}] {self.question_text[:60]}'

    @property
    def is_objective(self):
        return self.question_type in self.OBJECTIVE_TYPES


class QuestionOption(models.Model):
    """Options for MCQ and True/False questions."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    option_text = models.CharField(max_length=400)
    is_correct = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.option_text[:50]} ({"Correct" if self.is_correct else "Option"})'


class IdealAnswer(models.Model):
    """Instructor-provided reference answer and evaluation criteria."""

    question = models.OneToOneField(Question, on_delete=models.CASCADE, related_name='ideal_answer')
    ideal_text = models.TextField()
    evaluation_criteria = models.TextField(blank=True, default='')
    partial_marking_rules = models.JSONField(default=dict, blank=True)
    show_model_answer = models.BooleanField(default=True)

    def __str__(self):
        return f'Ideal Answer for Q#{self.question_id}'


class QuestionKeyword(models.Model):
    """Important keywords expected in a student's theory answer."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='keywords')
    keyword = models.CharField(max_length=120)
    weight = models.FloatField(default=1.0)

    def __str__(self):
        return self.keyword


class QuestionConcept(models.Model):
    """Important concepts expected in a student's theory answer."""

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='concepts')
    concept_text = models.CharField(max_length=250)
    synonyms = models.CharField(max_length=300, blank=True, default='', help_text='Comma-separated alternative phrases')

    def __str__(self):
        return self.concept_text


class Quiz(models.Model):
    """Optional curated quiz grouping multiple questions."""

    title = models.CharField(max_length=200)
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True, related_name='quizzes')
    description = models.TextField(blank=True, default='')
    questions = models.ManyToManyField(Question, related_name='quizzes', blank=True)
    time_limit_minutes = models.PositiveSmallIntegerField(default=15)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Quizzes'

    def __str__(self):
        return self.title


class QuizAttempt(models.Model):
    """Tracks a student's quiz or unit practice session."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz = models.ForeignKey(Quiz, on_delete=models.SET_NULL, null=True, blank=True, related_name='attempts')
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True, related_name='quiz_attempts')
    total_marks = models.FloatField(default=0)
    obtained_marks = models.FloatField(default=0)
    percentage = models.FloatField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.user.email} - {self.percentage:.1f}%'


class StudentAnswer(models.Model):
    """Stores each student's answer submission and AI evaluation breakdown."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='student_answers')
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.SET_NULL, null=True, blank=True, related_name='answers')
    submitted_text = models.TextField(blank=True, default='')
    selected_option = models.ForeignKey(QuestionOption, on_delete=models.SET_NULL, null=True, blank=True)
    marks_obtained = models.FloatField(default=0)
    max_marks = models.FloatField(default=5)
    percentage = models.FloatField(default=0)
    is_correct = models.BooleanField(default=False)
    matched_keywords = models.JSONField(default=list, blank=True)
    missing_concepts = models.JSONField(default=list, blank=True)
    feedback_summary = models.TextField(blank=True, default='')
    suggestions = models.TextField(blank=True, default='')
    evaluation_breakdown = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.email} -> Q#{self.question_id} ({self.marks_obtained}/{self.max_marks})'
