import json
import random
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from curriculum.models import Unit
from practice.evaluation import evaluate_descriptive_answer
from practice.models import Question as PracticeQuestion
from .models import VivaEvaluation, VivaQuestion, VivaResponse, VivaSession
from .speech import synthesize_speech_piper, transcribe_audio_whisper


def _sync_theory_questions_to_viva():
    """Ensure published theory questions from Units 1-5 are available in the AI Viva bank."""
    existing_texts = set(VivaQuestion.objects.values_list('question_text', flat=True))
    theory_qs = (
        PracticeQuestion.objects.filter(is_published=True)
        .exclude(question_type__in=['mcq', 'true_false', 'coding'])
        .select_related('unit', 'topic', 'ideal_answer')
        .prefetch_related('keywords', 'concepts')
    )
    to_create = []
    for pq in theory_qs:
        q_txt = pq.question_text.strip()
        if not q_txt or q_txt in existing_texts:
            continue
        ideal_obj = getattr(pq, 'ideal_answer', None)
        ideal_txt = ideal_obj.ideal_text if ideal_obj else pq.explanation
        if not ideal_txt:
            continue
        existing_texts.add(q_txt)
        to_create.append(VivaQuestion(
            unit=pq.unit,
            topic_name=pq.topic.title if pq.topic else f'Unit {pq.unit.number}',
            question_text=q_txt,
            ideal_answer=ideal_txt,
            keywords=[k.keyword for k in pq.keywords.all()],
            important_concepts=[c.concept_text for c in pq.concepts.all()],
            maximum_marks=max(5, pq.max_marks),
            difficulty=pq.difficulty,
            is_published=True,
        ))
    if to_create:
        VivaQuestion.objects.bulk_create(to_create)


@login_required
def viva_setup_view(request):
    _sync_theory_questions_to_viva()
    units = Unit.objects.order_by('number')
    past_sessions = VivaSession.objects.filter(user=request.user).select_related('unit').order_by('-started_at')[:20]
    completed_qs = VivaSession.objects.filter(user=request.user, status='completed')
    viva_stats = {
        'total_sessions': completed_qs.count(),
        'avg_score': round(completed_qs.aggregate(avg=Avg('overall_percentage'))['avg'] or 0.0, 1),
        'best_score': round(completed_qs.aggregate(mx=Max('overall_percentage'))['mx'] or 0.0, 1),
        'latest_score': round(completed_qs.first().overall_percentage, 1) if completed_qs.exists() else 0.0,
    }
    total_viva_questions = VivaQuestion.objects.filter(is_published=True).count()
    return render(request, 'viva/setup.html', {
        'units': units,
        'past_sessions': past_sessions,
        'viva_stats': viva_stats,
        'total_viva_questions': total_viva_questions,
    })


@login_required
@require_POST
def start_viva_view(request):
    _sync_theory_questions_to_viva()
    unit_val = request.POST.get('unit', 'all')
    difficulty_mode = request.POST.get('difficulty', 'progressive')
    num_questions = int(request.POST.get('num_questions', 5) or 5)
    num_questions = max(1, min(15, num_questions))

    qs = VivaQuestion.objects.filter(is_published=True)
    unit = None
    if unit_val and unit_val != 'all':
        unit = get_object_or_404(Unit, number=int(unit_val))
        qs = qs.filter(unit=unit)

    if difficulty_mode in ('easy', 'medium', 'hard'):
        filtered = qs.filter(difficulty=difficulty_mode)
        if filtered.exists():
            qs = filtered

    all_qs = list(qs)
    if not all_qs:
        messages.warning(request, 'No AI Viva questions are available for this selection yet.')
        return redirect('viva:setup')

    # Track previously asked Viva questions for this student so every interview is fresh
    seen_q_ids = set(
        VivaResponse.objects.filter(session__user=request.user).values_list('question_id', flat=True)
    )
    unseen = [q for q in all_qs if q.id not in seen_q_ids]
    seen = [q for q in all_qs if q.id in seen_q_ids]
    random.shuffle(unseen)
    random.shuffle(seen)
    pool = unseen + seen

    diff_rank = {'easy': 0, 'medium': 1, 'hard': 2}
    if difficulty_mode == 'progressive':
        # Pick from pool first (preferring unseen), then sort selected easy -> medium -> hard
        selected = pool[:num_questions]
        selected.sort(key=lambda q: diff_rank.get(q.difficulty, 1))
    else:
        selected = pool[:num_questions]

    total_marks = sum(q.maximum_marks for q in selected)

    session = VivaSession.objects.create(
        user=request.user,
        unit=unit,
        difficulty_mode=difficulty_mode,
        question_ids=[q.id for q in selected],
        total_marks=float(total_marks),
    )
    return redirect('viva:room', session_id=session.id)


@login_required
def viva_room_view(request, session_id):
    session = get_object_or_404(VivaSession, id=session_id, user=request.user)
    if session.status == 'completed':
        return redirect('viva:report', session_id=session.id)

    q_ids = session.question_ids or []
    if session.current_index >= len(q_ids):
        return redirect('viva:finish', session_id=session.id)

    current_q = get_object_or_404(VivaQuestion.objects.select_related('unit'), id=q_ids[session.current_index])
    return render(request, 'viva/room.html', {
        'session': session,
        'question': current_q,
        'question_number': session.current_index + 1,
        'total_questions': len(q_ids),
    })


@login_required
@require_POST
def viva_tts_api(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        payload = request.POST
    text = (payload.get('text') or '').strip()
    if not text:
        return JsonResponse({'error': 'Text is required'}, status=400)

    wav_bytes = synthesize_speech_piper(text)
    if wav_bytes:
        return HttpResponse(wav_bytes, content_type='audio/wav')
    return JsonResponse({'engine': 'browser_tts', 'text': text})


@login_required
@require_POST
def submit_viva_response_api(request, session_id):
    session = get_object_or_404(VivaSession, id=session_id, user=request.user)
    if session.status == 'completed':
        return JsonResponse({'error': 'Session is already completed.'}, status=400)

    q_ids = session.question_ids or []
    if session.current_index >= len(q_ids):
        return JsonResponse({'error': 'No more questions in this session.'}, status=400)

    question = get_object_or_404(VivaQuestion, id=q_ids[session.current_index])

    transcript = (request.POST.get('transcript') or '').strip()
    speaking_seconds = int(request.POST.get('speaking_seconds', 0) or 0)
    audio_file = request.FILES.get('audio')

    if audio_file and not transcript:
        whisper_text = transcribe_audio_whisper(audio_file)
        if whisper_text:
            transcript = whisper_text

    if not transcript:
        return JsonResponse({'error': 'No spoken or typed response detected. Please try speaking again.'}, status=400)

    eval_data = evaluate_descriptive_answer(
        student_answer=transcript,
        ideal_answer=question.ideal_answer,
        keywords=question.keywords or [],
        concepts=question.important_concepts or [],
        max_marks=float(question.maximum_marks),
    )

    pct = eval_data['percentage']
    if pct >= 85:
        quality = 'Excellent'
    elif pct >= 60:
        quality = 'Good'
    elif pct >= 35:
        quality = 'Fair'
    else:
        quality = 'Needs Improvement'

    response_obj = VivaResponse.objects.create(
        session=session,
        question=question,
        transcript=transcript,
        audio_file=audio_file,
        speaking_duration_seconds=max(0, speaking_seconds),
    )
    VivaEvaluation.objects.create(
        response=response_obj,
        marks_obtained=eval_data['marks_obtained'],
        max_marks=eval_data['max_marks'],
        percentage=pct,
        matched_keywords=eval_data['matched_keywords'],
        matched_concepts=eval_data['matched_concepts'],
        missing_concepts=eval_data['missing_concepts'],
        contradictions=eval_data['contradictions'],
        answer_quality=quality,
        feedback_summary=eval_data['feedback_summary'],
        suggestions=eval_data['suggestions'],
    )

    session.marks_obtained = round(session.marks_obtained + eval_data['marks_obtained'], 2)
    session.total_speaking_seconds += max(0, speaking_seconds)
    session.current_index += 1
    session.overall_percentage = round((session.marks_obtained / session.total_marks) * 100, 1) if session.total_marks else 0.0
    session.save()

    has_next = session.current_index < len(q_ids)

    return JsonResponse({
        'status': 'ok',
        'transcript': transcript,
        'evaluation': eval_data,
        'answer_quality': quality,
        'follow_up_question': question.follow_up_question,
        'has_next': has_next,
        'next_url': f'/viva/room/{session.id}/' if has_next else f'/viva/finish/{session.id}/',
    })


@login_required
def finish_viva_view(request, session_id):
    session = get_object_or_404(VivaSession, id=session_id, user=request.user)
    if session.status != 'completed':
        session.status = 'completed'
        session.completed_at = timezone.now()
        # Recompute actual total_marks from answered questions if ended early
        answered_max = sum(r.evaluation.max_marks for r in session.responses.select_related('evaluation') if hasattr(r, 'evaluation'))
        if answered_max > 0:
            session.total_marks = answered_max
            session.overall_percentage = round((session.marks_obtained / answered_max) * 100, 1)
        session.save()

        try:
            from gamification.services import (
                award_xp,
                record_learning_activity,
                unlock_achievement,
                update_daily_mission_progress,
            )
            record_learning_activity(request.user)
            update_daily_mission_progress(request.user, 'complete_viva', 1)

            # Performance-based XP
            base = 25
            bonus = int(round((session.overall_percentage / 100.0) * 35))
            total_xp = max(10, base + bonus) if session.responses.exists() else 0
            if total_xp > 0:
                award_xp(
                    request.user,
                    custom_amount=total_xp,
                    source_type='viva_session',
                    source_id=str(session.id),
                    description=f'Completed AI Viva ({session.overall_percentage:.0f}%)',
                )
            if session.overall_percentage >= 80.0 and session.responses.exists():
                unlock_achievement(request.user, 'ai_viva_champion')
        except Exception:
            pass

    return redirect('viva:report', session_id=session.id)


@login_required
def viva_report_view(request, session_id):
    session = get_object_or_404(VivaSession, id=session_id, user=request.user)
    responses = session.responses.select_related('question', 'question__unit', 'evaluation').all()

    strengths = []
    improvements = []
    for resp in responses:
        ev = getattr(resp, 'evaluation', None)
        if not ev:
            continue
        for c in ev.matched_concepts:
            if c not in strengths:
                strengths.append(c)
        for c in ev.missing_concepts:
            if c not in improvements:
                improvements.append(c)

    return render(request, 'viva/report.html', {
        'session': session,
        'responses': responses,
        'strengths': strengths[:8],
        'improvements': improvements[:8],
    })
