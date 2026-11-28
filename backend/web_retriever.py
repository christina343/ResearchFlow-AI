import html
import logging
import re
import urllib.parse
import warnings
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from backend.config import get_serper_api_key, get_tavily_api_key
from backend.research_schema import ResearchSource
from backend.source_processor import generate_source_id

logger = logging.getLogger("researchflow.web_retriever")

DUCKDUCKGO_HTML_URL = "https://html.duckduckgo.com/html/"
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
SERPER_SEARCH_URL = "https://google.serper.dev/search"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _extract_approximate_date(text: str) -> Tuple[Optional[str], Optional[int]]:
    """
    Attempts to extract an approximate publication date or 4-digit year
    from snippet text (e.g. 'Oct 14, 2024 ...' or '2023-05-12').
    """
    if not text:
        return None, None

    # Check for ISO format date (YYYY-MM-DD)
    iso_match = re.search(r"\b(20[12]\d-[01]\d-[0-3]\d)\b", text)
    if iso_match:
        date_str = iso_match.group(1)
        year = int(date_str[:4])
        return date_str, year

    # Check for 4-digit Year (2010 to 2026)
    year_match = re.search(r"\b(20[12]\d)\b", text)
    if year_match:
        year = int(year_match.group(1))
        return str(year), year

    return None, None


def parse_web_search_result(
    result: Dict[str, Any],
    query: str,
    provider: str = "duckduckgo",
) -> Optional[ResearchSource]:
    """
    Converts a generic web search dictionary (title, href/url/link, snippet/body/content)
    into a standardized ResearchSource instance with provider tracking.
    """
    if not isinstance(result, dict):
        return None

    title = result.get("title")
    if not title or not isinstance(title, str) or not title.strip():
        return None
    clean_title = title.strip()

    url = result.get("href") or result.get("url") or result.get("link")
    if not url or not isinstance(url, str) or not url.strip():
        return None
    clean_url = url.strip()

    # Skip DuckDuckGo internal advertising redirects or empty URLs
    if "/y.js" in clean_url or clean_url.startswith("javascript:"):
        return None

    snippet = (
        result.get("body")
        or result.get("snippet")
        or result.get("content")
        or result.get("description")
        or ""
    )
    clean_snippet = snippet.strip() if isinstance(snippet, str) else ""

    # Attempt to extract approximate year/date from snippet
    pub_date, year = _extract_approximate_date(clean_snippet)

    # Relevant passages
    passages = [clean_snippet] if clean_snippet else []

    source_id = generate_source_id("web_source", clean_title, None, clean_url)

    return ResearchSource(
        source_id=source_id,
        title=clean_title,
        authors=[],  # Web snippets rarely contain full academic author lists
        publication_date=pub_date,
        year=year,
        url=clean_url,
        doi=None,
        source_type="web_source",
        abstract=clean_snippet if clean_snippet else None,
        relevant_passages=passages,
        venue=None,
        citation_count=None,
        open_access_pdf_url=clean_url if clean_url.lower().endswith(".pdf") else None,
        retrieved_from_query=query,
        source_provider=provider,
    )


# ==============================================================================
# DuckDuckGo Direct HTML Search
# ==============================================================================
def search_duckduckgo_html(
    query: str,
    limit: int = 4,
    client: Optional[httpx.Client] = None,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Direct HTTP POST search to DuckDuckGo HTML endpoint (https://html.duckduckgo.com/html/).
    Bypasses JavaScript bot detection and extracts unquoted clean URLs from the 'uddg' param.
    """
    clean_query = query.strip()
    if not clean_query:
        return [], None

    should_close = False
    if client is None:
        client = httpx.Client(
            headers=DEFAULT_HEADERS,
            timeout=12.0,
            follow_redirects=True,
        )
        should_close = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        response = client.post(
            DUCKDUCKGO_HTML_URL,
            data={"q": clean_query, "b": ""},
        )

        if response.status_code == 429 or response.status_code == 202:
            error_msg = f"DuckDuckGo HTML rate limit ({response.status_code}) for query '{clean_query}'"
            logger.warning(error_msg)
            return [], error_msg

        if response.status_code != 200:
            error_msg = f"DuckDuckGo HTML search returned HTTP {response.status_code} for query '{clean_query}'"
            logger.warning(error_msg)
            return [], error_msg

        html_text = response.text
        if not html_text:
            return [], None

        # Parse HTML results
        # Each organic result block begins with class containing 'result'
        blocks = re.split(r'<div[^>]*class="[^"]*\bresult\b[^"]*"', html_text)
        for block in blocks[1:]:
            # Find result__a link and title
            a_match = re.search(
                r'<a[^>]*class="[^"]*\bresult__a\b[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                block,
                re.DOTALL,
            )
            if not a_match:
                continue

            raw_href = a_match.group(1)
            raw_title = a_match.group(2)

            # Clean title
            clean_title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()

            # Clean URL: extract actual destination from 'uddg' query parameter
            if "uddg=" in raw_href:
                parsed_q = urllib.parse.parse_qs(urllib.parse.urlsplit(raw_href).query)
                dest = parsed_q.get("uddg", [raw_href])[0]
                clean_url = urllib.parse.unquote(dest).strip()
            else:
                clean_url = raw_href.strip()

            if clean_url.startswith("//"):
                clean_url = "https:" + clean_url

            # Find snippet
            snip_match = re.search(
                r'class="[^"]*\bresult__snippet\b[^"]*"[^>]*>(.*?)</a>',
                block,
                re.DOTALL,
            )
            if not snip_match:
                snip_match = re.search(
                    r'class="[^"]*\bresult__snippet\b[^"]*"[^>]*>(.*?)</(?:div|span|td)>',
                    block,
                    re.DOTALL,
                )
            raw_snippet = snip_match.group(1) if snip_match else ""
            clean_snippet = html.unescape(re.sub(r"<[^>]+>", "", raw_snippet)).strip()

            parsed_source = parse_web_search_result(
                {
                    "title": clean_title,
                    "url": clean_url,
                    "snippet": clean_snippet,
                },
                query=clean_query,
                provider="duckduckgo",
            )
            if parsed_source:
                sources.append(parsed_source)
                if len(sources) >= limit:
                    break

    except httpx.TimeoutException:
        error_msg = f"DuckDuckGo HTML search timed out for query '{clean_query}'"
        logger.warning(error_msg)
    except Exception as ex:
        error_msg = f"DuckDuckGo HTML search error for '{clean_query}': {str(ex)}"
        logger.warning(error_msg)
    finally:
        if should_close:
            client.close()

    return sources, error_msg


# ==============================================================================
# DuckDuckGo Library Fallback
# ==============================================================================
def search_duckduckgo_library(
    query: str,
    limit: int = 4,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Fallback web search using the installed duckduckgo_search or ddgs package.
    """
    clean_query = query.strip()
    if not clean_query:
        return [], None

    try:
        try:
            from ddgs import DDGS
        except ImportError:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                from duckduckgo_search import DDGS
    except ImportError:
        msg = "duckduckgo_search package is not available"
        return [], msg

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ddgs = DDGS()
            results = list(ddgs.text(clean_query, max_results=min(max(1, limit), 10)))

        for item in results:
            parsed = parse_web_search_result(item, clean_query, provider="duckduckgo")
            if parsed:
                sources.append(parsed)

    except Exception as ex:
        err_str = str(ex)
        error_msg = f"DuckDuckGo library error for query '{clean_query}': {err_str}"
        logger.warning(error_msg)

    return sources, error_msg


# ==============================================================================
# Optional External Web Providers (Tavily & Serper)
# ==============================================================================
def search_tavily(
    query: str,
    limit: int = 4,
    api_key: Optional[str] = None,
    client: Optional[httpx.Client] = None,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Optional external web search via Tavily API (https://tavily.com/).
    Activated automatically when TAVILY_API_KEY is configured in backend/.env.
    """
    key = api_key or get_tavily_api_key()
    if not key:
        return [], "Tavily API key not configured"

    clean_query = query.strip()
    if not clean_query:
        return [], None

    should_close = False
    if client is None:
        client = httpx.Client(timeout=10.0)
        should_close = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        payload = {
            "api_key": key,
            "query": clean_query,
            "max_results": min(max(1, limit), 10),
            "search_depth": "basic",
            "include_answer": False,
        }
        resp = client.post(TAVILY_SEARCH_URL, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("results", []):
                parsed = parse_web_search_result(
                    {
                        "title": item.get("title"),
                        "url": item.get("url"),
                        "snippet": item.get("content") or item.get("snippet", ""),
                    },
                    query=clean_query,
                    provider="tavily",
                )
                if parsed:
                    sources.append(parsed)
        else:
            error_msg = f"Tavily API returned HTTP {resp.status_code}"
    except Exception as ex:
        error_msg = f"Tavily search error: {str(ex)}"
    finally:
        if should_close:
            client.close()

    return sources, error_msg


def search_serper(
    query: str,
    limit: int = 4,
    api_key: Optional[str] = None,
    client: Optional[httpx.Client] = None,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Optional external web search via Serper (Google Search API, https://serper.dev/).
    Activated automatically when SERPER_API_KEY is configured in backend/.env.
    """
    key = api_key or get_serper_api_key()
    if not key:
        return [], "Serper API key not configured"

    clean_query = query.strip()
    if not clean_query:
        return [], None

    should_close = False
    if client is None:
        client = httpx.Client(timeout=10.0)
        should_close = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        headers = {
            "X-API-KEY": key,
            "Content-Type": "application/json",
        }
        payload = {
            "q": clean_query,
            "num": min(max(1, limit), 10),
        }
        resp = client.post(SERPER_SEARCH_URL, headers=headers, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("organic", []):
                parsed = parse_web_search_result(
                    {
                        "title": item.get("title"),
                        "url": item.get("link"),
                        "snippet": item.get("snippet", ""),
                    },
                    query=clean_query,
                    provider="serper",
                )
                if parsed:
                    sources.append(parsed)
        else:
            error_msg = f"Serper API returned HTTP {resp.status_code}"
    except Exception as ex:
        error_msg = f"Serper search error: {str(ex)}"
    finally:
        if should_close:
            client.close()

    return sources, error_msg


# ==============================================================================
# Multi-Provider Web Search Orchestration
# ==============================================================================
def search_web_multi_provider(
    query: str,
    limit: int = 4,
    client: Optional[httpx.Client] = None,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Tiered multi-provider general web search:
    1. If TAVILY_API_KEY configured -> Use Tavily
    2. If SERPER_API_KEY configured -> Use Serper
    3. Default -> Direct DuckDuckGo HTML search
    4. Fallback -> DuckDuckGo library search
    """
    # 1. Check Tavily
    if get_tavily_api_key():
        sources, err = search_tavily(query, limit, client=client)
        if sources:
            return sources, None
        logger.info(f"Tavily search yielded 0 or error ({err}); falling back to standard web.")

    # 2. Check Serper
    if get_serper_api_key():
        sources, err = search_serper(query, limit, client=client)
        if sources:
            return sources, None
        logger.info(f"Serper search yielded 0 or error ({err}); falling back to standard web.")

    # 3. Direct DuckDuckGo HTML
    sources, err = search_duckduckgo_html(query, limit, client=client)
    if sources:
        return sources, None

    # 4. DuckDuckGo library fallback
    logger.info("DuckDuckGo HTML search returned 0 results; trying library fallback...")
    lib_sources, lib_err = search_duckduckgo_library(query, limit)
    if lib_sources:
        return lib_sources, None

    # If all failed, return the most informative error
    primary_err = err or lib_err or "Web search returned no results"
    return [], primary_err


# Backward compatibility alias
search_duckduckgo = search_web_multi_provider


def retrieve_web_sources_for_plan(
    queries: List[str],
    keywords: List[str],
    limit_per_query: int = 4,
    max_total_sources: int = 10,
    custom_search_fn: Optional[
        Callable[[str, int], Tuple[List[ResearchSource], Optional[str]]]
    ] = None,
    client: Optional[httpx.Client] = None,
) -> Tuple[List[ResearchSource], List[str], List[str]]:
    """
    Executes general web searches across queries derived from the Stage 1 plan.
    Supports dependency injection via custom_search_fn for deterministic offline unit testing.

    Returns:
        (sources_list, errors_list, warnings_list)
    """
    all_sources: List[ResearchSource] = []
    errors: List[str] = []
    warnings: List[str] = []

    def _default_search(q: str, lim: int) -> Tuple[List[ResearchSource], Optional[str]]:
        return search_web_multi_provider(q, lim, client=client)

    search_fn = custom_search_fn if custom_search_fn is not None else _default_search

    # Select top 2 queries for web search to avoid rate limits
    target_queries: List[str] = []
    for q in queries:
        if q and q.strip() and q.strip() not in target_queries:
            target_queries.append(q.strip())
            if len(target_queries) >= 2:
                break

    if not target_queries and keywords:
        target_queries.append(" ".join(keywords[:3]))

    for q in target_queries:
        sources, err = search_fn(q, limit_per_query)
        if err:
            if "rate limit" in err.lower() or "ratelimit" in err.lower() or "429" in err or "202" in err:
                warnings.append(err)
            else:
                errors.append(err)
        elif sources:
            all_sources.extend(sources)

        if len(all_sources) >= max_total_sources:
            break

    return all_sources, errors, warnings
