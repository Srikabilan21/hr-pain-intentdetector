import re
from signals.rules import ROLE_CLASSIFICATIONS

def classify_role(author_role_text: str) -> str:
    """
    Classify an author's role title into one of the four categories:
    - decision_maker
    - hiring_owner
    - practitioner
    - observer (fallback)
    """
    if not author_role_text:
        return "observer"
        
    role_lower = author_role_text.lower().strip()
    
    # Check decision maker patterns
    for pattern in ROLE_CLASSIFICATIONS["decision_maker"]:
        if re.search(pattern, role_lower):
            return "decision_maker"
            
    # Check hiring owner patterns
    for pattern in ROLE_CLASSIFICATIONS["hiring_owner"]:
        if re.search(pattern, role_lower):
            return "hiring_owner"
            
    # Check practitioner patterns
    for pattern in ROLE_CLASSIFICATIONS["practitioner"]:
        if re.search(pattern, role_lower):
            return "practitioner"
            
    # Check observer patterns
    for pattern in ROLE_CLASSIFICATIONS["observer"]:
        if re.search(pattern, role_lower):
            return "observer"
            
    # Default to observer for unknown general titles
    return "observer"
