# AI Tool Usage Log: Agent Session History

This log documents the interactive collaboration between the developer (USER) and the AI coding assistant (Antigravity) during the construction of the Hiring Pain & Intent Detector system.

---

## Session Details
* **AI Assistant**: Antigravity (Google DeepMind pair programming assistant)
* **OS Environment**: Windows (Local powershell runner)
* **Workspace Directory**: `c:\intentdetector`

---

## Architectural Iterations & Design Timeline

### Phase 1: Core Foundation (Initial Draft)
The initial implementation plan outlined a simple rule-based detector fetching RSS feeds, utilizing keyword matrices, and calculating a general score blending role and pain.
* **AI Code Generation**: Proposed a modular structure:
  - `signals/detector.py` (matched themes, scored pain, extracted role)
  - `utils/ingest.py` (loaded local data and RSS feeds)
  - `utils/db.py` (SQLite operations)
  - `handler.py` (CLI and FastAPI server)

### Phase 2: Refinements and separation of concerns
The user provided detailed, enterprise-grade requirements to elevate the detector from a simple keyword matcher to a production-grade intent analyser:
1. **Split of Signals Module**:
   - Split `detector.py` into separate components: `signals/detector.py` (orchestrations), `signals/scorer.py` (confidence calculator), `signals/classifier.py` (role title classification).
   - This improved the separation of concerns.
2. **Explicit Source Credibility Scoring**:
   - Isolated source domain ranking (SHRM = 20, HR Dive = 18, Recruiting Daily = 16, LinkedIn = 14, Unknown = 5).
3. **Firsthand Ownership Proximity Layer**:
   - Implemented direct proximity matching: checking if a single sentence contains a first-person pronoun, a recruiting subject, and an operational struggle verb (worth 25 points). General market comments score 0.
4. **Decision Influence Categories**:
   - Classified titles into `decision_maker`, `hiring_owner`, `practitioner`, and `observer`.
5. **Deduplication Strategy**:
   - Added content and URL normalization + SHA-256 hashing.
6. **Explainability & Breakdown**:
   - Added the `score_breakdown` field containing the values of the individual scoring factors, plus metadata on matched rules.
7. **Severity Thresholds**:
   - Mapped scores into High, Medium, Weak, and Noise, filtering out Noise (<40).
8. **Recency Weight**:
   - Added a 10-point bonus for articles/posts published within the last 30 days.
9. **Minimal Web Dashboard**:
   - Shifted from a complex dashboard to a clean, highly readable HTML/CSS dashboard focusing on details, filtering, and score breakdowns.

---

## Generated Code Modules

### 1. Rules and Lexicons (`signals/rules.py`)
- **Generated**: Comprehensive keyword lists for 5 pain themes, regex patterns for roles, firsthand pronouns, firsthand subjects, firsthand struggles, and intensity keywords.
- **Verification**: Verified exact word boundary matches (`\b`) to prevent false-positives (e.g. matching "applicant" with "app").

### 2. Role Classification (`signals/classifier.py`)
- **Generated**: `classify_role` regex loop matching author title strings to target categories.
- **Verification**: Tested against "CHRO", "VP of TA", "Lead Technical Recruiter", and "Analyst" in `verify.py`.

### 3. Scoring Engine (`signals/scorer.py`)
- **Generated**: Sentence parsing logic for firsthand proximity matching, intensity density counter, domain URL credibility matcher, and recency date parsing.
- **Verification**: Tested Case A (CHRO firsthand = 100), Case B (Recruiter firsthand = 51), and Case C (Analyst blog = 20) to assert scoring variance.

### 4. Orchestrator (`signals/detector.py`)
- **Generated**: Company name extractor using regex lookahead patterns on titles and content, multi-theme looping logic, sentence context extraction, and explainable reason compilation.
- **Verification**: Successfully generated distinct signal entries for multiple themes matched in a single document.

### 5. Utilities (`utils/parser.py`, `utils/dedupe.py`, `utils/db.py`, `utils/ingest.py`)
- **Generated**:
  - `parser.py`: HTML stripping via `BeautifulSoup` and standard date formatting.
  - `dedupe.py`: Stripping protocols/tracking params from URLs and punctuation/spaces from text, compiling SHA-256 hashes.
  - `db.py`: SQLite initialization, unique constraint checks, and database CRUD.
  - `ingest.py`: RSS and Google News loaders, local mock dataset parser.
- **Verification**: Debugged deduplication constraint error where secondary themes from the same document were blocked by global UNIQUE hashes. Fixed by shifting constraint to `UNIQUE(hash, signal_type)`.

### 6. CLI Runner and Web Dashboard (`handler.py`)
- **Generated**: `argparse` CLI, `rich` console tables, FastAPI routes, and a Vanilla CSS interactive dashboard served as a single HTML response.
- **Verification**: Fixed `invalid escape sequence` syntax warnings by applying a raw string prefix (`r`) to the JS regexes inside the dashboard string.

---

## Validation & Correctness Summary
The entire system was validated locally via `verify.py` unit assertions and the `handler.py` CLI analysis script. 
All tests passed, SQLite records deduplicated successfully, and the generated files `output/signals.db` and `output/signals.json` correctly reflect the production-grade schema and intent-aware scoring logic.
