import re
from datetime import datetime, timezone
from typing import Dict, Any, List
from signals.rules import PAIN_THEMES
from signals.classifier import classify_role
from signals.scorer import compute_score

class IntentDetector:
    def __init__(self):
        pass

    def extract_company(self, author_role: str, text: str) -> str:
        """
        Attempts to extract company name from author role title or content text.
        e.g., "VP of Talent at ACME Corp" or "VP of People @ Google"
        """
        if author_role:
            # Check for @ Company or at Company patterns
            match = re.search(r'(?:@|at)\s+([A-Z][a-zA-Z0-9\s\.\,\-\&]+)', author_role)
            if match:
                # Clean up extracted company name
                company = match.group(1).split(',')[0].split(' - ')[0].strip()
                if len(company) > 1:
                    return company
                    
        # Check text body for common constructs like "recruiters at [Company]" or "HR team at [Company]"
        if text:
            match = re.search(r'(?:recruiters|recruiting|hiring|team|roles)\s+at\s+([A-Z][a-zA-Z0-9\s]+)', text)
            if match:
                company = match.group(1).split('.')[0].split(',')[0].strip()
                words = company.split()
                if words:
                    # Take first 2 capitalized words as company name
                    cleaned = []
                    for w in words:
                        if w[0].isupper() and w.lower() not in ["the", "we", "our", "my", "i"]:
                            cleaned.append(w)
                        else:
                            break
                    if cleaned:
                        return " ".join(cleaned)
                        
        return "Unknown Corp"

    def detect_signals(self, doc: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Processes a raw document dictionary and outputs a list of structured signal records.
        Each detected pain theme results in a separate signal record.
        """
        text = doc.get("text", "")
        author_name = doc.get("author_name", "Anonymous")
        author_role = doc.get("author_role", "")
        source_url = doc.get("source_url", "")
        source_type = doc.get("source_type", "unknown")
        published_date = doc.get("published_date", "")
        
        # Get explicit company or extract it
        company = doc.get("company")
        if not company or company.lower() == "unknown":
            company = self.extract_company(author_role, text)
            
        role_class = classify_role(author_role)
        
        signals = []
        text_lower = text.lower()
        
        # Scan for each theme
        for theme_name, keywords in PAIN_THEMES.items():
            matched_kw_set = set()
            matched_sentences = []
            
            # Simple keyword scan
            for keyword in keywords:
                if keyword in text_lower:
                    matched_kw_set.add(keyword)
                    
            if not matched_kw_set:
                continue
                
            # If keywords match, extract sentences that contains any of the keywords
            sentences = re.split(r'[.!?\n]+', text)
            for sentence in sentences:
                sentence_strip = sentence.strip()
                if not sentence_strip:
                    continue
                s_lower = sentence_strip.lower()
                if any(kw in s_lower for kw in matched_kw_set):
                    matched_sentences.append(sentence_strip)
                    
            # Compute score and details
            score, confidence, breakdown = compute_score(
                role_classification=role_class,
                source_url=source_url,
                source_type=source_type,
                text=text,
                published_date_str=published_date
            )
            
            # Generate a plain language explanation
            # Format role classification for readability
            role_display = role_class.replace("_", " ")
            theme_display = theme_name.replace("_", " ")
            
            reason = f"Detected '{theme_display}' signal expressed by a {role_display}"
            if author_role and author_role != "unknown":
                reason += f" ({author_role})"
            if company and company != "Unknown Corp":
                reason += f" at {company}"
                
            # Highlight first-person aspect
            if breakdown["firsthand_pain"] == 25:
                reason += " showing direct, firsthand operational ownership of this issue."
            elif breakdown["firsthand_pain"] == 12:
                reason += " indicating personal/team association with this pain point."
            else:
                reason += " referencing generic or market-wide observations."
                
            signal_record = {
                "company": company,
                "author_name": author_name,
                "author_role": author_role,
                "role_classification": role_class,
                "signal_type": theme_name,
                "source_type": source_type,
                "source_url": source_url,
                "matched_keywords": list(matched_kw_set),
                "matched_phrases": matched_sentences[:3], # Limit to top 3 sentences for readability
                "signal_score": score,
                "confidence_level": confidence,
                "detected_at": datetime.now(timezone.utc).isoformat(),
                "reason": reason,
                "score_breakdown": breakdown
            }
            
            signals.append(signal_record)
            
        return signals
