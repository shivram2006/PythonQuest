import os
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import NoteBookmark, Notes, Topic, TopicProgress, Unit


def _extract_docx_paragraphs(file_field):
    """Extract readable paragraphs from a DOCX file if python-docx is available."""
    try:
        import docx
        doc = docx.Document(file_field.path)
        return [p.text for p in doc.paragraphs if p.text.strip()]
    except Exception:
        return []


@login_required
def unit_list_view(request):
    units = Unit.objects.prefetch_related('topics').order_by('number')
    completed_topic_ids = set(
        TopicProgress.objects.filter(user=request.user, is_completed=True).values_list('topic_id', flat=True)
    )
    unit_cards = []
    for unit in units:
        topics = list(unit.topics.all())
        total = len(topics)
        done = sum(1 for t in topics if t.id in completed_topic_ids)
        pct = int((done / total) * 100) if total else 0
        unit_cards.append({
            'unit': unit,
            'topics': topics,
            'total_topics': total,
            'completed_topics': done,
            'progress_pct': pct,
            'is_completed': total > 0 and done == total,
        })
    return render(request, 'curriculum/unit_list.html', {'unit_cards': unit_cards})


@login_required
def unit_detail_view(request, unit_number):
    unit = get_object_or_404(Unit, number=unit_number)
    topics = list(unit.topics.prefetch_related('subtopics', 'notes').order_by('order', 'id'))
    progress_map = {
        tp.topic_id: tp
        for tp in TopicProgress.objects.filter(user=request.user, topic__unit=unit)
    }
    topic_items = []
    completed_count = 0
    for topic in topics:
        tp = progress_map.get(topic.id)
        is_done = bool(tp and tp.is_completed)
        if is_done:
            completed_count += 1
        topic_items.append({
            'topic': topic,
            'progress': tp,
            'is_completed': is_done,
            'notes_count': topic.notes.filter(is_published=True).count(),
        })
    total = len(topics)
    pct = int((completed_count / total) * 100) if total else 0
    return render(request, 'curriculum/unit_detail.html', {
        'unit': unit,
        'topic_items': topic_items,
        'completed_count': completed_count,
        'total_topics': total,
        'progress_pct': pct,
    })


@login_required
def topic_reader_view(request, slug):
    topic = get_object_or_404(Topic.objects.select_related('unit'), slug=slug)
    unit = topic.unit
    unit_topics = list(unit.topics.order_by('order', 'id'))

    # Previous / Next navigation
    idx = next((i for i, t in enumerate(unit_topics) if t.id == topic.id), 0)
    prev_topic = unit_topics[idx - 1] if idx > 0 else None
    next_topic = unit_topics[idx + 1] if idx + 1 < len(unit_topics) else None

    # Track access
    tp, _ = TopicProgress.objects.get_or_create(user=request.user, topic=topic)
    if tp.reading_progress == 0:
        tp.reading_progress = 20
        tp.save(update_fields=['reading_progress', 'last_accessed_at'])

    search_q = request.GET.get('q', '').strip()
    notes_qs = topic.notes.filter(is_published=True).select_related('subtopic')
    if search_q:
        notes_qs = notes_qs.filter(Q(title__icontains=search_q) | Q(content_text__icontains=search_q))

    notes_list = []
    bookmarked_ids = set(
        NoteBookmark.objects.filter(user=request.user, note__topic=topic).values_list('note_id', flat=True)
    )
    for note in notes_qs:
        docx_paragraphs = []
        if note.note_type == 'docx' and note.file:
            docx_paragraphs = _extract_docx_paragraphs(note.file)
        notes_list.append({
            'note': note,
            'is_bookmarked': note.id in bookmarked_ids,
            'docx_paragraphs': docx_paragraphs,
        })

    # Sidebar progress map
    completed_ids = set(
        TopicProgress.objects.filter(
            user=request.user, topic__unit=unit, is_completed=True
        ).values_list('topic_id', flat=True)
    )

    # Associated practice question count
    from practice.models import Question
    practice_count = Question.objects.filter(topic=topic, is_published=True).count()

    return render(request, 'curriculum/topic_reader.html', {
        'unit': unit,
        'topic': topic,
        'unit_topics': unit_topics,
        'completed_ids': completed_ids,
        'prev_topic': prev_topic,
        'next_topic': next_topic,
        'topic_progress': tp,
        'notes_list': notes_list,
        'search_q': search_q,
        'practice_count': practice_count,
    })


@login_required
@require_POST
def mark_topic_complete_api(request, topic_id):
    topic = get_object_or_404(Topic.objects.select_related('unit'), id=topic_id)
    tp, _ = TopicProgress.objects.get_or_create(user=request.user, topic=topic)
    newly_completed = False
    xp_awarded = 0
    unit_completed_now = False
    new_badges = []
    level_up = None

    if not tp.is_completed:
        tp.is_completed = True
        tp.reading_progress = 100
        tp.completed_at = timezone.now()
        tp.save()
        newly_completed = True

        try:
            from gamification.services import (
                award_xp,
                record_learning_activity,
                unlock_achievement,
                update_daily_mission_progress,
            )
            xp_res = award_xp(
                request.user,
                amount_key='complete_topic',
                source_type='topic_complete',
                source_id=str(topic.id),
                description=f'Completed topic: {topic.title}',
            )
            xp_awarded += xp_res.get('xp_awarded', 0)
            if xp_res.get('level_up'):
                level_up = xp_res['level_up']
            record_learning_activity(request.user)
            update_daily_mission_progress(request.user, 'complete_topic', 1)

            # Check if entire unit is now complete
            unit = topic.unit
            total_in_unit = unit.topics.count()
            done_in_unit = TopicProgress.objects.filter(
                user=request.user, topic__unit=unit, is_completed=True
            ).count()
            if total_in_unit > 0 and done_in_unit >= total_in_unit:
                unit_res = award_xp(
                    request.user,
                    amount_key='complete_unit',
                    source_type='unit_complete',
                    source_id=str(unit.id),
                    description=f'Completed Unit {unit.number}: {unit.title}',
                )
                if unit_res.get('xp_awarded', 0) > 0:
                    unit_completed_now = True
                    xp_awarded += unit_res['xp_awarded']
                if unit_res.get('level_up'):
                    level_up = unit_res['level_up']
                if unit.number == 1:
                    b = unlock_achievement(request.user, 'unit_1_master')
                    if b:
                        new_badges.append(b)
                b_exp = unlock_achievement(request.user, 'python_explorer')
                if b_exp:
                    new_badges.append(b_exp)
        except Exception:
            pass

    return JsonResponse({
        'status': 'ok',
        'is_completed': tp.is_completed,
        'newly_completed': newly_completed,
        'xp_awarded': xp_awarded,
        'unit_completed': unit_completed_now,
        'new_badges': new_badges,
        'level_up': level_up,
    })


@login_required
@require_POST
def update_reading_progress_api(request, topic_id):
    topic = get_object_or_404(Topic, id=topic_id)
    try:
        pct = max(0, min(100, int(request.POST.get('progress', 0))))
    except ValueError:
        pct = 0
    tp, _ = TopicProgress.objects.get_or_create(user=request.user, topic=topic)
    if pct > tp.reading_progress:
        tp.reading_progress = pct
        tp.save(update_fields=['reading_progress', 'last_accessed_at'])
    return JsonResponse({'status': 'ok', 'reading_progress': tp.reading_progress})


@login_required
@require_POST
def toggle_bookmark_api(request, note_id):
    note = get_object_or_404(Notes, id=note_id, is_published=True)
    bm = NoteBookmark.objects.filter(user=request.user, note=note).first()
    if bm:
        bm.delete()
        bookmarked = False
    else:
        NoteBookmark.objects.create(user=request.user, note=note)
        bookmarked = True
    return JsonResponse({'status': 'ok', 'bookmarked': bookmarked})


@login_required
def download_note_view(request, note_id):
    note = get_object_or_404(Notes, id=note_id, is_published=True)
    if not note.allow_download or not note.file:
        raise Http404('Download is not available for this note.')
    if not os.path.exists(note.file.path):
        raise Http404('File not found on server.')
    return FileResponse(open(note.file.path, 'rb'), as_attachment=True, filename=os.path.basename(note.file.name))


@login_required
def bookmarks_view(request):
    bookmarks = NoteBookmark.objects.filter(user=request.user).select_related('note__topic__unit').order_by('-created_at')
    return render(request, 'curriculum/bookmarks.html', {'bookmarks': bookmarks})
