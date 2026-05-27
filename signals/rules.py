import re

# Theme Mapping and Keywords
PAIN_THEMES = {
    "interview_speed": [
        "interview speed", "slow process", "slow interviews", "interview process is dragging",
        "takes too long to interview", "candidates drop out", "feedback delay", "hiring velocity",
        "sluggish interview", "too many rounds", "delayed feedback", "scheduling delays",
        "long feedback loop", "slow response times", "candidates ghosting"
    ],
    "recruiter_overload": [
        "recruiters are burnt out", "overloaded recruiters", "too many open reqs", "recruiting capacity",
        "drowning in resumes", "recruiter fatigue", "overwhelmed team", "talent team capacity",
        "recruiter bandwidth", "backlog", "understaffed", "burnt out recruiters", "recruiters leaving",
        "overworked recruiters", "talent acquisition capacity", "high req load"
    ],
    "inconsistent_evaluation": [
        "unstructured interviews", "inconsistent feedback", "hiring managers using different criteria",
        "lack of alignment", "bias in interviews", "inconsistent evaluation", "inconsistent assessment",
        "hiring alignment", "vague feedback", "subjective interview", "no grading rubric",
        "interviewer calibration", "inconsistent grading", "misaligned expectations", "subjective feedback"
    ],
    "hiring_quality": [
        "bad hires", "hiring quality", "poor quality of hire", "skills gap", "missed talent",
        "churn rate", "hiring mistakes", "wrong hire", "quality of candidates", "underperforming hires",
        "poor performance", "early turnover", "bad candidate fit", "skills mismatch", "regrettable turnover"
    ],
    "time_to_hire_pressure": [
        "time to hire", "days to close", "pressure to fill", "vacancies open for months",
        "time to fill", "speed to hire", "open positions for weeks", "aging reqs",
        "talent acquisition speed", "fill positions faster", "extended vacancies", "empty desks",
        "unfilled roles", "hiring bottleneck", "rushing to hire"
    ]
}

# Role Mapping for Classifications
ROLE_CLASSIFICATIONS = {
    "decision_maker": [
        r"\bchro\b", r"\bchief people officer\b", r"\bvp of hr\b", r"\bvp of talent\b",
        r"\bvp of people\b", r"\bhead of hr\b", r"\bhead of people\b", r"\bdirector of people operations\b",
        r"\bdirector of hr\b", r"\bchief human resources officer\b", r"\bvp of talent acquisition\b",
        r"\bhead of talent\b", r"\bhead of talent acquisition\b"
    ],
    "hiring_owner": [
        r"\bhead of recruiting\b", r"\bdirector of talent acquisition\b", r"\bta director\b",
        r"\brecruiting manager\b", r"\btalent acquisition manager\b", r"\bhiring manager\b",
        r"\bengineering manager\b", r"\bvp of engineering\b", r"\brecruiting director\b",
        r"\brecruiting lead\b", r"\bta lead\b", r"\bta manager\b"
    ],
    "practitioner": [
        r"\brecruiter\b", r"\btalent partner\b", r"\bsourcer\b", r"\bta coordinator\b",
        r"\brecruiting coordinator\b", r"\bhr generalist\b", r"\bhr specialist\b",
        r"\btalent acquisition specialist\b", r"\btalent acquisition partner\b"
    ],
    "observer": [
        r"\banalyst\b", r"\bconsultant\b", r"\badvisor\b", r"\bblogger\b", r"\bjournalist\b",
        r"\bwriter\b", r"\bauthor\b", r"\bresearcher\b", r"\bexpert\b"
    ]
}

# Base Scores per Role Category (Max 30)
ROLE_SCORES = {
    "decision_maker": 30,
    "hiring_owner": 20,
    "practitioner": 10,
    "observer": 5
}

# Source Credibility Mapping (Max 20)
SOURCE_CREDIBILITY = {
    "shrm": 20,
    "hr dive": 18,
    "recruiting daily": 16,
    "linkedin": 14,
    "unknown": 5
}

# Firsthand Ownership Detection Patterns
FIRSTHAND_PRONOUNS = [r"\bi\b", r"\bmy\b", r"\bwe\b", r"\bour\b", r"\bme\b", r"\bus\b", r"\bmyself\b", r"\bourselves\b"]

FIRSTHAND_SUBJECTS = [
    r"\bteam\b", r"\brecruiters\b", r"\bpipeline\b", r"\bprocess\b", r"\bcandidates\b",
    r"\bhiring manager(s)?\b", r"\breqs\b", r"\bheadcount\b", r"\binterviews\b",
    r"\broles\b", r"\bpositions\b", r"\brecruiting\b", r"\bhires\b", r"\bta team\b"
]

FIRSTHAND_STRUGGLE_PHRASES = [
    r"\bstruggling\b", r"\bcan't keep up\b", r"\boverloaded\b", r"\boverwhelmed\b",
    r"\bdrowning\b", r"\bbehind on\b", r"\bspending too much time\b", r"\blosing candidates\b",
    r"\bexhausted\b", r"\bburnt out\b", r"\bfrustrated\b", r"\bfailing\b", r"\btoo slow\b",
    r"\bbroken\b", r"\bbacklog\b", r"\bbottleneck(s)?\b", r"\bstretched thin\b"
]

# Pain Intensity Keywords for Density Calculation (Max 15)
PAIN_INTENSITY_KEYWORDS = [
    "drowning", "overwhelmed", "backlog", "bottleneck", "failing", "exhausted",
    "burnt out", "frustrated", "broken", "critical", "severe", "painful",
    "struggle", "disaster", "nightmare", "crisis", "bleeding", "dread",
    "breaking point", "suffering", "understaffed", "behind"
]

# Severity Levels mapping
SEVERITY_LEVELS = {
    "high": "High Intent",
    "medium": "Medium Intent",
    "weak": "Weak Signal",
    "noise": "Noise"
}
