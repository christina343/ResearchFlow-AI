import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


# Search for .env in the backend folder first, then parent/workspace root
_backend_dir = Path(__file__).resolve().parent
_backend_env = _backend_dir / ".env"
_root_env = _backend_dir.parent / ".env"

if _backend_env.is_file():
    load_dotenv(dotenv_path=_backend_env, override=True)
elif _root_env.is_file():
    load_dotenv(dotenv_path=_root_env, override=True)
else:
    load_dotenv(override=True)


def get_groq_api_key() -> str:
    """Retrieve the Groq API key from environment variables."""
    # Ensure fresh read from environment if changed at runtime
    return os.getenv("GROQ_API_KEY", "").strip()


def get_groq_model() -> str:
    """
    Retrieve the configured Groq model name.
    Defaults to 'openai/gpt-oss-20b', which supports reliable reasoning
    and structured JSON outputs on Groq.
    """
    model = os.getenv("GROQ_MODEL", "").strip()
    return model if model else "openai/gpt-oss-20b"


def is_groq_configured() -> bool:
    """Check if a non-empty Groq API key is present."""
    key = get_groq_api_key()
    return bool(key and len(key) > 5)


def get_masked_api_key() -> str:
    """Return a masked representation of the API key for safe UI status reporting."""
    key = get_groq_api_key()
    if not key:
        return "Not Configured"
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"


def get_semantic_scholar_api_key() -> Optional[str]:
    """Retrieve optional Semantic Scholar API key from environment variables."""
    key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip()
    return key if key else None


def get_openalex_api_key() -> Optional[str]:
    """Retrieve optional OpenAlex API key from environment variables."""
    key = os.getenv("OPENALEX_API_KEY", "").strip()
    return key if key else None


def get_academic_contact_email() -> str:
    """Retrieve polite contact email for OpenAlex and Crossref APIs."""
    email = os.getenv("ACADEMIC_CONTACT_EMAIL", "").strip()
    return email if email else "contact@researchflow.ai"


def get_tavily_api_key() -> Optional[str]:
    """Retrieve optional Tavily web search API key."""
    key = os.getenv("TAVILY_API_KEY", "").strip()
    return key if key else None


def get_serper_api_key() -> Optional[str]:
    """Retrieve optional Serper web search API key."""
    key = os.getenv("SERPER_API_KEY", "").strip()
    return key if key else None


