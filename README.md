# PythonQuest — Gamified AI-Powered Python Semester Learning Platform

PythonQuest is a free, interactive, gamified EdTech platform built with **Django** for students studying Python Programming across **five official academic units (CO1–CO5)**. It combines structured unit-wise notes, AI-evaluated theory practice (with voice/audio answer support), spoken AI Python Viva interviews, an online Monaco + Judge0/sandbox coding lab, daily missions, mock examinations, analytics, and verified leaderboards.

---

## Key Features

- **100% Free for Students:** No subscriptions, paywalls, or paid course tiers.
- **Authentication First:** Mandatory student registration and login (email-based auth, password hashing, Remember Me, Forgot Password / Reset flow, email verification, and profile/avatar management).
- **Official 5-Unit Python Syllabus:**
  1. **Unit 1 (CO1):** Introduction to Python Programming
  2. **Unit 2 (CO2):** Data Structures in Python
  3. **Unit 3 (CO3):** Introduction to NumPy
  4. **Unit 4 (CO4):** Data Analysis with Pandas
  5. **Unit 5 (CO5):** Data Visualization with Matplotlib and Seaborn
- **Unit-Wise Notes Reader:** Supports structured text, PDF, DOCX, and images with a topic sidebar, search, Previous/Next navigation, reading progress, bookmarks, downloads, and topic completion (`+15 XP` per topic, `+100 XP` per unit).
- **Theory-Based Practice Engine (Primary Activity):**
  - Supports MCQs, True/False, Short Answer, Descriptive, Definition-Based, Explain-the-Concept, Difference-Between, Output-Based, Find-the-Error, and Coding questions.
  - **Voice / Audio Answer Support:** Students can type or speak answers directly into the theory answer box using live Speech-to-Text (`SpeechRecognition`) with `faster-whisper` audio fallback.
  - **Intelligent Partial-Mark AI Evaluator (`practice/evaluation.py`):** Evaluates against instructor-provided ideal answers, keywords, concepts (with synonyms), semantic similarity, coherence (anti-keyword-stuffing), and negation/contradiction detection.
- **AI Python Interview / Viva Module:**
  - Interactive Interview Room with a 6-state animated AI Interviewer Avatar (`idle`, `speaking`, `listening`, `thinking`, `smiling`, `reacting`) and custom frame pipeline support.
  - Free, open-source speech stack: **Piper TTS** (`PIPER_MODEL_PATH`) with browser `speechSynthesis` fallback, and **faster-whisper** STT with browser Web Speech API fallback.
  - Generates detailed AI Viva Performance Reports (marks, strengths, missing concepts, speaking duration, transcripts, and ideal answers).
- **Online Python Coding Practice:**
  - **Monaco Editor** workspace with custom `stdin`, **Run Code**, and **Submit Solution** against public and hidden test cases.
  - Primary **Judge0** integration (`JUDGE0_URL`) with an isolated local subprocess sandbox fallback (supporting Python 3, NumPy, Pandas, Matplotlib, and Seaborn).
- **Gamification, Analytics & Mock Exams:**
  - Immutable `XPTransaction` ledger preventing duplicate XP rewards.
  - 7 student levels (`Python Beginner` → `Python Master`), 10 unlockable achievement badges, daily learning streaks (requiring meaningful learning activity), 30-day activity heatmap, Daily Missions, Chart.js analytics, Overall/Weekly/Monthly/Unit-wise Leaderboards with Top-3 Podium, and timed 5-unit Mock Examinations.
- **Instructor / Admin CMS (`/cms/`):**
  - Manage the 5 units, topics, and subtopics; upload PDF/DOCX/image/text notes; add or bulk-import (JSON/CSV) theory and AI Viva questions; and monitor student progress.

---

## Project Structure

```text
pythonquest/
├── accounts/          # Custom email User, StudentProfile, auth & profile views
├── curriculum/        # 5 Units, Topics, Subtopics, Notes, TopicProgress, Bookmarks
├── practice/          # Theory/MCQ Question Bank, StudentAnswer, AI evaluation.py
├── viva/              # AI Viva sessions, speech.py (Piper TTS / Whisper), reports
├── coding/            # CodingQuestion, TestCase, CodeSubmission, executor.py (Judge0/Sandbox)
├── gamification/      # XPTransaction, Levels, Streaks, Badges, Leaderboards, MockExams, Tests
├── admin_panel/       # Staff-protected CMS (/cms/) & JSON/CSV bulk importers
├── templates/         # Responsive Tailwind CSS + Lucide + Monaco + Chart.js templates
├── static/            # Custom animations & gamification JS (confetti, XP toasts, level-up)
├── .env.example       # Environment variable template
└── requirements.txt   # Python dependencies
```

---

## Local Setup & Installation

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env` if you want to configure PostgreSQL, SMTP email, Judge0, Piper TTS, or Whisper.
By default (with no `.env`), PythonQuest runs out of the box using:
- **Database:** SQLite (`db.sqlite3`)
- **Email:** Django Console Email Backend
- **Code Execution:** Isolated local Python subprocess sandbox
- **Voice:** Browser Web Speech API + SpeechSynthesis

### 3. Run Migrations & Seed Content
```powershell
python manage.py migrate
python manage.py seed_pythonquest
python manage.py import_unit1_content
python manage.py import_unit2_content
python manage.py import_unit3_content
python manage.py import_unit4_content
python manage.py import_unit5_content
```

### 4. Start the Development Server
```powershell
python manage.py runserver 127.0.0.1:8000
```
Open **http://127.0.0.1:8000/** in your browser.

---

## Default Accounts (Seeded)

| Role | Email | Password |
|---|---|---|
| Demo Student | `demo@pythonquest.edu` | `Demo@1234` |
| Seeded Student | `student@pythonquest.edu` | `StudentQuest@2026` |
| Instructor / Admin CMS (`/cms/`) | `admin@pythonquest.edu` | `AdminQuest@2026` |

---

## Running Tests

```powershell
python manage.py test gamification.tests
```
