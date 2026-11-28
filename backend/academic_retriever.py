import html
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from backend.config import (
    get_academic_contact_email,
    get_openalex_api_key,
    get_semantic_scholar_api_key,
)
from backend.research_schema import ResearchSource
from backend.source_processor import deduplicate_sources, generate_source_id

logger = logging.getLogger("researchflow.academic")

SEMANTIC_SCHOLAR_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_WORKS_URL = "https://api.openalex.org/works"
CROSSREF_WORKS_URL = "https://api.crossref.org/works"

DEFAULT_S2_FIELDS = "paperId,title,authors,year,publicationDate,abstract,url,venue,citationCount,openAccessPdf,externalIds"


# ==============================================================================
# Semantic Scholar Parser & Search
# ==============================================================================
def parse_semantic_scholar_paper(paper: Dict[str, Any], query: str) -> Optional[ResearchSource]:
    """
    Safely parses a single Semantic Scholar API paper record into a standardized ResearchSource.
    """
    if not isinstance(paper, dict):
        return None

    title = paper.get("title")
    if not title or not isinstance(title, str) or not title.strip():
        return None
    clean_title = title.strip()

    raw_authors = paper.get("authors") or []
    authors: List[str] = []
    if isinstance(raw_authors, list):
        for a in raw_authors:
            if isinstance(a, dict) and a.get("name"):
                authors.append(str(a["name"]).strip())
            elif isinstance(a, str) and a.strip():
                authors.append(a.strip())

    pub_date = paper.get("publicationDate")
    pub_date = pub_date.strip() if pub_date and isinstance(pub_date, str) else None

    year = paper.get("year")
    if year is not None:
        try:
            year = int(year)
        except (ValueError, TypeError):
            year = None

    if year is None and pub_date and len(pub_date) >= 4 and pub_date[:4].isdigit():
        year = int(pub_date[:4])

    external_ids = paper.get("externalIds") or {}
    doi: Optional[str] = None
    if isinstance(external_ids, dict):
        raw_doi = external_ids.get("DOI")
        if raw_doi and isinstance(raw_doi, str) and raw_doi.strip():
            doi = raw_doi.strip()

    paper_id = paper.get("paperId")
    url = paper.get("url")
    if not url:
        if doi:
            url = f"https://doi.org/{doi}"
        elif paper_id:
            url = f"https://www.semanticscholar.org/paper/{paper_id}"

    abstract = paper.get("abstract")
    abstract = abstract.strip() if abstract and isinstance(abstract, str) else None

    passages: List[str] = []
    if abstract:
        passages.append(abstract[:400] + ("..." if len(abstract) > 400 else ""))

    venue = paper.get("venue")
    venue = venue.strip() if venue and isinstance(venue, str) else None

    citation_count = paper.get("citationCount")
    if citation_count is not None:
        try:
            citation_count = int(citation_count)
        except (ValueError, TypeError):
            citation_count = None

    open_access_pdf_url: Optional[str] = None
    oa_pdf = paper.get("openAccessPdf")
    if isinstance(oa_pdf, dict):
        raw_pdf_url = oa_pdf.get("url")
        if raw_pdf_url and isinstance(raw_pdf_url, str) and raw_pdf_url.strip():
            open_access_pdf_url = raw_pdf_url.strip()

    source_id = generate_source_id("academic_paper", clean_title, doi, url)

    return ResearchSource(
        source_id=source_id,
        title=clean_title,
        authors=authors,
        publication_date=pub_date,
        year=year,
        url=url,
        doi=doi,
        source_type="academic_paper",
        abstract=abstract,
        relevant_passages=passages,
        venue=venue,
        citation_count=citation_count,
        open_access_pdf_url=open_access_pdf_url,
        retrieved_from_query=query,
        source_provider="semantic_scholar",
    )


def search_semantic_scholar(
    query: str,
    limit: int = 5,
    api_key: Optional[str] = None,
    client: Optional[httpx.Client] = None,
    max_retries: int = 2,
    timeout_seconds: float = 10.0,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Executes a scholarly search against the Semantic Scholar Academic Graph API.
    """
    clean_query = query.strip()
    if not clean_query:
        return [], None

    resolved_key = api_key if api_key is not None else get_semantic_scholar_api_key()

    headers = {
        "User-Agent": "ResearchFlowAI/1.0 (academic-multi-agent-research-assistant)",
        "Accept": "application/json",
    }
    if resolved_key:
        headers["x-api-key"] = resolved_key

    params = {
        "query": clean_query,
        "limit": min(max(1, limit), 20),
        "fields": DEFAULT_S2_FIELDS,
    }

    close_client = False
    if client is None:
        client = httpx.Client(timeout=timeout_seconds)
        close_client = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        for attempt in range(max_retries + 1):
            try:
                response = client.get(
                    SEMANTIC_SCHOLAR_SEARCH_URL,
                    params=params,
                    headers=headers,
                )

                if response.status_code == 200:
                    payload = response.json()
                    raw_papers = payload.get("data", [])
                    if not raw_papers:
                        return [], None

                    for p in raw_papers:
                        parsed = parse_semantic_scholar_paper(p, clean_query)
                        if parsed:
                            sources.append(parsed)

                    logger.info(f"Semantic Scholar successfully retrieved {len(sources)} papers for '{clean_query}'.")
                    return sources, None

                elif response.status_code == 429:
                    retry_after_hdr = response.headers.get("Retry-After") or response.headers.get("retry-after")
                    retry_seconds: Optional[float] = None
                    if retry_after_hdr:
                        try:
                            retry_seconds = float(retry_after_hdr)
                        except (ValueError, TypeError):
                            retry_seconds = None

                    if attempt < max_retries:
                        sleep_time = min(max(retry_seconds or 2.0 * (2 ** attempt), 1.2), 12.0)
                        logger.warning(
                            f"Semantic Scholar rate limit (429) for '{clean_query}'. "
                            f"Backing off for {sleep_time:.1f}s before attempt {attempt+1}/{max_retries}..."
                        )
                        time.sleep(sleep_time)
                        continue
                    else:
                        error_msg = f"Semantic Scholar rate limit (429) reached for query '{clean_query}'."
                        logger.warning(error_msg)
                        return [], error_msg

                elif response.status_code in (400, 404):
                    return [], None

                else:
                    error_msg = f"Semantic Scholar returned HTTP {response.status_code}: {response.text[:100]}"
                    logger.warning(error_msg)
                    return [], error_msg

            except httpx.TimeoutException:
                if attempt < max_retries:
                    time.sleep(1.2)
                    continue
                error_msg = f"Semantic Scholar timed out after {timeout_seconds}s for query '{clean_query}'."
                return [], error_msg

            except httpx.NetworkError as net_err:
                error_msg = f"Network error connecting to Semantic Scholar: {net_err}"
                return [], error_msg

            except Exception as ex:
                error_msg = f"Unexpected Semantic Scholar error: {ex}"
                return [], error_msg

    finally:
        if close_client:
            client.close()

    return sources, error_msg


# ==============================================================================
# OpenAlex Parser & Search (Fallback 1)
# ==============================================================================
def reconstruct_openalex_abstract(inverted_index: Optional[Dict[str, List[int]]]) -> Optional[str]:
    """
    Reconstructs full linear abstract text from OpenAlex's abstract_inverted_index.
    """
    if not inverted_index or not isinstance(inverted_index, dict):
        return None
    try:
        words_with_pos: List[Tuple[int, str]] = []
        for word, positions in inverted_index.items():
            for p in positions:
                words_with_pos.append((p, word))
        words_with_pos.sort(key=lambda x: x[0])
        return " ".join(w[1] for w in words_with_pos).strip()
    except Exception:
        return None


def parse_openalex_work(work: Dict[str, Any], query: str) -> Optional[ResearchSource]:
    """
    Parses an OpenAlex work object into a standardized ResearchSource.
    """
    if not isinstance(work, dict):
        return None

    title = work.get("title") or work.get("display_name")
    if not title or not isinstance(title, str) or not title.strip():
        return None
    clean_title = title.strip()

    # Extract authors
    authors: List[str] = []
    authorships = work.get("authorships") or []
    if isinstance(authorships, list):
        for auth_entry in authorships:
            if isinstance(auth_entry, dict):
                author_obj = auth_entry.get("author") or {}
                name = author_obj.get("display_name")
                if name and isinstance(name, str) and name.strip():
                    authors.append(name.strip())

    pub_date = work.get("publication_date")
    year = work.get("publication_year")
    if year is not None:
        try:
            year = int(year)
        except (ValueError, TypeError):
            year = None

    doi = work.get("doi")
    if doi and isinstance(doi, str):
        doi = doi.strip()
    else:
        doi = None

    # Canonical URL
    primary_loc = work.get("primary_location") or {}
    url = doi or primary_loc.get("landing_page_url") or work.get("id")

    # Venue / Source journal
    source_obj = primary_loc.get("source") or {}
    venue = source_obj.get("display_name") if isinstance(source_obj, dict) else None

    # Citation count
    citation_count = work.get("cited_by_count")
    if citation_count is not None:
        try:
            citation_count = int(citation_count)
        except (ValueError, TypeError):
            citation_count = None

    # Open access PDF
    oa_info = work.get("open_access") or {}
    open_access_pdf_url = oa_info.get("oa_url") if isinstance(oa_info, dict) else None

    # Reconstruct abstract
    abstract = reconstruct_openalex_abstract(work.get("abstract_inverted_index"))

    passages: List[str] = []
    if abstract:
        passages.append(abstract[:400] + ("..." if len(abstract) > 400 else ""))

    source_id = generate_source_id("academic_paper", clean_title, doi, url)

    return ResearchSource(
        source_id=source_id,
        title=clean_title,
        authors=authors,
        publication_date=pub_date,
        year=year,
        url=url,
        doi=doi,
        source_type="academic_paper",
        abstract=abstract,
        relevant_passages=passages,
        venue=venue,
        citation_count=citation_count,
        open_access_pdf_url=open_access_pdf_url,
        retrieved_from_query=query,
        source_provider="openalex",
    )


def search_openalex(
    query: str,
    limit: int = 5,
    email: Optional[str] = None,
    api_key: Optional[str] = None,
    client: Optional[httpx.Client] = None,
    timeout_seconds: float = 10.0,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Executes an academic search against OpenAlex API works endpoint.
    """
    clean_query = query.strip()
    if not clean_query:
        return [], None

    contact_email = email or get_academic_contact_email()
    resolved_key = api_key or get_openalex_api_key()

    headers = {
        "User-Agent": f"ResearchFlowAI/1.0 (mailto:{contact_email})",
        "Accept": "application/json",
    }
    params: Dict[str, Any] = {
        "search": clean_query,
        "per_page": min(max(1, limit), 20),
        "sort": "relevance_score:desc",
    }
    if resolved_key:
        params["api_key"] = resolved_key

    close_client = False
    if client is None:
        client = httpx.Client(timeout=timeout_seconds)
        close_client = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        response = client.get(OPENALEX_WORKS_URL, params=params, headers=headers)
        if response.status_code == 200:
            payload = response.json()
            results = payload.get("results", [])
            for w in results:
                parsed = parse_openalex_work(w, clean_query)
                if parsed:
                    sources.append(parsed)
            logger.info(f"OpenAlex successfully retrieved {len(sources)} papers for '{clean_query}'.")
            return sources, None
        elif response.status_code == 429:
            error_msg = f"OpenAlex rate limit (429) for '{clean_query}'."
            logger.warning(error_msg)
            return [], error_msg
        else:
            error_msg = f"OpenAlex returned HTTP {response.status_code}: {response.text[:100]}"
            logger.warning(error_msg)
            return [], error_msg
    except Exception as ex:
        error_msg = f"OpenAlex error: {ex}"
        logger.warning(error_msg)
        return [], error_msg
    finally:
        if close_client:
            client.close()


# ==============================================================================
# Crossref Parser & Search (Fallback 2)
# ==============================================================================
def parse_crossref_item(item: Dict[str, Any], query: str) -> Optional[ResearchSource]:
    """
    Parses a Crossref metadata work item into a standardized ResearchSource.
    """
    if not isinstance(item, dict):
        return None

    raw_titles = item.get("title") or []
    if isinstance(raw_titles, list) and raw_titles:
        title = raw_titles[0]
    elif isinstance(raw_titles, str):
        title = raw_titles
    else:
        return None

    if not title or not title.strip():
        return None
    # Unescape HTML entities (e.g. &amp; &lt;)
    clean_title = html.unescape(title).strip()

    # Extract authors
    authors: List[str] = []
    author_list = item.get("author") or []
    if isinstance(author_list, list):
        for a in author_list:
            if isinstance(a, dict):
                given = a.get("given", "").strip()
                family = a.get("family", "").strip()
                full = f"{given} {family}".strip()
                if full:
                    authors.append(full)

    # Date and year
    year: Optional[int] = None
    pub_date: Optional[str] = None
    pub_obj = (
        item.get("published-print")
        or item.get("published-online")
        or item.get("published")
        or item.get("issued")
        or {}
    )
    date_parts = pub_obj.get("date-parts", [[]])
    if date_parts and date_parts[0]:
        try:
            year = int(date_parts[0][0])
            if len(date_parts[0]) >= 3:
                pub_date = f"{year:04d}-{date_parts[0][1]:02d}-{date_parts[0][2]:02d}"
            elif len(date_parts[0]) >= 2:
                pub_date = f"{year:04d}-{date_parts[0][1]:02d}"
            else:
                pub_date = str(year)
        except (ValueError, TypeError, IndexError):
            pass

    doi = item.get("DOI")
    doi = doi.strip() if doi and isinstance(doi, str) else None
    url = item.get("URL") or (f"https://doi.org/{doi}" if doi else None)

    # Venue
    container = item.get("container-title") or []
    venue = container[0].strip() if isinstance(container, list) and container else None

    # Citation count
    citation_count = item.get("is-referenced-by-count")
    if citation_count is not None:
        try:
            citation_count = int(citation_count)
        except (ValueError, TypeError):
            citation_count = None

    # Abstract (Crossref sometimes provides JATS XML format)
    abstract: Optional[str] = None
    raw_abs = item.get("abstract")
    if raw_abs and isinstance(raw_abs, str):
        # Strip JATS XML tags
        clean_abs = re.sub(r"<[^>]+>", "", raw_abs).strip()
        if clean_abs:
            abstract = html.unescape(clean_abs)

    passages: List[str] = []
    if abstract:
        passages.append(abstract[:400] + ("..." if len(abstract) > 400 else ""))

    # Open access PDF link
    open_access_pdf_url: Optional[str] = None
    links = item.get("link") or []
    if isinstance(links, list):
        for lnk in links:
            if isinstance(lnk, dict) and lnk.get("content-type") == "application/pdf":
                open_access_pdf_url = lnk.get("URL")
                break

    source_id = generate_source_id("academic_paper", clean_title, doi, url)

    return ResearchSource(
        source_id=source_id,
        title=clean_title,
        authors=authors,
        publication_date=pub_date,
        year=year,
        url=url,
        doi=doi,
        source_type="academic_paper",
        abstract=abstract,
        relevant_passages=passages,
        venue=venue,
        citation_count=citation_count,
        open_access_pdf_url=open_access_pdf_url,
        retrieved_from_query=query,
        source_provider="crossref",
    )


def search_crossref(
    query: str,
    limit: int = 5,
    email: Optional[str] = None,
    client: Optional[httpx.Client] = None,
    timeout_seconds: float = 10.0,
) -> Tuple[List[ResearchSource], Optional[str]]:
    """
    Executes an academic search against Crossref API works endpoint.
    """
    clean_query = query.strip()
    if not clean_query:
        return [], None

    contact_email = email or get_academic_contact_email()
    headers = {
        "User-Agent": f"ResearchFlowAI/1.0 (mailto:{contact_email})",
        "Accept": "application/json",
    }
    params: Dict[str, Any] = {
        "query": clean_query,
        "rows": min(max(1, limit), 20),
        "mailto": contact_email,
    }

    close_client = False
    if client is None:
        client = httpx.Client(timeout=timeout_seconds)
        close_client = True

    sources: List[ResearchSource] = []
    error_msg: Optional[str] = None

    try:
        response = client.get(CROSSREF_WORKS_URL, params=params, headers=headers)
        if response.status_code == 200:
            payload = response.json()
            items = payload.get("message", {}).get("items", [])
            for itm in items:
                parsed = parse_crossref_item(itm, clean_query)
                if parsed:
                    sources.append(parsed)
            logger.info(f"Crossref successfully retrieved {len(sources)} papers for '{clean_query}'.")
            return sources, None
        else:
            error_msg = f"Crossref returned HTTP {response.status_code}: {response.text[:100]}"
            logger.warning(error_msg)
            return [], error_msg
    except Exception as ex:
        error_msg = f"Crossref error: {ex}"
        logger.warning(error_msg)
        return [], error_msg
    finally:
        if close_client:
            client.close()


# ==============================================================================
# Multi-Provider Orchestrator with Intelligent Tiered Fallback
# ==============================================================================
def retrieve_academic_papers_for_plan(
    queries: List[str],
    keywords: List[str],
    limit_per_query: int = 4,
    max_total_papers: int = 15,
    min_sufficient_papers: int = 3,
    api_key: Optional[str] = None,
    client: Optional[httpx.Client] = None,
    inter_query_delay: float = 1.3,
) -> Tuple[List[ResearchSource], List[str], List[str], List[str]]:
    """
    Executes academic literature discovery across multiple providers with tiered fallback:
      1. Semantic Scholar (Primary)
      2. OpenAlex (First Fallback if Semantic Scholar throttles or returns insufficient papers)
      3. Crossref (Second Fallback if still insufficient)

    Preserves all successfully retrieved papers across providers and deduplicates cleanly.

    Returns:
        (papers_list, errors_list, warnings_list, providers_queried)
    """
    all_papers: List[ResearchSource] = []
    errors: List[str] = []
    warnings: List[str] = []
    providers_used: List[str] = []

    # Prepare prioritized queries
    query_queue: List[str] = []
    for q in queries:
        if q and q.strip() and q.strip() not in query_queue:
            query_queue.append(q.strip())

    if len(query_queue) < 3:
        for kw in keywords:
            if kw and kw.strip() and kw.strip() not in query_queue:
                query_queue.append(kw.strip())

    active_queries = query_queue[:3]

    # --------------------------------------------------------------------------
    # Tier 1: Semantic Scholar (Primary)
    # --------------------------------------------------------------------------
    providers_used.append("semantic_scholar")
    s2_success = False

    for idx, q in enumerate(active_queries):
        if idx > 0 and not api_key and not get_semantic_scholar_api_key():
            time.sleep(inter_query_delay)

        papers, err = search_semantic_scholar(
            query=q,
            limit=limit_per_query,
            api_key=api_key,
            client=client,
        )

        if err:
            warnings.append(f"Semantic Scholar [{q}]: {err}")
        elif papers:
            all_papers.extend(papers)
            s2_success = True

        if len(all_papers) >= max_total_papers:
            break

    # Deduplicate after Tier 1
    all_papers = deduplicate_sources(all_papers)

    # If Semantic Scholar produced sufficient papers, return immediately!
    if len(all_papers) >= min_sufficient_papers:
        logger.info(f"Semantic Scholar provided {len(all_papers)} papers (>= {min_sufficient_papers}). No fallback needed.")
        return all_papers, errors, warnings, providers_used

    # --------------------------------------------------------------------------
    # Tier 2: OpenAlex (Fallback 1)
    # --------------------------------------------------------------------------
    logger.info(
        f"Semantic Scholar yielded {len(all_papers)} papers (< {min_sufficient_papers}). "
        f"Activating Fallback 1: OpenAlex..."
    )
    providers_used.append("openalex")

    for q in active_queries:
        openalex_papers, err = search_openalex(
            query=q,
            limit=limit_per_query,
            client=client,
        )
        if err:
            warnings.append(f"OpenAlex [{q}]: {err}")
        elif openalex_papers:
            all_papers.extend(openalex_papers)

        all_papers = deduplicate_sources(all_papers)
        if len(all_papers) >= max_total_papers:
            break

    if len(all_papers) >= min_sufficient_papers:
        logger.info(f"OpenAlex fallback satisfied target: {len(all_papers)} papers. Returning.")
        return all_papers, errors, warnings, providers_used

    # --------------------------------------------------------------------------
    # Tier 3: Crossref (Fallback 2)
    # --------------------------------------------------------------------------
    logger.info(
        f"Current papers count is {len(all_papers)} (< {min_sufficient_papers}). "
        f"Activating Fallback 2: Crossref..."
    )
    providers_used.append("crossref")

    for q in active_queries:
        crossref_papers, err = search_crossref(
            query=q,
            limit=limit_per_query,
            client=client,
        )
        if err:
            warnings.append(f"Crossref [{q}]: {err}")
        elif crossref_papers:
            all_papers.extend(crossref_papers)

        all_papers = deduplicate_sources(all_papers)
        if len(all_papers) >= max_total_papers:
            break

    return all_papers, errors, warnings, providers_used
