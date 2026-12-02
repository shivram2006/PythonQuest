import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from curriculum.models import Topic, Unit
from .evaluation import evaluate_descriptive_answer
from .models import Question, QuestionOption, StudentAnswer


@login_required
def practice_hub_view(request):
    units = Unit.objects.order_by('number')
    unit_id = request.GET.get('unit')
    topic_id = request.GET.get('topic')
    q_type = request.GET.get('type')
    difficulty = request.GET.get('difficulty')

    qs = Question.objects.filter(is_published=True).select_related('unit', 'topic')
    if unit_id:
        qs = qs.filter(unit__number=unit_id)
    if topic_id:
        qs = qs.filter(topic_id=topic_id)
    if q_type:
        qs = qs.filter(question_type=q_type)
    if difficulty:
        qs = qs.filter(difficulty=difficulty)

    # Prioritize theory questions over coding
    questions = list(qs.order_by('unit__number', 'id'))
    questions.sort(key=lambda q: (1 if q.question_type == 'coding' else 0, q.unit.number, q.id))

    solved_ids = set(
        StudentAnswer.objects.filter(user=request.user, is_correct=True).values_list('question_id', flat=True)
    )
    attempted_ids = set(
        StudentAnswer.objects.filter(user=request.user).values_list('question_id', flat=True)
    )

    topics = Topic.objects.select_related('unit').order_by('unit__number', 'order')

    return render(request, 'practice/practice_hub.html', {
        'units': units,
        'topics': topics,
        'questions': questions,
        'solved_ids': solved_ids,
        'attempted_ids': attempted_ids,
        'question_types': Question.QUESTION_TYPES,
        'selected_unit': unit_id or '',
        'selected_topic': topic_id or '',
        'selected_type': q_type or '',
        'selected_difficulty': difficulty or '',
    })


@login_required
def question_solve_view(request, question_id):
    question = get_object_or_404(
        Question.objects.select_related('unit', 'topic').prefetch_related('options', 'keywords', 'concepts'),
        id=question_id,
        is_published=True,
    )
    previous_answers = StudentAnswer.objects.filter(user=request.user, question=question).order_by('-created_at')[:5]

    # Next/prev in same unit
    unit_q_ids = list(
        Question.objects.filter(unit=question.unit, is_published=True).order_by('id').values_list('id', flat=True)
    )
    idx = unit_q_ids.index(question.id) if question.id in unit_q_ids else 0
    prev_q_id = unit_q_ids[idx - 1] if idx > 0 else None
    next_q_id = unit_q_ids[idx + 1] if idx + 1 < len(unit_q_ids) else None

    return render(request, 'practice/question_solve.html', {
        'question': question,
        'previous_answers': previous_answers,
        'prev_q_id': prev_q_id,
        'next_q_id': next_q_id,
    })


@login_required
@require_POST
def submit_answer_api(request, question_id):
    question = get_object_or_404(
        Question.objects.select_related('unit', 'topic').prefetch_related('options', 'keywords', 'concepts'),
        id=question_id,
        is_published=True,
    )

    try:
        payload = json.loads(request.body.decode('utf-8')) if request.content_type == 'application/json' else request.POST
    except Exception:
        payload = request.POST

    selected_option = None
    submitted_text = (payload.get('answer_text') or '').strip()
    if not submitted_text and request.FILES.get('audio'):
        try:
            from viva.speech import transcribe_audio_whisper
            whisper_text = transcribe_audio_whisper(request.FILES['audio'])
            if whisper_text:
                submitted_text = whisper_text.strip()
        except Exception:
            pass

    if question.is_objective:
        option_id = payload.get('option_id')
        if not option_id:
            return JsonResponse({'error': 'Please select an option before submitting.'}, status=400)
        selected_option = get_object_or_404(QuestionOption, id=option_id, question=question)
        submitted_text = selected_option.option_text
        is_correct = selected_option.is_correct
        marks_obtained = float(question.max_marks) if is_correct else 0.0
        percentage = 100.0 if is_correct else 0.0
        correct_opt = question.options.filter(is_correct=True).first()
        model_answer = correct_opt.option_text if correct_opt else ''
        eval_result = {
            'marks_obtained': marks_obtained,
            'max_marks': float(question.max_marks),
            'percentage': percentage,
            'is_correct': is_correct,
            'matched_keywords': [],
            'missing_keywords': [],
            'matched_concepts': [],
            'missing_concepts': [],
            'contradictions': [],
            'feedback_summary': (
                'Spot on! That is the correct answer.'
                if is_correct
                else f'Not quite. The correct answer is "{model_answer}".'
            ),
            'suggestions': question.explanation or 'Review the concept in the unit notes and try again!',
            'model_answer': model_answer,
        }
    else:
        if not submitted_text:
            return JsonResponse({'error': 'Please enter your answer before submitting.'}, status=400)
        ideal = getattr(question, 'ideal_answer', None)
        ideal_text = ideal.ideal_text if ideal else question.explanation
        keywords = [k.keyword for k in question.keywords.all()]
        concepts = [{'text': c.concept_text, 'synonyms': c.synonyms} for c in question.concepts.all()]
        eval_result = evaluate_descriptive_answer(
            student_answer=submitted_text,
            ideal_answer=ideal_text,
            keywords=keywords,
            concepts=concepts,
            max_marks=float(question.max_marks),
        )
        if ideal and not ideal.show_model_answer:
            eval_result['model_answer'] = ''

    answer_record = StudentAnswer.objects.create(
        user=request.user,
        question=question,
        submitted_text=submitted_text,
        selected_option=selected_option,
        marks_obtained=eval_result['marks_obtained'],
        max_marks=eval_result['max_marks'],
        percentage=eval_result['percentage'],
        is_correct=eval_result['is_correct'],
        matched_keywords=eval_result['matched_keywords'],
        missing_concepts=eval_result['missing_concepts'],
        feedback_summary=eval_result['feedback_summary'],
        suggestions=eval_result['suggestions'],
        evaluation_breakdown=eval_result,
    )

    xp_awarded = 0
    new_badges = []
    level_up = None

    try:
        from gamification.services import (
            award_xp,
            record_learning_activity,
            unlock_achievement,
            update_daily_mission_progress,
        )
        record_learning_activity(request.user)
        if eval_result['is_correct']:
            xp_key = 'correct_mcq' if question.is_objective else 'correct_theory'
            xp_res = award_xp(
                request.user,
                amount_key=xp_key,
                source_type='question_solve',
                source_id=str(question.id),
                description=f'Solved {question.get_question_type_display()} in Unit {question.unit.number}',
            )
            xp_awarded = xp_res.get('xp_awarded', 0)
            level_up = xp_res.get('level_up')

            if not question.is_objective:
                update_daily_mission_progress(request.user, 'theory_questions', 1)

            # Check achievements
            solved_count = StudentAnswer.objects.filter(user=request.user, is_correct=True).values('question_id').distinct().count()
            if solved_count >= 1:
                b = unlock_achievement(request.user, 'first_question')
                if b:
                    new_badges.append(b)
            if solved_count >= 10:
                b = unlock_achievement(request.user, 'ten_questions')
                if b:
                    new_badges.append(b)
            if eval_result['percentage'] >= 100.0:
                b = unlock_achievement(request.user, 'perfect_score')
                if b:
                    new_badges.append(b)
    except Exception:
        pass

    return JsonResponse({
        'status': 'ok',
        'answer_id': answer_record.id,
        'evaluation': eval_result,
        'explanation': question.explanation,
        'xp_awarded': xp_awarded,
        'new_badges': new_badges,
        'level_up': level_up,
    })


@login_required
def practice_history_view(request):
    answers = (
        StudentAnswer.objects.filter(user=request.user)
        .select_related('question', 'question__unit')
        .order_by('-created_at')[:50]
    )
    return render(request, 'practice/history.html', {'answers': answers})
