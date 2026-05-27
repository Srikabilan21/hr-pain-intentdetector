import hashlib
import re

def normalize_url(url: str) -> str:
    """
    Normalizes a URL by converting to lowercase, stripping protocol (http/https),
    removing query/hash parameters, and stripping trailing slashes.
    """
    if not url:
        return ""
    url_clean = url.lower().strip()
    # Strip protocols
    url_clean = re.sub(r'^https?://(www\.)?', '', url_clean)
    # Strip query parameters and anchors
    url_clean = url_clean.split('?')[0].split('#')[0]
    # Strip trailing slash
    if url_clean.endswith('/'):
        url_clean = url_clean[:-1]
    return url_clean

def normalize_text(text: str) -> str:
    """
    Normalizes text to detect identical content.
    Converts to lowercase, removes all punctuation, and strips all whitespace.
    """
    if not text:
        return ""
    # Lowercase
    text_clean = text.lower()
    # Remove punctuation
    text_clean = re.sub(r'[^\w\s]', '', text_clean)
    # Remove all whitespace
    text_clean = re.sub(r'\s+', '', text_clean)
    return text_clean

def generate_hash(value: str) -> str:
    """
    Generates a SHA-256 hash of a normalized value.
    """
    return hashlib.sha256(value.encode('utf-8')).hexdigest()
