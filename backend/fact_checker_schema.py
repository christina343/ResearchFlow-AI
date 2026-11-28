from typing import List, Optional
from pydantic import BaseModel, Field


class ClaimEvidence(BaseModel):
    """
    Evidence citation grounding a factual claim in an empirical source.
    """

    source_id: str = Field(
        ...,
        description="Deterministic identifier of the source providing this evidence",
    )
    source_title: str = Field(
        ...,
        description="Title of the citing source",
    )
    source_url: Optional[str] = Field(
        default=None,
        description="Canonical URL or DOI link for the source",
    )
    source_type: str = Field(
        default="academic_paper",
        description="'academic_paper' or 'web_source'",
    )
    snippet: str = Field(
        ...,
        description="Direct excerpt, key passage, or empirical finding from the source",
    )
    stance: str = Field(
        default="SUPPORTS",
        description="Relationship of this evidence to the claim: 'SUPPORTS', 'CONTRADICTS', or 'MENTIONS'",
    )


class FactClaim(BaseModel):
    """
    A single important factual claim extracted from retrieved literature,
    cross-examined across sources, and assigned a verification status.
    """

    claim_id: str = Field(
        ...,
        description="Unique claim identifier (e.g. 'claim-1', 'claim-2')",
    )
    claim_text: str = Field(
        ...,
        description="Specific empirical claim extracted from the literature",
    )
    status: str = Field(
        ...,
        description="Verification verdict: strictly 'Supported', 'Contradicted', or 'Uncertain'",
    )
    confidence: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Confidence score for this assessment (0.0 to 1.0)",
    )
    explanation: str = Field(
        ...,
        description="Synthesis explaining why the claim is Supported, Contradicted, or Uncertain",
    )
    primary_source_id: str = Field(
        ...,
        description="Source ID where the claim was primarily asserted",
    )
    primary_source_title: str = Field(
        ...,
        description="Title of the primary source",
    )
    primary_source_url: Optional[str] = Field(
        default=None,
        description="Direct URL or DOI link to the primary source",
    )
    evidence: List[ClaimEvidence] = Field(
        default_factory=list,
        description="List of supporting or contradicting evidence citations from retrieved sources",
    )


class FactCheckSummary(BaseModel):
    """
    Quantitative summary of the fact-checking evaluation.
    """

    total_claims: int = Field(default=0, description="Total empirical claims evaluated")
    supported_claims: int = Field(default=0, description="Count of Supported claims")
    contradicted_claims: int = Field(default=0, description="Count of Contradicted claims")
    uncertain_claims: int = Field(default=0, description="Count of Uncertain claims")
    consensus_summary: str = Field(
        default="",
        description="High-level overview of literature consensus and active research debates",
    )


class FactCheckResult(BaseModel):
    """
    Complete output package produced by the Stage 3 Fact-Checking Agent.
    """

    research_topic: str = Field(
        ...,
        description="The research topic or inquiry being investigated",
    )
    claims: List[FactClaim] = Field(
        default_factory=list,
        description="List of extracted, cross-verified factual claims",
    )
    summary: FactCheckSummary = Field(
        default_factory=FactCheckSummary,
        description="Summary statistics of the verification evaluation",
    )
    verification_status: str = Field(
        default="completed",
        description="'completed', 'partial', 'empty', or 'failed'",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-fatal warnings or diagnostic notes encountered during verification",
    )
