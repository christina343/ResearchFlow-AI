from typing import List, Optional
from pydantic import BaseModel, Field


class SourceCitation(BaseModel):
    """
    Structured citation reference grounding a synthesis finding or insight
    in a genuine Stage 2 retrieved source.
    """

    source_id: str = Field(
        ...,
        description="Deterministic source identifier matching Stage 2 collection",
    )
    title: str = Field(
        ...,
        description="Title of the cited academic paper or web source",
    )
    url: Optional[str] = Field(
        default=None,
        description="Canonical URL or DOI link for the source",
    )
    doi: Optional[str] = Field(
        default=None,
        description="Digital Object Identifier if available",
    )
    authors: List[str] = Field(
        default_factory=list,
        description="Author names for the cited source",
    )
    year: Optional[int] = Field(
        default=None,
        description="Publication year",
    )
    source_type: str = Field(
        default="academic_paper",
        description="'academic_paper' or 'web_source'",
    )


class SynthesisFinding(BaseModel):
    """
    A core empirical finding synthesized across retrieved literature.
    """

    id: str = Field(
        ...,
        description="Identifier (e.g. 'finding-1', 'finding-2')",
    )
    title: str = Field(
        ...,
        description="Concise headline for this finding",
    )
    finding: str = Field(
        ...,
        description="Detailed substantive summary of the empirical finding",
    )
    confidence: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Confidence level grounded in evidence (0.0 to 1.0)",
    )
    supporting_sources: List[SourceCitation] = Field(
        default_factory=list,
        description="List of sources supporting this finding",
    )
    related_claim_ids: List[str] = Field(
        default_factory=list,
        description="Associated Stage 3 claim identifiers (e.g. ['claim-1'])",
    )


class CommonPattern(BaseModel):
    """
    A recurrent theme or pattern observed across multiple independent sources.
    """

    id: str = Field(
        ...,
        description="Identifier (e.g. 'pattern-1')",
    )
    theme: str = Field(
        ...,
        description="Theme name (e.g. 'Task-Biased Automation Shift')",
    )
    description: str = Field(
        ...,
        description="Synthesis of how multiple sources corroborate this pattern",
    )
    affected_sectors_or_domains: List[str] = Field(
        default_factory=list,
        description="Sectors or disciplines prominently exhibiting this pattern",
    )
    sources: List[SourceCitation] = Field(
        default_factory=list,
        description="Corroborating sources exhibiting this pattern",
    )


class ConflictingFinding(BaseModel):
    """
    An area where retrieved sources report divergent empirical conclusions or trade-offs.
    """

    id: str = Field(
        ...,
        description="Identifier (e.g. 'conflict-1')",
    )
    topic_or_metric: str = Field(
        ...,
        description="The subject of disagreement or divergent magnitude",
    )
    perspective_a: str = Field(
        ...,
        description="First viewpoint or empirical outcome reported in the literature",
    )
    perspective_a_sources: List[SourceCitation] = Field(
        default_factory=list,
        description="Sources supporting perspective A",
    )
    perspective_b: str = Field(
        ...,
        description="Conflicting viewpoint or divergent outcome reported",
    )
    perspective_b_sources: List[SourceCitation] = Field(
        default_factory=list,
        description="Sources supporting perspective B",
    )
    explanation_or_tradeoff: str = Field(
        ...,
        description="Underlying methodological, sectoral, or contextual drivers of the conflict",
    )
    resolution_or_consensus: str = Field(
        default="",
        description="Current literature consensus or open debate status",
    )


class ResearchGap(BaseModel):
    """
    An area insufficiently addressed, under-studied, or lacking empirical consensus.
    """

    id: str = Field(
        ...,
        description="Identifier (e.g. 'gap-1')",
    )
    gap_title: str = Field(
        ...,
        description="Title of the unaddressed area or limitation",
    )
    description: str = Field(
        ...,
        description="Why current literature or empirical data is insufficient",
    )
    severity_or_importance: str = Field(
        default="High",
        description="'High', 'Medium', or 'Emerging'",
    )
    suggested_methodology_or_data: Optional[str] = Field(
        default=None,
        description="Recommended empirical approach or dataset to address the gap",
    )
    associated_sources: List[SourceCitation] = Field(
        default_factory=list,
        description="Sources highlighting or exhibiting this limitation",
    )


class KeyInsight(BaseModel):
    """
    A high-level scholarly insight addressing a specific Stage 1 research question.
    """

    id: str = Field(
        ...,
        description="Identifier (e.g. 'insight-1')",
    )
    target_research_question: str = Field(
        ...,
        description="Exact Stage 1 research question being addressed",
    )
    insight: str = Field(
        ...,
        description="Synthesized analytical answer and core takeaway",
    )
    synthesis_rationale: str = Field(
        ...,
        description="Evidence-backed reasoning incorporating Stage 3 claim verifications",
    )
    evidence_strength: str = Field(
        default="Moderate",
        description="'High', 'Moderate', 'Preliminary', 'Low', or 'Insufficient'",
    )
    citations: List[SourceCitation] = Field(
        default_factory=list,
        description="Citations supporting this insight",
    )
    related_claim_ids: List[str] = Field(
        default_factory=list,
        description="Associated Stage 3 claim identifiers (e.g. ['claim-1'])",
    )


class SynthesisResult(BaseModel):
    """
    Complete output package produced by the Stage 4 Synthesis & Insights Agent.
    """

    research_topic: str = Field(
        ...,
        description="The research topic being synthesized",
    )
    executive_summary: str = Field(
        default="",
        description="Structured synthesis executive overview",
    )
    main_findings: List[SynthesisFinding] = Field(
        default_factory=list,
        description="Key empirical findings extracted from the literature",
    )
    common_patterns: List[CommonPattern] = Field(
        default_factory=list,
        description="Recurring cross-source themes and patterns",
    )
    conflicting_findings: List[ConflictingFinding] = Field(
        default_factory=list,
        description="Documented empirical disagreements and trade-offs",
    )
    research_gaps: List[ResearchGap] = Field(
        default_factory=list,
        description="Identified open limitations and under-studied areas",
    )
    key_insights: List[KeyInsight] = Field(
        default_factory=list,
        description="Insights directly answering Stage 1 research questions",
    )
    synthesis_status: str = Field(
        default="completed",
        description="'completed', 'partial', 'empty', 'failed', or 'blocked'",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-fatal diagnostic notes or evidence cautions",
    )
