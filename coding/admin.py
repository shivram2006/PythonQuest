from django.contrib import admin

from .models import CodeSubmission, CodingQuestion, TestCase, TestCaseResult


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 2


@admin.register(CodingQuestion)
class CodingQuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'unit', 'difficulty', 'max_marks', 'is_published')
    list_filter = ('unit', 'difficulty', 'is_published')
    inlines = [TestCaseInline]


@admin.register(CodeSubmission)
class CodeSubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'coding_question', 'status', 'passed_cases', 'total_cases', 'marks_obtained', 'created_at')
    list_filter = ('status', 'coding_question__unit')


@admin.register(TestCaseResult)
class TestCaseResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'submission', 'test_case', 'passed', 'execution_time_ms')
