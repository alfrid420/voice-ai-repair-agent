"""Configuration and LLM/LangSmith initialization."""

import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Ensure GOOGLE_API_KEY is populated if only GEMINI_API_KEY is set
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")
if GEMINI_API_KEY and not os.getenv("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/repair_service"
)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "repair_service_logs")

CANONICAL_SLOTS = [
    "09:00-11:00",
    "11:00-13:00",
    "14:00-16:00",
    "16:00-18:00",
]

IVR_PROMPT = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."


def get_llm(temperature: float = 0.0, model: str | None = None) -> ChatGoogleGenerativeAI:
    """Return a configured Gemini chat model via LangChain."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set. "
            "Set it in your environment or .env file."
        )
    return ChatGoogleGenerativeAI(
        model=model or GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        temperature=temperature,
        timeout=10,
        max_retries=1,
    )


def langsmith_enabled() -> bool:
    """Check whether LangSmith tracing is configured."""
    return (
        os.getenv("LANGCHAIN_TRACING_V2", "").lower() == "true"
        and bool(os.getenv("LANGCHAIN_API_KEY") or os.getenv("LANGSMITH_API_KEY"))
    )
