import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import email.utils

def clean_html(html_content: str) -> str:
    """
    Strips HTML tags and normalizes whitespace in the text.
    """
    if not html_content:
        return ""
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator=" ")
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    except Exception:
        # Fallback to simple regex if BeautifulSoup fails
        text = re.sub(r'<[^>]*>', ' ', html_content)
        return re.sub(r'\s+', ' ', text).strip()

def parse_rss_date(date_str: str) -> str:
    """
    Parses various RSS date formats (like RFC 822 or ISO) and returns an ISO 8601 YYYY-MM-DD date.
    """
    if not date_str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
    # Try parsing RFC 822 (standard for RSS feeds e.g., "Mon, 26 May 2026 09:12:00 GMT")
    try:
        parsed_tuple = email.utils.parsedate_tz(date_str)
        if parsed_tuple:
            timestamp = email.utils.mktime_tz(parsed_tuple)
            dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
        
    # Try parsing ISO format (standard for Atom feeds)
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
            
    # If all parsing fails, return today's date
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")
