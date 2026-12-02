from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from coding.executor import execute_python_code
from coding.models import CodingQuestion
from curriculum.models import Topic, Unit
from gamification.models import MockExam, XPTransaction
from practice.evaluation import evaluate_descriptive_answer
from practice.models import Question
from viva.models import VivaSession


class PythonQuestWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_pythonquest')

    def setUp(self):
        self.client = Client()
        self.student = User.objects.get(email='student@pythonquest.edu')

    def test_authentication_required_for_all_learning_routes(self):
        protected_urls = [
            reverse('gamification:dashboard'),
            reverse('curriculum:unit_list'),
            reverse('practice:hub'),
            reverse('viva:setup'),
            reverse('coding:list'),
            reverse('gamification:leaderboard'),
            reverse('gamification:mock_exams'),
            reverse('admin_panel:dashboard'),
        ]
        for url in protected_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, f'Expected redirect for {url}')
            self.assertIn('/accounts/login/', resp.url)

    def test_exact_five_official_units(self):
        units = Unit.objects.order_by('number')
        self.assertEqual(units.count(), 5)
        self.assertEqual([u.course_outcome_code for u in units], ['CO1', 'CO2', 'CO3', 'CO4', 'CO5'])

    def test_ai_evaluator_partial_marks_and_anti_keyword_stuffing(self):
        ideal = 'Python is a high-level, interpreted, general-purpose programming language known for its simple syntax and readability.'
        kws = ['high-level', 'interpreted', 'general-purpose', 'readability', 'simple syntax']
        concepts = ['High-level programming language', 'Interpreted execution', 'Simple readable syntax']

        good = evaluate_descriptive_answer(
            'Python is an interpreted high-level programming language which is easy to read and use.',
            ideal, kws, concepts, max_marks=10.0,
        )
        self.assertGreaterEqual(good['marks_obtained'], 5.0)
        self.assertTrue(good['is_correct'])

        dump = evaluate_descriptive_answer(
            'high-level interpreted readability',
            ideal, kws, concepts, max_marks=10.0,
        )
        self.assertLessEqual(dump['percentage'], 55.0)

        contradiction = evaluate_descriptive_answer(
            'Python is not an interpreted language and is low-level.',
            ideal, kws, concepts, max_marks=10.0,
        )
        self.assertTrue(len(contradiction['contradictions']) > 0)
        self.assertLess(contradiction['marks_obtained'], good['marks_obtained'])

    def test_topic_completion_and_duplicate_xp_prevention(self):
        self.client.force_login(self.student)
        topic = Topic.objects.first()
        url = reverse('curriculum:mark_topic_complete', args=[topic.id])

        r1 = self.client.post(url)
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertTrue(d1['newly_completed'])
        self.assertGreater(d1['xp_awarded'], 0)

        # Repeating should NOT award duplicate XP
        r2 = self.client.post(url)
        d2 = r2.json()
        self.assertFalse(d2['newly_completed'])
        self.assertEqual(d2['xp_awarded'], 0)

    def test_practice_submission_and_dashboard(self):
        self.client.force_login(self.student)
        q = Question.objects.filter(question_type='definition').first()
        resp = self.client.post(
            reverse('practice:submit_answer', args=[q.id]),
            data='{"answer_text": "Python is a high-level interpreted general-purpose programming language with simple syntax and readability."}',
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['evaluation']['is_correct'])
        self.assertGreater(data['xp_awarded'], 0)

        dash = self.client.get(reverse('gamification:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, self.student.full_name)

    def test_coding_sandbox_execution_and_security(self):
        res = execute_python_code('import numpy as np\nprint(np.mean([10, 20, 30]))')
        self.assertEqual(res['stderr'], '')
        self.assertEqual(res['stdout'].strip(), '20.0')

        blocked = execute_python_code('import subprocess\nsubprocess.run(["echo", "hi"])')
        self.assertIn('SecurityError', blocked['stderr'])

        self.client.force_login(self.student)
        cq = CodingQuestion.objects.first()
        sub_resp = self.client.post(
            reverse('coding:submit_code', args=[cq.id]),
            data='{"source_code": "n = int(input())\\nprint(sum(i for i in range(2, n+1, 2)))"}',
            content_type='application/json',
        )
        self.assertEqual(sub_resp.status_code, 200)
        self.assertEqual(sub_resp.json()['submission_status'], 'accepted')

    def test_viva_and_mock_exam_flows(self):
        self.client.force_login(self.student)
        start_resp = self.client.post(reverse('viva:start'), {'unit': '1', 'difficulty': 'progressive', 'num_questions': '1'})
        self.assertEqual(start_resp.status_code, 302)
        session = VivaSession.objects.filter(user=self.student).first()
        self.assertIsNotNone(session)

        eval_resp = self.client.post(
            reverse('viva:respond', args=[session.id]),
            {'transcript': 'Python is a high-level interpreted general-purpose programming language known for readability.', 'speaking_seconds': '8'},
        )
        self.assertEqual(eval_resp.status_code, 200)
        self.assertEqual(eval_resp.json()['status'], 'ok')

        fin = self.client.get(reverse('viva:finish', args=[session.id]), follow=True)
        self.assertEqual(fin.status_code, 200)
        self.assertContains(fin, 'AI Viva Performance Report')

        exam = MockExam.objects.first()
        m_start = self.client.post(reverse('gamification:start_mock_exam', args=[exam.id]), follow=True)
        self.assertEqual(m_start.status_code, 200)
        self.assertContains(m_start, exam.title)

        lb = self.client.get(reverse('gamification:leaderboard'))
        self.assertEqual(lb.status_code, 200)
        self.assertTrue(XPTransaction.objects.filter(user=self.student).exists())
