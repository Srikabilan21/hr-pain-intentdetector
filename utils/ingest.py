import json
import os
import urllib.parse
import feedparser
import requests
from typing import List, Dict, Any
from utils.parser import clean_html, parse_rss_date

# Default RSS feeds to poll
HR_FEED_URLS = {
    "HR Dive": "https://www.hrdive.com/feed/",
    "Recruiting Daily": "https://recruitingdaily.com/feed/",
}

# Google News RSS searches
GOOGLE_NEWS_QUERIES = [
    '"recruiter burnout" OR "time to hire" OR "slow hiring" OR "interview process is broken"',
    'CHRO "hiring quality" OR "recruiting overload"',
    '"VP of Talent" "talent acquisition" struggle OR pain'
]

def load_local_data(file_path: str) -> List[Dict[str, Any]]:
    """
    Loads raw text documents and social media posts from a local JSON file.
    Provides a fallback dataset if live feeds cannot be accessed.
    """
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "documents" in data:
                return data["documents"]
    except Exception as e:
        print(f"Error loading local data file {file_path}: {e}")
    return []

def fetch_rss_feed(feed_url: str, source_type: str = "blog") -> List[Dict[str, Any]]:
    """
    Fetches and parses a single RSS feed.
    """
    documents = []
    try:
        feed = feedparser.parse(feed_url)
        # Check if feed parsed correctly
        if feed.bozo and not feed.entries:
            print(f"Warning: RSS feed parsing returned errors for {feed_url}")
            
        for entry in feed.entries:
            # Extract content text (check summary, description, or content fields)
            text_html = ""
            if "content" in entry:
                text_html = entry.content[0].value
            elif "summary" in entry:
                text_html = entry.summary
            elif "description" in entry:
                text_html = entry.description
                
            clean_text = clean_html(text_html)
            title = getattr(entry, "title", "")
            
            # Combine title and body text for richer keywords searching
            full_text = f"{title}\n\n{clean_text}" if title else clean_text
            
            # Parse published date
            raw_date = getattr(entry, "published", "") or getattr(entry, "updated", "")
            iso_date = parse_rss_date(raw_date)
            
            # Author metadata
            author_name = getattr(entry, "author", "Anonymous Blogger")
            
            documents.append({
                "text": full_text,
                "author_name": author_name,
                "author_role": "Industry Observer", # Default for general articles
                "company": "Unknown",
                "source_url": getattr(entry, "link", ""),
                "source_type": source_type,
                "published_date": iso_date
            })
    except Exception as e:
        print(f"Failed to fetch RSS feed {feed_url}: {e}")
    return documents

def fetch_google_news_signals() -> List[Dict[str, Any]]:
    """
    Searches Google News RSS feeds for HR leader keywords.
    """
    documents = []
    base_url = "https://news.google.com/rss/search?q="
    
    for query in GOOGLE_NEWS_QUERIES:
        query_encoded = urllib.parse.quote(query)
        feed_url = f"{base_url}{query_encoded}&hl=en-US&gl=US&ceid=US:en"
        
        # Determine specific source tags
        source_type = "google_news"
        parsed_entries = fetch_rss_feed(feed_url, source_type)
        documents.extend(parsed_entries)
        
    return documents

def fetch_all_live_sources() -> List[Dict[str, Any]]:
    """
    Aggregates documents from both specific HR publications and Google News RSS.
    """
    all_docs = []
    
    # Fetch from dedicated publications
    for source_name, feed_url in HR_FEED_URLS.items():
        source_type = source_name.lower().replace(" ", "_")
        print(f"Fetching RSS feed: {source_name}...")
        docs = fetch_rss_feed(feed_url, source_type)
        print(f"  Found {len(docs)} entries.")
        all_docs.extend(docs)
        
    # Fetch from Google News searches
    print("Fetching Google News RSS searches...")
    news_docs = fetch_google_news_signals()
    print(f"  Found {len(news_docs)} entries.")
    all_docs.extend(news_docs)
    
    return all_docs
