from typing import List, Optional
from pydantic import BaseModel, Field


class ReportReference(BaseModel):
    """
    Bibliographic reference grounding a section or claim in a genuine Stage 2 source.
    """

    source_id: str = Field(
        ...,
        description="Deterministic source identifier matching Stage 2 collection",
    )
    title: str = Field(
        ...,
        description="Genuine title of the academic publication or web source",
    )
    authors: List[str] = Field(
        default_factory=list,
        description="List of authors",
    )
    year: Optional[int] = Field(
        default=None,
        description="Publication year",
    )
    venue: Optional[str] = Field(
        default=None,
        description="Journal, conference, or publishing organization",
    )
    url: Optional[str] = Field(
        default=None,
        description="Canonical URL or DOI link",
    )
    doi: Optional[str] = Field(
        default=None,
        description="Digital Object Identifier if available",
    )
    source_type: str = Field(
        default="academic_paper",
        description="'academic_paper' or 'web_source'",
    )
    citation_text: str = Field(
        default="",
        description="Formatted APA/academic style citation entry",
    )


class ResearchReport(BaseModel):
    """
    Comprehensive publication-grade academic research report produced by the
    Stage 5 Report Generation Agent in ResearchFlow AI.
    """

    research_topic: str = Field(
        ...,
        description="The primary research inquiry investigated",
    )
    report_title: str = Field(
        ...,
        description="Professional academic title of the research report",
    )
    executive_summary: str = Field(
        ...,
        description="Cohesive executive summary of core scholarly consensus, debate, and outcomes",
    )
    objectives_and_questions: str = Field(
        ...,
        description="Formal statement of research objectives and research questions",
    )
    methodology: str = Field(
        ...,
        description="Automated multi-agent investigative methodology and analytical workflow",
    )
    literature_review: str = Field(
        ...,
        description="Synthesized review of retrieved academic and authoritative literature",
    )
    verified_findings: str = Field(
        ...,
        description="Detailed Stage 3 claim verification analysis (Supported, Contradicted, Uncertain)",
    )
    synthesis_and_key_insights: str = Field(
        ...,
        description="Cross-study analytical insights directly answering the research questions",
    )
    conflicting_evidence: str = Field(
        ...,
        description="Detailed comparative analysis of empirical divergence, tensions, and trade-offs",
    )
    research_gaps: str = Field(
        ...,
        description="Identified unexplored areas, empirical limitations, and future research directions",
    )
    limitations: str = Field(
        ...,
        description="Methodological boundaries, sample constraints, and evidence cautions",
    )
    conclusion: str = Field(
        ...,
        description="Scholarly conclusion answering the primary investigation objective",
    )
    references: List[ReportReference] = Field(
        default_factory=list,
        description="Exhaustive list of verified source references with canonical links",
    )
    markdown_content: str = Field(
        default="",
        description="Complete compiled Markdown document ready for export and supervisor review",
    )
    report_status: str = Field(
        default="completed",
        description="'completed', 'partial', 'blocked', 'empty', or 'failed'",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-fatal warnings or diagnostic notices",
    )
