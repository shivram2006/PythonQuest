import json
import random
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import StudentProfile
from coding.models import CodeSubmission
from curriculum.models import Topic, TopicProgress, Unit
from practice.evaluation import evaluate_descriptive_answer
from practice.models import Question, QuestionOption, StudentAnswer
from viva.models import VivaSession
from .models import (
    Achievement,
    DailyActivityLog,
    DailyMission,
    LearningStreak,
    MockExam,
    MockExamAttempt,
    StudentAchievement,
    StudentDailyMission,
    XPTransaction,
)
from .services import award_xp, get_level_info, record_learning_activity, unlock_achievement


def _compute_leaderboard(scope='overall', unit_number=None):
    """Compute verified server-side leaderboard rows."""
    profiles = StudentProfile.objects.select_related('user').all()
    now = timezone.now()

    if scope == 'weekly':
        since = now - timedelta(days=7)
        xp_map = dict(
            XPTransaction.objects.filter(created_at__gte=since)
            .values('user_id')
            .annotate(xp=Sum('amount'))
            .values_list('user_id', 'xp')
        )
    elif scope == 'monthly':
        since = now - timedelta(days=30)
        xp_map = dict(
            XPTransaction.objects.filter(created_at__gte=since)
            .values('user_id')
            .annotate(xp=Sum('amount'))
            .values_list('user_id', 'xp')
        )
    elif scope == 'unit' and unit_number:
        # Sum verified marks/answers in that unit * 5 as unit score proxy + solved count
        unit_stats = (
            StudentAnswer.objects.filter(question__unit__number=unit_number)
            .values('user_id')
            .annotate(
                solved=Count('question_id', filter=Q(is_correct=True), distinct=True),
                marks=Sum('marks_obtained'),
            )
        )
        xp_map = {row['user_id']: int(round((row['marks'] or 0) * 5)) for row in unit_stats}
    else:
        xp_map = {p.user_id: p.total_xp for p in profiles}

    # Aggregate question stats per user
    ans_stats = {
        row['user_id']: row
        for row in StudentAnswer.objects.values('user_id').annotate(
            total_attempts=Count('id'),
            correct_attempts=Count('id', filter=Q(is_correct=True)),
            solved_unique=Count('question_id', filter=Q(is_correct=True), distinct=True),
        )
    }

    rows = []
    for p in profiles:
        score_xp = xp_map.get(p.user_id, 0)
        st = ans_stats.get(p.user_id, {})
        total_att = st.get('total_attempts', 0)
        corr_att = st.get('correct_attempts', 0)
        accuracy = round((corr_att / total_att) * 100, 1) if total_att else 0.0
        lvl = get_level_info(p.total_xp)
        rows.append({
            'user': p.user,
            'profile': p,
            'xp': score_xp,
            'total_xp': p.total_xp,
            'level_number': lvl['level_number'],
            'level_name': lvl['level_name'],
            'questions_solved': st.get('solved_unique', 0),
            'accuracy': accuracy,
        })

    rows.sort(key=lambda r: (-r['xp'], -r['questions_solved'], -r['accuracy'], r['user'].full_name.lower()))
    for idx, r in enumerate(rows, start=1):
        r['rank'] = idx
    return rows


@login_required
def dashboard_view(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    level_info = get_level_info(profile.total_xp)
    streak, _ = LearningStreak.objects.get_or_create(user=request.user)

    # Units & course completion
    units = list(Unit.objects.prefetch_related('topics').order_by('number'))
    completed_topic_ids = set(
        TopicProgress.objects.filter(user=request.user, is_completed=True).values_list('topic_id', flat=True)
    )
    unit_cards = []
    total_topics = 0
    total_completed_topics = 0
    continue_topic = None

    for unit in units:
        topics = list(unit.topics.order_by('order', 'id'))
        u_total = len(topics)
        u_done = sum(1 for t in topics if t.id in completed_topic_ids)
        total_topics += u_total
        total_completed_topics += u_done
        if continue_topic is None:
            for t in topics:
                if t.id not in completed_topic_ids:
                    continue_topic = t
                    break
        unit_cards.append({
            'unit': unit,
            'total_topics': u_total,
            'completed_topics': u_done,
            'progress_pct': int((u_done / u_total) * 100) if u_total else 0,
        })

    course_completion_pct = int((total_completed_topics / total_topics) * 100) if total_topics else 0

    # Question stats
    answers_qs = StudentAnswer.objects.filter(user=request.user)
    total_attempted = answers_qs.count()
    correct_answers = answers_qs.filter(is_correct=True).count()
    overall_accuracy = round((correct_answers / total_attempted) * 100, 1) if total_attempted else 0.0

    # Coding challenges completed
    coding_completed = (
        CodeSubmission.objects.filter(user=request.user, status='accepted')
        .values('coding_question_id')
        .distinct()
        .count()
    )

    # AI Viva performance
    viva_completed = VivaSession.objects.filter(user=request.user, status='completed')
    viva_count = viva_completed.count()
    viva_avg = round(viva_completed.aggregate(avg=Avg('overall_percentage'))['avg'] or 0.0, 1)

    # Leaderboard position
    lb_rows = _compute_leaderboard('overall')
    my_rank = next((r['rank'] for r in lb_rows if r['user'].id == request.user.id), len(lb_rows) or 1)
    if my_rank <= 10 and profile.total_xp > 0:
        unlock_achievement(request.user, 'top_10_performer')

    # Recently studied topics
    recent_progress = (
        TopicProgress.objects.filter(user=request.user)
        .select_related('topic', 'topic__unit')
        .order_by('-last_accessed_at')[:4]
    )

    # Daily missions
    today = timezone.localdate()
    missions = DailyMission.objects.filter(is_active=True)
    mission_cards = []
    for m in missions:
        sdm, _ = StudentDailyMission.objects.get_or_create(user=request.user, mission=m, mission_date=today)
        mission_cards.append({
            'mission': m,
            'progress': sdm.progress_count,
            'is_completed': sdm.is_completed,
            'pct': min(100, int((sdm.progress_count / max(1, m.target_count)) * 100)),
        })

    # Daily Challenge: deterministic question of the day from real question bank
    all_q_ids = list(Question.objects.filter(is_published=True).order_by('id').values_list('id', flat=True))
    daily_challenge = None
    if all_q_ids:
        idx = today.toordinal() % len(all_q_ids)
        daily_challenge = Question.objects.select_related('unit', 'topic').filter(id=all_q_ids[idx]).first()

    # Recent badges
    recent_badges = (
        StudentAchievement.objects.filter(user=request.user)
        .select_related('achievement')
        .order_by('-unlocked_at')[:6]
    )

    return render(request, 'gamification/dashboard.html', {
        'profile': profile,
        'level_info': level_info,
        'streak': streak,
        'course_completion_pct': course_completion_pct,
        'unit_cards': unit_cards,
        'total_attempted': total_attempted,
        'correct_answers': correct_answers,
        'overall_accuracy': overall_accuracy,
        'coding_completed': coding_completed,
        'viva_count': viva_count,
        'viva_avg': viva_avg,
        'my_rank': my_rank,
        'total_students': len(lb_rows),
        'recent_progress': recent_progress,
        'continue_topic': continue_topic,
        'mission_cards': mission_cards,
        'daily_challenge': daily_challenge,
        'recent_badges': recent_badges,
    })


@login_required
def leaderboard_view(request):
    scope = request.GET.get('scope', 'overall')
    unit_param = request.GET.get('unit')
    unit_number = int(unit_param) if unit_param and unit_param.isdigit() else None
    if scope == 'unit' and not unit_number:
        unit_number = 1

    rows = _compute_leaderboard(scope=scope, unit_number=unit_number)
    podium = rows[:3]
    my_row = next((r for r in rows if r['user'].id == request.user.id), None)
    units = Unit.objects.order_by('number')

    return render(request, 'gamification/leaderboard.html', {
        'rows': rows,
        'podium': podium,
        'my_row': my_row,
        'scope': scope,
        'unit_number': unit_number,
        'units': units,
    })


@login_required
def analytics_view(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    level_info = get_level_info(profile.total_xp)
    streak, _ = LearningStreak.objects.get_or_create(user=request.user)

    units = Unit.objects.order_by('number')
    unit_labels = []
    unit_accuracies = []
    unit_completion = []
    unit_details = []

    for u in units:
        unit_labels.append(f'Unit {u.number}')
        u_ans = StudentAnswer.objects.filter(user=request.user, question__unit=u)
        tot = u_ans.count()
        cor = u_ans.filter(is_correct=True).count()
        acc = round((cor / tot) * 100, 1) if tot else 0

        t_tot = u.topics.count()
        t_done = TopicProgress.objects.filter(user=request.user, topic__unit=u, is_completed=True).count()
        comp = round((t_done / t_tot) * 100, 1) if t_tot else 0

        unit_accuracies.append(acc)
        unit_completion.append(comp)
        unit_details.append({
            'number': u.number,
            'title': u.title,
            'accuracy': acc,
            'completion': comp,
            'attempted': tot,
            'correct': cor,
            'topics_done': t_done,
            'topics_total': t_tot,
        })

    # Coding & Mock Exam summary
    coding_solved = (
        CodeSubmission.objects.filter(user=request.user, status='accepted')
        .values('coding_question_id')
        .distinct()
        .count()
    )
    mock_completed = MockExamAttempt.objects.filter(user=request.user, status='completed')
    mock_count = mock_completed.count()
    mock_avg = round(mock_completed.aggregate(avg=Avg('percentage'))['avg'] or 0.0, 1)

    # XP breakdown by source category
    xp_by_source = dict(
        XPTransaction.objects.filter(user=request.user)
        .values('source_type')
        .annotate(total=Sum('amount'))
        .values_list('source_type', 'total')
    )
    xp_breakdown = {
        'theory': xp_by_source.get('question_solve', 0),
        'notes': xp_by_source.get('topic_complete', 0) + xp_by_source.get('unit_complete', 0),
        'coding': xp_by_source.get('coding_solve', 0),
        'viva': xp_by_source.get('viva_session', 0),
        'streaks_badges': (
            xp_by_source.get('daily_streak', 0)
            + xp_by_source.get('daily_mission', 0)
            + xp_by_source.get('achievement', 0)
            + xp_by_source.get('mock_exam', 0)
        ),
    }

    # 30-day calendar heatmap
    today = timezone.localdate()
    start_day = today - timedelta(days=29)
    logs_map = {
        log.activity_date: log
        for log in DailyActivityLog.objects.filter(user=request.user, activity_date__gte=start_day)
    }
    heatmap_days = []
    for i in range(30):
        d = start_day + timedelta(days=i)
        log = logs_map.get(d)
        count = log.actions_count if log else 0
        level = 0 if count == 0 else (1 if count <= 2 else (2 if count <= 5 else 3))
        heatmap_days.append({
            'date': d.strftime('%b %d'),
            'count': count,
            'xp': log.xp_earned if log else 0,
            'level': level,
        })

    all_badges = Achievement.objects.all().order_by('id')
    unlocked_ids = set(
        StudentAchievement.objects.filter(user=request.user).values_list('achievement_id', flat=True)
    )
    xp_history = XPTransaction.objects.filter(user=request.user).order_by('-created_at')[:15]

    # AI Viva scores & trend
    viva_sessions = list(
        VivaSession.objects.filter(user=request.user, status='completed')
        .select_related('unit')
        .order_by('completed_at', 'started_at')
    )
    viva_labels = [
        f"#{idx} ({s.started_at.strftime('%b %d')})"
        for idx, s in enumerate(viva_sessions, start=1)
    ]
    viva_scores = [round(s.overall_percentage, 1) for s in viva_sessions]
    viva_avg = round(sum(viva_scores) / len(viva_scores), 1) if viva_scores else 0.0
    viva_best = max(viva_scores) if viva_scores else 0.0

    return render(request, 'gamification/analytics.html', {
        'profile': profile,
        'level_info': level_info,
        'streak': streak,
        'unit_labels_json': json.dumps(unit_labels),
        'unit_accuracies_json': json.dumps(unit_accuracies),
        'unit_completion_json': json.dumps(unit_completion),
        'unit_details': unit_details,
        'heatmap_days': heatmap_days,
        'all_badges': all_badges,
        'unlocked_ids': unlocked_ids,
        'unlocked_count': len(unlocked_ids),
        'total_badges': all_badges.count(),
        'xp_history': xp_history,
        'xp_breakdown': xp_breakdown,
        'xp_breakdown_json': json.dumps([
            xp_breakdown['theory'],
            xp_breakdown['notes'],
            xp_breakdown['coding'],
            xp_breakdown['viva'],
            xp_breakdown['streaks_badges'],
        ]),
        'coding_solved': coding_solved,
        'mock_count': mock_count,
        'mock_avg': mock_avg,
        'viva_sessions': list(reversed(viva_sessions))[:10],
        'viva_labels_json': json.dumps(viva_labels),
        'viva_scores_json': json.dumps(viva_scores),
        'viva_avg': viva_avg,
        'viva_best': viva_best,
        'viva_count': len(viva_sessions),
    })


@login_required
def mock_exam_list_view(request):
    exams = MockExam.objects.filter(is_published=True).order_by('id')
    attempts = MockExamAttempt.objects.filter(user=request.user).select_related('exam').order_by('-started_at')[:10]
    return render(request, 'gamification/mock_exam_list.html', {
        'exams': exams,
        'attempts': attempts,
    })


@login_required
@require_POST
def start_mock_exam_view(request, exam_id):
    exam = get_object_or_404(MockExam, id=exam_id, is_published=True)
    selected_ids = []

    # Collect previously seen question IDs from this student's earlier mock exams
    seen_q_ids = set()
    for prev_q_list in MockExamAttempt.objects.filter(user=request.user).values_list('question_ids', flat=True):
        if isinstance(prev_q_list, list):
            seen_q_ids.update(prev_q_list)

    for unit in Unit.objects.order_by('number'):
        unit_q_ids = list(
            Question.objects.filter(unit=unit, is_published=True)
            .exclude(question_type='coding')
            .values_list('id', flat=True)
        )
        unseen = [qid for qid in unit_q_ids if qid not in seen_q_ids]
        seen = [qid for qid in unit_q_ids if qid in seen_q_ids]
        random.shuffle(unseen)
        random.shuffle(seen)
        pool = unseen + seen
        selected_ids.extend(pool[:exam.questions_per_unit])

    if not selected_ids:
        messages.warning(request, 'Not enough questions in the bank to start this mock exam.')
        return redirect('gamification:mock_exams')

    total_marks = sum(Question.objects.filter(id__in=selected_ids).values_list('max_marks', flat=True))
    attempt = MockExamAttempt.objects.create(
        user=request.user,
        exam=exam,
        question_ids=selected_ids,
        total_marks=float(total_marks),
    )
    return redirect('gamification:mock_exam_take', attempt_id=attempt.id)


@login_required
def mock_exam_take_view(request, attempt_id):
    attempt = get_object_or_404(MockExamAttempt.objects.select_related('exam'), id=attempt_id, user=request.user)
    if attempt.status == 'completed':
        return redirect('gamification:mock_exam_result', attempt_id=attempt.id)

    q_map = {
        q.id: q
        for q in Question.objects.filter(id__in=attempt.question_ids).select_related('unit').prefetch_related('options')
    }
    questions = [q_map[qid] for qid in attempt.question_ids if qid in q_map]
    return render(request, 'gamification/mock_exam_take.html', {
        'attempt': attempt,
        'questions': questions,
    })


@login_required
@require_POST
def submit_mock_exam_view(request, attempt_id):
    attempt = get_object_or_404(MockExamAttempt.objects.select_related('exam'), id=attempt_id, user=request.user)
    if attempt.status == 'completed':
        return redirect('gamification:mock_exam_result', attempt_id=attempt.id)

    questions = Question.objects.filter(id__in=attempt.question_ids).select_related('unit').prefetch_related(
        'options', 'keywords', 'concepts'
    )
    q_map = {q.id: q for q in questions}

    total_obtained = 0.0
    answers_map = {}
    unit_breakdown = {}

    for qid in attempt.question_ids:
        q = q_map.get(qid)
        if not q:
            continue
        u_key = f'Unit {q.unit.number}: {q.unit.title}'
        unit_breakdown.setdefault(u_key, {'obtained': 0.0, 'max': 0.0, 'count': 0})
        unit_breakdown[u_key]['max'] += float(q.max_marks)
        unit_breakdown[u_key]['count'] += 1

        field_name = f'q_{q.id}'
        if q.is_objective:
            opt_id = request.POST.get(field_name)
            opt = QuestionOption.objects.filter(id=opt_id, question=q).first() if opt_id else None
            is_corr = bool(opt and opt.is_correct)
            marks = float(q.max_marks) if is_corr else 0.0
            correct_opt = q.options.filter(is_correct=True).first()
            answers_map[str(q.id)] = {
                'submitted': opt.option_text if opt else 'Not answered',
                'marks': marks,
                'max_marks': float(q.max_marks),
                'is_correct': is_corr,
                'model_answer': correct_opt.option_text if correct_opt else '',
                'feedback': 'Correct!' if is_corr else 'Incorrect option selected.',
            }
        else:
            text_ans = (request.POST.get(field_name) or '').strip()
            ideal = getattr(q, 'ideal_answer', None)
            ideal_text = ideal.ideal_text if ideal else q.explanation
            ev = evaluate_descriptive_answer(
                student_answer=text_ans,
                ideal_answer=ideal_text,
                keywords=[k.keyword for k in q.keywords.all()],
                concepts=[{'text': c.concept_text, 'synonyms': c.synonyms} for c in q.concepts.all()],
                max_marks=float(q.max_marks),
            )
            marks = ev['marks_obtained']
            answers_map[str(q.id)] = {
                'submitted': text_ans or 'Not answered',
                'marks': marks,
                'max_marks': float(q.max_marks),
                'is_correct': ev['is_correct'],
                'model_answer': ev['model_answer'],
                'feedback': ev['feedback_summary'],
            }

        total_obtained += marks
        unit_breakdown[u_key]['obtained'] = round(unit_breakdown[u_key]['obtained'] + marks, 1)

    for u_key, stats in unit_breakdown.items():
        stats['pct'] = round((stats['obtained'] / stats['max']) * 100, 1) if stats['max'] else 0.0

    attempt.answers_map = answers_map
    attempt.unit_breakdown = unit_breakdown
    attempt.marks_obtained = round(total_obtained, 1)
    attempt.percentage = round((total_obtained / attempt.total_marks) * 100, 1) if attempt.total_marks else 0.0
    attempt.status = 'completed'
    attempt.completed_at = timezone.now()
    attempt.save()

    record_learning_activity(request.user)
    if attempt.marks_obtained > 0:
        xp_bonus = max(15, int(round(attempt.percentage * 0.5)))
        award_xp(
            request.user,
            custom_amount=xp_bonus,
            source_type='mock_exam',
            source_id=str(attempt.id),
            description=f'Completed Mock Exam ({attempt.percentage:.0f}%)',
        )

    return redirect('gamification:mock_exam_result', attempt_id=attempt.id)


@login_required
def mock_exam_result_view(request, attempt_id):
    attempt = get_object_or_404(MockExamAttempt.objects.select_related('exam'), id=attempt_id, user=request.user)
    q_map = {q.id: q for q in Question.objects.filter(id__in=attempt.question_ids).select_related('unit')}
    review_items = []
    for qid in attempt.question_ids:
        q = q_map.get(qid)
        if not q:
            continue
        ans = attempt.answers_map.get(str(qid), {})
        review_items.append({'question': q, 'answer': ans})

    return render(request, 'gamification/mock_exam_result.html', {
        'attempt': attempt,
        'review_items': review_items,
    })
