import os
import openai
import dotenv
from settings import settings

# Load environment variables
dotenv.load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI client
client = openai.OpenAI(api_key=OPENAI_API_KEY)

def summarize_article(article):
    """Summarizes the article content using OpenAI API."""
    title = article.get("translated_title", article["title"])  # Use translated title if available
    content = article.get("content", "")

    try:
        prompt = (
            f"Summarize the following article in a concise and clear way:\n\n"
            f"Title: {title}\n\n"
            f"Content: {content}\n\n"
            "The summary should be in English, 2-3 sentences long capturing the key points."
        )

        response = client.chat.completions.create(
            model=settings.llm.model,
            messages=[{"role": "system", "content": "You are an AI that generates clear and concise summaries of articles."},
                      {"role": "user", "content": prompt}]
        )

        summary = response.choices[0].message.content.strip()
        article["summary"] = summary  # Add summary to article dictionary
        return article

    except Exception as e:
        print(f"Error summarizing article '{title}': {e}")
        article["summary"] = "Summary unavailable due to an error."
        return article