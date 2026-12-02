from django.contrib import admin

from .models import (
    Achievement,
    DailyActivityLog,
    DailyMission,
    LearningStreak,
    MockExam,
    MockExamAttempt,
    StudentAchievement,
    StudentDailyMission,
    StudentLevel,
    XPTransaction,
)


@admin.register(StudentLevel)
class StudentLevelAdmin(admin.ModelAdmin):
    list_display = ('level_number', 'name', 'min_xp', 'badge_icon')


@admin.register(XPTransaction)
class XPTransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'source_type', 'description', 'created_at')
    list_filter = ('source_type',)


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('slug', 'name', 'icon', 'xp_reward', 'category')


@admin.register(StudentAchievement)
class StudentAchievementAdmin(admin.ModelAdmin):
    list_display = ('user', 'achievement', 'unlocked_at')


@admin.register(LearningStreak)
class LearningStreakAdmin(admin.ModelAdmin):
    list_display = ('user', 'current_streak', 'longest_streak', 'last_activity_date')


@admin.register(DailyMission)
class DailyMissionAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'mission_type', 'target_count', 'xp_reward', 'is_active')


@admin.register(MockExam)
class MockExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'duration_minutes', 'questions_per_unit', 'is_published')


@admin.register(MockExamAttempt)
class MockExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'exam', 'marks_obtained', 'total_marks', 'percentage', 'status', 'started_at')
