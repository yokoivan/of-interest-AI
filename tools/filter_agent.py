import os
import openai
import numpy as np
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from dateutil.parser import parse
from sklearn.metrics.pairwise import cosine_similarity
from newspaper import Article
from settings import settings

# ENVIRONMENT
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError(
        "OPENAI_API_KEY not found in .env file or environment variables."
    )

# CONFIG
ARTICLE_AGE = settings.search.article_age_days

# Uses the model configured in config.yaml
LLM_MODEL = settings.llm.model
EMBEDDING_MODEL = settings.embedding.embedding_model
SIMILARITY_THRESHOLD = 0.85

# OPENAI CLIENT INITITALIZATION
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# DATE FILTERING
def _verify_and_filter_by_date(articles, max_age_days=ARTICLE_AGE):
    """
    Verifies the real publication date by visiting the URL and filters articles.
    """

    if not articles:
        return []

    verified_list = []

    time_limit = (
        datetime.now(timezone.utc)
        - timedelta(days=max_age_days)
    )

    for article_data in articles:
        try:
            article_parser = Article(article_data["url"])
            article_parser.download()
            article_parser.parse()

            real_publish_date = article_parser.publish_date

            verified_date = real_publish_date

            if verified_date is None:
                verified_date = parse(article_data["publishedAt"])

            if verified_date.tzinfo is None:
                verified_date = verified_date.replace(
                    tzinfo=timezone.utc
                )
            else:
                verified_date = verified_date.astimezone(
                    timezone.utc
                )

            if verified_date >= time_limit:
                verified_list.append(article_data)
            else:
                print(
                    f"Discarding old article "
                    f"(verified date): "
                    f"'{article_data.get('title')}' "
                    f"from {verified_date.date()}"
                )

        except Exception as e:
            print(
                f"Could not verify date for "
                f"'{article_data.get('title')}'. "
                f"Error: {e}"
            )
            continue

    print(
        f"Verified and filtered by date: "
        f"{len(articles)} -> {len(verified_list)} articles."
    )

    return verified_list

# LLM RELEVANCE FILTER
def _filter_by_llm_relevance(articles):
    if not articles:
        return []

    relevant_list = []

    for article in articles:
        try:
            prompt = (
                f"Determine if the following news article "
                f"is relevant to the name keyword "
                f"/ product keyword: "
                f"'{article['keyword']}'. "
                "Return only 'yes' or 'no'.\n\n"
                f"Title: {article.get('title', '')}\n"
                f"Content: {article.get('content', '')}"
            )

            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a news relevance filter.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                max_tokens=5,
                temperature=0.2,
            )

            if (
                "yes"
                in response.choices[0]
                .message.content.strip()
                .lower()
            ):
                relevant_list.append(article)

        except Exception as e:
            print(
                f"Error during LLM relevance check: {e}"
            )
            continue

    print(
        f"Filtered by LLM relevance: "
        f"{len(articles)} -> {len(relevant_list)} articles."
    )

    return relevant_list

def _filter_by_llm_relevance_summaries(articles):
    if not articles:
        return []

    relevant_list = []

    for article in articles:
        try:
            summary = article.get("summary", "")

            if not summary:
                summary = (
                    f"{article.get('title', '')}\n"
                    f"{article.get('content', '')}"
                )

            prompt = (
                f"Determine if the following news "
                f"article summary is relevant to "
                f"the name keyword / "
                f" product keyword: "
                f"'{article['keyword']}'. "
                "Answer 'yes' if relevant. "
                "Answer 'no' otherwise. "
                "Return only 'yes' or 'no'.\n\n"
                f"Summary: {summary}"
            )

            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a news relevance filter.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                max_tokens=5,
                temperature=0.2,
            )

            if (
                "yes"
                in response.choices[0]
                .message.content.strip()
                .lower()
            ):
                relevant_list.append(article)

        except Exception as e:
            print(
                f"Error during LLM relevance check: {e}"
            )
            continue

    print(
        f"Filtered by LLM relevance "
        f"(summaries): "
        f"{len(articles)} -> {len(relevant_list)} articles."
    )

    return relevant_list

# EMBEDDINGS
def get_embeddings(texts, model=EMBEDDING_MODEL):
    try:
        response = client.embeddings.create(
            input=texts,
            model=model,
        )

        return [
            item.embedding
            for item in response.data
        ]

    except Exception as e:
        print(f"Error generating embeddings: {e}")
        return []

# DEDUPLICATION
def _remove_duplicates_by_summary_embedding(
    articles,
    threshold=SIMILARITY_THRESHOLD,
):
    if not articles:
        return []

    texts = []

    for article in articles:
        summary = article.get("summary", "")

        if summary:
            texts.append(summary)
        else:
            texts.append(
                f"{article.get('title', '')}\n"
                f"{article.get('content', '')}"
            )

    embeddings = get_embeddings(texts)

    if (
        not embeddings
        or len(embeddings) != len(articles)
    ):
        return articles

    cosine_sim_matrix = cosine_similarity(
        np.array(embeddings)
    )

    unique_list = []
    processed_indices = set()

    for i in range(len(articles)):
        if i in processed_indices:
            continue

        similar_indices = np.where(
            cosine_sim_matrix[i] >= threshold
        )[0]

        similar_group = [
            articles[j]
            for j in similar_indices
        ]

        best_article = max(
            similar_group,
            key=lambda x: len(
                x.get(
                    "summary",
                    x.get("content", "")
                )
            ),
        )

        unique_list.append(best_article)
        processed_indices.update(similar_indices)

    print(
        f"Deduplicated with summary embeddings: "
        f"{len(articles)} -> {len(unique_list)} articles."
    )

    return unique_list

def _remove_duplicates_by_embedding(
    articles,
    threshold=SIMILARITY_THRESHOLD,
):
    if not articles:
        return []

    texts = [
        f"{article.get('title', '')}\n"
        f"{article.get('content', '')}"
        for article in articles
    ]

    embeddings = get_embeddings(texts)

    if (
        not embeddings
        or len(embeddings) != len(articles)
    ):
        return articles

    cosine_sim_matrix = cosine_similarity(
        np.array(embeddings)
    )

    unique_list = []
    processed_indices = set()

    for i in range(len(articles)):
        if i in processed_indices:
            continue

        similar_indices = np.where(
            cosine_sim_matrix[i] >= threshold
        )[0]

        similar_group = [
            articles[j]
            for j in similar_indices
        ]

        best_article = max(
            similar_group,
            key=lambda x: len(
                x.get("content", "")
            ),
        )

        unique_list.append(best_article)
        processed_indices.update(similar_indices)

    print(
        f"Deduplicated with embeddings: "
        f"{len(articles)} -> {len(unique_list)} articles."
    )

    return unique_list

# PUBLIC PIPELINE
def filter_recent_articles(
    articles,
    max_age_days=ARTICLE_AGE,
):
    print("\n--- Filtering by Date ---")

    recent_articles = _verify_and_filter_by_date(
        articles,
        max_age_days,
    )

    print("--- Date Filtering Complete ---\n")

    return recent_articles


def filter_relevant_and_unique_summaries(
    articles,
):
    print(
        "\n--- Filtering by Relevance "
        "and Uniqueness (Summaries) ---"
    )

    relevant_articles = (
        _filter_by_llm_relevance_summaries(
            articles
        )
    )

    unique_articles = (
        _remove_duplicates_by_summary_embedding(
            relevant_articles
        )
    )

    print(
        "--- Relevance and Uniqueness "
        "Filtering Complete ---\n"
    )

    return unique_articles