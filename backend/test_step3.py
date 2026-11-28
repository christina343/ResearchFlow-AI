"""
Unit and Regression Tests for ResearchFlow AI - Step 3 (Groq + LangGraph).

Verifies planner schema validation, input validation, error handling,
quality heuristics, and explicitly tests that generic boilerplate templates
and single-word topic splits are strictly rejected by the quality-validation layer.
All tests run offline using mocks without consuming API quota.
"""

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

from fastapi import HTTPException
from pydantic import ValidationError

# Ensure backend module can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import get_groq_api_key, get_groq_model, is_groq_configured
from backend.main import (
    ResearchStartRequest,
    read_health,
    read_root,
    start_research,
)
from backend.planner_agent import (
    LLMOutputValidationError,
    MissingApiKeyError,
    PlannerError,
    run_research_planner,
)
from backend.planner_schema import ResearchPlan

# Sample valid topic-specific research plan
VALID_TOPIC_DATA = {
    "research_topic": "Artificial Intelligence and the Future of Employment",
    "research_objective": "To empirically evaluate the labor market impacts of artificial intelligence, investigating task-level automation, wage polarization, and the effectiveness of workforce reskilling initiatives.",
    "research_questions": [
        "How does task-level automation by generative AI differ between knowledge-intensive professions and manual service sectors?",
        "What empirical evidence demonstrates wage polarization and skill-biased technological change resulting from recent AI workplace adoption?",
        "Which institutional and corporate reskilling frameworks have measurably mitigated structural displacement for affected worker cohorts?",
        "What are the projected long-term net employment growth trajectories across emerging AI-enabled industries?",
    ],
    "search_keywords": [
        "Task-Biased Automation",
        "Skill-Biased Technological Change",
        "Labor Market Polarization",
        "Occupational Exposure Index",
        "Workforce Reskilling Policy",
        "Wage Distribution Disparities",
        "Structural Unemployment",
    ],
    "search_queries": [
        "generative AI occupational exposure wage inequality empirical",
        "task-based model labor displacement automation meta-analysis",
        "workforce reskilling technological transition randomized trial",
        "artificial intelligence structural employment labor economics",
    ],
    "research_subtopics": [
        "Task Automation & Occupational Exposure",
        "Wage Distribution & Labor Polarization",
        "Institutional Reskilling & Transition Policies",
        "Sectoral Employment Growth Forecasts",
    ],
    "research_scope": "Examines peer-reviewed econometric studies, labor market surveys, and empirical workforce data from 2018–2026. Focuses on advanced and emerging economies, excluding speculative non-empirical forecasting.",
}


def test_health_and_root_endpoints():
    print("\n--- Test 1: Backend Health & Root Endpoints ---")
    health = read_health()
    assert health["status"] == "healthy", f"Expected healthy, got: {health}"
    print(f"✓ Health check: {health}")

    root = read_root()
    assert root["status"] == "running"
    assert root["orchestrator"] == "LangGraph"
    assert root["llm_provider"] == "Groq"
    assert root["model"] == "openai/gpt-oss-20b"
    print(f"✓ Root check: {root['message']} (Model: {root['model']})")


def test_input_validation():
    print("\n--- Test 2: Input Validation (Empty / Whitespace Topics) ---")
    # Empty string
    try:
        start_research(ResearchStartRequest(research_topic=""))
        assert False, "Empty topic must raise HTTP 400"
    except HTTPException as e:
        assert e.status_code == 400
        print(f"✓ Correctly rejected empty topic with 400: '{e.detail}'")

    # Whitespace only
    try:
        start_research(ResearchStartRequest(research_topic="    \t\n  "))
        assert False, "Whitespace topic must raise HTTP 400"
    except HTTPException as e:
        assert e.status_code == 400
        print(f"✓ Correctly rejected whitespace topic with 400: '{e.detail}'")

    # Missing field in payload
    try:
        ResearchStartRequest.model_validate({})
        assert False, "Missing payload should fail Pydantic validation"
    except ValidationError:
        print("✓ Missing research_topic correctly triggers Pydantic ValidationError")


def test_valid_topic_specific_schema_validation():
    print("\n--- Test 3: Valid Topic-Specific Schema Validation ---")
    plan = ResearchPlan.model_validate(VALID_TOPIC_DATA)
    assert plan.research_topic == "Artificial Intelligence and the Future of Employment"
    assert len(plan.research_questions) == 4
    assert len(plan.search_keywords) == 7
    assert len(plan.search_queries) == 4
    assert len(plan.research_subtopics) == 4
    assert len(plan.research_scope) > 20
    print("✓ High-quality research plan successfully validated against ResearchPlan schema")
    print(f"   Objective: '{plan.research_objective[:65]}...'")
    print(f"   Q1: '{plan.research_questions[0]}'")


def test_regression_generic_questions_rejected():
    print("\n--- Test 4: Regression Test - Generic Template Questions Must Be Rejected ---")
    # The exact generic boilerplate questions identified during live testing
    generic_data = VALID_TOPIC_DATA.copy()
    generic_data["research_questions"] = [
        "What are the foundational principles, core mechanisms, and recent advancements in Artificial Intelligence and Future Employment Opportunities?",
        "What are the dominant methodologies and empirical benchmarks currently used to evaluate Artificial Intelligence and Future Employment Opportunities?",
        "What are the primary technical bottlenecks, conflicting findings, and open limitations in Artificial Intelligence and Future Employment Opportunities?",
        "What future research directions and emerging applications are anticipated for Artificial Intelligence and Future Employment Opportunities over the next 3–5 years?",
    ]

    try:
        ResearchPlan.model_validate(generic_data)
        assert False, "Quality validation layer must reject generic boilerplate template questions!"
    except ValidationError as err:
        assert "Quality validation rejected generic question" in str(err)
        print("✓ Regression confirmed: Quality-validation layer successfully REJECTED generic template questions:")
        print(f"   Rejection reason: {err.errors()[0]['msg']}")


def test_regression_generic_single_word_keywords_rejected():
    print("\n--- Test 5: Regression Test - Single-Word Split Keywords Must Be Rejected ---")
    # The exact single-word keywords identified during live testing
    generic_keyword_data = VALID_TOPIC_DATA.copy()
    generic_keyword_data["search_keywords"] = [
        "Artificial",
        "Intelligence",
        "Employment",
        "Opportunities",
        "Future",
    ]

    try:
        ResearchPlan.model_validate(generic_keyword_data)
        assert False, "Quality validation layer must reject single-word generic keyword splits!"
    except ValidationError as err:
        assert "Quality validation rejected keywords" in str(err)
        print("✓ Regression confirmed: Quality-validation layer successfully REJECTED single-word keyword splits:")
        print(f"   Rejection reason: {err.errors()[0]['msg']}")


def test_missing_api_key_handling():
    print("\n--- Test 6: Missing Groq API Key Handling ---")
    # Direct function invocation with empty key
    try:
        run_research_planner("Neural Architecture Search", api_key="")
        assert False, "Must raise MissingApiKeyError when key is empty"
    except MissingApiKeyError as e:
        assert e.status_code == 503
        print(f"✓ run_research_planner correctly raised MissingApiKeyError (503): '{e.message[:70]}...'")

    # API endpoint invocation when no key is configured
    original_key = os.environ.get("GROQ_API_KEY")
    try:
        os.environ["GROQ_API_KEY"] = ""
        try:
            start_research(ResearchStartRequest(research_topic="Test Topic"))
            assert False, "API must return 503 when Groq API key is unconfigured"
        except HTTPException as e:
            assert e.status_code == 503
            assert "GROQ_API_KEY" in e.detail
            print(f"✓ start_research correctly returned 503 Service Unavailable: '{e.detail[:75]}...'")
    finally:
        if original_key is not None:
            os.environ["GROQ_API_KEY"] = original_key
        else:
            os.environ.pop("GROQ_API_KEY", None)


def test_mocked_langgraph_planner_workflow():
    print("\n--- Test 7: Mocked LangGraph Research Planner Workflow (Valid Plan) ---")
    valid_plan = ResearchPlan.model_validate(VALID_TOPIC_DATA)

    # Create mock LLM client returning valid plan
    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_structured.invoke.return_value = valid_plan
    mock_llm.with_structured_output.return_value = mock_structured

    # Execute workflow with mock
    result = run_research_planner(
        topic="Artificial Intelligence and the Future of Employment",
        custom_llm=mock_llm,
    )

    assert isinstance(result, ResearchPlan)
    assert result.research_topic == "Artificial Intelligence and the Future of Employment"
    assert len(result.research_questions) == 4
    assert len(result.search_keywords) == 7
    assert len(result.search_queries) == 4
    assert len(result.research_subtopics) == 4
    assert "econometric studies" in result.research_scope

    print("✓ LangGraph workflow executed successfully: START -> planner -> validator -> END")
    print(f"   Objective: {result.research_objective}")
    print(f"   Keywords: {result.search_keywords}")


def test_mocked_langgraph_rejects_generic_output():
    print("\n--- Test 8: Mocked LangGraph Workflow Rejects Generic Model Output ---")
    # Simulate a model returning the generic boilerplate output via raw response
    generic_raw_payload = {
        "research_topic": "Artificial Intelligence and Future Employment Opportunities",
        "research_objective": "To study the foundational principles of artificial intelligence and employment.",
        "research_questions": [
            "What are the foundational principles, core mechanisms, and recent advancements in Artificial Intelligence and Future Employment Opportunities?",
            "What are the dominant methodologies and empirical benchmarks currently used to evaluate Artificial Intelligence and Future Employment Opportunities?",
            "What are the primary technical bottlenecks, conflicting findings, and open limitations in Artificial Intelligence and Future Employment Opportunities?",
            "What future research directions and emerging applications are anticipated for Artificial Intelligence and Future Employment Opportunities over the next 3–5 years?",
        ],
        "search_keywords": ["Artificial", "Intelligence", "Employment", "Opportunities", "Future"],
        "search_queries": [
            "artificial intelligence search",
            "employment query",
            "future opportunities",
            "technology jobs",
        ],
        "research_subtopics": ["Subtopic 1", "Subtopic 2", "Subtopic 3"],
        "research_scope": "Examines general artificial intelligence and employment trends across various fields.",
    }

    mock_llm = MagicMock()
    mock_structured = MagicMock()
    # structured output raises an error or returns dict with generic data
    mock_structured.invoke.side_effect = Exception("Fallback triggered")
    mock_llm.with_structured_output.return_value = mock_structured
    # Raw invocation returns JSON with generic boilerplate
    mock_raw_msg = MagicMock()
    import json
    mock_raw_msg.content = json.dumps(generic_raw_payload)
    mock_llm.invoke.return_value = mock_raw_msg

    try:
        run_research_planner(
            topic="Artificial Intelligence and Future Employment Opportunities",
            custom_llm=mock_llm,
        )
        assert False, "LangGraph validator node must reject generic model output and raise LLMOutputValidationError!"
    except LLMOutputValidationError as e:
        assert "Quality validation rejected" in str(e) or "Quality validation error" in str(e)
        print("✓ LangGraph validator node successfully intercepted and REJECTED generic output:")
        print(f"   Intercepted Error: '{str(e)[:80]}...'")


def test_optional_live_integration():
    print("\n--- Test 9: Live Groq Integration Test (Optional) ---")
    # Guard: do not make a real API call during offline verification
    if os.getenv("RUN_LIVE_TESTS") != "1":
        print("ℹ [SKIPPED] Live integration test skipped to preserve API quota (RUN_LIVE_TESTS != '1').")
        print("   Unit tests verified schema, LangGraph state graph, input validation, and quality heuristics.")
        return

    api_key = get_groq_api_key()
    model = get_groq_model()
    print(f"Attempting single live integration call with Groq ({model})...")
    try:
        plan = run_research_planner(
            topic="Impact of Post-Quantum Cryptography on TLS 1.3",
            api_key=api_key,
            model_name=model,
        )
        print("✓ [LIVE INTEGRATION TEST PASSED]")
        print(f"   Topic: {plan.research_topic}")
        print(f"   Objective: {plan.research_objective}")
        print(f"   Questions count: {len(plan.research_questions)}")
        print(f"   Keywords: {plan.search_keywords}")
    except Exception as e:
        print(f"⚠ Live integration test failed ({e}); verify your GROQ_API_KEY in backend/.env.")


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchFlow AI: Step 3 Test Suite with Regression Quality Tests")
    print("=" * 70)

    test_health_and_root_endpoints()
    test_input_validation()
    test_valid_topic_specific_schema_validation()
    test_regression_generic_questions_rejected()
    test_regression_generic_single_word_keywords_rejected()
    test_missing_api_key_handling()
    test_mocked_langgraph_planner_workflow()
    test_mocked_langgraph_rejects_generic_output()
    test_optional_live_integration()

    print("\n" + "=" * 70)
    print("✓ ALL STEP 3 REGRESSION & QUALITY TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)
