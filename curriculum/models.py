from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


class Unit(models.Model):
    """Official five-unit Python syllabus."""

    number = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    course_outcome_code = models.CharField(max_length=10)
    course_outcome_text = models.TextField()
    icon = models.CharField(max_length=40, default='book-open')
    accent_color = models.CharField(max_length=20, default='indigo')

    class Meta:
        ordering = ['number']

    def __str__(self):
        return f'Unit {self.number}: {self.title}'


class Topic(models.Model):
    """Syllabus topic belonging to one of the five units."""

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='topics')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    order = models.PositiveIntegerField(default=1)
    summary = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['unit__number', 'order', 'id']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f'u{self.unit.number}-{self.title}')[:200]
            candidate = base
            idx = 1
            while Topic.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f'{base}-{idx}'
                idx += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Unit {self.unit.number} - {self.title}'


class Subtopic(models.Model):
    """Optional finer-grained subtopic inside a topic."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='subtopics')
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.topic.title} -> {self.title}'


class Notes(models.Model):
    """Academic notes mapped to a topic (and optionally a subtopic)."""

    NOTE_TYPE_CHOICES = [
        ('text', 'Structured Text'),
        ('pdf', 'PDF Document'),
        ('docx', 'DOCX Document'),
        ('image', 'Image / Diagram'),
    ]

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='notes')
    subtopic = models.ForeignKey(
        Subtopic, on_delete=models.SET_NULL, null=True, blank=True, related_name='notes'
    )
    title = models.CharField(max_length=200)
    note_type = models.CharField(max_length=16, choices=NOTE_TYPE_CHOICES, default='text')
    content_text = models.TextField(blank=True, default='')
    file = models.FileField(upload_to='notes/%Y/%m/', blank=True, null=True)
    allow_download = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name_plural = 'Notes'

    def __str__(self):
        return f'{self.title} ({self.get_note_type_display()})'


class TopicProgress(models.Model):
    """Tracks per-student topic reading progress and completion."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='topic_progress')
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='student_progress')
    reading_progress = models.PositiveSmallIntegerField(default=0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'topic')
        ordering = ['-last_accessed_at']

    def __str__(self):
        return f'{self.user.email} - {self.topic.title} ({self.reading_progress}%)'


class NoteBookmark(models.Model):
    """Student bookmarks on specific notes."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='note_bookmarks')
    note = models.ForeignKey(Notes, on_delete=models.CASCADE, related_name='bookmarks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'note')

    def __str__(self):
        return f'{self.user.email} bookmarked {self.note.title}'
