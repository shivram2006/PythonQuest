from django.contrib import admin

from .models import (
    IdealAnswer,
    Question,
    QuestionConcept,
    QuestionKeyword,
    QuestionOption,
    Quiz,
    QuizAttempt,
    StudentAnswer,
)


class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 2


class QuestionKeywordInline(admin.TabularInline):
    model = QuestionKeyword
    extra = 3


class QuestionConceptInline(admin.TabularInline):
    model = QuestionConcept
    extra = 2


class IdealAnswerInline(admin.StackedInline):
    model = IdealAnswer
    extra = 1


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'unit', 'topic', 'question_type', 'difficulty', 'max_marks', 'is_published')
    list_filter = ('unit', 'question_type', 'difficulty', 'is_published')
    search_fields = ('question_text',)
    inlines = [IdealAnswerInline, QuestionKeywordInline, QuestionConceptInline, QuestionOptionInline]


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'unit', 'time_limit_minutes', 'is_published')


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'unit', 'obtained_marks', 'total_marks', 'percentage', 'started_at')


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ('user', 'question', 'marks_obtained', 'max_marks', 'is_correct', 'created_at')
    list_filter = ('is_correct', 'question__unit')
