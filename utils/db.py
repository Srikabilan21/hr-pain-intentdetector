import os
import sqlite3
import json
from typing import Dict, Any, List
from utils.dedupe import normalize_url, normalize_text, generate_hash

class SignalDatabase:
    def __init__(self, db_path: str = "output/signals.db"):
        self.db_path = db_path
        # Ensure output directory exists
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """
        Creates the signals table with indices on hashes for quick deduplication.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT,
                    author_name TEXT,
                    author_role TEXT,
                    role_classification TEXT,
                    signal_type TEXT,
                    source_type TEXT,
                    source_url TEXT,
                    matched_keywords TEXT,
                    matched_phrases TEXT,
                    signal_score INTEGER,
                    confidence_level TEXT,
                    detected_at TEXT,
                    reason TEXT,
                    score_breakdown TEXT,
                    url_hash TEXT,
                    content_hash TEXT,
                    UNIQUE(url_hash, signal_type),
                    UNIQUE(content_hash, signal_type)
                )
            """)
            # Create indexes for speed
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_url_hash ON signals(url_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_content_hash ON signals(content_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_score ON signals(signal_score)")
            conn.commit()

    def is_duplicate(self, url: str, text: str, signal_type: str) -> bool:
        """
        Checks if a URL or text for a specific signal type is already present in the database.
        """
        url_normalized = normalize_url(url) if url else ""
        text_normalized = normalize_text(text) if text else ""
        
        url_hash = generate_hash(url_normalized) if url_normalized else ""
        content_hash = generate_hash(text_normalized) if text_normalized else ""
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if url_hash:
                cursor.execute("SELECT 1 FROM signals WHERE url_hash = ? AND signal_type = ?", (url_hash, signal_type))
                if cursor.fetchone():
                    return True
            if content_hash:
                cursor.execute("SELECT 1 FROM signals WHERE content_hash = ? AND signal_type = ?", (content_hash, signal_type))
                if cursor.fetchone():
                    return True
        return False

    def save_signal(self, signal: Dict[str, Any], text_body: str) -> bool:
        """
        Saves a signal to the SQLite database. Checks duplicates first.
        Returns True if saved, False if skipped as duplicate.
        """
        url = signal.get("source_url", "")
        url_normalized = normalize_url(url) if url else ""
        text_normalized = normalize_text(text_body) if text_body else ""
        
        url_hash = generate_hash(url_normalized) if url_normalized else ""
        content_hash = generate_hash(text_normalized) if text_normalized else ""
        signal_type = signal.get("signal_type", "")
        
        if self.is_duplicate(url, text_body, signal_type):
            return False
            
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO signals (
                        company, author_name, author_role, role_classification,
                        signal_type, source_type, source_url, matched_keywords,
                        matched_phrases, signal_score, confidence_level,
                        detected_at, reason, score_breakdown, url_hash, content_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    signal.get("company", "Unknown Corp"),
                    signal.get("author_name", "Anonymous"),
                    signal.get("author_role", ""),
                    signal.get("role_classification", "observer"),
                    signal_type,
                    signal.get("source_type", "unknown"),
                    url,
                    json.dumps(signal.get("matched_keywords", [])),
                    json.dumps(signal.get("matched_phrases", [])),
                    signal.get("signal_score", 0),
                    signal.get("confidence_level", "noise"),
                    signal.get("detected_at", ""),
                    signal.get("reason", ""),
                    json.dumps(signal.get("score_breakdown", {})),
                    url_hash,
                    content_hash
                ))
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                # Secondary safety catch if database UNIQUE constraint triggers
                return False


    def get_all_signals(self, min_score: int = 40, theme: str = None) -> List[Dict[str, Any]]:
        """
        Queries signals from the database. Default filters out noise (score < 40).
        """
        query = "SELECT * FROM signals WHERE signal_score >= ?"
        params = [min_score]
        
        if theme:
            query += " AND signal_type = ?"
            params.append(theme)
            
        query += " ORDER BY signal_score DESC, detected_at DESC"
        
        signals = []
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            for row in cursor.fetchall():
                signals.append({
                    "id": row["id"],
                    "company": row["company"],
                    "author_name": row["author_name"],
                    "author_role": row["author_role"],
                    "role_classification": row["role_classification"],
                    "signal_type": row["signal_type"],
                    "source_type": row["source_type"],
                    "source_url": row["source_url"],
                    "matched_keywords": json.loads(row["matched_keywords"]),
                    "matched_phrases": json.loads(row["matched_phrases"]),
                    "signal_score": row["signal_score"],
                    "confidence_level": row["confidence_level"],
                    "detected_at": row["detected_at"],
                    "reason": row["reason"],
                    "score_breakdown": json.loads(row["score_breakdown"])
                })
        return signals
        
    def clear_database(self):
        """Clears all records (used for test setup)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM signals")
            conn.commit()
