import os
import re
import openai
from dotenv import load_dotenv
from settings import settings

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI client
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# Precompile translations mapping
TRANSLATIONS = settings.translations

def _preferred_names_prompt(title: str) -> str:
    """Build a hint string for the LLM with preferred translations found in the title."""
    hints = [f"{foreign} is {english}" for foreign, english in TRANSLATIONS.items() if foreign in title]
    if hints:
        return "Use these preferred English names when translating: " + ", ".join(hints) + "."
    return ""


def _apply_translations(text: str, title: str) -> str:
    """Post-process the translated text to ensure configured translations are applied."""
    result = text
    for foreign, english in TRANSLATIONS.items():
        if foreign in title:
            # If the translated text still contains foreign characters, replace them
            if foreign in result:
                result = result.replace(foreign, english)
    return result


def detect_and_translate(article):
    """Detects if an article title is not in English and translates it to English."""
    title = article["title"]
    
    try:
        # Build a hint with preferred name translations if any foreign keys are in the title
        preference_hint = _preferred_names_prompt(title)
        system_msg = "You are a language expert that detects and translates foreign language text to English."
        if preference_hint:
            system_msg += f" {preference_hint}"
        
        prompt = (
            f"Determine if the following text is in English. If it is not, translate it to English. "
            f"Otherwise, return the original text unchanged.\n\n"
            f"Text: {title}"
        )

        response = client.chat.completions.create(
            model=settings.llm.model,
            messages=[{"role": "system", "content": system_msg},
                      {"role": "user", "content": prompt}]
        )

        translated_title = response.choices[0].message.content.strip()
        
        # Post-process: force any configured translations that appear in the original title
        translated_title = _apply_translations(translated_title, title)
        
        article["translated_title"] = translated_title  # Add translated title to article dictionary
        return article

    except Exception as e:
        print(f"Error translating article '{title}': {e}")
        article["translated_title"] = title  # Fallback to original title
        return article

