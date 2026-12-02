from django.conf import settings
from django.db import models

from curriculum.models import Topic, Unit


class CodingQuestion(models.Model):
    """Python coding challenge with public and hidden test cases."""

    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='coding_questions')
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name='coding_questions')
    title = models.CharField(max_length=200)
    problem_statement = models.TextField()
    starter_code = models.TextField(default='# Write your Python 3 solution here\n')
    difficulty = models.CharField(max_length=12, choices=DIFFICULTY_CHOICES, default='easy')
    max_marks = models.PositiveSmallIntegerField(default=20)
    time_limit_seconds = models.FloatField(default=5.0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['unit__number', 'id']

    def __str__(self):
        return f'[U{self.unit.number}] {self.title}'


class TestCase(models.Model):
    """Public or hidden test case for a CodingQuestion."""

    coding_question = models.ForeignKey(CodingQuestion, on_delete=models.CASCADE, related_name='test_cases')
    input_data = models.TextField(blank=True, default='')
    expected_output = models.TextField()
    is_hidden = models.BooleanField(default=False)
    marks_weight = models.FloatField(default=1.0)

    def __str__(self):
        kind = 'Hidden' if self.is_hidden else 'Public'
        return f'{self.coding_question.title} ({kind} Case #{self.id})'


class CodeSubmission(models.Model):
    """Stores a student's coding submission and evaluation summary."""

    STATUS_CHOICES = [
        ('accepted', 'Accepted'),
        ('partial', 'Partial Score'),
        ('wrong_answer', 'Wrong Answer'),
        ('runtime_error', 'Runtime Error'),
        ('time_limit_exceeded', 'Time Limit Exceeded'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='code_submissions')
    coding_question = models.ForeignKey(CodingQuestion, on_delete=models.CASCADE, related_name='submissions')
    source_code = models.TextField()
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='wrong_answer')
    passed_cases = models.PositiveSmallIntegerField(default=0)
    total_cases = models.PositiveSmallIntegerField(default=0)
    marks_obtained = models.FloatField(default=0)
    max_marks = models.FloatField(default=20)
    execution_time_ms = models.FloatField(default=0)
    memory_kb = models.PositiveIntegerField(default=0)
    stdout = models.TextField(blank=True, default='')
    stderr = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.email} -> {self.coding_question.title} ({self.status})'


class TestCaseResult(models.Model):
    """Per-test-case execution result."""

    submission = models.ForeignKey(CodeSubmission, on_delete=models.CASCADE, related_name='case_results')
    test_case = models.ForeignKey(TestCase, on_delete=models.CASCADE)
    passed = models.BooleanField(default=False)
    actual_output = models.TextField(blank=True, default='')
    error_message = models.TextField(blank=True, default='')
    execution_time_ms = models.FloatField(default=0)
