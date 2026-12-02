from django.contrib import admin

from .models import VivaEvaluation, VivaQuestion, VivaResponse, VivaSession


@admin.register(VivaQuestion)
class VivaQuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'unit', 'topic_name', 'difficulty', 'maximum_marks', 'is_published')
    list_filter = ('unit', 'difficulty', 'is_published')
    search_fields = ('question_text', 'topic_name')


@admin.register(VivaSession)
class VivaSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'unit', 'difficulty_mode', 'status', 'overall_percentage', 'started_at')
    list_filter = ('status', 'difficulty_mode')


@admin.register(VivaResponse)
class VivaResponseAdmin(admin.ModelAdmin):
    list_display = ('id', 'session', 'question', 'speaking_duration_seconds', 'created_at')


@admin.register(VivaEvaluation)
class VivaEvaluationAdmin(admin.ModelAdmin):
    list_display = ('id', 'response', 'marks_obtained', 'max_marks', 'answer_quality')
