from pathlib import Path
import yaml
from pydantic import BaseModel


class SearchConfig(BaseModel):
    article_age_days: int


class LLMConfig(BaseModel):
    model: str


class EmbeddingConfig(BaseModel):
    embedding_model: str


class EmailConfig(BaseModel):
    sender: str
    recipients: list[str]


class LanguageConfig(BaseModel):
    foreign: str
    lang: str
    langcode: str
    langmethod: str


class AppConfig(BaseModel):
    keywords: list[str]
    translations: dict[str, str] = {}
    search: SearchConfig
    llm: LLMConfig
    embedding: EmbeddingConfig
    email: EmailConfig
    language: LanguageConfig


CONFIG_PATH = Path("config/config.yaml")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    settings = AppConfig.model_validate(
        yaml.safe_load(f)
    )