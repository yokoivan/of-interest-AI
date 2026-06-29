# of-interest-AI

An automated news monitoring pipeline that searches Google News RSS for specified keywords, validates publication dates, translates foreign-language articles, summarizes content using an LLM, deduplicates via embeddings, and emails a formatted report, all in a single workflow.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [API Keys Setup](#api-keys-setup)
- [Configuration (`config.yaml`)](#configuration-configyaml)
  - [Keywords](#keywords)
  - [Main Model (LLM)](#main-model-llm)
  - [Embedding Model](#embedding-model)
  - [Search Settings](#search-settings)
  - [Language Settings](#language-settings)
  - [Keyword Translations](#keyword-translations)
  - [Email Settings](#email-settings)
- [Usage](#usage)
- [Workflow Pipeline](#workflow-pipeline)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Prerequisites

- Python 3.10+ (see `.python-version`)
- UV package manager: [installation guide](https://docs.astral.sh/uv/getting-started/installation/)
- An [OpenAI API](https://platform.openai.com/api-keys) account (API key required)
- A [SMTP2GO](https://www.smtp2go.com/) account (for sending email reports)

---

## Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/yokoivan/of-interest-AI.git
   cd of-interest-AI
   ```

2. **Install dependencies**

   ```bash
   uv pip install -r requirements.txt
   ```

3. **Set up your environment variables**

   Create a `.env` file in the project root (see [API Keys Setup](#api-keys-setup)).

---

## API Keys Setup

API keys are **not** stored in `config.yaml`. They are managed via a `.env` file in the project root for security.

Create a `.env` file with the following content:

```env
# OpenAI API Key (required)
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# SMTP2GO Credentials (required for email delivery)
SMTP2GO_USERNAME=your_smtp2go_username
SMTP2GO_PASSWORD=your_smtp2go_password
```

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key. Get one at [platform.openai.com/api-keys](https://platform.openai.com/api-keys). |
| `SMTP2GO_USERNAME` | Yes | SMTP2GO account username. Sign up at [smtp2go.com](https://www.smtp2go.com/). |
| `SMTP2GO_PASSWORD` | Yes | SMTP2GO account password. |

> **Note:** The workflow will fail immediately if `OPENAI_API_KEY` is missing. Without SMTP2GO credentials, the email step will error out but earlier steps (search, translate, summarize) will run.

---

## Configuration (`config.yaml`)

All runtime settings are controlled through `config/config.yaml`. Below is every field explained.

### Keywords

```yaml
keywords:
  - Anthropic
  - 삼성전자
  - Agent Harness
```

A list of search terms used to query Google News RSS. Each keyword is searched independently, and results from all keywords are merged.

- **English keywords** will be searched against English-language news (hl=en, gl=US).
- **Foreign-language keywords** (containing characters matching the configured `langmethod`) will be searched against the configured `lang`/`langcode` region. See [Language Settings](#language-settings).

### Main Model (LLM)

```yaml
llm:
  model: gpt-5.4-nano-2026-03-17
```

The OpenAI chat model used for:

- Translating non-English article content
- Summarizing article text
- Filtering articles by relevance to their keyword

Set this to any OpenAI chat model you have access to (e.g.:`gpt-5.4-nano-2026-03-17`, etc.).

> **Recommendation:** A smaller/faster model works well for this pipeline and keeps costs low.

### Embedding Model

```yaml
embedding:
  embedding_model: text-embedding-3-small
```

The OpenAI embedding model used for **deduplication**. Articles with similar semantic content (above a similarity threshold of 0.85) are grouped, and only the article with the longest summary/content is kept.

Common options:

| Model | Description |
|---|---|
| `text-embedding-3-small` | Faster, lower cost (recommended) |
| `text-embedding-3-large` | Higher accuracy, higher cost |

### Search Settings

```yaml
search:
  article_age_days: 15
```

The maximum age (in days) of articles to include.

### Language Settings

```yaml
language:
  foreign: Korean
  lang: ko
  langcode: KR
  langmethod: \uac00-\ud7af
```

These settings configure how foreign-language keywords are detected and searched.

| Field | Description | Example |
|---|---|---|
| `foreign` | Display name of the foreign language | `Korean`, `Japanese` |
| `lang` | Google News language code | `ko`, `ja` |
| `langcode` | Google News region code | `KR`, `JP` |
| `langmethod` | Unicode range for character detection | `\uac00-\ud7af` (Korean), `\u3040-\u309f` (Hiragana) |

If a keyword contains characters within the `langmethod` range, it will be treated as foreign-language and searched against `lang`/`langcode` in Google News.

### Email Settings

```yaml
email:
  sender: your-email@example.com
  recipients:
    - recipient1@example.com
    - recipient2@example.com
```

| Field | Description |
|---|---|
| `sender` | The "From" address for the email. Must be verified in your SMTP2GO account. |
| `recipients` | A list of email addresses that will receive the report. |

---

## Usage

Once everything is configured, run the workflow:

```bash
uv run main.py
```

### What happens

1. The script searches Google News RSS for each keyword.
2. Results are filtered by date (based on `article_age_days`).
3. Non-English articles are translated.
4. Each article is summarized using the configured LLM model.
5. Summaries are filtered by relevance to their keyword, then deduplicated via embeddings.
6. A formatted HTML table is generated.
7. The table is emailed as an HTML report (with CSV attachment) via SMTP2GO.

If no relevant articles survive the filtering pipeline, the workflow halts gracefully with a message and sends no email.

---

## Workflow Pipeline

```
  ┌──────────────┐
  │  Keywords     │
  │  (config)     │
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Google News   │
  │ RSS Search    │
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Date Filter  │  ─── Discards articles older than article_age_days
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Translate     │  ─── LLM-based translation of foreign content
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Summarize     │  ─── LLM generates a summary for each article
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Relevance     │  ─── LLM checks if the summary is relevant to its keyword
  │ + Dedup       │  ─── Embeddings remove near-duplicate articles
  └──────┬───────┘
         ▼
  ┌──────────────┐
  │ Format &      │
  │ Email Report  │  ─── HTML email + CSV attachment via SMTP2GO
  └──────────────┘
```

---

## Troubleshooting

### "OPENAI_API_KEY not found"

Ensure you have a `.env` file in the project root with a valid `OPENAI_API_KEY`. The file must be in the same directory as `main.py`.

### No articles found / empty report

- Check your **keywords** — try broader search terms.
- Increase `article_age_days` in `config.yaml` to include older articles.
- Verify that your foreign keywords match the configured `langmethod` character range.
- Run the script and check the console output for "Found X articles" messages.

### Email not sent

- Verify `SMTP2GO_USERNAME` and `SMTP2GO_PASSWORD` are set in `.env`.
- Check that the `sender` email is verified in your SMTP2GO account.
- Confirm `recipients` list is correctly formatted.
- The script will print diagnostic information if the email send fails.

### "ValueError" during embedding generation

Ensure your OpenAI API key has access to the configured `embedding_model`. The default (`text-embedding-3-small`) is available on most tiers.

---

## License

This project is licensed under the terms specified in the [LICENSE](LICENSE) file.