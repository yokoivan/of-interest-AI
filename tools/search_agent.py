import time
import json
import re
import logging
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus
import feedparser
from dateutil import parser
from pathlib import Path
from settings import settings

# LOGGING
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# CONSTANTS FROM SETTINGS
KEYWORDS = settings.keywords
ARTICLE_AGE = settings.search.article_age_days
LANG = settings.language.lang
LANGCODE = settings.language.langcode
LANGMETHOD = settings.language.langmethod
FOREIGN_NAME = settings.language.foreign

# PATHS
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# HELPERS
FOREIGN_PATTERN = re.compile(rf"[{LANGMETHOD}]")

def is_foreign_keyword(keyword: str) -> bool:
    return bool(FOREIGN_PATTERN.search(keyword))

def get_time_limit() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=ARTICLE_AGE)

# CORE FETCHER
def fetch_google_news_rss(keyword: str) -> list[dict]:
    """Fetch news articles from Google News RSS feed for a given keyword."""

    encoded_query = quote_plus(keyword)
    is_foreign = is_foreign_keyword(keyword)

    if is_foreign:
        url = f"https://news.google.com/rss/search?q={encoded_query}&hl={LANG}&gl={LANGCODE}"
    else:
        url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en&gl=US"

    logger.info("Fetching keyword='%s' url=%s", keyword, url)

    feed = feedparser.parse(url)
    articles = []

    time_limit = get_time_limit()

    for entry in feed.entries:
        if not hasattr(entry, "published"):
            continue

        try:
            published_date = parser.parse(entry.published).astimezone(timezone.utc)
        except Exception:
            continue

        if published_date < time_limit:
            continue

        articles.append({
            "keyword": keyword,
            "title": entry.get("title", ""),
            "url": entry.get("link", ""),
            "content": entry.get("summary", ""),
            "publishedAt": published_date.isoformat(),
            "source": getattr(entry, "source", {}).get("title", "Unknown") if hasattr(entry, "source") else "Unknown",
            "language": FOREIGN_NAME if is_foreign else "English"
        })

    return articles

# MAIN PIPELINE
def search_articles(keywords: list[str]) -> list[dict]:
    """Search for news articles and persist results."""

    all_results = []

    for keyword in keywords:
        logger.info("Searching keyword: %s", keyword)

        try:
            articles = fetch_google_news_rss(keyword)
            all_results.extend(articles)

        except Exception as e:
            logger.exception("Error fetching news for %s: %s", keyword, e)

        time.sleep(0.3)  # basic rate limiting

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = DATA_DIR / f"news_results_{timestamp}.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    logger.info("Found %d articles. Saved to %s", len(all_results), output_file)

    return all_results

# Test run entrypoint
if __name__ == "__main__":
    search_articles(KEYWORDS)