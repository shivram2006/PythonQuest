from django.contrib import admin

from .models import NoteBookmark, Notes, Subtopic, Topic, TopicProgress, Unit


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ('number', 'title', 'course_outcome_code')


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'unit', 'order', 'slug')
    list_filter = ('unit',)
    search_fields = ('title',)


@admin.register(Subtopic)
class SubtopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'order')


@admin.register(Notes)
class NotesAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'note_type', 'is_published', 'allow_download', 'updated_at')
    list_filter = ('note_type', 'is_published', 'topic__unit')
    search_fields = ('title', 'content_text')


@admin.register(TopicProgress)
class TopicProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'topic', 'is_completed', 'reading_progress', 'last_accessed_at')
    list_filter = ('is_completed', 'topic__unit')


@admin.register(NoteBookmark)
class NoteBookmarkAdmin(admin.ModelAdmin):
    list_display = ('user', 'note', 'created_at')
