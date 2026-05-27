import os
import sys
from signals.classifier import classify_role
from signals.scorer import analyze_firsthand_pain, compute_score
from utils.dedupe import normalize_url, normalize_text
from utils.db import SignalDatabase

def run_tests():
    print("=" * 60)
    print("RUNNING INTENT DETECTOR TESTS")
    print("=" * 60)

    # 1. Test Role Classification
    print("\n[1] Testing Role Classification...")
    assert classify_role("CHRO") == "decision_maker", "CHRO should be classified as decision_maker"
    assert classify_role("VP of Talent Acquisition") == "decision_maker", "VP of TA should be classified as decision_maker"
    assert classify_role("Technical Recruiter @ Stripe") == "practitioner", "Recruiter should be classified as practitioner"
    assert classify_role("Analyst") == "observer", "Analyst should be classified as observer"
    assert classify_role("") == "observer", "Empty title should default to observer"
    print("[OK] Role Classification tests passed.")

    # 2. Test Firsthand Pain Scanning
    print("\n[2] Testing Firsthand Pain Detection...")
    # Pronoun ("my") + Subject ("team") + Struggle ("overwhelmed")
    strong_text = "My recruiting team is overwhelmed by the sheer volume of open reqs."
    assert analyze_firsthand_pain(strong_text) == 25, f"Should return 25 points for strong firsthand, got {analyze_firsthand_pain(strong_text)}"
    
    # Pronoun ("I") + Struggle ("drowning")
    weak_text = "I am drowning in emails."
    assert analyze_firsthand_pain(weak_text) == 12, f"Should return 12 points for weak firsthand, got {analyze_firsthand_pain(weak_text)}"
    
    # Third-person general commentary
    third_person = "Many companies struggle to hire talent in today's market."
    assert analyze_firsthand_pain(third_person) == 0, f"Should return 0 points for third-person pain, got {analyze_firsthand_pain(third_person)}"
    print("[OK] Firsthand Pain detection tests passed.")

    # 3. Test Deduplication Hash Normalization
    print("\n[3] Testing Deduplication Normalization...")
    url1 = "https://www.SHRM.org/articles/some-hiring-pain?utm_source=twitter&ref=social"
    url2 = "http://shrm.org/articles/some-hiring-pain/"
    assert normalize_url(url1) == normalize_url(url2), f"URLs should normalize to the same string: {normalize_url(url1)} vs {normalize_url(url2)}"
    
    text1 = "My recruiting team is overwhelmed! We need help."
    text2 = "my recruiting team is overwhelmed we need help  "
    assert normalize_text(text1) == normalize_text(text2), "Texts should normalize to the same alphanumeric sequence"
    print("[OK] Deduplication normalization tests passed.")

    # 4. Test Scoring Variances
    print("\n[4] Testing Score Computations (Variance Assertions)...")
    # Case A: CHRO (30), SHRM (20), Firsthand Pain (25), High Intensity (15), Recent (10) = 100
    score_a, level_a, _ = compute_score(
        role_classification="decision_maker",
        source_url="https://www.shrm.org/post1",
        source_type="shrm",
        text="My recruiting team is overwhelmed and drowning. We are failing our hiring targets.",
        published_date_str="2026-05-20"
    )
    # Case B: Recruiter (10), LinkedIn (14), Firsthand Pain (12), Low Intensity (5), Recent (10) = 51
    score_b, level_b, _ = compute_score(
        role_classification="practitioner",
        source_url="https://www.linkedin.com/posts/xyz",
        source_type="linkedin_post",
        text="I am overwhelmed with my workload.",
        published_date_str="2026-05-20"
    )
    # Case C: Analyst (5), Blog (5), No Firsthand Pain (0), No Intensity (0), Recent (10) = 20
    score_c, level_c, _ = compute_score(
        role_classification="observer",
        source_url="https://medium.com/trends",
        source_type="unknown",
        text="Companies should improve their interview questions to get better candidates.",
        published_date_str="2026-05-20"
    )
    
    assert score_a == 100, f"Case A should score 100, got {score_a}"
    assert score_b == 51, f"Case B should score 51, got {score_b}"
    assert score_c == 20, f"Case C should score 20, got {score_c}"
    
    assert level_a == "high", f"Case A should be high intent, got {level_a}"
    assert level_b == "weak", f"Case B should be weak intent, got {level_b}"
    assert level_c == "noise", f"Case C should be noise, got {level_c}"
    print("[OK] Scoring variance tests passed.")

    # 5. Test Database Deduplication
    print("\n[5] Testing Database Deduplication Storage...")
    test_db = SignalDatabase("output/test_signals.db")
    test_db.clear_database()
    
    dummy_signal = {
        "company": "Acme Corp",
        "author_name": "Test User",
        "author_role": "CHRO",
        "role_classification": "decision_maker",
        "signal_type": "recruiter_overload",
        "source_type": "linkedin_post",
        "source_url": "https://www.linkedin.com/posts/test-unique-123",
        "matched_keywords": ["overwhelmed"],
        "matched_phrases": ["My team is overwhelmed"],
        "signal_score": 85,
        "confidence_level": "high",
        "detected_at": "2026-05-27T10:30:00Z",
        "reason": "Test explanation",
        "score_breakdown": {}
    }
    
    text_content = "My team is overwhelmed by recruiting requirements."
    
    # First save should succeed
    saved_first = test_db.save_signal(dummy_signal, text_content)
    assert saved_first is True, "First save of unique signal should succeed"
    
    # Second save of same signal should fail (duplicate URL / Text hash)
    saved_second = test_db.save_signal(dummy_signal, text_content)
    assert saved_second is False, "Second save of same signal should be rejected as duplicate"
    
    # Clean up test DB file
    test_db.clear_database()
    try:
        os.remove("output/test_signals.db")
    except Exception:
        pass
    print("[OK] Database deduplication storage tests passed.")
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
