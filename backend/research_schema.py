from typing import List, Optional
from pydantic import BaseModel, Field


class ResearchSource(BaseModel):
    """
    Unified 15-field data structure for both academic papers and web sources
    collected during Stage 2 Web Research (13 core source metadata attributes,
    query attribution, and relevance scoring).
    """

    source_id: str = Field(
        ...,
        description="Unique deterministic identifier (hash or service-provided ID)",
    )
    title: str = Field(
        ...,
        description="Title of the paper or web publication",
    )
    authors: List[str] = Field(
        default_factory=list,
        description="List of author names",
    )
    publication_date: Optional[str] = Field(
        default=None,
        description="Full publication date string (YYYY-MM-DD or formatted)",
    )
    year: Optional[int] = Field(
        default=None,
        description="Publication calendar year",
    )
    url: Optional[str] = Field(
        default=None,
        description="Canonical or accessible web URL",
    )
    doi: Optional[str] = Field(
        default=None,
        description="Digital Object Identifier (DOI) if available",
    )
    source_type: str = Field(
        default="academic_paper",
        description="'academic_paper' or 'web_source'",
    )
    abstract: Optional[str] = Field(
        default=None,
        description="Scholarly abstract or comprehensive synopsis",
    )
    relevant_passages: List[str] = Field(
        default_factory=list,
        description="Extracted key passages, snippets, or findings",
    )
    venue: Optional[str] = Field(
        default=None,
        description="Journal, conference proceedings, or publisher venue",
    )
    citation_count: Optional[int] = Field(
        default=None,
        description="Total citation count recorded by academic graph",
    )
    open_access_pdf_url: Optional[str] = Field(
        default=None,
        description="Direct download URL for open-access PDF if available",
    )
    retrieved_from_query: str = Field(
        default="",
        description="The research query or keyword that retrieved this source",
    )
    relevance_score: Optional[float] = Field(
        default=None,
        description="Calculated relevance score against research topic and questions (0.0 to 1.0)",
    )
    source_provider: Optional[str] = Field(
        default=None,
        description="Originating provider (e.g. 'semantic_scholar', 'openalex', 'crossref', 'duckduckgo')",
    )



class ResearchCollection(BaseModel):
    """
    Structured collection aggregating all retrieved, deduplicated, and ranked
    academic literature and web sources for the current research investigation.
    """

    research_topic: str = Field(
        ...,
        description="The original topic or question being investigated",
    )
    academic_papers: List[ResearchSource] = Field(
        default_factory=list,
        description="Ranked list of academic research papers",
    )
    web_sources: List[ResearchSource] = Field(
        default_factory=list,
        description="Ranked list of authoritative general web sources",
    )
    all_sources: List[ResearchSource] = Field(
        default_factory=list,
        description="Complete list of unique deduplicated sources",
    )
    total_retrieved: int = Field(
        default=0,
        description="Total raw sources retrieved across all queries before deduplication",
    )
    unique_sources: int = Field(
        default=0,
        description="Count of unique sources remaining after multi-attribute deduplication",
    )
    academic_retrieval_status: str = Field(
        default="pending",
        description="Status of academic retrieval: pending, completed, partial, empty, or failed",
    )
    web_search_status: str = Field(
        default="pending",
        description="Status of web search: pending, completed, partial, empty, unavailable, or failed",
    )
    search_queries_used: List[str] = Field(
        default_factory=list,
        description="List of academic and web queries executed",
    )
    academic_providers_used: List[str] = Field(
        default_factory=list,
        description="List of academic search providers queried (e.g. semantic_scholar, openalex, crossref)",
    )

    errors: List[str] = Field(
        default_factory=list,
        description="Non-fatal warning or error messages encountered during retrieval",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Informational diagnostics (e.g. rate limit encountered, web search fallback)",
    )
