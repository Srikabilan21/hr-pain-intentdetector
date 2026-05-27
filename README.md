# Hiring Pain & Intent Detector (Track 3)

A professional, rule-based signal detector that identifies public expressions of hiring pain from HR leaders, recruiters, and hiring managers. It evaluates source credibility, author role influence, firsthand ownership, and pain intensity using a local multi-dimensional grading scale. 

Features a standard CLI utility, lightweight FastAPI server, an elegant **Naukri-inspired recruiter dashboard UI**, and local Serverless Framework entry points. **No paid APIs, no external LLM dependencies, 100% deterministic, auditable, and locally runnable.**

---

## Setup and Run

### Prerequisites
*   **Python 3.8+** (verify using `python --version`)
*   *Optional*: [Serverless Framework](https://www.serverless.com/) (version 3.x) for running local Lambda triggers (`npm install -g serverless`)

### 1. Installation
Clone the repository and install the required dependencies directly from the root directory:
```bash
# Navigate to the repository root directory
cd your-repo  # Replace with your cloned repository directory name

# Install required packages
pip install -r requirements.txt
```

### 2. Verify Logic & Run Unit Tests
To run the automated suite testing role classification, firsthand proximity rules, deduplication normalization, score variances, and SQLite integrity checks:
```bash
python verify.py
```

### 3. Run Pipeline (CLI Mode)
Analyze public signals and persist structured outputs to both an SQLite database and a clean JSON export:

```bash
# Clear database to ensure a clean slate (optional)
python handler.py clear

# Analyze curated sample set (Stable demo - covers all score levels and checks duplicates)
python handler.py analyze --source data/sample_posts.json

# Ingest live feeds from HR Dive, Recruiting Daily, and Google News RSS (requires network connection)
python handler.py analyze --source live
```

**Artifacts Generated on Run:**
*   `output/signals.db` — SQLite database with indices optimized for deduplication and sorting.
*   `output/signals.json` — A structured JSON file containing all tracked signals with a score of `40` or higher.

---

### 4. Interactive Web Dashboard
Run the built-in FastAPI web server to inspect the signals through a premium Naukri-inspired visual recruiter dashboard:
```bash
python handler.py serve
```
Navigate to **`http://localhost:8000`** in your browser.
*   **Stats Overview**: View widgets displaying total high-intent, medium-intent, and weak signals tracked.
*   **Dynamic Filters**: Filter by intent score threshold, specific pain themes, and role classifications in real time.
*   **Deep-Dive Cards**: Expand any signal card to view the plain-language reasoning, matched keywords, and a complete, visual mathematical score breakdown.

---

### 5. Serverless Framework Entry Points (Local Simulation)
If you wish to test local Serverless handlers without deploying to AWS:
```bash
# Simulates the Lambda function running the analysis pipeline
serverless invoke local -f analyze --data "{\"source\": \"data/sample_posts.json\"}"

# Simulates exporting tracked signals to output/signals.json
serverless invoke local -f export
```

---

## Data Ingestion Approach

### Sources Explored
The system is built to scan free, public, and high-quality channels that aggregate recruiting and HR thought leadership:

| Source | Target / Query | Justification & Rationale |
| :--- | :--- | :--- |
| **Curated Local Data** | `data/sample_posts.json` | A stable, reproducible test suite composed of paraphrased LinkedIn posts and industry commentary. Contains representative metadata (real companies, specific titles) and tests edge cases like intentional duplicates. |
| **HR Dive RSS** | `https://www.hrdive.com/feed/` | Dedicated HR publication. High signal-to-noise ratio for industry issues like recruiting operations, interview bottlenecks, and HR technology. |
| **Recruiting Daily RSS** | `https://recruitingdaily.com/feed/` | A hub specifically targeted at recruiting professionals, filled with firsthand complaints about practitioner bandwidth, burnout, and hiring speeds. |
| **Google News RSS** | `https://news.google.com/...` | Query-targeted search aggregator fetching headlines mentioning `"recruiter burnout"`, `"time to hire"`, `"interview speed"`, and `"CHRO hiring quality"` without running into paid search APIs. |

### Technical Challenges & Workarounds
*   **LinkedIn Login Walls**: Real-time crawling of LinkedIn posts triggers security challenges (CAPTCHAs/login walls). 
    *   *Workaround*: We map realistic LinkedIn post structures to the local curated sample JSON and query the Google News RSS feed, which frequently indexes public thought-leadership columns syndicating LinkedIn discussions.
*   **RSS HTML Cleanup**: Ingested feeds often pack content inside raw HTML blocks within the XML summary tags.
    *   *Workaround*: Created `utils/parser.py` using `BeautifulSoup` to strip script/style tags, eliminate HTML markup, and normalize all whitespaces into plain readable text.
*   **Unattributed Feed Authors**: General RSS news stories often lack direct author profile data, outputting generic author strings.
    *   *Workaround*: The system tags these stories with `Industry Observer` as a fallback, which automatically down-ranks them in the scoring pipeline to prevent generic news from masking high-intent signals.

---

### Signal vs. Noise (Distinction Strategy)
A key challenge of this system is that standard keyword searches (e.g., matching "hiring is slow") do not necessarily represent operational pain. We distinguish real signals from noise based on two filters:

1.  **Linguistic Proximity (The Sentence Rule)**: A post discussing general market challenges is **noise**. A post where a leader uses a personal pronoun alongside an operational subject and a struggle keyword in the *same sentence* is a **signal**.
    *   *Noise (Market Observer)*: *"Many organizations struggle with unstructured interviews in 2026."* (Low score)
    *   *Signal (High Intent)*: *"Our hiring managers are using different criteria, creating a massive bottleneck in our feedback loops."* (High score)
2.  **Strict Floor Threshold**: Detections scoring below `40` are computed but discarded from storage/JSON exports, ensuring that only high, medium, and qualified weak intent signals reach a sales representative.

---

## Scoring Logic

The pipeline scores signals on a **0 to 100** point scale, computed using five additive dimensions configured in `signals/scorer.py`:

```
Confidence Score = (Role Score) + (Source Score) + (Firsthand Score) + (Intensity Score) + (Recency Score)
```

### Scoring Dimensions

| Dimension | Max Points | Grading Matrix |
| :--- | :---: | :--- |
| **Author Role** | **30** | `decision_maker` (CHRO, VP of Talent, VP of HR) = **30**<br>`hiring_owner` (Head of Recruiting, TA Manager, Engineering Manager) = **20**<br>`practitioner` (Recruiter, Sourcer) = **10**<br>`observer` (Analyst, Journalist, Blogger) = **5** |
| **Source Credibility** | **20** | **SHRM** = **20**<br>**HR Dive** = **18**<br>**Recruiting Daily** = **16**<br>**LinkedIn** = **14**<br>Unknown/Blogs = **5** |
| **Firsthand Ownership** | **25** | **Strong Proximity** (Pronoun + Operational Subject + Struggle Term inside the *same sentence*) = **25**<br>**Weak Proximity** (Pronoun + Struggle Term anywhere in text) = **12**<br>Otherwise (Passive/Third-person) = **0** |
| **Pain Intensity** | **15** | Density of unique crisis words (*overwhelmed, bottleneck, drowning, understaffed*):<br>3+ terms = **15**<br>2 terms = **10**<br>1 term = **5**<br>0 terms = **0** |
| **Recency** | **10** | Published date within past 30 days = **10**<br>Older than 30 days = **0** *(invalid/missing dates default to 10 assuming fresh ingest)* |

---

### What the Scores Mean
*   **80–100 (High Intent)**: An influential decision maker (e.g., CHRO) complaining on a highly credible channel (e.g., SHRM) about acute operational pain that they personally own. *Ideal sales target.*
*   **60–79 (Medium Intent)**: A hands-on hiring manager or head of recruiting expressing firsthand operational struggles, typically on LinkedIn. *Strong prospect.*
*   **40–59 (Weak Signal)**: A practitioner venting about general task volumes, or a decision maker writing a general post without expressing sharp, firsthand pain. *Keep on radar.*
*   **<40 (Filtered Noise)**: Third-person articles, general thought-leadership trends, and analyst commentaries. *Filtered automatically.*

### What the Score Cannot Capture
*   **Sarcasm / Double Negatives**: Lexical keyword matching can misread positive sarcasms (e.g., *"Our interview speed is blazing fast, if you measure speed in geological eras!"*).
*   **Fabricated Titles**: Authors misrepresenting their roles in online bios (e.g., *"Chief Recruiting Officer"* on a personal blog).
*   **Cross-Post Spans**: An identical article syndicated across three different blog URLs will generate separate source entries (partially mitigated by text-normalization content hashing).
*   **Buying Authority**: High firsthand pain does not guarantee active budget or current intent to purchase software.

### Deduplication Strategy
To prevent feed poll overload, `utils/dedupe.py` normalizes text and URLs:
1.  **URL Normalization**: Strips protocols (`http`/`https`), removes tracking parameters (`utm_source`), strips trailing slashes, and ignores `www.` prefixes.
2.  **Text Normalization**: Strips all punctuation, whitespaces, and normalizes casing to form a continuous character sequence.
3.  **Hash Constraints**: Generates unique SHA-256 hashes for both normalized URLs and normalized content. Database tables enforce `UNIQUE(url_hash, signal_type)` and `UNIQUE(content_hash, signal_type)` constraints to avoid duplicate theme logging.

---

## Assumptions and Limitations

### Core Assumptions
*   **Lexical Proxies**: We assume that certain keywords (*burnout, bottleneck, delayed*) correlate reliably with real operational pain when used by the right people.
*   **Syntactic Proximity**: We assume that if a first-person pronoun (`my`, `our`), a team subject (`TA team`, `recruiters`), and a struggle verb (`overwhelmed`, `understaffed`) occur in the same sentence, the author is describing their own firsthand experience.
*   **Role Hierarchy**: We assume that standard job titles match traditional authority boundaries (e.g., a *CHRO* possesses direct purchasing influence compared to a *Technical Recruiter*).

### Known Limitations
*   **Keyword Bindings**: Misses highly unique or localized phrasing not covered by the `PAIN_THEMES` lexicon.
*   **Company Name Extraction**: Relies on syntactic patterns (e.g., `at [Company]` or `@ [Company]`). Fails on complex bio grammar (e.g., *"Head of Talent formerly at Apple now advising startups"*).
*   **Aggregator Authors**: In RSS feeds, the `author` field often maps to the editor or platform instead of the guest writer, causing occasional down-ranking.

### AI Tool Usage Log
*   **AI-Generated Foundations**: Initial modular scaffolding, boilerplate SQLite query structures, and the basic HTML layout for the FastAPI recruiter dashboard were generated using AI.
*   **Human-Verified & Modified**: 
    *   Crafted the strict **sentence-level proximity logic** in `signals/scorer.py` to correctly identify firsthand pain and filter general commentary.
    *   Designed the **score normalization ceilings** and verified variance boundaries.
    *   Designed the **SQLite unique hash index schema** in `utils/db.py` to prevent redundant entries.
    *   Created the deterministic test matrix in `verify.py` to run fully locally without sandbox errors.

### First Fixes with More Time
1.  **Semantic Matchers**: Incorporate an offline sentence-transformers embedding library (e.g., `SentenceTransformers` running locally via CPU) to perform semantic vector searches for pain themes, completely bypassing brittle keyword matching.
2.  **Named Entity Recognition (NER)**: Implement local spaCy model processing for reliable company and author extraction directly from the body text rather than depending on title regexes.
3.  **Syndication Tracking**: Add cross-source similarity comparison to block matching posts with slight lexical variations.
