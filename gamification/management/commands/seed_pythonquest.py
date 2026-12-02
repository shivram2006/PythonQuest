from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import StudentProfile, User
from coding.models import CodingQuestion, TestCase
from curriculum.models import Topic, Unit
from gamification.models import Achievement, DailyMission, MockExam, StudentLevel
from practice.models import IdealAnswer, Question, QuestionConcept, QuestionKeyword, QuestionOption
from viva.models import VivaQuestion


class Command(BaseCommand):
    help = 'Seed official 5-unit Python syllabus, gamification rules, and sample test questions.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Seeding PythonQuest database...')

        # 1. Official 5-Unit Syllabus
        syllabus = [
            {
                'number': 1,
                'title': 'Introduction to Python Programming',
                'co_code': 'CO1',
                'co_text': 'Apply Python programming constructs to solve real-world problems.',
                'description': 'Core Python syntax, variables, data types, control flow, loops, and functions.',
                'topics': [
                    'Python syntax and indentation',
                    'Variables',
                    'Data types and typecasting',
                    'Input/output operations',
                    'Control flow: if-else',
                    'Loops',
                    'Functions and scope',
                ],
            },
            {
                'number': 2,
                'title': 'Data Structures in Python',
                'co_code': 'CO2',
                'co_text': 'Use Python data structures to manage and manipulate data.',
                'description': 'Built-in collections, list comprehensions, string operations, and file handling.',
                'topics': [
                    'Lists',
                    'Tuples',
                    'Dictionaries',
                    'Sets',
                    'List comprehensions',
                    'String manipulation',
                    'Basic file handling (read/write CSV/text files)',
                ],
            },
            {
                'number': 3,
                'title': 'Introduction to NumPy',
                'co_code': 'CO3',
                'co_text': 'Implement NumPy for efficient data processing.',
                'description': 'High-performance numerical arrays, indexing, slicing, and mathematical/statistical operations.',
                'topics': [
                    'Arrays and array operations',
                    'Indexing and slicing',
                    'Array manipulation',
                    'Mathematical operations',
                    'Statistical operations',
                ],
            },
            {
                'number': 4,
                'title': 'Data Analysis with Pandas',
                'co_code': 'CO4',
                'co_text': 'Implement Pandas for efficient data processing.',
                'description': 'Tabular data structures, CSV ingestion, cleaning missing values, and groupby aggregations.',
                'topics': [
                    'Series and DataFrame creation',
                    'Reading data from CSV files',
                    'Data cleaning',
                    'Handling missing values',
                    'Renaming columns',
                    'Dropping columns',
                    'Data aggregation and grouping',
                ],
            },
            {
                'number': 5,
                'title': 'Data Visualization with Matplotlib and Seaborn',
                'co_code': 'CO5',
                'co_text': 'Visualize data using Matplotlib and Seaborn for data-driven insights.',
                'description': 'Statistical and exploratory plots with titles, labels, and legends.',
                'topics': [
                    'Line plots',
                    'Bar plots',
                    'Pie charts',
                    'Histograms',
                    'Boxplots',
                    'Scatter plots',
                    'Heatmaps',
                    'Basic customization of plots (titles, labels, legends)',
                ],
            },
        ]

        unit_objs = {}
        topic_objs = {}
        for u_data in syllabus:
            unit, _ = Unit.objects.update_or_create(
                number=u_data['number'],
                defaults={
                    'title': u_data['title'],
                    'course_outcome_code': u_data['co_code'],
                    'course_outcome_text': u_data['co_text'],
                    'description': u_data['description'],
                },
            )
            unit_objs[unit.number] = unit
            for idx, t_title in enumerate(u_data['topics'], start=1):
                topic, _ = Topic.objects.get_or_create(
                    unit=unit,
                    title=t_title,
                    defaults={'order': idx},
                )
                topic_objs[(unit.number, idx)] = topic

        # 2. Student Levels
        levels = [
            (1, 'Python Beginner', 0, '🐍'),
            (2, 'Code Explorer', 100, '🧭'),
            (3, 'Python Learner', 250, '📘'),
            (4, 'Logic Builder', 500, '🧩'),
            (5, 'Python Pro', 850, '⚡'),
            (6, 'Data Explorer', 1300, '📊'),
            (7, 'Python Master', 2000, '👑'),
        ]
        for num, name, min_xp, icon in levels:
            StudentLevel.objects.update_or_create(
                level_number=num,
                defaults={'name': name, 'min_xp': min_xp, 'badge_icon': icon},
            )

        # 3. Achievements
        achievements = [
            ('first_login', 'First Login', 'Joined PythonQuest and started your journey.', '🎉', 10),
            ('first_question', 'First Question Solved', 'Correctly answered your first practice question.', '💡', 15),
            ('ten_questions', '10 Questions Completed', 'Solved 10 unique practice questions.', '🔟', 30),
            ('perfect_score', 'Perfect Score', 'Achieved 100% on a practice question.', '💯', 20),
            ('first_coding', 'First Coding Challenge', 'Passed all test cases on a coding problem.', '💻', 25),
            ('unit_1_master', 'Unit 1 Master', 'Completed all topics in Unit 1.', '🏅', 40),
            ('python_explorer', 'Python Explorer', 'Completed your first full unit of the syllabus.', '🧭', 30),
            ('seven_day_streak', '7-Day Streak', 'Learned Python for 7 consecutive days.', '🔥', 50),
            ('ai_viva_champion', 'AI Viva Champion', 'Scored 80% or higher in an AI Viva interview.', '🎙️', 40),
            ('top_10_performer', 'Top 10 Performer', 'Reached the Top 10 on the leaderboard.', '🏆', 35),
        ]
        for slug, name, desc, icon, xp in achievements:
            Achievement.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc, 'icon': icon, 'xp_reward': xp},
            )

        # 4. Daily Missions
        missions = [
            ('daily_theory_5', 'Answer 5 Theory Questions', 'Submit 5 correct theory answers today.', 'theory_questions', 5, 30),
            ('daily_topic_1', 'Complete One Topic', 'Mark at least 1 syllabus topic as completed today.', 'complete_topic', 1, 20),
            ('daily_coding_1', 'Solve One Coding Problem', 'Pass all test cases on 1 coding challenge.', 'solve_coding', 1, 35),
            ('daily_viva_1', 'Attend One AI Viva', 'Complete 1 spoken AI Viva session today.', 'complete_viva', 1, 30),
        ]
        for code, title, desc, mtype, target, xp in missions:
            DailyMission.objects.update_or_create(
                code=code,
                defaults={
                    'title': title,
                    'description': desc,
                    'mission_type': mtype,
                    'target_count': target,
                    'xp_reward': xp,
                    'is_active': True,
                },
            )

        # 5. Mock Exams (5 distinct exams across all 5 units)
        MockExam.objects.filter(title='Full 5-Unit Python Semester Mock Exam', attempts__isnull=True).delete()
        mock_exams = [
            ('Mock Exam 1 — Quick 5-Unit Warmup', 'Fast 10-question practice test sampling 2 questions from each of the 5 units.', 20, 2),
            ('Mock Exam 2 — Core Concepts & Foundations', '15-question assessment covering core Python, Data Structures, NumPy, Pandas & Visualization.', 30, 3),
            ('Mock Exam 3 — Intermediate Application Test', '20-question timed test focusing on comparisons, conceptual clarity, and problem solving.', 40, 4),
            ('Mock Exam 4 — Comprehensive 5-Unit Challenge', '25-question deep-dive across all five units to test exam readiness.', 45, 5),
            ('Mock Exam 5 — Full Semester Grand Simulation', '30-question full-syllabus simulation (6 questions per unit) with unit-wise analytics.', 60, 6),
        ]
        for m_title, m_desc, m_dur, m_qpu in mock_exams:
            MockExam.objects.update_or_create(
                title=m_title,
                defaults={
                    'description': m_desc,
                    'duration_minutes': m_dur,
                    'questions_per_unit': m_qpu,
                    'is_published': True,
                },
            )

        # 6. Dummy Test Questions (only if Question bank is empty)
        if not Question.objects.exists():
            sample_theory = [
                (1, 1, 'definition', 'What is Python?',
                 'Python is a high-level, interpreted, general-purpose programming language known for its simple syntax and readability.',
                 ['high-level', 'interpreted', 'general-purpose', 'readability', 'simple syntax'],
                 ['High-level programming language', 'Interpreted execution', 'Simple readable syntax']),
                (1, 3, 'short_answer', 'What is typecasting in Python? Give an example.',
                 'Typecasting is converting a value from one data type to another, such as converting a string "10" to an integer using int("10").',
                 ['typecasting', 'convert', 'data type', 'int', 'str'],
                 ['Converting one data type to another', 'Built-in functions like int() or str()']),
                (2, 2, 'difference_between', 'Explain the difference between a list and a tuple in Python.',
                 'A list is mutable and defined using square brackets [], whereas a tuple is immutable and defined using parentheses ().',
                 ['mutable', 'immutable', 'square brackets', 'parentheses'],
                 ['List is mutable', 'Tuple is immutable', 'Lists use square brackets', 'Tuples use parentheses']),
                (3, 1, 'explain_concept', 'What is a NumPy array and why is it faster than a Python list?',
                 'A NumPy ndarray is a homogeneous multidimensional array stored in contiguous memory, enabling fast vectorized operations in C.',
                 ['ndarray', 'homogeneous', 'contiguous memory', 'vectorized'],
                 ['Homogeneous data elements', 'Vectorized operations', 'Faster memory layout']),
                (4, 1, 'definition', 'What is a Pandas DataFrame?',
                 'A Pandas DataFrame is a two-dimensional, labeled tabular data structure with rows and columns, similar to a spreadsheet or SQL table.',
                 ['two-dimensional', 'labeled', 'tabular', 'rows', 'columns'],
                 ['Two-dimensional labeled structure', 'Rows and columns']),
                (5, 7, 'explain_concept', 'What is a heatmap in Seaborn and when is it used?',
                 'A heatmap is a two-dimensional graphical representation of data where values are encoded as colors, commonly used for correlation matrices.',
                 ['color', 'matrix', 'correlation', '2d'],
                 ['Color-encoded matrix values', 'Used for correlation visualization']),
            ]
            for u_num, t_idx, q_type, q_text, ideal, kws, concepts in sample_theory:
                q = Question.objects.create(
                    unit=unit_objs[u_num],
                    topic=topic_objs.get((u_num, t_idx)),
                    question_type=q_type,
                    question_text=q_text,
                    difficulty='easy',
                    max_marks=10 if q_type in ('difference_between', 'explain_concept') else 5,
                    explanation=ideal,
                )
                IdealAnswer.objects.create(question=q, ideal_text=ideal)
                for kw in kws:
                    QuestionKeyword.objects.create(question=q, keyword=kw)
                for c in concepts:
                    QuestionConcept.objects.create(question=q, concept_text=c)

            # Sample MCQs across units
            sample_mcqs = [
                (1, 'Which keyword is used to define a function in Python?', [('def', True), ('func', False), ('function', False), ('define', False)]),
                (2, 'Which Python collection stores unique unordered elements?', [('Set', True), ('List', False), ('Tuple', False), ('String', False)]),
                (3, 'Which NumPy attribute returns the dimensions (rows, columns) of an array?', [('shape', True), ('len', False), ('count', False), ('type', False)]),
                (4, 'Which Pandas method removes rows containing missing (NaN) values?', [('dropna()', True), ('fillna()', False), ('isnull()', False), ('rename()', False)]),
                (5, 'Which Matplotlib function adds a title to a plot?', [('plt.title()', True), ('plt.label()', False), ('plt.legend()', False), ('plt.head()', False)]),
            ]
            for u_num, q_text, opts in sample_mcqs:
                q = Question.objects.create(
                    unit=unit_objs[u_num],
                    question_type='mcq',
                    question_text=q_text,
                    difficulty='easy',
                    max_marks=5,
                )
                for idx, (opt_txt, is_corr) in enumerate(opts, start=1):
                    QuestionOption.objects.create(question=q, option_text=opt_txt, is_correct=is_corr, order=idx)

        # 7. Dummy AI Viva Questions
        if not VivaQuestion.objects.exists():
            viva_samples = [
                (1, 'Python Introduction', 'What is Python?',
                 'Python is a high-level, interpreted, general-purpose programming language known for readability and simple syntax.',
                 ['high-level', 'interpreted', 'general-purpose', 'readability'],
                 ['High-level language', 'Interpreted execution', 'Simple syntax'], 'easy',
                 'Can you name two real-world domains where Python is widely used?'),
                (2, 'Data Structures', 'Explain the difference between a list and a tuple.',
                 'A list is mutable and uses square brackets, while a tuple is immutable and uses parentheses.',
                 ['mutable', 'immutable', 'square brackets', 'parentheses'],
                 ['List is mutable', 'Tuple is immutable'], 'easy',
                 'When would you prefer a tuple over a list?'),
                (3, 'NumPy Arrays', 'What is vectorization in NumPy?',
                 'Vectorization performs element-wise operations on entire arrays without explicit Python loops, making computations much faster.',
                 ['element-wise', 'arrays', 'without loops', 'faster'],
                 ['Element-wise array operations', 'Avoids explicit Python loops'], 'medium', ''),
                (4, 'Pandas DataFrame', 'How do you handle missing values in Pandas?',
                 'Missing values can be detected with isnull() and handled by removing them with dropna() or filling them with fillna().',
                 ['isnull', 'dropna', 'fillna', 'missing'],
                 ['Detecting missing values', 'Dropping or filling missing values'], 'medium', ''),
                (5, 'Data Visualization', 'What is the difference between a bar plot and a histogram?',
                 'A bar plot compares categorical variables, whereas a histogram shows the frequency distribution of continuous numerical data.',
                 ['categorical', 'continuous', 'frequency', 'distribution'],
                 ['Bar plot for categories', 'Histogram for continuous distribution'], 'medium', ''),
            ]
            for u_num, t_name, q_txt, ideal, kws, concepts, diff, follow_up in viva_samples:
                VivaQuestion.objects.create(
                    unit=unit_objs[u_num],
                    topic_name=t_name,
                    question_text=q_txt,
                    ideal_answer=ideal,
                    keywords=kws,
                    important_concepts=concepts,
                    maximum_marks=10,
                    difficulty=diff,
                    follow_up_question=follow_up,
                )

        # 8. Dummy Coding Challenges
        if not CodingQuestion.objects.exists():
            c1 = CodingQuestion.objects.create(
                unit=unit_objs[1],
                title='Sum of Even Numbers',
                problem_statement='Read an integer N from input and print the sum of all even numbers from 1 to N (inclusive).',
                starter_code='n = int(input())\n# Print the sum of even numbers from 1 to n\n',
                difficulty='easy',
                max_marks=20,
            )
            TestCase.objects.create(coding_question=c1, input_data='6', expected_output='12', is_hidden=False)
            TestCase.objects.create(coding_question=c1, input_data='10', expected_output='30', is_hidden=True)

            c2 = CodingQuestion.objects.create(
                unit=unit_objs[3],
                title='NumPy Array Mean',
                problem_statement='Given space-separated integers on one line, create a NumPy array and print its mean rounded to 1 decimal place.',
                starter_code='import numpy as np\nnums = list(map(int, input().split()))\n# Compute and print mean rounded to 1 decimal place\n',
                difficulty='easy',
                max_marks=20,
            )
            TestCase.objects.create(coding_question=c2, input_data='10 20 30 40', expected_output='25.0', is_hidden=False)
            TestCase.objects.create(coding_question=c2, input_data='5 10 15', expected_output='10.0', is_hidden=True)

        # 9. Default Admin & Demo Student Accounts
        if not User.objects.filter(email='admin@pythonquest.edu').exists():
            admin_user = User.objects.create_superuser(
                email='admin@pythonquest.edu',
                password='AdminQuest@2026',
                full_name='Prof. Python Admin',
            )
            StudentProfile.objects.get_or_create(user=admin_user, defaults={'semester': '1', 'email_verified': True})

        if not User.objects.filter(email='student@pythonquest.edu').exists():
            stu = User.objects.create_user(
                email='student@pythonquest.edu',
                password='StudentQuest@2026',
                full_name='Aarav Sharma',
            )
            StudentProfile.objects.get_or_create(
                user=stu,
                defaults={'college_university': 'Demo University', 'semester': '3', 'email_verified': True},
            )

        self.stdout.write(self.style.SUCCESS('PythonQuest seeded successfully!'))
