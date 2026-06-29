import pandas as pd

def format_results(articles):
    """Formats the summarized articles into a structured table."""
    formatted_data = []

    for article in articles:
        formatted_data.append({
            "Article Date": article.get("publishedAt", "Unknown")[:10],
            "Keyword": article.get("keyword", "Unknown"),
            "Original Title": article.get("title", "No Title Available"),
            "Summarized Content": article.get("summary", "No summary available"),
            "Site Link": article.get("url", "No link available")
        })

    # Convert to Pandas DataFrame
    df = pd.DataFrame(formatted_data)
    return df