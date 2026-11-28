import logging
from typing import Any, Callable, Dict, List, Optional
from typing_extensions import TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from backend.academic_retriever import retrieve_academic_papers_for_plan
from backend.config import get_groq_api_key, get_groq_model, get_semantic_scholar_api_key
from backend.fact_checker_agent import create_fact_checker_node
from backend.fact_checker_schema import FactCheckResult
from backend.planner_agent import (
    LLMOutputValidationError,
    MissingApiKeyError,
    ModelUnavailableError,
    PlannerError,
    RateLimitError,
    create_planner_node,
    validator_node,
)
from backend.planner_schema import ResearchPlan
from backend.report_agent import create_report_generator_node
from backend.report_schema import ResearchReport
from backend.research_schema import ResearchCollection, ResearchSource
from backend.source_processor import deduplicate_sources, rank_and_filter_sources
from backend.synthesis_agent import create_synthesis_node
from backend.synthesis_schema import SynthesisResult
from backend.web_retriever import retrieve_web_sources_for_plan

logger = logging.getLogger("researchflow.stage2")


# ==============================================================================
# LangGraph Workflow State for Multi-Agent Pipeline (Stage 1 + Stage 2)
# ==============================================================================
class ResearchWorkflowState(TypedDict):
    """
    Unified LangGraph State carrying context through Stage 1 (Planner)
    and Stage 2 (Web Research Agent).
    """

    research_topic: str
    raw_response: Optional[Any]
    plan: Optional[ResearchPlan]
    error: Optional[str]

    # Stage 2 state fields
    raw_academic_papers: Optional[List[ResearchSource]]
    raw_web_sources: Optional[List[ResearchSource]]
    collection: Optional[ResearchCollection]
    retrieval_errors: Optional[List[str]]
    retrieval_warnings: Optional[List[str]]
    academic_providers_used: Optional[List[str]]

    # Stage 3 state fields
    fact_check_result: Optional[FactCheckResult]

    # Stage 4 state fields
    synthesis_result: Optional[SynthesisResult]

    # Stage 5 state fields
    report_result: Optional[ResearchReport]


# ==============================================================================
# Stage 2 Node Implementations
# ==============================================================================
def create_academic_retrieval_node(
    api_key: Optional[str] = None,
    http_client: Optional[httpx.Client] = None,
):
    """Factory creating the sequential academic retrieval node for LangGraph."""

    def academic_retrieval_node(state: ResearchWorkflowState) -> Dict[str, Any]:
        if state.get("error"):
            return {
                "raw_academic_papers": [],
                "retrieval_errors": [state["error"]],
                "retrieval_warnings": [],
            }

        plan: Optional[ResearchPlan] = state.get("plan")
        if not plan:
            return {
                "raw_academic_papers": [],
                "retrieval_errors": ["No validated research plan found in state"],
                "retrieval_warnings": [],
            }

        logger.info(f"Retrieving academic literature sequentially for topic: {plan.research_topic}")
        papers, errors, warnings, providers = retrieve_academic_papers_for_plan(
            queries=plan.search_queries,
            keywords=plan.search_keywords,
            limit_per_query=5,
            api_key=api_key,
            client=http_client,
            inter_query_delay=1.3,
        )

        return {
            "raw_academic_papers": papers,
            "retrieval_errors": errors,
            "retrieval_warnings": warnings,
            "academic_providers_used": providers,
        }

    return academic_retrieval_node


def create_web_retrieval_node(
    custom_search_fn: Optional[Callable] = None,
):
    """Factory creating the general web retrieval node for LangGraph."""

    def web_retrieval_node(state: ResearchWorkflowState) -> Dict[str, Any]:
        if state.get("error"):
            return {"raw_web_sources": []}

        plan: Optional[ResearchPlan] = state.get("plan")
        if not plan:
            return {"raw_web_sources": []}

        logger.info(f"Retrieving general web sources for topic: {plan.research_topic}")
        web_sources, errors, warnings = retrieve_web_sources_for_plan(
            queries=plan.search_queries,
            keywords=plan.search_keywords,
            limit_per_query=4,
            custom_search_fn=custom_search_fn,
        )

        existing_errors = list(state.get("retrieval_errors") or [])
        existing_warnings = list(state.get("retrieval_warnings") or [])

        existing_errors.extend(errors)
        existing_warnings.extend(warnings)

        return {
            "raw_web_sources": web_sources,
            "retrieval_errors": existing_errors,
            "retrieval_warnings": existing_warnings,
        }

    return web_retrieval_node


def source_processing_node(state: ResearchWorkflowState) -> Dict[str, Any]:
    """
    LangGraph node that normalizes, deduplicates, relevance-ranks, and structures
    all collected sources into a reconciled ResearchCollection.
    Enforces exact count reconciliation:
      Unique sources = Academic papers + General web sources
    """
    if state.get("error"):
        return {"collection": None}

    plan: Optional[ResearchPlan] = state.get("plan")
    topic = state.get("research_topic") or (plan.research_topic if plan else "Unknown Topic")
    questions = plan.research_questions if plan else []
    keywords = plan.search_keywords if plan else []
    subtopics = plan.research_subtopics if plan else []
    queries = plan.search_queries if plan else []

    academic_raw = state.get("raw_academic_papers") or []
    web_raw = state.get("raw_web_sources") or []
    total_retrieved = len(academic_raw) + len(web_raw)

    errors = list(state.get("retrieval_errors") or [])
    warnings = list(state.get("retrieval_warnings") or [])

    # 1. Multi-attribute deduplication across all raw sources
    all_raw = list(academic_raw) + list(web_raw)
    deduped = deduplicate_sources(all_raw)

    # 2. Strict relevance scoring & ranking (threshold 0.20)
    # Filters out irrelevant pages (e.g. general AI landing pages with no labor/skills content)
    ranked_all = rank_and_filter_sources(
        sources=deduped,
        topic=topic,
        questions=questions,
        keywords=keywords,
        subtopics=subtopics,
        min_relevance=0.20,
    )

    # 3. Categorize into academic papers and web sources
    ranked_academic = [s for s in ranked_all if s.source_type == "academic_paper"]
    ranked_web = [s for s in ranked_all if s.source_type == "web_source"]

    # Deduplication and relevance filtering diagnostic
    filtered_out_count = len(deduped) - len(ranked_all)
    if filtered_out_count > 0:
        warnings.append(
            f"Filtered out {filtered_out_count} low-relevance source(s) failing minimum relevance threshold (score < 0.20)."
        )

    # 4. Strict reconciliation guarantee:
    # unique_sources must equal len(academic_papers) + len(web_sources)
    unique_count = len(ranked_academic) + len(ranked_web)
    all_accepted = ranked_academic + ranked_web

    # 5. Determine individual service statuses
    academic_providers = state.get("academic_providers_used") or []
    if len(ranked_academic) > 0:
        academic_status = "completed"
    elif any("rate limit" in e.lower() or "429" in e.lower() or "semantic scholar" in e.lower() for e in errors + warnings):
        academic_status = "failed"
    else:
        academic_status = "empty"

    # Web search status
    if len(ranked_web) > 0:
        web_status = "completed"
    elif any("rate limit" in w.lower() or "ratelimit" in w.lower() or "duckduckgo" in w.lower() for w in warnings):
        web_status = "unavailable"
    elif any("duckduckgo" in e.lower() or "web search" in e.lower() for e in errors):
        web_status = "failed"
    else:
        web_status = "empty"

    collection = ResearchCollection(
        research_topic=topic,
        academic_papers=ranked_academic,
        web_sources=ranked_web,
        all_sources=all_accepted,
        total_retrieved=total_retrieved,
        unique_sources=unique_count,
        academic_retrieval_status=academic_status,
        web_search_status=web_status,
        academic_providers_used=academic_providers,
        search_queries_used=queries,
        errors=errors,
        warnings=warnings,
    )

    return {"collection": collection}


# ==============================================================================
# LangGraph Workflow Graph Construction
# ==============================================================================
def should_continue_to_research(state: ResearchWorkflowState) -> str:
    """Conditional router: proceeds to Stage 2 research only if plan validation succeeded."""
    if state.get("error"):
        return END
    return "academic_retrieval"


def build_full_research_workflow(
    llm_client: Any,
    academic_api_key: Optional[str] = None,
    http_client: Optional[httpx.Client] = None,
    custom_search_fn: Optional[Callable] = None,
):
    """
    Builds the combined LangGraph StateGraph pipeline:
    START -> planner -> validator -> [conditional] -> academic_retrieval -> web_retrieval -> source_processing -> END
    """
    workflow = StateGraph(ResearchWorkflowState)

    workflow.add_node("planner", create_planner_node(llm_client))
    workflow.add_node("validator", validator_node)
    workflow.add_node(
        "academic_retrieval",
        create_academic_retrieval_node(academic_api_key, http_client),
    )
    workflow.add_node(
        "web_retrieval",
        create_web_retrieval_node(custom_search_fn),
    )
    workflow.add_node("source_processing", source_processing_node)
    workflow.add_node("fact_checker", create_fact_checker_node(llm_client))
    workflow.add_node("synthesis", create_synthesis_node(llm_client))
    workflow.add_node("report_generator", create_report_generator_node(llm_client))

    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "validator")
    workflow.add_conditional_edges(
        "validator",
        should_continue_to_research,
        {"academic_retrieval": "academic_retrieval", END: END},
    )
    workflow.add_edge("academic_retrieval", "web_retrieval")
    workflow.add_edge("web_retrieval", "source_processing")
    workflow.add_edge("source_processing", "fact_checker")
    workflow.add_edge("fact_checker", "synthesis")
    workflow.add_edge("synthesis", "report_generator")
    workflow.add_edge("report_generator", END)

    return workflow.compile()


# ==============================================================================
# Public Orchestration API for Stage 2
# ==============================================================================
def run_stage2_web_research(
    topic: str,
    groq_api_key: Optional[str] = None,
    groq_model: Optional[str] = None,
    custom_llm: Optional[Any] = None,
    existing_plan: Optional[ResearchPlan] = None,
    academic_api_key: Optional[str] = None,
    http_client: Optional[httpx.Client] = None,
    custom_web_search_fn: Optional[Callable] = None,
) -> Dict[str, Any]:
    """
    Executes the full Stage 1 (Planner) + Stage 2 (Web Research) workflow.

    Returns:
        Dict with keys: "plan", "collection", "error"
    """
    cleaned_topic = topic.strip()
    if not cleaned_topic:
        raise PlannerError("Research topic cannot be empty.", status_code=400)

    # 1. If an existing validated plan is passed (e.g. from tests or prior run)
    if existing_plan is not None:
        initial_state: ResearchWorkflowState = {
            "research_topic": cleaned_topic,
            "raw_response": None,
            "plan": existing_plan,
            "error": None,
            "raw_academic_papers": None,
            "raw_web_sources": None,
            "collection": None,
            "retrieval_errors": None,
            "retrieval_warnings": None,
            "academic_providers_used": None,
            "fact_check_result": None,
            "synthesis_result": None,
            "report_result": None,
        }

        # Build sub-graph for retrieval and processing only
        retrieval_graph = StateGraph(ResearchWorkflowState)
        retrieval_graph.add_node(
            "academic_retrieval",
            create_academic_retrieval_node(academic_api_key, http_client),
        )
        retrieval_graph.add_node(
            "web_retrieval",
            create_web_retrieval_node(custom_web_search_fn),
        )
        retrieval_graph.add_node("source_processing", source_processing_node)

        retrieval_graph.add_edge(START, "academic_retrieval")
        retrieval_graph.add_edge("academic_retrieval", "web_retrieval")
        retrieval_graph.add_edge("web_retrieval", "source_processing")

        if custom_llm is not None:
            retrieval_graph.add_node("fact_checker", create_fact_checker_node(custom_llm))
            retrieval_graph.add_node("synthesis", create_synthesis_node(custom_llm))
            retrieval_graph.add_node("report_generator", create_report_generator_node(custom_llm))
            retrieval_graph.add_edge("source_processing", "fact_checker")
            retrieval_graph.add_edge("fact_checker", "synthesis")
            retrieval_graph.add_edge("synthesis", "report_generator")
            retrieval_graph.add_edge("report_generator", END)
        else:
            retrieval_graph.add_edge("source_processing", END)

        app = retrieval_graph.compile()
        final_state = app.invoke(initial_state)

        return {
            "plan": existing_plan,
            "collection": final_state.get("collection"),
            "fact_check_result": final_state.get("fact_check_result"),
            "synthesis_result": final_state.get("synthesis_result"),
            "report_result": final_state.get("report_result"),
            "error": final_state.get("error"),
        }

    # 2. Resolve LLM client for end-to-end execution
    if custom_llm is not None:
        llm = custom_llm
    else:
        resolved_key = (groq_api_key if groq_api_key is not None else get_groq_api_key()).strip()
        if not resolved_key:
            raise MissingApiKeyError()

        resolved_model = (groq_model or get_groq_model()).strip()
        try:
            from langchain_groq import ChatGroq

            llm = ChatGroq(
                model=resolved_model,
                groq_api_key=resolved_key,
                temperature=0.2,
                max_tokens=4096,
                max_retries=2,
            )
        except Exception as init_err:
            err_str = str(init_err).lower()
            if "model" in err_str:
                raise ModelUnavailableError(resolved_model, str(init_err))
            raise PlannerError(f"Failed to initialize ChatGroq client: {init_err}")

    # 3. Build end-to-end workflow
    workflow_app = build_full_research_workflow(
        llm_client=llm,
        academic_api_key=academic_api_key,
        http_client=http_client,
        custom_search_fn=custom_web_search_fn,
    )

    initial_state = {
        "research_topic": cleaned_topic,
        "raw_response": None,
        "plan": None,
        "error": None,
        "raw_academic_papers": None,
        "raw_web_sources": None,
        "collection": None,
        "retrieval_errors": None,
        "retrieval_warnings": None,
        "academic_providers_used": None,
        "fact_check_result": None,
        "synthesis_result": None,
        "report_result": None,
    }

    try:
        final_state = workflow_app.invoke(initial_state)
    except Exception as run_err:
        err_msg = str(run_err)
        err_lower = err_msg.lower()
        if "rate limit" in err_lower or "429" in err_lower:
            raise RateLimitError(err_msg)
        if "authentication" in err_lower or "invalid api key" in err_lower or "401" in err_lower:
            raise PlannerError("Groq API authentication failed. Verify GROQ_API_KEY.", status_code=401)
        raise PlannerError(f"Workflow execution failed: {err_msg}", status_code=502)

    if final_state.get("error"):
        raise LLMOutputValidationError(final_state["error"])

    plan = final_state.get("plan")
    collection = final_state.get("collection")
    fact_check_result = final_state.get("fact_check_result")
    synthesis_result = final_state.get("synthesis_result")
    report_result = final_state.get("report_result")

    return {
        "plan": plan,
        "collection": collection,
        "fact_check_result": fact_check_result,
        "synthesis_result": synthesis_result,
        "report_result": report_result,
        "error": None,
    }
