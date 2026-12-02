import csv
import io
import json
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import StudentProfile
from coding.models import CodeSubmission
from curriculum.models import Notes, Subtopic, Topic, TopicProgress, Unit
from practice.models import (
    IdealAnswer,
    Question,
    QuestionConcept,
    QuestionKeyword,
    QuestionOption,
    StudentAnswer,
)
from viva.models import VivaQuestion, VivaSession


def staff_required(view_func):
    return user_passes_test(lambda u: u.is_authenticated and u.is_staff, login_url='/accounts/login/')(view_func)


@staff_required
def admin_dashboard_view(request):
    stats = {
        'students_count': StudentProfile.objects.count(),
        'notes_count': Notes.objects.count(),
        'questions_count': Question.objects.count(),
        'viva_count': VivaQuestion.objects.count(),
        'submissions_count': CodeSubmission.objects.count(),
        'viva_sessions_count': VivaSession.objects.count(),
    }
    return render(request, 'admin_panel/dashboard.html', {'stats': stats})


@staff_required
def manage_courses_view(request):
    units = Unit.objects.prefetch_related('topics__subtopics').order_by('number')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_unit':
            unit = get_object_or_404(Unit, id=request.POST.get('unit_id'))
            unit.title = request.POST.get('title', unit.title).strip()
            unit.description = request.POST.get('description', '').strip()
            unit.course_outcome_text = request.POST.get('course_outcome_text', unit.course_outcome_text).strip()
            unit.save()
            messages.success(request, f'Updated Unit {unit.number}.')
        elif action == 'add_topic':
            unit = get_object_or_404(Unit, id=request.POST.get('unit_id'))
            title = request.POST.get('title', '').strip()
            if title:
                Topic.objects.create(
                    unit=unit,
                    title=title,
                    summary=request.POST.get('summary', '').strip(),
                    order=int(request.POST.get('order', 1) or 1),
                )
                messages.success(request, f'Added topic "{title}" to Unit {unit.number}.')
        elif action == 'add_subtopic':
            topic = get_object_or_404(Topic, id=request.POST.get('topic_id'))
            title = request.POST.get('title', '').strip()
            if title:
                Subtopic.objects.create(
                    topic=topic,
                    title=title,
                    description=request.POST.get('description', '').strip(),
                )
                messages.success(request, f'Added subtopic "{title}".')
        return redirect('admin_panel:courses')

    return render(request, 'admin_panel/courses.html', {'units': units})


@staff_required
def manage_notes_view(request):
    topics = Topic.objects.select_related('unit').order_by('unit__number', 'order')
    notes = Notes.objects.select_related('topic', 'topic__unit').order_by('-updated_at')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_note':
            topic = get_object_or_404(Topic, id=request.POST.get('topic_id'))
            title = request.POST.get('title', '').strip()
            note_type = request.POST.get('note_type', 'text')
            content_text = request.POST.get('content_text', '').strip()
            uploaded_file = request.FILES.get('file')
            allow_download = request.POST.get('allow_download') == 'on'
            is_published = request.POST.get('is_published') == 'on'
            if title:
                Notes.objects.create(
                    topic=topic,
                    title=title,
                    note_type=note_type,
                    content_text=content_text,
                    file=uploaded_file,
                    allow_download=allow_download,
                    is_published=is_published,
                )
                messages.success(request, f'Note "{title}" saved successfully.')
        elif action == 'delete_note':
            note = get_object_or_404(Notes, id=request.POST.get('note_id'))
            note.delete()
            messages.info(request, 'Note deleted.')
        return redirect('admin_panel:notes')

    return render(request, 'admin_panel/notes.html', {'topics': topics, 'notes': notes})


@staff_required
def manage_questions_view(request):
    units = Unit.objects.order_by('number')
    topics = Topic.objects.select_related('unit').order_by('unit__number', 'order')
    questions = Question.objects.select_related('unit', 'topic').order_by('-id')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_question':
            unit = get_object_or_404(Unit, number=int(request.POST.get('unit_number')))
            topic_id = request.POST.get('topic_id')
            topic = Topic.objects.filter(id=topic_id).first() if topic_id else None
            q_type = request.POST.get('question_type', 'short_answer')
            q = Question.objects.create(
                unit=unit,
                topic=topic,
                question_type=q_type,
                question_text=request.POST.get('question_text', '').strip(),
                code_snippet=request.POST.get('code_snippet', '').strip(),
                difficulty=request.POST.get('difficulty', 'easy'),
                max_marks=int(request.POST.get('max_marks', 5) or 5),
                explanation=request.POST.get('explanation', '').strip(),
                is_published=request.POST.get('is_published') == 'on',
            )
            ideal_text = request.POST.get('ideal_answer', '').strip()
            if ideal_text:
                IdealAnswer.objects.create(question=q, ideal_text=ideal_text)

            for kw in request.POST.get('keywords', '').split(','):
                if kw.strip():
                    QuestionKeyword.objects.create(question=q, keyword=kw.strip())

            for c in request.POST.get('concepts', '').split(','):
                if c.strip():
                    QuestionConcept.objects.create(question=q, concept_text=c.strip())

            if q.is_objective:
                correct_idx = request.POST.get('correct_option', '1')
                for i in range(1, 5):
                    opt_txt = request.POST.get(f'option_{i}', '').strip()
                    if opt_txt:
                        QuestionOption.objects.create(
                            question=q,
                            option_text=opt_txt,
                            is_correct=(str(i) == correct_idx),
                            order=i,
                        )
            messages.success(request, f'Question #{q.id} created.')
            return redirect('admin_panel:questions')

        elif action == 'bulk_import':
            upload = request.FILES.get('import_file')
            if not upload:
                messages.error(request, 'Please select a JSON or CSV file.')
                return redirect('admin_panel:questions')
            try:
                raw = upload.read().decode('utf-8')
                items = json.loads(raw) if upload.name.endswith('.json') else list(csv.DictReader(io.StringIO(raw)))
                created_cnt = 0
                with transaction.atomic():
                    for item in items:
                        unit_num = int(item.get('unit', 1))
                        unit = Unit.objects.filter(number=unit_num).first()
                        if not unit:
                            continue
                        q = Question.objects.create(
                            unit=unit,
                            question_type=item.get('question_type', 'short_answer'),
                            question_text=item.get('question', item.get('question_text', '')).strip(),
                            difficulty=item.get('difficulty', 'easy'),
                            max_marks=int(item.get('max_marks', item.get('maximum_marks', 5)) or 5),
                            explanation=item.get('explanation', ''),
                            is_published=True,
                        )
                        ideal_txt = item.get('ideal_answer', '').strip()
                        if ideal_txt:
                            IdealAnswer.objects.create(question=q, ideal_text=ideal_txt)
                        kws = item.get('keywords', [])
                        if isinstance(kws, str):
                            kws = [k.strip() for k in kws.split(',') if k.strip()]
                        for kw in kws:
                            QuestionKeyword.objects.create(question=q, keyword=kw)
                        concepts = item.get('important_concepts', item.get('concepts', []))
                        if isinstance(concepts, str):
                            concepts = [c.strip() for c in concepts.split(',') if c.strip()]
                        for c in concepts:
                            QuestionConcept.objects.create(question=q, concept_text=c)
                        created_cnt += 1
                messages.success(request, f'Imported {created_cnt} questions successfully!')
            except Exception as exc:
                messages.error(request, f'Import failed: {exc}')
            return redirect('admin_panel:questions')

        elif action == 'toggle_publish':
            q = get_object_or_404(Question, id=request.POST.get('question_id'))
            q.is_published = not q.is_published
            q.save(update_fields=['is_published'])
            messages.info(request, f'Question #{q.id} {"published" if q.is_published else "unpublished"}.')
            return redirect('admin_panel:questions')

        elif action == 'delete_question':
            q = get_object_or_404(Question, id=request.POST.get('question_id'))
            q.delete()
            messages.info(request, 'Question deleted.')
            return redirect('admin_panel:questions')

    return render(request, 'admin_panel/questions.html', {
        'units': units,
        'topics': topics,
        'questions': questions[:100],
        'question_types': Question.QUESTION_TYPES,
    })


@staff_required
def manage_viva_view(request):
    units = Unit.objects.order_by('number')
    viva_questions = VivaQuestion.objects.select_related('unit').order_by('unit__number', '-id')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_viva':
            unit = get_object_or_404(Unit, number=int(request.POST.get('unit_number')))
            kws = [k.strip() for k in request.POST.get('keywords', '').split(',') if k.strip()]
            concepts = [c.strip() for c in request.POST.get('important_concepts', '').split(',') if c.strip()]
            VivaQuestion.objects.create(
                unit=unit,
                topic_name=request.POST.get('topic_name', '').strip(),
                question_text=request.POST.get('question_text', '').strip(),
                ideal_answer=request.POST.get('ideal_answer', '').strip(),
                keywords=kws,
                important_concepts=concepts,
                maximum_marks=int(request.POST.get('maximum_marks', 10) or 10),
                difficulty=request.POST.get('difficulty', 'easy'),
                follow_up_question=request.POST.get('follow_up_question', '').strip(),
                is_published=True,
            )
            messages.success(request, 'AI Viva question added!')
        elif action == 'bulk_import':
            upload = request.FILES.get('import_file')
            if upload:
                try:
                    raw = upload.read().decode('utf-8')
                    items = json.loads(raw) if upload.name.endswith('.json') else list(csv.DictReader(io.StringIO(raw)))
                    cnt = 0
                    for item in items:
                        unit = Unit.objects.filter(number=int(item.get('unit', 1))).first()
                        if not unit:
                            continue
                        kws = item.get('keywords', [])
                        if isinstance(kws, str):
                            kws = [k.strip() for k in kws.split(',') if k.strip()]
                        concepts = item.get('important_concepts', [])
                        if isinstance(concepts, str):
                            concepts = [c.strip() for c in concepts.split(',') if c.strip()]
                        VivaQuestion.objects.create(
                            unit=unit,
                            topic_name=item.get('topic', item.get('topic_name', 'General')),
                            question_text=item.get('question', item.get('question_text', '')).strip(),
                            ideal_answer=item.get('ideal_answer', '').strip(),
                            keywords=kws,
                            important_concepts=concepts,
                            maximum_marks=int(item.get('maximum_marks', 10) or 10),
                            difficulty=item.get('difficulty', 'easy'),
                            follow_up_question=item.get('follow_up_question', ''),
                            is_published=True,
                        )
                        cnt += 1
                    messages.success(request, f'Imported {cnt} AI Viva questions!')
                except Exception as exc:
                    messages.error(request, f'Viva import failed: {exc}')
        elif action == 'delete_viva':
            vq = get_object_or_404(VivaQuestion, id=request.POST.get('viva_id'))
            vq.delete()
            messages.info(request, 'Viva question deleted.')
        return redirect('admin_panel:viva')

    return render(request, 'admin_panel/viva.html', {
        'units': units,
        'viva_questions': viva_questions,
    })


@staff_required
def manage_students_view(request):
    profiles = StudentProfile.objects.select_related('user').order_by('-total_xp')
    student_rows = []
    for p in profiles:
        u = p.user
        ans_count = StudentAnswer.objects.filter(user=u).count()
        code_count = CodeSubmission.objects.filter(user=u, status='accepted').values('coding_question_id').distinct().count()
        viva_count = VivaSession.objects.filter(user=u, status='completed').count()
        topics_done = TopicProgress.objects.filter(user=u, is_completed=True).count()
        student_rows.append({
            'profile': p,
            'ans_count': ans_count,
            'code_count': code_count,
            'viva_count': viva_count,
            'topics_done': topics_done,
        })
    return render(request, 'admin_panel/students.html', {'student_rows': student_rows})
