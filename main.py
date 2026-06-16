from dotenv import load_dotenv
from tools.search_agent import search_articles
from tools.filter_agent import filter_recent_articles, filter_relevant_and_unique_summaries
from settings import settings

load_dotenv()

# CONSTANTS FROM SETTINGS
KEYWORDS = settings.keywords

def main():
    print("Starting workflow...")

    # Step 1: Search for news articles
    print("Searching for articles...")
    search_results = search_articles(KEYWORDS)

    # Step 2: Filter by date
    print("Filtering recent articles...")
    recent_articles = filter_recent_articles(search_results)