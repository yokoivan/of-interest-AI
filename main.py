from dotenv import load_dotenv
from tools.search_agent import search_articles
from tools.filter_agent import filter_recent_articles, filter_relevant_and_unique_summaries
from tools.translate_agent import detect_and_translate
from tools.summarize_agent import summarize_article
from tools.format_results import format_results
from tools.email_agent import send_email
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

    # Step 3: Translate articles
    print("Translating non-English articles...")
    translated_articles = [detect_and_translate(article) for article in recent_articles]

    # Step 4: Summarize articles
    print("Summarizing articles...")
    summarized_articles = [summarize_article(article) for article in translated_articles]

    # Step 5: Filter by relevance and uniqueness using summaries
    print("Filtering relevant and unique articles...")
    filtered_articles = filter_relevant_and_unique_summaries(summarized_articles)

    # Step 6: Generate a table with results
    print("Generating summary table...")
    table_content = format_results(filtered_articles)

    # --- ROBUSTNESS CHECK ---
    if table_content.empty:
        print("Workflow halted: No relevant articles were found after filtering.")
        print("Workflow completed successfully (no articles to report).")
        return

    # Step 7: Send email with the summary
    print("Sending summary email...")
    send_email(table_content)

    print("Workflow completed successfully.")

if __name__ == "__main__":
    main()