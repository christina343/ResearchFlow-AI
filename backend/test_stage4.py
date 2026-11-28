import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure backend package can be imported from parent directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.fact_checker_schema import ClaimEvidence, FactCheckResult, FactCheckSummary, FactClaim
from backend.main import ResearchStartRequest, start_research
from backend.planner_schema import ResearchPlan
from backend.research_schema import ResearchCollection, ResearchSource
from backend.synthesis_agent import (
    _extract_json_from_text,
    _make_citation,
    _post_process_synthesis,
    _resolve_citations,
    create_synthesis_node,
    synthesize_research,
)
from backend.synthesis_schema import (
    CommonPattern,
    ConflictingFinding,
    KeyInsight,
    ResearchGap,
    SourceCitation,
    SynthesisFinding,
    SynthesisResult,
)
from backend.web_researcher_agent import run_stage2_web_research

SAMPLE_TOPIC = "Impact of Artificial Intelligence on Employment Opportunities and Future Job Skills"

SAMPLE_ACADEMIC_SOURCE_1 = ResearchSource(
    source_id="acad-acemoglu-2024",
    title="Generative AI and the Labor Market: Task Automation, Job Displacement, and Wage Polarization",
    authors=["Dr. Daron Acemoglu", "Dr. Pascual Restrepo"],
    year=2024,
    publication_date="2024-03-15",
    url="https://doi.org/10.1093/qje/qje2024",
    doi="10.1093/qje/qje2024",
    source_type="academic_paper",
    abstract="We evaluate how task-biased automation by generative AI alters labor market demand, wage polarization, and workforce skill requirements across occupations.",
    relevant_passages=["Empirical modeling indicates a 14% displacement in routine cognitive roles."],
    venue="Quarterly Journal of Economics",
    citation_count=184,
    source_provider="openalex",
    relevance_score=0.92,
)

SAMPLE_ACADEMIC_SOURCE_2 = ResearchSource(
    source_id="acad-brynjolfsson-2024",
    title="Generative AI at Work: Productivity and Skill Acquisition Across Cohorts",
    authors=["Erik Brynjolfsson", "Danielle Li"],
    year=2024,
    publication_date="2024-02-15",
    url="https://www.nber.org/papers/w31161",
    doi="10.3386/w31161",
    source_type="academic_paper",
    abstract="Studying customer support agents, we find AI assistance increases worker productivity by 14% on average, with gains concentrated among novice workers.",
    relevant_passages=["AI assistance compresses the productivity distribution."],
    venue="NBER Working Paper Series",
    citation_count=310,
    source_provider="openalex",
    relevance_score=0.94,
)

SAMPLE_WEB_SOURCE = ResearchSource(
    source_id="web-oecd-2024",
    title="OECD Employment Outlook 2024: Artificial Intelligence and Future Skills",
    authors=[],
    year=2024,
    url="https://www.oecd.org/employment/outlook/",
    source_type="web_source",
    abstract="The OECD finds that while generative AI automates routine tasks, net employment effects remain positive in industries pairing automation with workforce reskilling.",
    relevant_passages=["Net employment effects remain positive in reskilled sectors."],
    venue="OECD Publishing",
    citation_count=None,
    source_provider="duckduckgo",
    relevance_score=0.88,
)

SAMPLE_COLLECTION = ResearchCollection(
    research_topic=SAMPLE_TOPIC,
    academic_papers=[SAMPLE_ACADEMIC_SOURCE_1, SAMPLE_ACADEMIC_SOURCE_2],
    web_sources=[SAMPLE_WEB_SOURCE],
    all_sources=[SAMPLE_ACADEMIC_SOURCE_1, SAMPLE_ACADEMIC_SOURCE_2, SAMPLE_WEB_SOURCE],
    total_retrieved=3,
    unique_sources=3,
    academic_retrieval_status="completed",
    web_search_status="completed",
    academic_providers_used=["openalex"],
)

SAMPLE_VALID_PLAN = ResearchPlan.model_validate({
    "research_topic": SAMPLE_TOPIC,
    "research_objective": "Evaluate AI labor market impacts on employment and job skills.",
    "research_questions": [
        "How does task-level automation compare to occupational displacement?",
        "What empirical evidence demonstrates wage polarization from AI adoption?",
        "How do reskilling programs mitigate structural unemployment?",
        "What new occupational skills are expanding most rapidly?",
    ],
    "search_keywords": [
        "Task Automation",
        "Wage Polarization",
        "Reskilling Policy",
        "Labor Market Transitions",
        "Skill Discretion",
    ],
    "search_queries": [
        "ai employment displacement",
        "task automation wage inequality",
        "workforce reskilling policy AI adoption",
        "generative ai job skills demand transition",
    ],
    "research_subtopics": [
        "Task Automation Dynamics",
        "Wage Inequality Impact",
        "Institutional Reskilling Policies",
    ],
    "research_scope": "Examines OECD nation labor market transitions between 2020 and 2026.",
})

SAMPLE_FACT_RESULT = FactCheckResult(
    research_topic=SAMPLE_TOPIC,
    claims=[
        FactClaim(
            claim_id="claim-1",
            claim_text="Generative AI automates routine cognitive sub-tasks in knowledge professions.",
            status="Supported",
            confidence=0.92,
            explanation="Corroborated by Acemoglu & Restrepo (2024) and Brynjolfsson (2024).",
            primary_source_id="acad-acemoglu-2024",
            primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
            primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            evidence=[],
        ),
        FactClaim(
            claim_id="claim-2",
            claim_text="AI adoption causes immediate net job destruction across all industrial sectors.",
            status="Contradicted",
            confidence=0.88,
            explanation="Contradicted by OECD (2024) empirical findings showing positive net employment in reskilled cohorts.",
            primary_source_id="acad-acemoglu-2024",
            primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
            primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            evidence=[],
        ),
        FactClaim(
            claim_id="claim-3",
            claim_text="Emerging neural agents will fully displace 50% of junior programmers by 2026.",
            status="Uncertain",
            confidence=0.45,
            explanation="Preliminary projection with insufficient empirical consensus.",
            primary_source_id="web-oecd-2024",
            primary_source_title=SAMPLE_WEB_SOURCE.title,
            primary_source_url=SAMPLE_WEB_SOURCE.url,
            evidence=[],
        ),
    ],
    summary=FactCheckSummary(
        total_claims=3,
        supported_claims=1,
        contradicted_claims=1,
        uncertain_claims=1,
        consensus_summary="Empirical consensus on task augmentation, active debate on net employment destruction.",
    ),
    verification_status="completed",
)


class TestStage4SynthesisAgent(unittest.TestCase):
    """
    Offline test suite for Stage 4 Synthesis & Insights Agent using mocked LLM responses.
    Directly tests:
      1. Successful synthesis
      2. Common themes and patterns
      3. Conflicting evidence
      4. Research gaps
      5. Supported, Contradicted, and Uncertain Stage 3 claims integration
      6. Empty Stage 2 sources
      7. Partial Stage 2 retrieval
      8. Invalid LLM output
      9. Missing or invalid source IDs and URLs
      10. LangGraph workflow integration
      11. FastAPI start_research response serialization
    """

    # --------------------------------------------------------------------------
    # 1. Test Successful Synthesis
    # --------------------------------------------------------------------------
    def test_1_successful_synthesis(self):
        """Verify full synthesis result generation with findings, patterns, conflicts, gaps, and insights."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Empirical studies indicate AI functions primarily through task augmentation rather than full job displacement.",
            "main_findings": [
                {
                    "id": "finding-1",
                    "title": "Task Augmentation Dominance",
                    "finding": "AI models accelerate productivity in routine cognitive tasks by 14% without uniform net job loss.",
                    "confidence": 0.94,
                    "supporting_sources": ["acad-brynjolfsson-2024"],
                    "related_claim_ids": ["claim-1"],
                }
            ],
            "common_patterns": [
                {
                    "id": "pattern-1",
                    "theme": "Routine Task Substitution",
                    "description": "Routine cognitive tasks face direct substitution while non-routine problem solving sees increased demand.",
                    "affected_sectors_or_domains": ["Customer Service", "Financial Services"],
                    "sources": ["acad-acemoglu-2024", "acad-brynjolfsson-2024"],
                }
            ],
            "conflicting_findings": [
                {
                    "id": "conflict-1",
                    "topic_or_metric": "Net Employment Trajectories",
                    "perspective_a": "Permanent routine displacement across knowledge sectors.",
                    "perspective_a_sources": ["acad-acemoglu-2024"],
                    "perspective_b": "Net positive employment through institutional reskilling.",
                    "perspective_b_sources": ["web-oecd-2024"],
                    "explanation_or_tradeoff": "Divergence between unmitigated automation models vs. institutions with proactive training.",
                    "resolution_or_consensus": "Net outcomes depend heavily on complementary training policy.",
                }
            ],
            "research_gaps": [
                {
                    "id": "gap-1",
                    "gap_title": "Longitudinal Developing-Economy Exposure",
                    "description": "Current literature disproportionately evaluates OECD nations with limited empirical data on global south economies.",
                    "severity_or_importance": "High",
                    "suggested_methodology_or_data": "Longitudinal enterprise surveys in emerging markets.",
                    "associated_sources": ["acad-acemoglu-2024"],
                }
            ],
            "key_insights": [
                {
                    "id": "insight-1",
                    "target_research_question": "How does task-level automation compare to occupational displacement?",
                    "insight": "Automation operates at discrete task levels rather than eliminating whole occupations.",
                    "synthesis_rationale": "Grounded in empirical findings from Brynjolfsson et al. (2024).",
                    "evidence_strength": "High",
                    "citations": ["acad-brynjolfsson-2024"],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        self.assertEqual(result.synthesis_status, "completed")
        self.assertIn("task augmentation", result.executive_summary.lower())
        self.assertEqual(len(result.main_findings), 1)
        self.assertEqual(result.main_findings[0].title, "Task Augmentation Dominance")
        self.assertEqual(len(result.common_patterns), 1)
        self.assertEqual(len(result.conflicting_findings), 1)
        self.assertEqual(len(result.research_gaps), 1)
        self.assertEqual(len(result.key_insights), 1)
        # Citations correctly resolved
        self.assertEqual(result.main_findings[0].supporting_sources[0].source_id, "acad-brynjolfsson-2024")
        self.assertEqual(result.main_findings[0].supporting_sources[0].url, SAMPLE_ACADEMIC_SOURCE_2.url)

    # --------------------------------------------------------------------------
    # 2. Test Common Themes and Patterns
    # --------------------------------------------------------------------------
    def test_2_common_themes_and_patterns(self):
        """Verify extraction and attribution of multi-source recurrent patterns."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Recurrent patterns across sources.",
            "common_patterns": [
                {
                    "id": "pattern-cross-1",
                    "theme": "Skill Polarization Gradient",
                    "description": "Studies universally observe middle-skill routine wage stagnation paired with high-skill wage expansion.",
                    "affected_sectors_or_domains": ["Financial Services", "Software Engineering"],
                    "sources": ["acad-acemoglu-2024", "acad-brynjolfsson-2024", "web-oecd-2024"],
                }
            ],
            "main_findings": [],
            "conflicting_findings": [],
            "research_gaps": [],
            "key_insights": [],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        self.assertEqual(len(result.common_patterns), 1)
        pat = result.common_patterns[0]
        self.assertEqual(pat.theme, "Skill Polarization Gradient")
        self.assertEqual(len(pat.sources), 3)
        self.assertEqual(len(pat.affected_sectors_or_domains), 2)
        # Verify fallback populated insights from research questions
        self.assertGreaterEqual(len(result.key_insights), 1)

    # --------------------------------------------------------------------------
    # 3. Test Conflicting Evidence
    # --------------------------------------------------------------------------
    def test_3_conflicting_evidence(self):
        """Verify handling of conflicting perspectives and trade-offs."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Active disagreement documented.",
            "main_findings": [],
            "common_patterns": [],
            "conflicting_findings": [
                {
                    "id": "conflict-labor",
                    "topic_or_metric": "Elasticity of Labor Demand Under Generative AI",
                    "perspective_a": "Labor displacement outpaces re-employment, leading to structural job destruction.",
                    "perspective_a_sources": ["acad-acemoglu-2024"],
                    "perspective_b": "Productivity gains drive spillover demand and job augmentation.",
                    "perspective_b_sources": ["acad-brynjolfsson-2024", "web-oecd-2024"],
                    "explanation_or_tradeoff": "Short-run adjustment friction versus long-run macroeconomic reallocation.",
                    "resolution_or_consensus": "Consensus unresolved; depends on institutional retraining pace.",
                }
            ],
            "research_gaps": [],
            "key_insights": [],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        self.assertEqual(len(result.conflicting_findings), 1)
        cf = result.conflicting_findings[0]
        self.assertEqual(cf.topic_or_metric, "Elasticity of Labor Demand Under Generative AI")
        self.assertEqual(len(cf.perspective_a_sources), 1)
        self.assertEqual(len(cf.perspective_b_sources), 2)
        self.assertEqual(cf.perspective_a_sources[0].source_id, "acad-acemoglu-2024")

    # --------------------------------------------------------------------------
    # 4. Test Research Gaps
    # --------------------------------------------------------------------------
    def test_4_research_gaps(self):
        """Verify identification of open limitations, severity ratings, and suggested approaches."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Overview with identified gaps.",
            "main_findings": [],
            "common_patterns": [],
            "conflicting_findings": [],
            "research_gaps": [
                {
                    "id": "gap-eval",
                    "gap_title": "Lack of Real-World Enterprise Micro-Data",
                    "description": "Most published literature relies on theoretical modeling or short-term trials rather than multi-year enterprise datasets.",
                    "severity_or_importance": "High",
                    "suggested_methodology_or_data": "Multi-year corporate administrative panel data.",
                    "associated_sources": ["acad-brynjolfsson-2024"],
                }
            ],
            "key_insights": [],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        self.assertEqual(len(result.research_gaps), 1)
        gap = result.research_gaps[0]
        self.assertEqual(gap.gap_title, "Lack of Real-World Enterprise Micro-Data")
        self.assertEqual(gap.severity_or_importance, "High")
        self.assertIsNotNone(gap.suggested_methodology_or_data)
        self.assertEqual(gap.associated_sources[0].source_id, "acad-brynjolfsson-2024")

    # --------------------------------------------------------------------------
    # 5. Test Supported, Contradicted, and Uncertain Claims Integration
    # --------------------------------------------------------------------------
    def test_5_supported_contradicted_uncertain_claims(self):
        """Verify prompt construction appropriately passes and qualifies Supported, Contradicted, and Uncertain claims."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Synthesized with fact-check verification nuances.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Substantiated Routine Automation",
                    "finding": "Routine cognitive tasks face automation, supported across empirical evaluations.",
                    "confidence": 0.95,
                    "supporting_sources": ["acad-acemoglu-2024"],
                    "related_claim_ids": ["claim-1"],
                }
            ],
            "conflicting_findings": [
                {
                    "id": "c-1",
                    "topic_or_metric": "Universal Job Destruction",
                    "perspective_a": "Permanent job destruction claim.",
                    "perspective_a_sources": ["acad-acemoglu-2024"],
                    "perspective_b": "Empirical contradiction showing reskilling offsets losses.",
                    "perspective_b_sources": ["web-oecd-2024"],
                    "explanation_or_tradeoff": "Claim-2 was marked Contradicted due to divergent empirical evidence.",
                    "resolution_or_consensus": "Job destruction is not universal.",
                }
            ],
            "research_gaps": [
                {
                    "id": "g-1",
                    "gap_title": "Unverified High-Magnitude Projections",
                    "description": "Claim-3 (50% junior programmer displacement) remains Uncertain and lacks empirical verification.",
                    "severity_or_importance": "Medium",
                    "associated_sources": ["web-oecd-2024"],
                }
            ],
            "key_insights": [],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        # Ensure LLM was called and prompt contained Stage 3 claim tags
        self.assertTrue(mock_llm.invoke.called)
        call_args = mock_llm.invoke.call_args[0][0]
        prompt_text = call_args[1].content
        self.assertIn("[SUPPORTED] (claim-1)", prompt_text)
        self.assertIn("[CONTRADICTED] (claim-2)", prompt_text)
        self.assertIn("[UNCERTAIN] (claim-3)", prompt_text)

        self.assertEqual(result.synthesis_status, "completed")
        self.assertEqual(result.main_findings[0].related_claim_ids, ["claim-1"])

    # --------------------------------------------------------------------------
    # 6. Test Empty Stage 2 Sources
    # --------------------------------------------------------------------------
    def test_6_empty_stage2_sources(self):
        """Verify that when 0 sources are available, Stage 4 returns empty status safely without calling LLM."""
        mock_llm = MagicMock()
        empty_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=[],
            web_sources=[],
            all_sources=[],
            total_retrieved=0,
            unique_sources=0,
        )

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, empty_collection, None, mock_llm)

        self.assertEqual(result.synthesis_status, "empty")
        self.assertEqual(len(result.main_findings), 0)
        self.assertEqual(len(result.key_insights), 0)
        self.assertTrue(len(result.warnings) > 0)
        self.assertFalse(mock_llm.invoke.called)

        # Test with None collection
        result_none = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, None, None, mock_llm)
        self.assertEqual(result_none.synthesis_status, "empty")

    # --------------------------------------------------------------------------
    # 7. Test Partial Stage 2 Retrieval
    # --------------------------------------------------------------------------
    def test_7_partial_stage2_retrieval(self):
        """Verify synthesis succeeds on partial retrieval (e.g. only web sources or only academic)."""
        partial_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=[],
            web_sources=[SAMPLE_WEB_SOURCE],
            all_sources=[SAMPLE_WEB_SOURCE],
            total_retrieved=1,
            unique_sources=1,
            academic_retrieval_status="failed",
            web_search_status="completed",
        )

        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Partial synthesis from web literature.",
            "main_findings": [
                {
                    "id": "f-web-1",
                    "title": "OECD Workforce Projections",
                    "finding": "Reskilling initiatives mitigate net displacement.",
                    "confidence": 0.82,
                    "supporting_sources": ["web-oecd-2024"],
                }
            ],
            "key_insights": [
                {
                    "id": "i-web-1",
                    "target_research_question": "How do reskilling programs mitigate structural unemployment?",
                    "insight": "Institutional reskilling offsets automation displacement.",
                    "synthesis_rationale": "OECD 2024 outlook data.",
                    "citations": ["web-oecd-2024"],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, partial_collection, None, mock_llm)

        self.assertEqual(result.synthesis_status, "completed")
        self.assertEqual(len(result.main_findings), 1)
        self.assertEqual(result.main_findings[0].supporting_sources[0].source_id, "web-oecd-2024")
        self.assertTrue(any("without prior Stage 3" in w for w in result.warnings))

    # --------------------------------------------------------------------------
    # 8. Test Invalid LLM Output
    # --------------------------------------------------------------------------
    def test_8_invalid_llm_output(self):
        """Verify that malformed JSON, strings, or lists are caught safely without crashing."""
        mock_llm = MagicMock()

        # Case A: Plain text response
        mock_resp_a = MagicMock()
        mock_resp_a.content = "Plain conversational response with no JSON structure."
        mock_resp_a.additional_kwargs = {}
        mock_llm.invoke.return_value = mock_resp_a

        result_a = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)
        self.assertEqual(result_a.synthesis_status, "failed")
        self.assertTrue(len(result_a.warnings) > 0)

        # Case B: Top-level JSON is a list instead of dict
        mock_resp_b = MagicMock()
        mock_resp_b.content = json.dumps(["finding 1", "finding 2"])
        mock_resp_b.additional_kwargs = {}
        mock_llm.invoke.return_value = mock_resp_b

        result_b = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)
        self.assertEqual(result_b.synthesis_status, "failed")

        # Case C: Empty string response
        mock_resp_c = MagicMock()
        mock_resp_c.content = ""
        mock_resp_c.additional_kwargs = {}
        mock_llm.invoke.return_value = mock_resp_c

        result_c = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)
        self.assertEqual(result_c.synthesis_status, "failed")

    # --------------------------------------------------------------------------
    # 9. Test Missing or Invalid Source IDs and URLs
    # --------------------------------------------------------------------------
    def test_9_missing_or_invalid_source_ids(self):
        """Verify that hallucinated or missing source IDs are handled safely and anchored to corpus."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        # Model returns hallucinated source IDs that do not exist in corpus
        mock_resp.content = json.dumps({
            "executive_summary": "Evaluation with unknown IDs.",
            "main_findings": [
                {
                    "id": "f-unknown",
                    "title": "Finding with Unmatched ID",
                    "finding": "Empirical observation.",
                    "supporting_sources": ["hallucinated-source-999"],
                }
            ],
            "key_insights": [
                {
                    "id": "i-unknown",
                    "target_research_question": "Unspecified Question",
                    "insight": "Insight with empty citation.",
                    "citations": [],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(SAMPLE_TOPIC, SAMPLE_VALID_PLAN, SAMPLE_COLLECTION, SAMPLE_FACT_RESULT, mock_llm)

        self.assertEqual(result.synthesis_status, "completed")
        self.assertEqual(len(result.main_findings), 1)
        # Unmatched ID became a safe placeholder citation without crashing
        self.assertEqual(result.main_findings[0].supporting_sources[0].source_id, "hallucinated-source-999")
        self.assertIsNone(result.main_findings[0].supporting_sources[0].url)

        # Empty citation on key insight fell back to first corpus source as an anchor
        self.assertEqual(len(result.key_insights[0].citations), 1)
        self.assertEqual(result.key_insights[0].citations[0].source_id, SAMPLE_ACADEMIC_SOURCE_1.source_id)
        self.assertEqual(result.key_insights[0].citations[0].url, SAMPLE_ACADEMIC_SOURCE_1.url)

    # --------------------------------------------------------------------------
    # 10. LangGraph Workflow Integration Test
    # --------------------------------------------------------------------------
    def test_10_langgraph_workflow_integration(self):
        """Verify end-to-end LangGraph state graph executes planner -> academic -> web -> fact_checker -> synthesis."""
        mock_llm = MagicMock()
        # Mock responses for fact_checker and synthesis
        mock_resp_fact = MagicMock()
        mock_resp_fact.content = json.dumps({
            "consensus_summary": "All sources verified.",
            "claims": [
                {
                    "claim_id": "c-1",
                    "claim_text": "Routine tasks face automation.",
                    "status": "Supported",
                    "confidence": 0.90,
                    "primary_source_id": SAMPLE_ACADEMIC_SOURCE_1.source_id,
                }
            ],
        })

        mock_resp_synth = MagicMock()
        mock_resp_synth.content = json.dumps({
            "executive_summary": "Full workflow synthesis complete.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Integrated Finding",
                    "finding": "Validated by LangGraph pipeline.",
                    "supporting_sources": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
            "key_insights": [
                {
                    "id": "ins-1",
                    "target_research_question": SAMPLE_VALID_PLAN.research_questions[0],
                    "insight": "Task-based displacement precedes occupational transition.",
                    "citations": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
        })

        # LLM invoke returns fact_check first, then synthesis
        mock_llm.invoke.side_effect = [mock_resp_fact, mock_resp_synth]

        mock_search_fn = MagicMock(return_value=([SAMPLE_WEB_SOURCE], None))

        with patch("backend.web_researcher_agent.retrieve_academic_papers_for_plan") as mock_acad:
            mock_acad.return_value = ([SAMPLE_ACADEMIC_SOURCE_1], [], [], ["openalex"])

            result = run_stage2_web_research(
                topic=SAMPLE_TOPIC,
                existing_plan=SAMPLE_VALID_PLAN,
                custom_llm=mock_llm,
                custom_web_search_fn=mock_search_fn,
            )

            self.assertIsNotNone(result.get("plan"))
            self.assertIsNotNone(result.get("collection"))
            self.assertIsNotNone(result.get("fact_check_result"))
            self.assertIsNotNone(result.get("synthesis_result"))

            synth_res: SynthesisResult = result["synthesis_result"]
            self.assertEqual(synth_res.synthesis_status, "completed")
            self.assertEqual(len(synth_res.main_findings), 1)
            self.assertEqual(len(synth_res.key_insights), 1)

    # --------------------------------------------------------------------------
    # 11. FastAPI start_research Serialization
    # --------------------------------------------------------------------------
    def test_11_fastapi_start_research_response(self):
        """Verify start_research response includes synthesis_result and updates Analysis Agent status."""
        with patch("backend.main.run_stage2_web_research") as mock_run:
            fact_result = FactCheckResult(
                research_topic=SAMPLE_TOPIC,
                claims=[],
                verification_status="completed",
            )
            synthesis_result = SynthesisResult(
                research_topic=SAMPLE_TOPIC,
                executive_summary="Executive synthesis summary.",
                main_findings=[
                    SynthesisFinding(
                        id="finding-api-1",
                        title="API Response Finding",
                        finding="Substantive finding from Analysis Agent.",
                        supporting_sources=[_make_citation(SAMPLE_ACADEMIC_SOURCE_1.source_id, {SAMPLE_ACADEMIC_SOURCE_1.source_id: SAMPLE_ACADEMIC_SOURCE_1})],
                    )
                ],
                key_insights=[
                    KeyInsight(
                        id="insight-api-1",
                        target_research_question=SAMPLE_VALID_PLAN.research_questions[0],
                        insight="Key synthesized insight.",
                        synthesis_rationale="Grounded in evidence.",
                        citations=[_make_citation(SAMPLE_ACADEMIC_SOURCE_1.source_id, {SAMPLE_ACADEMIC_SOURCE_1.source_id: SAMPLE_ACADEMIC_SOURCE_1})],
                    )
                ],
                synthesis_status="completed",
            )

            mock_run.return_value = {
                "plan": SAMPLE_VALID_PLAN,
                "collection": SAMPLE_COLLECTION,
                "fact_check_result": fact_result,
                "synthesis_result": synthesis_result,
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_TOPIC)
            response = start_research(req)

            self.assertEqual(response.status, "success")
            self.assertEqual(response.agents_status["Research Planner Agent"], "completed")
            self.assertEqual(response.agents_status["Web Research Agent"], "completed")
            self.assertEqual(response.agents_status["Fact-Checking Agent"], "completed")
            self.assertEqual(response.agents_status["Analysis Agent"], "completed")
            self.assertEqual(response.agents_status["Report Generation Agent"], "pending")
            self.assertIsNotNone(response.synthesis_result)
            self.assertEqual(len(response.synthesis_result.main_findings), 1)
            self.assertEqual(len(response.synthesis_result.key_insights), 1)
            self.assertIn("Analysis Agent", response.message)

    # --------------------------------------------------------------------------
    # 12. Stage 3 Failed Blocks Stage 4 Synthesis
    # --------------------------------------------------------------------------
    def test_12_stage3_failed_blocks_stage4(self):
        """
        Verify that when Stage 3 Fact Verification fails, Stage 4 Synthesis is strictly
        blocked, returning synthesis_status='blocked' without invoking the LLM.
        """
        mock_llm = MagicMock()
        failed_fact_result = FactCheckResult(
            research_topic=SAMPLE_TOPIC,
            claims=[],
            verification_status="failed",
            warnings=["Stage 3 Model execution error: ValueError"],
        )

        result = synthesize_research(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=failed_fact_result,
            llm_client=mock_llm,
        )

        self.assertEqual(result.synthesis_status, "blocked")
        self.assertEqual(len(result.main_findings), 0)
        self.assertEqual(len(result.key_insights), 0)
        self.assertIn("blocked", result.executive_summary.lower())
        self.assertFalse(mock_llm.invoke.called)

    # --------------------------------------------------------------------------
    # 13. Synthesis Node Blocks Execution When Stage 3 Failed
    # --------------------------------------------------------------------------
    def test_13_synthesis_node_blocks_when_fact_failed(self):
        """Verify LangGraph synthesis node returns blocked result when Stage 3 has failed."""
        mock_llm = MagicMock()
        node = create_synthesis_node(mock_llm)
        failed_state = {
            "research_topic": SAMPLE_TOPIC,
            "plan": SAMPLE_VALID_PLAN,
            "collection": SAMPLE_COLLECTION,
            "fact_check_result": FactCheckResult(
                research_topic=SAMPLE_TOPIC,
                claims=[],
                verification_status="failed",
            ),
        }

        output = node(failed_state)
        synth_res = output.get("synthesis_result")
        self.assertIsNotNone(synth_res)
        self.assertEqual(synth_res.synthesis_status, "blocked")
        self.assertFalse(mock_llm.invoke.called)

    # --------------------------------------------------------------------------
    # 14. Stage 3 Partial Marks Stage 4 Partial
    # --------------------------------------------------------------------------
    def test_14_stage3_partial_marks_stage4_partial(self):
        """Verify that when Stage 3 is partial, Stage 4 marks synthesis_status='partial'."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Cautious synthesis of preliminary evidence.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Preliminary Finding",
                    "finding": "Task displacement observed in initial cohorts.",
                    "confidence": 0.80,
                    "supporting_sources": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
            "common_patterns": [],
            "conflicting_findings": [],
            "research_gaps": [],
            "key_insights": [
                {
                    "id": "i-1",
                    "target_research_question": SAMPLE_VALID_PLAN.research_questions[0],
                    "insight": "Partial evidence suggests skill variance compression.",
                    "synthesis_rationale": "Derived from limited corpus.",
                    "evidence_strength": "Preliminary",
                    "citations": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        partial_fact_result = FactCheckResult(
            research_topic=SAMPLE_TOPIC,
            claims=SAMPLE_FACT_RESULT.claims,
            verification_status="partial",
        )

        result = synthesize_research(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=partial_fact_result,
            llm_client=mock_llm,
        )

        self.assertEqual(result.synthesis_status, "partial")
        self.assertTrue(any("partial" in w.lower() for w in result.warnings))

    # --------------------------------------------------------------------------
    # 15. FastAPI start_research Blocks Stage 4 When Stage 3 Fails
    # --------------------------------------------------------------------------
    def test_15_fastapi_blocks_stage4_when_stage3_fails(self):
        """Verify API response maps Analysis Agent to 'blocked' when Stage 3 fails."""
        with patch("backend.main.run_stage2_web_research") as mock_run:
            failed_fact_result = FactCheckResult(
                research_topic=SAMPLE_TOPIC,
                claims=[],
                verification_status="failed",
            )
            blocked_synthesis = SynthesisResult(
                research_topic=SAMPLE_TOPIC,
                executive_summary="Stage 4 Synthesis blocked: Stage 3 failed.",
                synthesis_status="blocked",
            )

            mock_run.return_value = {
                "plan": SAMPLE_VALID_PLAN,
                "collection": SAMPLE_COLLECTION,
                "fact_check_result": failed_fact_result,
                "synthesis_result": blocked_synthesis,
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_TOPIC)
            response = start_research(req)

            self.assertEqual(response.status, "success")
            self.assertEqual(response.agents_status["Fact-Checking Agent"], "failed")
            self.assertEqual(response.agents_status["Analysis Agent"], "blocked")
            self.assertIn("blocked", response.message.lower())

    # --------------------------------------------------------------------------
    # 16. Evidence Consistency: All Uncertain Claims Cannot Have Evidence: High
    # --------------------------------------------------------------------------
    def test_16_uncertain_claims_evidence_consistency(self):
        """
        Verify that when all Stage 3 claims are Uncertain, Stage 4 downgrades any
        model-generated 'Evidence: High' to 'Low' or 'Insufficient' and limits finding confidence.
        """
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Empirical evidence is preliminary with ongoing debates.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Uncertain Task Shift",
                    "finding": "Task displacement remains contested in recent cohorts.",
                    "confidence": 0.92,  # Overconfident LLM score
                    "supporting_sources": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                    "related_claim_ids": ["claim-1", "claim-2"],
                }
            ],
            "common_patterns": [],
            "conflicting_findings": [],
            "research_gaps": [],
            "key_insights": [
                {
                    "id": "insight-1",
                    "target_research_question": SAMPLE_VALID_PLAN.research_questions[0],
                    "insight": "AI impacts on employment remain preliminary without broad consensus.",
                    "synthesis_rationale": "Synthesized from literature.",
                    "evidence_strength": "High",  # Inconsistent with all Uncertain claims
                    "citations": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                    "related_claim_ids": ["claim-1", "claim-2"],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        # Stage 3 evaluated 3 claims, all 3 are Uncertain
        uncertain_claims = [
            FactClaim(
                claim_id="claim-1",
                claim_text="AI causes 20% immediate task displacement across all service jobs.",
                status="Uncertain",
                confidence=0.55,
                explanation="Only reported in single study with limited empirical sample.",
                primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
                primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
                primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            ),
            FactClaim(
                claim_id="claim-2",
                claim_text="Wage compression from generative AI is universal across countries.",
                status="Uncertain",
                confidence=0.50,
                explanation="Cross-country consensus has not been established.",
                primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
                primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
                primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            ),
            FactClaim(
                claim_id="claim-3",
                claim_text="Reskilling completely offsets automation job displacement.",
                status="Uncertain",
                confidence=0.52,
                explanation="Longitudinal panel data is currently lacking.",
                primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
                primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
                primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            ),
        ]
        uncertain_fact_result = FactCheckResult(
            research_topic=SAMPLE_TOPIC,
            claims=uncertain_claims,
            summary=FactCheckSummary(
                total_claims=3,
                supported_claims=0,
                contradicted_claims=0,
                uncertain_claims=3,
                consensus_summary="All evaluated claims remain Uncertain due to limited empirical data.",
            ),
            verification_status="completed",
        )

        result = synthesize_research(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=uncertain_fact_result,
            llm_client=mock_llm,
        )

        self.assertEqual(len(result.key_insights), 1)
        insight = result.key_insights[0]

        # Key Insight MUST NOT have Evidence: High
        self.assertNotEqual(insight.evidence_strength, "High")
        self.assertIn(insight.evidence_strength, {"Low", "Insufficient"})
        self.assertTrue(
            any(word in insight.synthesis_rationale.lower() for word in ["uncertain", "limited", "preliminary"]),
            f"Expected limitation explanation in rationale, got: {insight.synthesis_rationale}",
        )
        self.assertEqual(insight.related_claim_ids, ["claim-1", "claim-2"])

        # Main finding confidence MUST NOT be high (capped <= 0.50)
        self.assertEqual(len(result.main_findings), 1)
        finding = result.main_findings[0]
        self.assertLessEqual(finding.confidence, 0.50)
        self.assertTrue(any(word in finding.finding.lower() for word in ["uncertain", "preliminary"]))

    # --------------------------------------------------------------------------
    # 17. Hallucinated Claim IDs Are Filtered Out
    # --------------------------------------------------------------------------
    def test_17_hallucinated_claim_id_filtered_out(self):
        """Verify non-existent claim IDs produced by LLM are discarded safely without crash."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "executive_summary": "Testing claim id grounding.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Finding With Hallucinated Claim",
                    "finding": "Substantive empirical finding.",
                    "confidence": 0.85,
                    "supporting_sources": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                    "related_claim_ids": ["claim-1", "claim-invented-999"],
                }
            ],
            "common_patterns": [],
            "conflicting_findings": [],
            "research_gaps": [],
            "key_insights": [
                {
                    "id": "insight-1",
                    "target_research_question": SAMPLE_VALID_PLAN.research_questions[0],
                    "insight": "Insight with invented claim ID.",
                    "synthesis_rationale": "Evidence-backed rationale.",
                    "evidence_strength": "High",
                    "citations": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                    "related_claim_ids": ["claim-fake-888"],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = synthesize_research(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=SAMPLE_FACT_RESULT,
            llm_client=mock_llm,
        )

        # "claim-invented-999" was discarded, only genuine "claim-1" retained
        self.assertEqual(result.main_findings[0].related_claim_ids, ["claim-1"])
        # "claim-fake-888" was discarded
        self.assertEqual(result.key_insights[0].related_claim_ids, [])


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchFlow AI: Stage 4 Synthesis & Insights Agent Test Suite")
    print("=" * 70)
    unittest.main(verbosity=2)
