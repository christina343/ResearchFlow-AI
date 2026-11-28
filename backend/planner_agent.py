import json
import logging
import re
from typing import Any, Dict, Optional
from typing_extensions import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph

from backend.config import get_groq_api_key, get_groq_model
from backend.planner_schema import ResearchPlan

logger = logging.getLogger("researchflow.planner")


# ==============================================================================
# Custom Exceptions for Clear Error Categorization
# ==============================================================================
class PlannerError(Exception):
    """Base exception for research planner agent errors."""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class MissingApiKeyError(PlannerError):
    """Raised when the Groq API key is missing or blank."""

    def __init__(self):
        super().__init__(
            "Groq API key is not configured. Please add your GROQ_API_KEY in backend/.env "
            "and restart the backend. Get a free key at https://console.groq.com/keys.",
            status_code=503,
        )


class RateLimitError(PlannerError):
    """Raised when the Groq API rate limit is reached."""

    def __init__(self, detail: str = ""):
        msg = "Groq API rate limit reached. Please wait a moment before trying again."
        if detail:
            msg += f" ({detail})"
        super().__init__(msg, status_code=429)


class ModelUnavailableError(PlannerError):
    """Raised when the configured model is unavailable or rejected."""

    def __init__(self, model_name: str, detail: str = ""):
        super().__init__(
            f"The configured Groq model '{model_name}' is unavailable or invalid. "
            f"Please update GROQ_MODEL in backend/.env (e.g. llama-3.3-70b-versatile). {detail}".strip(),
            status_code=400,
        )


class LLMOutputValidationError(PlannerError):
    """Raised when the LLM output fails schema validation."""

    def __init__(self, detail: str):
        super().__init__(
            f"Planner output validation failed: {detail}. The model did not produce a valid research plan.",
            status_code=502,
        )


# ==============================================================================
# LangGraph Workflow State Definition
# ==============================================================================
class PlannerWorkflowState(TypedDict):
    """
    State passed through the LangGraph Research Planner pipeline.
    Modular design allows subsequent agents (e.g. Web Research Agent) to extend this state.
    """

    research_topic: str
    raw_response: Optional[Any]
    plan: Optional[ResearchPlan]
    error: Optional[str]


PLANNER_SYSTEM_PROMPT = """You are the **Lead Research Planner Agent** for **ResearchFlow AI**, an autonomous multi-agent scholarly research system.

Your mission is to deeply analyze an academic research topic or inquiry and construct a tailored, intellectually rigorous, and substantive research plan.

### Core Principles for High-Quality Output:

1. **Topic-Specific Research Questions (Exactly 4)**:
   - Formulate 4 substantive, highly specific research questions addressing distinct, concrete dimensions of the topic (e.g., specific mechanisms, empirical impacts, trade-offs/tensions, and structural or institutional consequences).
   - **DO NOT USE GENERIC BOILERPLATE TEMPLATES**. Strictly avoid mechanical formulas such as:
     * "What are the foundational principles and recent advancements in [Topic]?"
     * "What are the dominant methodologies and benchmarks in [Topic]?"
     * "What are the technical bottlenecks and limitations in [Topic]?"
     * "What future research directions are anticipated for [Topic]?"
   - **AVOID AWKWARD TOPIC REPETITION**: Do NOT repeat the entire user research topic verbatim in every question. Instead, refer directly to specific mechanisms, sub-disciplines, metrics, or affected sectors.
   - *Example (for "AI and Employment")*:
     - Q1: How does task-level automation compare to full occupational displacement in knowledge-intensive versus manual service sectors?
     - Q2: What empirical evidence demonstrates wage polarization and skill-biased technological change resulting from recent generative AI adoption?
     - Q3: Which organizational and policy reskilling frameworks have proven effective in mitigating structural unemployment from algorithmic transition?
     - Q4: What are the projected long-term macroeconomic impacts of artificial intelligence on net job creation across emerging industries?

2. **Domain-Specific Search Keywords (6 to 8)**:
   - Provide 6 to 8 scholarly keywords or multi-word domain concepts (e.g., "Skill-Biased Technological Change", "Task Discretion", "Workforce Retraining", "Labor Polarization", "Routine Task Automation").
   - **STRICT PROHIBITION ON TRIVIAL WORD-SPLITTING**: NEVER split a topic into isolated generic words like "Artificial", "Intelligence", "Changing", or "Work". Every keyword must be a meaningful, recognized academic concept or phrase.

3. **Academic Search Queries (4 to 6)**:
   - Formulate 4 to 6 precise academic search queries tailored for databases like Semantic Scholar, arXiv, and Google Scholar.
   - Combine technical domain terms, synonyms, Boolean concepts, and empirical qualifiers (e.g., `"generative AI occupational exposure wage inequality empirical"`, `"automation labor displacement task-based model meta-analysis"`).

4. **Targeted Research Objective**:
   - Formulate a specific, measurable, high-impact statement (1–2 sentences) outlining the core investigative goal, methodological orientation, and expected analytical contribution.

5. **Distinct Research Subtopics (3 to 5)**:
   - Outline 3 to 5 modular research pillars or thematic areas (e.g., "Labor Economics & Task Substitution Models", "Empirical Displacement Metrics by Sector", "Workforce Transition Policies").
   - These must represent structured domains of investigation, NOT restatements of the research questions.

6. **Sensible Research Scope**:
   - Clearly delineate the boundaries of the investigation: key dimensions included, methodology types analyzed (e.g., empirical econometric studies, technical benchmarks), and sensible exclusions without inventing arbitrary restrictions the user did not request.

Maintain academic rigor, analytical clarity, and technical depth. Output valid JSON matching the required schema."""


def _extract_json_from_text(text: str) -> Dict[str, Any]:
    """Safely extracts JSON payload from a model's textual response."""
    # Check for markdown code fences: ```json ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        content = match.group(1).strip()
    else:
        # Check for outermost { ... }
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            content = text[start : end + 1].strip()
        else:
            content = text.strip()

    try:
        return json.loads(content)
    except Exception as e:
        raise ValueError(f"Failed to parse JSON string: {e}")


# ==============================================================================
# LangGraph Nodes
# ==============================================================================
def create_planner_node(llm_client: Any):
    """Factory creating the planner node with the configured LLM client."""

    def planner_node(state: PlannerWorkflowState) -> Dict[str, Any]:
        topic = state["research_topic"]
        logger.info(f"Research Planner node formulating plan for topic: {topic}")

        user_prompt = (
            f"Formulate a structured academic research plan for this topic:\n\n"
            f"Research Topic: \"{topic}\"\n\n"
            f"Guidelines:\n"
            f"- Generate 4 deeply specific research questions addressing real-world mechanisms and empirical debates (no generic boilerplate formulas).\n"
            f"- Avoid awkward verbatim repetition of the full topic in each question.\n"
            f"- Provide 6–8 multi-word scholarly keywords (do not split into trivial single words like 'Artificial', 'Intelligence', 'Work').\n"
            f"- Provide 4–6 precise academic search queries directly usable in Semantic Scholar or Google Scholar.\n"
            f"- Ensure research objective, subtopics, and scope are substantive and tailored."
        )

        # Attempt structured output first
        try:
            structured_llm = llm_client.with_structured_output(ResearchPlan)
            plan = structured_llm.invoke(
                [
                    SystemMessage(content=PLANNER_SYSTEM_PROMPT),
                    HumanMessage(content=user_prompt),
                ]
            )
            return {"plan": plan, "raw_response": None, "error": None}
        except Exception as structured_err:
            logger.warning(
                f"Direct structured output invocation threw error ({structured_err}); falling back to standard prompt parsing."
            )

        # Fallback: invoke plain LLM with explicit JSON formatting prompt
        try:
            fallback_prompt = (
                f"{PLANNER_SYSTEM_PROMPT}\n\n"
                f"{user_prompt}\n\n"
                f"You MUST return ONLY valid JSON without markdown wrapping or commentary, conforming to this exact structure:\n"
                f'{{\n'
                f'  "research_topic": "string",\n'
                f'  "research_objective": "string",\n'
                f'  "research_questions": ["Question 1", "Question 2", "Question 3", "Question 4"],\n'
                f'  "search_keywords": ["keyword phrase 1", "keyword phrase 2", "keyword phrase 3", "keyword phrase 4", "keyword phrase 5", "keyword phrase 6"],\n'
                f'  "search_queries": ["query phrase 1", "query phrase 2", "query phrase 3", "query phrase 4"],\n'
                f'  "research_subtopics": ["subtopic 1", "subtopic 2", "subtopic 3"],\n'
                f'  "research_scope": "string"\n'
                f'}}\n'
            )

            raw_result = llm_client.invoke([HumanMessage(content=fallback_prompt)])
            raw_text = raw_result.content if hasattr(raw_result, "content") else str(raw_result)
            return {"raw_response": raw_text, "plan": None, "error": None}
        except Exception as e:
            err_msg = str(e)
            logger.error(f"Error invoking Groq LLM in planner node: {err_msg}")
            return {"error": err_msg, "plan": None, "raw_response": None}

    return planner_node


def validator_node(state: PlannerWorkflowState) -> Dict[str, Any]:
    """
    Validates that the planner output conforms to ResearchPlan.
    Converts raw text/dict to validated ResearchPlan and enforces quality validation.
    """
    if state.get("error"):
        return {"error": state["error"], "plan": None}

    # If already a ResearchPlan instance from with_structured_output,
    # re-validate via model_validate to guarantee all field quality validators are executed
    if isinstance(state.get("plan"), ResearchPlan):
        try:
            validated = ResearchPlan.model_validate(state["plan"].model_dump())
            return {"plan": validated, "error": None}
        except Exception as val_err:
            return {"error": f"Quality validation error: {val_err}", "plan": None}

    # If structured output was a dictionary
    if isinstance(state.get("plan"), dict):
        try:
            validated = ResearchPlan.model_validate(state["plan"])
            return {"plan": validated, "error": None}
        except Exception as val_err:
            return {"error": f"Quality validation error: {val_err}", "plan": None}

    # Parse from raw_response
    raw = state.get("raw_response")
    if not raw:
        return {"error": "Planner node produced neither a validated plan nor a raw response", "plan": None}

    try:
        data = _extract_json_from_text(raw)
        validated = ResearchPlan.model_validate(data)
        return {"plan": validated, "error": None}
    except Exception as parse_err:
        return {"error": f"Failed to parse and validate plan JSON: {parse_err}", "plan": None}


# ==============================================================================
# LangGraph Workflow Construction
# ==============================================================================
def build_planner_workflow(llm_client: Any):
    """
    Builds and compiles the modular LangGraph StateGraph workflow:
    START -> planner_node -> validator_node -> END
    """
    workflow = StateGraph(PlannerWorkflowState)

    workflow.add_node("planner", create_planner_node(llm_client))
    workflow.add_node("validator", validator_node)

    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "validator")
    workflow.add_edge("validator", END)

    return workflow.compile()


# ==============================================================================
# Public Orchestration API
# ==============================================================================
def run_research_planner(
    topic: str,
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    custom_llm: Optional[Any] = None,
) -> ResearchPlan:
    """
    Execute the LangGraph Research Planner Agent workflow for the given topic.

    Args:
        topic: The user's research topic or question.
        api_key: Optional Groq API key (defaults to GROQ_API_KEY from config/env).
        model_name: Optional Groq model name (defaults to GROQ_MODEL from config/env).
        custom_llm: Optional pre-configured LLM instance (used in unit tests for mocking).

    Returns:
        A validated ResearchPlan object.

    Raises:
        MissingApiKeyError: If Groq API key is not configured.
        RateLimitError: If Groq rate limit is hit.
        ModelUnavailableError: If the model name is rejected.
        LLMOutputValidationError: If LLM output fails schema validation.
        PlannerError: For other API / execution errors.
    """
    cleaned_topic = topic.strip()
    if not cleaned_topic:
        raise PlannerError("Research topic cannot be empty.", status_code=400)

    # 1. Resolve LLM client
    if custom_llm is not None:
        llm = custom_llm
    else:
        resolved_key = (api_key if api_key is not None else get_groq_api_key()).strip()
        if not resolved_key:
            raise MissingApiKeyError()

        resolved_model = (model_name or get_groq_model()).strip()

        try:
            llm = ChatGroq(
                model=resolved_model,
                groq_api_key=resolved_key,
                temperature=0.2,
                max_retries=2,
            )
        except Exception as init_err:
            err_str = str(init_err).lower()
            if "model" in err_str:
                raise ModelUnavailableError(resolved_model, str(init_err))
            raise PlannerError(f"Failed to initialize ChatGroq client: {init_err}")

    # 2. Build and run the LangGraph workflow
    compiled_app = build_planner_workflow(llm)

    initial_state: PlannerWorkflowState = {
        "research_topic": cleaned_topic,
        "raw_response": None,
        "plan": None,
        "error": None,
    }

    try:
        final_state = compiled_app.invoke(initial_state)
    except Exception as run_err:
        err_msg = str(run_err)
        err_lower = err_msg.lower()

        if "rate limit" in err_lower or "429" in err_lower:
            raise RateLimitError(err_msg)
        if "authentication" in err_lower or "invalid api key" in err_lower or "401" in err_lower:
            raise PlannerError(
                "Groq API authentication failed. Please verify that your GROQ_API_KEY in backend/.env is valid.",
                status_code=401,
            )
        if "model" in err_lower and ("not found" in err_lower or "decommissioned" in err_lower or "unavailable" in err_lower):
            active_model = model_name or get_groq_model()
            raise ModelUnavailableError(active_model, err_msg)

        raise PlannerError(f"Groq API execution failed: {err_msg}", status_code=502)

    # 3. Check for errors stored in LangGraph state
    if final_state.get("error"):
        error_str = final_state["error"]
        err_lower = error_str.lower()
        if "rate limit" in err_lower or "429" in err_lower:
            raise RateLimitError(error_str)
        if "model" in err_lower and ("not found" in err_lower or "unavailable" in err_lower):
            active_model = model_name or get_groq_model()
            raise ModelUnavailableError(active_model, error_str)
        raise LLMOutputValidationError(error_str)

    plan = final_state.get("plan")
    if not isinstance(plan, ResearchPlan):
        raise LLMOutputValidationError("Workflow completed without producing a valid ResearchPlan instance.")

    return plan

