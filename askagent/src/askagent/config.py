"""All settings in one place, read from environment variables / the .env file."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]  # repository root
load_dotenv(ROOT / ".env")


def _bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    llm_backend: str = os.getenv("LLM_BACKEND", "groq")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
    llm_model_fast: str = os.getenv("LLM_MODEL_FAST", "openai/gpt-oss-20b")
    judge_model: str = os.getenv("JUDGE_MODEL", "qwen/qwen3.8-27b")
    reasoning_effort: str = os.getenv("REASONING_EFFORT", "low")  # gpt-oss models only: low | medium | high

    embed_backend: str = os.getenv("EMBED_BACKEND", "minilm")
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    top_k: int = int(os.getenv("TOP_K", "4"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "2"))
    use_crag: bool = _bool("USE_CRAG")

    # Chunking. all-MiniLM-L6-v2 truncates input at 256 word-pieces, so a "300 token"
    # chunk would be cut off. 150 words is about 200 word-pieces, leaving room for the title and heading.
    chunk_words: int = 150
    chunk_overlap_words: int = 25

    corpus_dir: Path = ROOT / "data" / "corpus"
    metadata_csv: Path = ROOT / "data" / "metadata.csv"
    tools_dir: Path = ROOT / "data" / "tools"
    chroma_dir: Path = Path(os.getenv("CHROMA_DIR", str(ROOT / ".chroma")))
    collection: str = "askagent_corpus"


settings = Settings()
