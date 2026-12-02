"""
Modular AI Answer Evaluation Service for Theory Practice & AI Viva.
Evaluates student answers against instructor-provided ideal answers,
keywords, important concepts, semantic similarity, coherence, and negations.
"""
import math
import re
from collections import Counter
from difflib import SequenceMatcher

STOPWORDS = {
    'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as', 'into',
    'and', 'or', 'but', 'if', 'then', 'so', 'that', 'this', 'these', 'those',
    'it', 'its', 'they', 'their', 'we', 'our', 'you', 'your', 'which', 'who',
    'what', 'when', 'where', 'how', 'can', 'could', 'would', 'should', 'will',
    'do', 'does', 'did', 'has', 'have', 'had', 'also', 'used', 'use', 'using',
}

NEGATION_WORDS = {'not', 'no', 'never', 'cannot', "can't", "isn't", "aren't", "doesn't", "don't", 'neither', 'nor', 'false', 'unlike'}

ANTONYM_PAIRS = [
    ('mutable', 'immutable'),
    ('changeable', 'unchangeable'),
    ('ordered', 'unordered'),
    ('interpreted', 'compiled'),
    ('dynamic', 'static'),
    ('local', 'global'),
    ('true', 'false'),
    ('synchronous', 'asynchronous'),
    ('high-level', 'low-level'),
]


def _normalize(text: str) -> str:
    text = (text or '').lower().strip()
    text = re.sub(r'[^\w\s\-]', ' ', text)
    return re.sub(r'\s+', ' ', text)


def _tokenize(text: str, remove_stop=True) -> list[str]:
    tokens = re.findall(r'[a-z0-9\-]+', _normalize(text))
    if remove_stop:
        tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 1]
    return tokens


def _stem_like(word: str) -> str:
    for suffix in ('ability', 'ibility', 'ation', 'ition', 'ment', 'ness', 'ing', 'tion', 'able', 'ible', 'ity', 'ies', 'es', 'ed', 'ly', 's'):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[:-len(suffix)]
    return word


def _stems_match(stem_a: str, stem_b: str) -> bool:
    if stem_a == stem_b:
        return True
    if len(stem_a) >= 4 and len(stem_b) >= 4:
        return stem_a.startswith(stem_b) or stem_b.startswith(stem_a)
    return False


def _cosine_similarity(tokens_a: list[str], tokens_b: list[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    ca = Counter(_stem_like(t) for t in tokens_a)
    cb = Counter(_stem_like(t) for t in tokens_b)
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[w] * cb[w] for w in common)
    mag_a = math.sqrt(sum(v * v for v in ca.values()))
    mag_b = math.sqrt(sum(v * v for v in cb.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def _detect_negation_near(norm_student: str, phrase: str) -> bool:
    """Check if a phrase is preceded within 3 words by a negation word."""
    norm_phrase = _normalize(phrase)
    if not norm_phrase or norm_phrase not in norm_student:
        return False
    words = norm_student.split()
    phrase_words = norm_phrase.split()
    plen = len(phrase_words)
    for i in range(len(words) - plen + 1):
        if words[i:i + plen] == phrase_words:
            window = words[max(0, i - 3):i]
            if any(w in NEGATION_WORDS for w in window):
                return True
    return False


def _detect_contradictions(norm_student: str, norm_ideal: str, keywords: list[str]) -> list[str]:
    """Detect direct contradictions/negations against the ideal answer or keywords."""
    contradictions = []
    for kw in keywords:
        kw_norm = _normalize(kw)
        if kw_norm in norm_ideal and not _detect_negation_near(norm_ideal, kw_norm):
            if _detect_negation_near(norm_student, kw_norm):
                contradictions.append(f'Negated expected concept/keyword: "{kw}"')

    for a, b in ANTONYM_PAIRS:
        if a in norm_ideal and b not in norm_ideal:
            if b in norm_student and not _detect_negation_near(norm_student, b):
                contradictions.append(f'Possible contradiction: used "{b}" instead of "{a}"')
        elif b in norm_ideal and a not in norm_ideal:
            if a in norm_student and not _detect_negation_near(norm_student, a):
                contradictions.append(f'Possible contradiction: used "{a}" instead of "{b}"')
    return contradictions


def _phrase_matches(norm_student: str, student_stems: set[str], phrase: str) -> bool:
    """Flexible matching for keywords and concept phrases."""
    p_norm = _normalize(phrase)
    if not p_norm:
        return False
    if p_norm in norm_student:
        return not _detect_negation_near(norm_student, p_norm)

    p_tokens = _tokenize(p_norm, remove_stop=True)
    if not p_tokens:
        return False
    p_stems = [_stem_like(t) for t in p_tokens]
    matched = sum(1 for ps in p_stems if any(_stems_match(ps, ss) for ss in student_stems))
    threshold = 0.5 if len(p_stems) == 2 else 0.6
    return (matched / len(p_stems)) >= threshold


def evaluate_descriptive_answer(
    student_answer: str,
    ideal_answer: str,
    keywords: list[str] | None = None,
    concepts: list[dict | str] | None = None,
    max_marks: float = 10.0,
) -> dict:
    """
    Evaluate a student's descriptive/viva answer against the instructor's reference.
    Returns partial marks, matched keywords, missing concepts, contradictions, and feedback.
    """
    student_answer = (student_answer or '').strip()
    ideal_answer = (ideal_answer or '').strip()
    keywords = [k.strip() for k in (keywords or []) if k and k.strip()]
    concepts = concepts or []

    if not student_answer:
        return {
            'marks_obtained': 0.0,
            'max_marks': float(max_marks),
            'percentage': 0.0,
            'is_correct': False,
            'matched_keywords': [],
            'missing_keywords': keywords,
            'matched_concepts': [],
            'missing_concepts': [c['text'] if isinstance(c, dict) else str(c) for c in concepts],
            'contradictions': [],
            'semantic_similarity': 0.0,
            'feedback_summary': 'No answer was provided.',
            'suggestions': 'Please write or speak an explanation covering the core Python concept.',
            'model_answer': ideal_answer,
        }

    norm_student = _normalize(student_answer)
    norm_ideal = _normalize(ideal_answer)
    student_tokens = _tokenize(student_answer, remove_stop=True)
    ideal_tokens = _tokenize(ideal_answer, remove_stop=True)
    student_stems = {_stem_like(t) for t in student_tokens}
    raw_words = norm_student.split()

    # 1. Keyword matching
    matched_keywords = []
    missing_keywords = []
    for kw in keywords:
        if _phrase_matches(norm_student, student_stems, kw):
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)
    keyword_score = (len(matched_keywords) / len(keywords)) if keywords else 0.0

    # 2. Concept matching (supports synonyms)
    matched_concepts = []
    missing_concepts = []
    for c in concepts:
        if isinstance(c, dict):
            c_text = c.get('text', '')
            syns = [s.strip() for s in c.get('synonyms', '').split(',') if s.strip()]
        else:
            c_text = str(c)
            syns = []
        variants = [c_text] + syns
        if any(_phrase_matches(norm_student, student_stems, v) for v in variants):
            matched_concepts.append(c_text)
        else:
            missing_concepts.append(c_text)
    concept_score = (len(matched_concepts) / len(concepts)) if concepts else 0.0

    # 3. Semantic similarity (cosine + sequence similarity)
    cos_sim = _cosine_similarity(student_tokens, ideal_tokens)
    seq_sim = SequenceMatcher(None, norm_student, norm_ideal).ratio() if norm_ideal else 0.0
    semantic_sim = min(1.0, (0.75 * cos_sim) + (0.25 * seq_sim))

    # 4. Coherence / anti-keyword-stuffing check
    # If student wrote very few words or no verbs/connectors, cap score so keyword dumping never gets full marks
    is_keyword_dump = len(raw_words) < 5 or (
        len(raw_words) <= len(matched_keywords) + 2 and len(raw_words) < 10
    )
    coherence_score = 0.35 if is_keyword_dump else min(1.0, len(raw_words) / max(8, min(20, len(norm_ideal.split()) * 0.6)))

    # 5. Contradiction / negation detection
    contradictions = _detect_contradictions(norm_student, norm_ideal, keywords)
    penalty = min(0.45, 0.20 * len(contradictions))

    # Weighted combination
    if concepts and keywords:
        raw_ratio = (0.38 * concept_score) + (0.24 * keyword_score) + (0.28 * semantic_sim) + (0.10 * coherence_score)
    elif keywords:
        raw_ratio = (0.42 * keyword_score) + (0.43 * semantic_sim) + (0.15 * coherence_score)
    elif concepts:
        raw_ratio = (0.50 * concept_score) + (0.38 * semantic_sim) + (0.12 * coherence_score)
    else:
        raw_ratio = (0.85 * semantic_sim) + (0.15 * coherence_score)

    if is_keyword_dump:
        raw_ratio = min(raw_ratio, 0.55)

    final_ratio = max(0.0, min(1.0, raw_ratio - penalty))
    # Round marks to nearest 0.5
    marks_obtained = round((final_ratio * float(max_marks)) * 2) / 2
    percentage = round((marks_obtained / float(max_marks)) * 100, 1) if max_marks else 0.0
    is_correct = percentage >= 60.0

    # Construct helpful feedback
    feedback_parts = []
    if percentage >= 85:
        feedback_parts.append('Excellent explanation! You captured the core concepts accurately.')
    elif percentage >= 60:
        feedback_parts.append('Good answer! You covered the main ideas, with room to include a bit more detail.')
    elif percentage >= 35:
        feedback_parts.append('Partial understanding shown. Some key concepts are present, but important details are missing.')
    else:
        feedback_parts.append('Needs improvement. Your response missed several core concepts from the expected answer.')

    if is_keyword_dump:
        feedback_parts.append('Note: Write complete explanatory sentences rather than listing isolated keywords.')
    if contradictions:
        feedback_parts.append('Attention: ' + '; '.join(contradictions) + '.')

    suggestions_parts = []
    if missing_concepts:
        suggestions_parts.append('Include these concepts: ' + ', '.join(missing_concepts[:4]) + '.')
    if missing_keywords:
        suggestions_parts.append('Try to incorporate key terms: ' + ', '.join(missing_keywords[:5]) + '.')
    if not suggestions_parts:
        suggestions_parts.append('Keep up the clarity and precision in your Python explanations!')

    return {
        'marks_obtained': marks_obtained,
        'max_marks': float(max_marks),
        'percentage': percentage,
        'is_correct': is_correct,
        'matched_keywords': matched_keywords,
        'missing_keywords': missing_keywords,
        'matched_concepts': matched_concepts,
        'missing_concepts': missing_concepts,
        'contradictions': contradictions,
        'semantic_similarity': round(semantic_sim * 100, 1),
        'feedback_summary': ' '.join(feedback_parts),
        'suggestions': ' '.join(suggestions_parts),
        'model_answer': ideal_answer,
    }
