import logging
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config import get_groq_model, get_masked_api_key, is_groq_configured
from backend.fact_checker_schema import FactCheckResult
from backend.planner_agent import (
    LLMOutputValidationError,
    MissingApiKeyError,
    ModelUnavailableError,
    PlannerError,
    RateLimitError,
    run_research_planner,
)
from backend.report_schema import ResearchReport
from backend.research_schema import ResearchCollection, ResearchSource
from backend.synthesis_schema import SynthesisResult
from backend.web_researcher_agent import run_stage2_web_research


logger = logging.getLogger("researchflow.api")

app = FastAPI(
    title="ResearchFlow AI API",
    description="Backend API for ResearchFlow AI: A Multi-Agent Research Assistant (Groq + LangGraph)",
    version="0.3.0",
)

# CORS configuration for local React frontend development
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================================================================
# Pydantic Request & Response Models
# ==============================================================================
class ResearchStartRequest(BaseModel):
    research_topic: str = Field(
        ...,
        description="The research inquiry or academic topic to investigate",
        example="Impact of Solid-State Batteries on Grid Energy Storage",
    )


class ResearchStartResponse(BaseModel):
    research_topic: str
    status: str
    message: str
    research_objective: Optional[str] = None
    research_questions: List[str] = Field(default_factory=list)
    search_keywords: List[str] = Field(default_factory=list)
    search_queries: List[str] = Field(default_factory=list)
    research_subtopics: List[str] = Field(default_factory=list)
    research_scope: Optional[str] = None
    agents_status: Dict[str, str] = Field(default_factory=dict)
    # Stage 2 additions
    academic_papers: List[ResearchSource] = Field(default_factory=list)
    web_sources: List[ResearchSource] = Field(default_factory=list)
    total_sources: int = 0
    unique_sources: int = 0
    academic_retrieval_status: str = "pending"
    web_search_status: str = "pending"
    retrieval_warnings: List[str] = Field(default_factory=list)
    retrieval_errors: List[str] = Field(default_factory=list)
    academic_providers_used: List[str] = Field(default_factory=list)
    # Stage 3 additions
    fact_check_result: Optional[FactCheckResult] = None
    fact_check_status: str = "pending"
    # Stage 4 additions
    synthesis_result: Optional[SynthesisResult] = None
    synthesis_status: str = "pending"
    # Stage 5 additions
    report_result: Optional[ResearchReport] = None
    report_status: str = "pending"


# ==============================================================================
# Endpoints
# ==============================================================================
@app.get("/")
def read_root():
    return {
        "message": "Welcome to ResearchFlow AI Backend API",
        "status": "running",
        "version": "0.5.0",
        "orchestrator": "LangGraph",
        "llm_provider": "Groq",
        "model": get_groq_model(),
        "groq_configured": is_groq_configured(),
        "stage": "Stage 5 (Planner + Web Research + Fact Verification + Synthesis & Insights + Executive Report)",
        "docs": "/docs",
    }


@app.get("/health")
def read_health():
    return {
        "status": "healthy",
        "groq_configured": is_groq_configured(),
        "groq_model": get_groq_model(),
        "key_status": get_masked_api_key(),
        "stage": "Stage 5 (Executive Research Report Agent Integrated)",
    }


@app.post("/api/research/start", response_model=ResearchStartResponse)
def start_research(payload: ResearchStartRequest):
    # 1. Validate non-empty topic
    cleaned_topic = payload.research_topic.strip()
    if not cleaned_topic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Research topic cannot be empty. Please enter a valid topic or research question.",
        )

    # 2. Check Groq API configuration upfront
    if not is_groq_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Groq API key is not configured. Please create a backend/.env file with "
                "GROQ_API_KEY=your_key_here (see backend/.env.example). "
                "Get a free API key at https://console.groq.com/keys."
            ),
        )

    # 3. Execute LangGraph Pipeline: Stages 1 through 5
    try:
        result = run_stage2_web_research(cleaned_topic)
        plan = result.get("plan")
        collection: Optional[ResearchCollection] = result.get("collection")
        fact_check_result: Optional[FactCheckResult] = result.get("fact_check_result")
        synthesis_result: Optional[SynthesisResult] = result.get("synthesis_result")
        report_result: Optional[ResearchReport] = result.get("report_result")
        if not plan:
            raise PlannerError("Research plan could not be formulated.", status_code=500)
    except MissingApiKeyError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except RateLimitError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except ModelUnavailableError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except LLMOutputValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except PlannerError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.exception("Unexpected error executing research workflow")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during research execution: {e}",
        )

    # 4. Formulate response with the 5 agent status mappings
    academic_papers = collection.academic_papers if collection else []
    web_sources = collection.web_sources if collection else []
    total_sources = collection.total_retrieved if collection else 0
    unique_sources = collection.unique_sources if collection else 0
    academic_status = collection.academic_retrieval_status if collection else "empty"
    web_status = collection.web_search_status if collection else "empty"
    retrieval_warnings = collection.warnings if collection else []
    retrieval_errors = collection.errors if collection else []

    # Accurate agent status reporting per Requirement E:
    # - COMPLETED: Both academic and web retrieval tasks succeeded.
    # - PARTIAL: Some retrieval succeeded (e.g. web) while others failed/rate-limited (e.g. academic).
    # - FAILED: No usable sources could be retrieved and errors/rate-limits occurred.
    # - EMPTY: Retrieval completed without fatal error but 0 sources met criteria.
    has_academic = len(academic_papers) > 0
    has_web = len(web_sources) > 0

    if has_academic and has_web:
        web_agent_status = "completed"
    elif has_academic and not has_web:
        web_agent_status = "partial" if web_status in ("failed", "unavailable") else "completed"
    elif has_web and not has_academic:
        web_agent_status = "partial"
    else:
        if any(s in ("failed", "unavailable") for s in (academic_status, web_status)) or retrieval_errors or retrieval_warnings:
            web_agent_status = "failed"
        else:
            web_agent_status = "empty"

    # Determine Stage 3 Fact-Checking Agent status
    if fact_check_result and fact_check_result.claims:
        fact_agent_status = "completed"
    elif fact_check_result and fact_check_result.verification_status == "empty":
        fact_agent_status = "empty"
    elif fact_check_result and fact_check_result.verification_status == "failed":
        fact_agent_status = "failed"
    elif fact_check_result and fact_check_result.verification_status == "partial":
        fact_agent_status = "partial"
    elif fact_check_result and fact_check_result.verification_status == "completed":
        fact_agent_status = "completed"
    elif not collection or not collection.all_sources:
        fact_agent_status = "empty"
    elif fact_check_result is None:
        fact_agent_status = "pending"
    else:
        fact_agent_status = "pending"

    # Determine Stage 4 Analysis/Synthesis Agent status (strictly dependent on Stage 3)
    if fact_agent_status in ("failed", "blocked") or (synthesis_result and synthesis_result.synthesis_status == "blocked"):
        analysis_agent_status = "blocked"
    elif fact_agent_status == "empty" or (synthesis_result and synthesis_result.synthesis_status == "empty") or (not collection or not collection.all_sources):
        analysis_agent_status = "empty"
    elif fact_agent_status == "partial" or (synthesis_result and synthesis_result.synthesis_status == "partial"):
        analysis_agent_status = "partial"
    elif synthesis_result and synthesis_result.synthesis_status == "failed":
        analysis_agent_status = "failed"
    elif synthesis_result and (synthesis_result.synthesis_status == "completed" or synthesis_result.main_findings or synthesis_result.key_insights):
        analysis_agent_status = "completed"
    elif synthesis_result is None:
        analysis_agent_status = "pending"
    else:
        analysis_agent_status = "pending"

    # Determine Stage 5 Report Generation Agent status
    if (
        analysis_agent_status == "blocked"
        or fact_agent_status in ("failed", "blocked")
        or (report_result and report_result.report_status == "blocked")
    ):
        report_agent_status = "blocked"
    elif analysis_agent_status == "empty" or (report_result and report_result.report_status == "empty"):
        report_agent_status = "empty"
    elif analysis_agent_status == "partial" or (report_result and report_result.report_status == "partial"):
        report_agent_status = "partial"
    elif report_result and report_result.report_status == "failed":
        report_agent_status = "failed"
    elif report_result and (report_result.report_status == "completed" or (report_result.markdown_content and report_result.markdown_content.strip())):
        report_agent_status = "completed"
    elif report_result is None:
        report_agent_status = "pending"
    else:
        report_agent_status = "pending"

    agents_status = {
        "Research Planner Agent": "completed",
        "Web Research Agent": web_agent_status,
        "Fact-Checking Agent": fact_agent_status,
        "Analysis Agent": analysis_agent_status,
        "Report Generation Agent": report_agent_status,
    }

    claims_count = len(fact_check_result.claims) if fact_check_result else 0
    findings_count = len(synthesis_result.main_findings) if synthesis_result else 0
    insights_count = len(synthesis_result.key_insights) if synthesis_result else 0

    if (
        web_agent_status == "completed"
        and fact_agent_status == "completed"
        and analysis_agent_status == "completed"
        and report_agent_status == "completed"
    ):
        status_message = (
            f"Stages 1–5 completed: Plan formulated by Research Planner Agent (Groq {get_groq_model()}), "
            f"literature retrieved ({len(academic_papers)} academic papers, {len(web_sources)} web sources), "
            f"{claims_count} empirical claims verified by Fact-Checking Agent, "
            f"{findings_count} findings & {insights_count} insights synthesized by Analysis Agent, "
            f"and Executive Research Report compiled by Report Generation Agent."
        )
    elif web_agent_status == "completed" and fact_agent_status == "completed" and analysis_agent_status == "completed":
        status_message = (
            f"Stages 1, 2, 3 & 4 completed: Plan formulated by Research Planner Agent (Groq {get_groq_model()}), "
            f"literature retrieved ({len(academic_papers)} academic papers, {len(web_sources)} web sources), "
            f"{claims_count} empirical claims verified by Fact-Checking Agent, and {findings_count} findings & {insights_count} insights synthesized by Analysis Agent."
        )
    elif analysis_agent_status == "blocked" or report_agent_status == "blocked":
        status_message = (
            f"Stage 2 literature retrieved, but Stage 3 Fact-Checking Agent failed. Stage 4 Analysis Agent is blocked."
        )
    elif web_agent_status in ("completed", "partial") and fact_agent_status == "completed" and analysis_agent_status in ("completed", "partial"):
        status_message = (
            f"Stages 1, 2, 3 & 4 partial: Literature retrieved ({len(academic_papers)} papers, {len(web_sources)} web sources), "
            f"{claims_count} claims verified by Fact-Checking Agent, and synthesis produced {findings_count} findings & {insights_count} insights. Review diagnostics."
        )
    elif web_agent_status in ("completed", "partial") and fact_agent_status == "completed":
        status_message = (
            f"Stages 1–3 completed: Plan formulated by Research Planner Agent (Groq {get_groq_model()}), "
            f"literature retrieved ({len(academic_papers)} academic papers, {len(web_sources)} web sources), "
            f"and {claims_count} empirical claims verified by Fact-Checking Agent."
        )
    elif analysis_agent_status == "blocked" or report_agent_status == "blocked":
        status_message = (
            f"Stage 2 literature retrieved, but Stage 3 Fact-Checking Agent failed. Stage 4 Analysis Agent is blocked."
        )
    elif fact_agent_status == "failed":
        status_message = (
            f"Stage 2 literature retrieved, but Stage 3 Fact-Checking Agent failed. Stage 4 Analysis Agent is blocked."
        )
    elif web_agent_status == "completed":
        status_message = (
            f"Stages 1 & 2 completed: Plan formulated by Research Planner Agent (Groq {get_groq_model()}) "
            f"and {len(academic_papers) + len(web_sources)} sources retrieved."
        )
    elif web_agent_status == "partial":
        status_message = (
            f"Stage 2 partial completion: Plan formulated, but retrieval was partially limited "
            f"({len(academic_papers)} academic papers, {len(web_sources)} web sources). Review diagnostics."
        )
    elif web_agent_status == "empty":
        status_message = (
            "Stage 1 plan formulated, but no qualifying sources met relevance criteria in Stage 2."
        )
    else:
        status_message = (
            "Stage 1 plan formulated, but Stage 2 literature retrieval failed. See error diagnostics."
        )

    return ResearchStartResponse(
        research_topic=plan.research_topic,
        status="success",
        message=status_message,
        research_objective=plan.research_objective,
        research_questions=plan.research_questions,
        search_keywords=plan.search_keywords,
        search_queries=plan.search_queries,
        research_subtopics=plan.research_subtopics,
        research_scope=plan.research_scope,
        agents_status=agents_status,
        academic_papers=academic_papers,
        web_sources=web_sources,
        total_sources=total_sources,
        unique_sources=unique_sources,
        academic_retrieval_status=academic_status,
        web_search_status=web_status,
        retrieval_warnings=retrieval_warnings,
        retrieval_errors=retrieval_errors,
        academic_providers_used=collection.academic_providers_used if collection else [],
        fact_check_result=fact_check_result,
        fact_check_status=fact_agent_status,
        synthesis_result=synthesis_result,
        synthesis_status=analysis_agent_status,
        report_result=report_result,
        report_status=report_agent_status,
    )


