import re
from datetime import datetime, timezone
from typing import Dict, Tuple, List
from signals.rules import (
    ROLE_SCORES, SOURCE_CREDIBILITY, FIRSTHAND_PRONOUNS,
    FIRSTHAND_SUBJECTS, FIRSTHAND_STRUGGLE_PHRASES, PAIN_INTENSITY_KEYWORDS
)

def analyze_firsthand_pain(text: str) -> int:
    """
    Scans the text to evaluate firsthand pain.
    - Max 25 points if a single sentence contains first-person pronoun/possessive + operational subject + struggle phrase.
    - 12 points if there are general/separated combinations of first-person pronouns and struggle phrases.
    - 0 points otherwise.
    """
    if not text:
        return 0
        
    text_lower = text.lower()
    
    # Split text into sentences for fine-grained proximity matching
    sentences = re.split(r'[.!?\n]+', text_lower)
    
    # Compile regexes for quick matching
    pronoun_rx = re.compile("|".join(FIRSTHAND_PRONOUNS))
    subject_rx = re.compile("|".join(FIRSTHAND_SUBJECTS))
    struggle_rx = re.compile("|".join(FIRSTHAND_STRUGGLE_PHRASES))
    
    strong_firsthand = False
    weak_firsthand = False
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        has_pronoun = bool(pronoun_rx.search(sentence))
        has_subject = bool(subject_rx.search(sentence))
        has_struggle = bool(struggle_rx.search(sentence))
        
        # Strong match: Pronoun + Subject + Struggle in the same sentence
        if has_pronoun and has_subject and has_struggle:
            strong_firsthand = True
            break
        # Weak match: Pronoun + Struggle (e.g. "I am drowning")
        elif has_pronoun and has_struggle:
            weak_firsthand = True

    if strong_firsthand:
        return 25
    elif weak_firsthand:
        return 12
    return 0

def analyze_pain_intensity(text: str) -> int:
    """
    Evaluates intensity of expression based on the number of unique pain keywords found.
    - 1 match: 5 points
    - 2 matches: 10 points
    - 3+ matches: 15 points
    """
    if not text:
        return 0
        
    text_lower = text.lower()
    matches = set()
    for keyword in PAIN_INTENSITY_KEYWORDS:
        # Use word boundaries for exact matching
        if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
            matches.add(keyword)
            
    num_matches = len(matches)
    if num_matches >= 3:
        return 15
    elif num_matches == 2:
        return 10
    elif num_matches == 1:
        return 5
    return 0

def analyze_source_credibility(source_url: str, source_type: str = "") -> int:
    """
    Computes source credibility based on URL and source type mappings.
    Max 20 points.
    """
    url_lower = (source_url or "").lower()
    type_lower = (source_type or "").lower()
    
    if "shrm.org" in url_lower or type_lower == "shrm" or "shrm" in url_lower:
        return SOURCE_CREDIBILITY["shrm"]
    elif "hrdive.com" in url_lower or type_lower == "hr_dive" or "hrdive" in url_lower:
        return SOURCE_CREDIBILITY["hr dive"]
    elif "recruitingdaily.com" in url_lower or type_lower == "recruiting_daily" or "recruitingdaily" in url_lower:
        return SOURCE_CREDIBILITY["recruiting daily"]
    elif "linkedin.com" in url_lower or type_lower == "linkedin_post" or "linkedin" in url_lower:
        return SOURCE_CREDIBILITY["linkedin"]
    else:
        return SOURCE_CREDIBILITY["unknown"]

def analyze_recency(published_date_str: str) -> int:
    """
    Computes recency weight. If published within 30 days, returns 10. Else 0.
    If date string is missing or invalid, default to 10 assuming fresh ingest context.
    """
    if not published_date_str:
        return 10  # assume fresh feed entry
        
    try:
        # Try common ISO or RSS formats
        # E.g. "2026-05-27T10:30:00Z" or "2026-05-27"
        date_str_clean = published_date_str.split('T')[0]
        pub_date = datetime.strptime(date_str_clean, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        diff_days = (now - pub_date).days
        if diff_days <= 30 and diff_days >= 0:
            return 10
        return 0
    except Exception:
        # Fallback formats or parse errors: assume recent if it fails parser
        return 10

def compute_score(
    role_classification: str,
    source_url: str,
    source_type: str,
    text: str,
    published_date_str: str
) -> Tuple[int, str, Dict[str, int]]:
    """
    Combines all scoring dimensions to calculate confidence score out of 100
    and determines the confidence/severity classification.
    """
    author_role_score = ROLE_SCORES.get(role_classification, 5)
    source_credibility_score = analyze_source_credibility(source_url, source_type)
    firsthand_pain_score = analyze_firsthand_pain(text)
    theme_intensity_score = analyze_pain_intensity(text)
    recency_weight_score = analyze_recency(published_date_str)
    
    total_score = (
        author_role_score +
        source_credibility_score +
        firsthand_pain_score +
        theme_intensity_score +
        recency_weight_score
    )
    
    # Cap total score at 100
    total_score = min(total_score, 100)
    
    # Determine severity/confidence level
    if total_score >= 80:
        confidence_level = "high"
    elif total_score >= 60:
        confidence_level = "medium"
    elif total_score >= 40:
        confidence_level = "weak"
    else:
        confidence_level = "noise"
        
    score_breakdown = {
        "author_role": author_role_score,
        "source_credibility": source_credibility_score,
        "firsthand_pain": firsthand_pain_score,
        "pain_intensity": theme_intensity_score,
        "recency_weight": recency_weight_score
    }
    
    return total_score, confidence_level, score_breakdown
