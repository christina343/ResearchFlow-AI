import hashlib
import logging
import re
from typing import List, Optional, Set
from urllib.parse import parse_qsl, urlencode, urlparse

from backend.research_schema import ResearchSource

logger = logging.getLogger("researchflow.source_processor")

# Patterns for recognized authoritative international, economic, and academic institutions
PREFERRED_AUTHORITATIVE_PATTERNS = [
    # Labor & Economic institutions
    r"ilo\.org",
    r"oecd\.org",
    r"weforum\.org",
    r"worldbank\.org",
    r"imf\.org",
    # Government labor statistics agencies
    r"bls\.gov",
    r"dol\.gov",
    r"ons\.gov\.uk",
    r"statcan\.gc\.ca",
    r"eurostat\.ec\.europa\.eu",
    r"gov\.uk",
    r"europa\.eu",
    # Reputable academic & economic research institutions
    r"\.edu\b",
    r"\.ac\.uk\b",
    r"nber\.org",
    r"brookings\.edu",
    r"pewresearch\.org",
    r"mckinsey\.com",
    r"mit\.edu",
    r"harvard\.edu",
    r"stanford\.edu",
    r"ox\.ac\.uk",
    # Academic publisher venues and preprints
    r"sciencedirect\.com",
    r"nature\.com",
    r"springer\.com",
    r"ieee\.org",
    r"acm\.org",
    r"arxiv\.org",
    r"tandfonline\.com",
    r"annualreviews\.org",
    r"academic\.oup\.com",
    r"cell\.com",
    r"pnas\.org",
    r"semanticscholar\.org",
]

# Common technology-only tokens that should not alone qualify a source
TECH_TOKENS = {
    "artificial", "intelligence", "ai", "machine", "learning", "deep",
    "algorithm", "algorithms", "algorithmic", "model", "models", "llm",
    "llms", "neural", "network", "networks", "generative", "technology",
    "tech", "software", "system", "systems", "computing", "computer"
}

# Domain keywords related to labor, employment, occupations, and skills
LABOR_SKILLS_TOKENS = {
    "employment", "job", "jobs", "labor", "labour", "workforce", "worker",
    "workers", "skill", "skills", "reskilling", "upskilling", "wage", "wages",
    "occupational", "occupation", "occupations", "displacement", "polarization",
    "unemployment", "career", "careers", "task", "tasks", "automation",
    "exposure", "lcos", "workplace", "productivity"
}


# ==============================================================================
# Normalization Utilities
# ==============================================================================
def normalize_doi(doi: Optional[str]) -> Optional[str]:
    """
    Normalizes a DOI string for canonical matching:
    - Strips whitespace and lowercases.
    - Removes http/https resolver prefixes (e.g. https://doi.org/, dx.doi.org/).
    - Removes 'doi:' prefix.
    """
    if not doi or not isinstance(doi, str):
        return None
    d = doi.strip().lower()
    d = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", d)
    d = re.sub(r"^doi:\s*", "", d)
    d = d.strip("/ ")
    return d if d else None


def normalize_url(url: Optional[str]) -> Optional[str]:
    """
    Normalizes a URL for canonical matching:
    - Strips scheme and standard www subdomains.
    - Removes standard tracking query parameters (utm_*, ref, etc.).
    - Strips URL fragments and trailing slashes.
    """
    if not url or not isinstance(url, str):
        return None
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u

    try:
        parsed = urlparse(u)
        netloc = parsed.netloc.lower()
        if netloc.startswith("www."):
            netloc = netloc[4:]

        # Filter out common marketing/tracking parameters
        tracking_params = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref", "fbclid"}
        filtered_query = [
            (k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=False)
            if k.lower() not in tracking_params
        ]
        query_str = urlencode(filtered_query)

        path = parsed.path.rstrip("/")
        norm = f"{netloc}{path}"
        if query_str:
            norm += f"?{query_str}"
        return norm
    except Exception:
        fallback = re.sub(r"^https?://(?:www\.)?", "", u.lower())
        return fallback.rstrip("/?# ")


def normalize_title(title: Optional[str]) -> str:
    """
    Normalizes a title for deduplication:
    - Lowercase
    - Removes punctuation and symbols
    - Collapses multiple whitespace
    - Preserves alphanumeric tokens
    """
    if not title or not isinstance(title, str):
        return ""
    t = title.lower()
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def generate_source_id(source_type: str, title: str, doi: Optional[str] = None, url: Optional[str] = None) -> str:
    """
    Generates a deterministic unique identifier for a source based on its canonical attributes.
    """
    norm_doi = normalize_doi(doi)
    if norm_doi:
        seed = f"doi:{norm_doi}"
    else:
        norm_url = normalize_url(url)
        if norm_url:
            seed = f"url:{norm_url}"
        else:
            seed = f"title:{normalize_title(title)}"

    hash_val = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:12]
    prefix = "acad" if source_type == "academic_paper" else "web"
    return f"{prefix}-{hash_val}"


# ==============================================================================
# Source Deduplication
# ==============================================================================
def deduplicate_sources(sources: List[ResearchSource]) -> List[ResearchSource]:
    """
    Deduplicates a collection of ResearchSource objects prioritizing:
    1. Canonical DOI matching when present.
    2. Normalized URL matching.
    3. Exact normalized title matching as fallback.

    If duplicates are detected, merges richer metadata (e.g. abstract, open_access_pdf_url)
    into the retained record.
    """
    seen_dois: Set[str] = set()
    seen_urls: Set[str] = set()
    seen_titles: Set[str] = set()

    unique_sources: List[ResearchSource] = []

    for src in sources:
        norm_doi = normalize_doi(src.doi)
        norm_url = normalize_url(src.url)
        norm_title = normalize_title(src.title)

        is_duplicate = False

        if norm_doi and norm_doi in seen_dois:
            is_duplicate = True
        elif norm_url and norm_url in seen_urls:
            is_duplicate = True
        elif norm_title and len(norm_title) > 8 and norm_title in seen_titles:
            is_duplicate = True

        if is_duplicate:
            for existing in unique_sources:
                match = (
                    (norm_doi and normalize_doi(existing.doi) == norm_doi) or
                    (norm_url and normalize_url(existing.url) == norm_url) or
                    (norm_title and normalize_title(existing.title) == norm_title)
                )
                if match:
                    if not existing.abstract and src.abstract:
                        existing.abstract = src.abstract
                    if not existing.open_access_pdf_url and src.open_access_pdf_url:
                        existing.open_access_pdf_url = src.open_access_pdf_url
                    if not existing.doi and src.doi:
                        existing.doi = src.doi
                    if not existing.venue and src.venue:
                        existing.venue = src.venue
                    if existing.citation_count is None and src.citation_count is not None:
                        existing.citation_count = src.citation_count
                    if src.relevant_passages:
                        for p in src.relevant_passages:
                            if p not in existing.relevant_passages:
                                existing.relevant_passages.append(p)
                    break
            continue

        if norm_doi:
            seen_dois.add(norm_doi)
        if norm_url:
            seen_urls.add(norm_url)
        if norm_title and len(norm_title) > 8:
            seen_titles.add(norm_title)

        unique_sources.append(src)

    return unique_sources


# ==============================================================================
# Relevance Scoring and Filtering
# ==============================================================================
def _extract_tokens(text: str) -> Set[str]:
    """Extract lowercase non-trivial alphanumeric tokens of length >= 3."""
    if not text:
        return set()
    tokens = re.findall(r"\b[a-zA-Z0-9_-]{3,}\b", text.lower())
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was",
        "were", "will", "what", "how", "why", "which", "into", "over", "than",
        "about", "these", "those", "have", "been", "their", "there", "when"
    }
    return {t for t in tokens if t not in stop_words}


def _is_authoritative_source(url: Optional[str], venue: Optional[str]) -> bool:
    """Checks whether the source URL or venue originates from preferred authoritative institutions."""
    candidate_text = f"{url or ''} {venue or ''}".lower()
    for pattern in PREFERRED_AUTHORITATIVE_PATTERNS:
        if re.search(pattern, candidate_text):
            return True
    return False


def calculate_source_relevance(
    source: ResearchSource,
    topic: str,
    questions: List[str],
    keywords: List[str],
    subtopics: List[str],
) -> float:
    """
    Calculates a relevance score (0.0 to 1.0) for a source against research context.
    Requirements enforced:
    - Must evaluate topic substance, not merely single technology buzzwords.
    - Penalizes generic pages that only mention AI without addressing labor/skills dimensions.
    - Boosts authoritative institutions (ILO, OECD, WEF, BLS, academic institutions, journals).
    - Requires title and content semantic overlap with research questions.
    """
    topic_tokens = _extract_tokens(topic)
    questions_tokens = set()
    for q in questions:
        questions_tokens.update(_extract_tokens(q))
    subtopics_tokens = set()
    for s in subtopics:
        subtopics_tokens.update(_extract_tokens(s))

    core_target_tokens = topic_tokens.union(questions_tokens).union(subtopics_tokens)
    if not core_target_tokens:
        return 0.5

    content_text = (source.abstract or "") + " " + " ".join(source.relevant_passages)
    combined_source_text = f"{source.title} {content_text}".lower()
    combined_tokens = _extract_tokens(combined_source_text)

    # 1. Dual-dimension substance check for AI and Employment topics:
    # If the topic touches employment / labor / skills, check that the source covers the impact dimension
    topic_has_labor = any(t in LABOR_SKILLS_TOKENS for t in topic_tokens)
    if topic_has_labor:
        source_has_labor = any(t in LABOR_SKILLS_TOKENS for t in combined_tokens)
        source_has_tech = any(t in TECH_TOKENS for t in combined_tokens)

        # If a web source ONLY matches generic tech buzzwords ("artificial intelligence")
        # and has ZERO tokens about employment, jobs, labor, skills, workers, wages, or careers,
        # it is an irrelevant page (e.g. OpenAI deployment landing page)
        if source_has_tech and not source_has_labor:
            logger.info(f"Source '{source.title}' penalized: matches tech keywords but zero labor/skills tokens.")
            return 0.11

    # 2. Title token overlap (weight: 0.35)
    title_tokens = _extract_tokens(source.title)
    title_overlap = len(title_tokens.intersection(core_target_tokens))
    title_score = min(1.0, title_overlap / max(1, min(len(title_tokens), 4)))

    # 3. Abstract / Passage token overlap (weight: 0.35)
    if content_text.strip():
        content_tokens = _extract_tokens(content_text)
        content_overlap = len(content_tokens.intersection(core_target_tokens))
        content_score = min(1.0, content_overlap / max(3, len(topic_tokens) * 2))
    else:
        content_score = title_score * 0.6

    # 4. Multi-word keyword phrase matching (weight: 0.20)
    phrase_hits = 0
    total_phrases = max(1, len(keywords))
    for kw in keywords:
        clean_kw = kw.strip().lower()
        if len(clean_kw) > 3 and clean_kw in combined_source_text:
            phrase_hits += 1
    keyword_score = min(1.0, phrase_hits / min(3, total_phrases))

    # 5. Metadata completeness & Authority boost (weight: 0.10 + boosts)
    meta_bonus = 0.0
    if source.abstract and len(source.abstract) > 50:
        meta_bonus += 0.04
    if source.authors and len(source.authors) > 0:
        meta_bonus += 0.02
    if source.year:
        meta_bonus += 0.02
    if source.venue:
        meta_bonus += 0.01
    if source.doi:
        meta_bonus += 0.01

    base_score = (
        (0.35 * title_score) +
        (0.35 * content_score) +
        (0.20 * keyword_score) +
        (0.10 * min(1.0, meta_bonus * 10))
    )

    # Authority boost: sources from ILO, OECD, WEF, BLS, government, universities, or academic journals
    is_auth = _is_authoritative_source(source.url, source.venue)
    if is_auth:
        base_score += 0.12

    # Boost for open-access PDF
    if source.open_access_pdf_url:
        base_score += 0.03

    return round(float(min(1.0, max(0.0, base_score))), 4)


def rank_and_filter_sources(
    sources: List[ResearchSource],
    topic: str,
    questions: List[str],
    keywords: List[str],
    subtopics: List[str],
    min_relevance: float = 0.20,
) -> List[ResearchSource]:
    """
    Scores each source, filters out sources below min_relevance (default 0.20),
    and sorts by relevance score descending.
    Excludes low-relevance generic pages while preserving topic-substantive sources.
    """
    scored_sources: List[ResearchSource] = []

    for src in sources:
        score = calculate_source_relevance(src, topic, questions, keywords, subtopics)
        src.relevance_score = score
        if score >= min_relevance:
            scored_sources.append(src)
        else:
            logger.info(f"Filtered out low-relevance source ({score:.2f} < {min_relevance}): '{src.title}' ({src.url})")

    scored_sources.sort(
        key=lambda s: (
            s.relevance_score or 0.0,
            s.citation_count or 0,
            s.year or 0,
        ),
        reverse=True,
    )

    return scored_sources
