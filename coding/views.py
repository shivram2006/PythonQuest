import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from curriculum.models import Unit
from .executor import execute_python_code
from .models import CodeSubmission, CodingQuestion, TestCaseResult


@login_required
def coding_list_view(request):
    units = Unit.objects.order_by('number')
    unit_filter = request.GET.get('unit')
    qs = CodingQuestion.objects.filter(is_published=True).select_related('unit', 'topic')
    if unit_filter:
        qs = qs.filter(unit__number=unit_filter)

    solved_ids = set(
        CodeSubmission.objects.filter(user=request.user, status='accepted').values_list('coding_question_id', flat=True)
    )
    return render(request, 'coding/list.html', {
        'units': units,
        'questions': qs,
        'solved_ids': solved_ids,
        'selected_unit': unit_filter or '',
    })


@login_required
def coding_workspace_view(request, question_id):
    question = get_object_or_404(CodingQuestion.objects.select_related('unit', 'topic'), id=question_id, is_published=True)
    public_cases = question.test_cases.filter(is_hidden=False)
    submissions = CodeSubmission.objects.filter(user=request.user, coding_question=question).order_by('-created_at')[:8]
    latest_code = submissions[0].source_code if submissions else question.starter_code
    return render(request, 'coding/workspace.html', {
        'question': question,
        'public_cases': public_cases,
        'submissions': submissions,
        'initial_code': latest_code,
    })


@login_required
@require_POST
def run_code_api(request, question_id):
    question = get_object_or_404(CodingQuestion, id=question_id, is_published=True)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        payload = request.POST
    source_code = payload.get('source_code', '')
    custom_input = payload.get('custom_input', '')
    if not source_code.strip():
        return JsonResponse({'error': 'Code cannot be empty.'}, status=400)

    if not custom_input.strip():
        sample_tc = question.test_cases.filter(is_hidden=False).first()
        if sample_tc and sample_tc.input_data:
            custom_input = sample_tc.input_data

    res = execute_python_code(source_code, stdin_data=custom_input, time_limit=question.time_limit_seconds)
    return JsonResponse({
        'status': 'ok',
        'stdout': res['stdout'],
        'stderr': res['stderr'],
        'timed_out': res['timed_out'],
        'execution_time_ms': res['execution_time_ms'],
        'memory_kb': res['memory_kb'],
    })


@login_required
@require_POST
def submit_code_api(request, question_id):
    question = get_object_or_404(CodingQuestion.objects.prefetch_related('test_cases'), id=question_id, is_published=True)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        payload = request.POST
    source_code = payload.get('source_code', '')
    if not source_code.strip():
        return JsonResponse({'error': 'Code cannot be empty.'}, status=400)

    test_cases = list(question.test_cases.all())
    if not test_cases:
        res = execute_python_code(source_code, time_limit=question.time_limit_seconds)
        passed = not res['stderr'] and not res['timed_out']
        sub = CodeSubmission.objects.create(
            user=request.user,
            coding_question=question,
            source_code=source_code,
            status='accepted' if passed else 'runtime_error',
            passed_cases=1 if passed else 0,
            total_cases=1,
            marks_obtained=float(question.max_marks) if passed else 0.0,
            max_marks=float(question.max_marks),
            execution_time_ms=res['execution_time_ms'],
            memory_kb=res['memory_kb'],
            stdout=res['stdout'],
            stderr=res['stderr'],
        )
        return JsonResponse({
            'status': 'ok',
            'submission_status': sub.status,
            'passed_cases': sub.passed_cases,
            'total_cases': sub.total_cases,
            'marks_obtained': sub.marks_obtained,
            'max_marks': sub.max_marks,
            'execution_time_ms': sub.execution_time_ms,
            'case_results': [],
            'stdout': sub.stdout,
            'stderr': sub.stderr,
            'xp_awarded': 0,
            'new_badges': [],
        })

    total_weight = sum(tc.marks_weight for tc in test_cases) or len(test_cases)
    earned_weight = 0.0
    passed_count = 0
    total_time = 0.0
    max_mem = 0
    any_timeout = False
    any_runtime_err = False
    first_stdout = ''
    first_stderr = ''
    case_payload = []

    sub = CodeSubmission.objects.create(
        user=request.user,
        coding_question=question,
        source_code=source_code,
        total_cases=len(test_cases),
        max_marks=float(question.max_marks),
    )

    for idx, tc in enumerate(test_cases, start=1):
        res = execute_python_code(source_code, stdin_data=tc.input_data, time_limit=question.time_limit_seconds)
        actual_norm = res['stdout'].strip().replace('\r\n', '\n')
        expected_norm = tc.expected_output.strip().replace('\r\n', '\n')
        passed = (not res['timed_out']) and (not res['stderr']) and (actual_norm == expected_norm)

        if res['timed_out']:
            any_timeout = True
        if res['stderr']:
            any_runtime_err = True
        if not first_stdout and res['stdout']:
            first_stdout = res['stdout']
        if not first_stderr and res['stderr']:
            first_stderr = res['stderr']

        if passed:
            passed_count += 1
            earned_weight += tc.marks_weight

        total_time += res['execution_time_ms']
        max_mem = max(max_mem, res['memory_kb'])

        TestCaseResult.objects.create(
            submission=sub,
            test_case=tc,
            passed=passed,
            actual_output=res['stdout'][:2000],
            error_message=res['stderr'][:1000],
            execution_time_ms=res['execution_time_ms'],
        )

        # Never leak hidden test case inputs/expected outputs
        case_payload.append({
            'case_number': idx,
            'is_hidden': tc.is_hidden,
            'passed': passed,
            'execution_time_ms': res['execution_time_ms'],
            'input_data': '' if tc.is_hidden else tc.input_data,
            'expected_output': '' if tc.is_hidden else tc.expected_output,
            'actual_output': '' if tc.is_hidden else res['stdout'][:500],
            'error': res['stderr'][:300] if (not tc.is_hidden or res['stderr']) else '',
        })

    marks_obtained = round((earned_weight / total_weight) * float(question.max_marks), 1)
    if passed_count == len(test_cases):
        sub_status = 'accepted'
    elif any_timeout:
        sub_status = 'time_limit_exceeded'
    elif any_runtime_err and passed_count == 0:
        sub_status = 'runtime_error'
    elif passed_count > 0:
        sub_status = 'partial'
    else:
        sub_status = 'wrong_answer'

    sub.status = sub_status
    sub.passed_cases = passed_count
    sub.marks_obtained = marks_obtained
    sub.execution_time_ms = round(total_time / len(test_cases), 2)
    sub.memory_kb = max_mem
    sub.stdout = first_stdout
    sub.stderr = first_stderr
    sub.save()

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
        if sub_status == 'accepted':
            diff_key = f'coding_{question.difficulty}'
            xp_res = award_xp(
                request.user,
                amount_key=diff_key,
                source_type='coding_solve',
                source_id=str(question.id),
                description=f'Solved coding challenge: {question.title}',
            )
            xp_awarded = xp_res.get('xp_awarded', 0)
            level_up = xp_res.get('level_up')
            update_daily_mission_progress(request.user, 'solve_coding', 1)
            b = unlock_achievement(request.user, 'first_coding')
            if b:
                new_badges.append(b)
    except Exception:
        pass

    return JsonResponse({
        'status': 'ok',
        'submission_status': sub_status,
        'passed_cases': passed_count,
        'total_cases': len(test_cases),
        'marks_obtained': marks_obtained,
        'max_marks': float(question.max_marks),
        'execution_time_ms': sub.execution_time_ms,
        'case_results': case_payload,
        'stdout': first_stdout,
        'stderr': first_stderr,
        'xp_awarded': xp_awarded,
        'new_badges': new_badges,
        'level_up': level_up,
    })
