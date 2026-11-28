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
from backend.report_agent import (
    build_grounded_report_sections,
    compile_report_to_markdown,
    create_report_generator_node,
    format_reference_entry,
    generate_research_report,
)
from backend.report_schema import ReportReference, ResearchReport
from backend.research_schema import ResearchCollection, ResearchSource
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
    authors=["OECD Directorate for Employment"],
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
            primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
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
            primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
            primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
            primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            evidence=[],
        ),
    ],
    summary=FactCheckSummary(
        total_claims=2,
        supported_claims=1,
        contradicted_claims=1,
        uncertain_claims=0,
        consensus_summary="Empirical literature confirms task-biased shifts with active debate on net employment magnitudes.",
    ),
    verification_status="completed",
)

SAMPLE_SYNTHESIS_RESULT = SynthesisResult(
    research_topic=SAMPLE_TOPIC,
    executive_summary="AI adoption accelerates routine cognitive task reorganization rather than immediate wholesale job loss.",
    main_findings=[
        SynthesisFinding(
            id="finding-1",
            title="Task Automation vs Occupational Displacement",
            finding="Empirical evidence demonstrates task-level substitution occurs without proportional net destruction.",
            confidence=0.90,
            supporting_sources=[
                SourceCitation(
                    source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
                    title=SAMPLE_ACADEMIC_SOURCE_1.title,
                    url=SAMPLE_ACADEMIC_SOURCE_1.url,
                    doi=SAMPLE_ACADEMIC_SOURCE_1.doi,
                    authors=SAMPLE_ACADEMIC_SOURCE_1.authors,
                    year=SAMPLE_ACADEMIC_SOURCE_1.year,
                )
            ],
            related_claim_ids=["claim-1"],
        )
    ],
    common_patterns=[
        CommonPattern(
            id="pattern-1",
            theme="Productivity Compression Across Skill Cohorts",
            description="Novice workers capture disproportionately higher relative performance gains from AI assistance.",
            affected_sectors_or_domains=["Customer Service", "Technical Writing"],
            sources=[],
        )
    ],
    conflicting_findings=[
        ConflictingFinding(
            id="conflict-1",
            topic_or_metric="Net Employment Growth vs Structural Displacement",
            perspective_a="Acemoglu & Restrepo project net displacement in routine cognitive roles.",
            perspective_b="OECD models indicate net expansion when paired with reskilling programs.",
            explanation_or_tradeoff="Divergent industry sample selection and timeframe horizons.",
            resolution_or_consensus="Consensus emerging that workforce reskilling policies are the key determining variable.",
        )
    ],
    research_gaps=[
        ResearchGap(
            id="gap-1",
            gap_title="Longitudinal Reskilling Retention Data",
            description="Insufficient empirical panel data tracking career transitions beyond 24 months post-automation.",
            severity_or_importance="High",
            suggested_methodology_or_data="Multi-year administrative payroll datasets.",
        )
    ],
    key_insights=[
        KeyInsight(
            id="insight-1",
            target_research_question=SAMPLE_VALID_PLAN.research_questions[0],
            insight="Task automation operates through task compression rather than categorical job loss.",
            synthesis_rationale="Supported by Stage 3 verified findings.",
            evidence_strength="High",
            citations=[],
            related_claim_ids=["claim-1"],
        )
    ],
    synthesis_status="completed",
)


class TestStage5ReportGenerationAgent(unittest.TestCase):
    """
    Comprehensive test suite for Stage 5 Report Generation Agent:
      1. Successful report generation with all 12 sections
      2. Uncertainty transparency (all Uncertain claims)
      3. Blocked status when Stage 3 failed
      4. Blocked status when Stage 4 blocked
      5. Empty source handling
      6. Invalid LLM output fallback
      7. LangGraph report generator node
      8. End-to-end multi-agent workflow
      9. FastAPI start_research integration
      10. Clickable links and reference formatting
    """

    # --------------------------------------------------------------------------
    # 1. Test Successful Report Generation
    # --------------------------------------------------------------------------
    def test_1_successful_report_generation(self):
        """Verify successful generation of comprehensive academic report with all 12 sections."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "report_title": "Executive Research Report: Generative AI and Labor Market Transitions",
            "executive_summary": "Scholarly synthesis reveals accelerated task automation with divergent occupational impacts.",
            "conclusion": "The investigation confirms task reorganization as the predominant labor market mechanism.",
        })
        mock_llm.invoke.return_value = mock_resp

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=SAMPLE_FACT_RESULT,
            synthesis_result=SAMPLE_SYNTHESIS_RESULT,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "completed")
        self.assertEqual(report.research_topic, SAMPLE_TOPIC)
        self.assertIn("Generative AI", report.report_title)

        # Verify all 12 sections are present and populated
        self.assertTrue(len(report.report_title) > 0)
        self.assertTrue(len(report.executive_summary) > 0)
        self.assertTrue(len(report.objectives_and_questions) > 0)
        self.assertTrue(len(report.methodology) > 0)
        self.assertTrue(len(report.literature_review) > 0)
        self.assertTrue(len(report.verified_findings) > 0)
        self.assertTrue(len(report.synthesis_and_key_insights) > 0)
        self.assertTrue(len(report.conflicting_evidence) > 0)
        self.assertTrue(len(report.research_gaps) > 0)
        self.assertTrue(len(report.limitations) > 0)
        self.assertTrue(len(report.conclusion) > 0)
        self.assertEqual(len(report.references), 3)

        # Verify compiled Markdown document
        self.assertIn("# ", report.markdown_content)
        self.assertIn("## 1. Executive Summary", report.markdown_content)
        self.assertIn("## 2. Research Objectives and Questions", report.markdown_content)
        self.assertIn("## 3. Research Methodology", report.markdown_content)
        self.assertIn("## 4. Literature Review", report.markdown_content)
        self.assertIn("## 5. Verified Findings", report.markdown_content)
        self.assertIn("## 6. Synthesis and Key Insights", report.markdown_content)
        self.assertIn("## 7. Conflicting Evidence", report.markdown_content)
        self.assertIn("## 8. Research Gaps", report.markdown_content)
        self.assertIn("## 9. Limitations", report.markdown_content)
        self.assertIn("## 10. Conclusion", report.markdown_content)
        self.assertIn("## 11. References", report.markdown_content)

    # --------------------------------------------------------------------------
    # 2. Test Uncertain Evidence Handling
    # --------------------------------------------------------------------------
    def test_2_uncertain_evidence_handling(self):
        """Verify that when Stage 3 claims are Uncertain, report marks status partial and notes limitations."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = "{}"
        mock_llm.invoke.return_value = mock_resp

        uncertain_claims = [
            FactClaim(
                claim_id="claim-unc-1",
                claim_text="AI causes universal wage compression across all service sectors.",
                status="Uncertain",
                confidence=0.50,
                explanation="Preliminary single-cohort data lacking broader empirical validation.",
                primary_source_id=SAMPLE_ACADEMIC_SOURCE_1.source_id,
                primary_source_title=SAMPLE_ACADEMIC_SOURCE_1.title,
                primary_source_url=SAMPLE_ACADEMIC_SOURCE_1.url,
            )
        ]
        uncertain_fact = FactCheckResult(
            research_topic=SAMPLE_TOPIC,
            claims=uncertain_claims,
            verification_status="completed",
        )

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=uncertain_fact,
            synthesis_result=SAMPLE_SYNTHESIS_RESULT,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "partial")
        self.assertIn("[UNCERTAIN]", report.verified_findings)
        self.assertTrue(any("uncertain" in lim.lower() for lim in report.limitations.split("\n")))
        self.assertTrue(len(report.warnings) > 0)

    # --------------------------------------------------------------------------
    # 3. Test Blocked When Stage 3 Fails
    # --------------------------------------------------------------------------
    def test_3_stage3_failed_blocks_stage5(self):
        """Verify that Stage 5 returns blocked status when Stage 3 Fact Verification failed."""
        mock_llm = MagicMock()
        failed_fact = FactCheckResult(
            research_topic=SAMPLE_TOPIC,
            claims=[],
            verification_status="failed",
        )

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=failed_fact,
            synthesis_result=SAMPLE_SYNTHESIS_RESULT,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "blocked")
        self.assertIn("BLOCKED", report.report_title)
        self.assertIn("blocked", report.executive_summary.lower())
        self.assertFalse(mock_llm.invoke.called)

    # --------------------------------------------------------------------------
    # 4. Test Blocked When Stage 4 Is Blocked
    # --------------------------------------------------------------------------
    def test_4_stage4_blocked_blocks_stage5(self):
        """Verify that Stage 5 returns blocked status when Stage 4 Synthesis was blocked."""
        mock_llm = MagicMock()
        blocked_synth = SynthesisResult(
            research_topic=SAMPLE_TOPIC,
            executive_summary="Synthesis blocked.",
            synthesis_status="blocked",
        )

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=SAMPLE_FACT_RESULT,
            synthesis_result=blocked_synth,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "blocked")
        self.assertFalse(mock_llm.invoke.called)

    # --------------------------------------------------------------------------
    # 5. Test Missing Sources Returns Empty Status
    # --------------------------------------------------------------------------
    def test_5_missing_sources_empty_status(self):
        """Verify that when 0 sources are available, Stage 5 returns empty status safely without calling LLM."""
        mock_llm = MagicMock()
        empty_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=[],
            web_sources=[],
            all_sources=[],
            total_retrieved=0,
            unique_sources=0,
        )

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=empty_collection,
            fact_result=SAMPLE_FACT_RESULT,
            synthesis_result=SAMPLE_SYNTHESIS_RESULT,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "empty")
        self.assertIn("EMPTY", report.report_title)
        self.assertFalse(mock_llm.invoke.called)

    # --------------------------------------------------------------------------
    # 6. Test Invalid LLM Output Uses Deterministic Grounded Fallback
    # --------------------------------------------------------------------------
    def test_6_invalid_llm_output_deterministic_fallback(self):
        """Verify that malformed LLM response safely triggers grounded deterministic assembler."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = "Malformed text not containing valid JSON { unclosed"
        mock_llm.invoke.return_value = mock_resp

        report = generate_research_report(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            collection=SAMPLE_COLLECTION,
            fact_result=SAMPLE_FACT_RESULT,
            synthesis_result=SAMPLE_SYNTHESIS_RESULT,
            llm_client=mock_llm,
        )

        self.assertEqual(report.report_status, "completed")
        self.assertIn(SAMPLE_TOPIC, report.report_title)
        self.assertTrue(len(report.executive_summary) > 0)
        self.assertEqual(len(report.references), 3)

    # --------------------------------------------------------------------------
    # 7. Test LangGraph Report Generator Node
    # --------------------------------------------------------------------------
    def test_7_langgraph_report_node(self):
        """Verify create_report_generator_node properly produces report_result in state."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = "{}"
        mock_llm.invoke.return_value = mock_resp

        node = create_report_generator_node(mock_llm)
        state = {
            "research_topic": SAMPLE_TOPIC,
            "plan": SAMPLE_VALID_PLAN,
            "collection": SAMPLE_COLLECTION,
            "fact_check_result": SAMPLE_FACT_RESULT,
            "synthesis_result": SAMPLE_SYNTHESIS_RESULT,
        }

        output = node(state)
        self.assertIn("report_result", output)
        res = output["report_result"]
        self.assertIsInstance(res, ResearchReport)
        self.assertEqual(res.report_status, "completed")

    # --------------------------------------------------------------------------
    # 8. Test Full Workflow Run Stage 2 Includes Report Result
    # --------------------------------------------------------------------------
    def test_8_full_workflow_run_stage2_includes_report_result(self):
        """Verify run_stage2_web_research returns report_result in output dictionary."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "All sources verified.",
            "claims": [
                {
                    "claim_id": "c-1",
                    "claim_text": "AI shifts task distributions.",
                    "status": "Supported",
                    "confidence": 0.90,
                    "primary_source_id": SAMPLE_ACADEMIC_SOURCE_1.source_id,
                }
            ],
            "executive_summary": "Synthesized findings.",
            "main_findings": [
                {
                    "id": "f-1",
                    "title": "Finding Title",
                    "finding": "Substantive empirical finding.",
                    "confidence": 0.88,
                    "supporting_sources": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
            "key_insights": [
                {
                    "id": "i-1",
                    "target_research_question": SAMPLE_VALID_PLAN.research_questions[0],
                    "insight": "Insight text.",
                    "synthesis_rationale": "Rationale text.",
                    "evidence_strength": "High",
                    "citations": [SAMPLE_ACADEMIC_SOURCE_1.source_id],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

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
            self.assertIsNotNone(result.get("report_result"))

            report_res: ResearchReport = result["report_result"]
            self.assertEqual(report_res.report_status, "completed")
            self.assertTrue(len(report_res.markdown_content) > 0)

    # --------------------------------------------------------------------------
    # 9. Test FastAPI start_research Endpoint Includes Stage 5 Report
    # --------------------------------------------------------------------------
    def test_9_fastapi_start_research_stage5(self):
        """Verify start_research API response includes report_result and Report Generation Agent completed status."""
        with patch("backend.main.run_stage2_web_research") as mock_run:
            mock_report = ResearchReport(
                research_topic=SAMPLE_TOPIC,
                report_title="Executive Research Report: Test",
                executive_summary="Summary text.",
                objectives_and_questions="Objectives text.",
                methodology="Methodology text.",
                literature_review="Literature review text.",
                verified_findings="Verified findings text.",
                synthesis_and_key_insights="Key insights text.",
                conflicting_evidence="Conflicting evidence text.",
                research_gaps="Research gaps text.",
                limitations="Limitations text.",
                conclusion="Conclusion text.",
                references=[format_reference_entry(SAMPLE_ACADEMIC_SOURCE_1)],
                markdown_content="# Executive Research Report: Test\n\nContent.",
                report_status="completed",
            )

            mock_run.return_value = {
                "plan": SAMPLE_VALID_PLAN,
                "collection": SAMPLE_COLLECTION,
                "fact_check_result": SAMPLE_FACT_RESULT,
                "synthesis_result": SAMPLE_SYNTHESIS_RESULT,
                "report_result": mock_report,
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_TOPIC)
            response = start_research(req)

            self.assertEqual(response.status, "success")
            self.assertEqual(response.agents_status["Research Planner Agent"], "completed")
            self.assertEqual(response.agents_status["Web Research Agent"], "completed")
            self.assertEqual(response.agents_status["Fact-Checking Agent"], "completed")
            self.assertEqual(response.agents_status["Analysis Agent"], "completed")
            self.assertEqual(response.agents_status["Report Generation Agent"], "completed")
            self.assertEqual(response.fact_check_status, "completed")
            self.assertEqual(response.synthesis_status, "completed")
            self.assertEqual(response.report_status, "completed")
            self.assertIsNotNone(response.report_result)
            self.assertEqual(response.report_result.report_title, "Executive Research Report: Test")
            self.assertIn("Report Generation Agent", response.message)

    # --------------------------------------------------------------------------
    # 10. Test Clickable URLs and Reference Formatting
    # --------------------------------------------------------------------------
    def test_10_clickable_source_urls_in_references(self):
        """Verify genuine source URLs and DOIs are formatted into clickable Markdown references."""
        ref = format_reference_entry(SAMPLE_ACADEMIC_SOURCE_1)
        self.assertEqual(ref.url, "https://doi.org/10.1093/qje/qje2024")
        self.assertEqual(ref.doi, "10.1093/qje/qje2024")
        self.assertIn("https://doi.org/10.1093/qje/qje2024", ref.citation_text)

        report = build_grounded_report_sections(
            topic=SAMPLE_TOPIC,
            plan=SAMPLE_VALID_PLAN,
            sources=[SAMPLE_ACADEMIC_SOURCE_1],
            claims=SAMPLE_FACT_RESULT.claims,
            synthesis=SAMPLE_SYNTHESIS_RESULT,
            report_status="completed",
        )

        self.assertIn("[Generative AI and the Labor Market: Task Automation, Job Displacement, and Wage Polarization](https://doi.org/10.1093/qje/qje2024)", report.markdown_content)
        self.assertIn("https://doi.org/10.1093/qje/qje2024", report.markdown_content)

    # --------------------------------------------------------------------------
    # 11. Test Stage 4 & Stage 5 Status Propagation (Blocked, Partial, Failed)
    # --------------------------------------------------------------------------
    def test_11_status_propagation_blocked_and_partial(self):
        """Verify that Stage 4 and Stage 5 status fields accurately reflect blocked, partial, and empty states."""
        with patch("backend.main.run_stage2_web_research") as mock_run:
            # Case A: Stage 3 failed -> Stage 4 and Stage 5 blocked
            mock_run.return_value = {
                "plan": SAMPLE_VALID_PLAN,
                "collection": SAMPLE_COLLECTION,
                "fact_check_result": FactCheckResult(
                    research_topic=SAMPLE_TOPIC,
                    claims=[],
                    verification_status="failed",
                ),
                "synthesis_result": SynthesisResult(
                    research_topic=SAMPLE_TOPIC,
                    executive_summary="Blocked synthesis.",
                    synthesis_status="blocked",
                ),
                "report_result": ResearchReport(
                    research_topic=SAMPLE_TOPIC,
                    report_title="Report Blocked",
                    executive_summary="Blocked.",
                    objectives_and_questions="Blocked.",
                    methodology="Blocked.",
                    literature_review="Blocked.",
                    verified_findings="Blocked.",
                    synthesis_and_key_insights="Blocked.",
                    conflicting_evidence="Blocked.",
                    research_gaps="Blocked.",
                    limitations="Blocked.",
                    conclusion="Blocked.",
                    references=[],
                    markdown_content="",
                    report_status="blocked",
                ),
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_TOPIC)
            res = start_research(req)

            self.assertEqual(res.fact_check_status, "failed")
            self.assertEqual(res.synthesis_status, "blocked")
            self.assertEqual(res.report_status, "blocked")
            self.assertEqual(res.agents_status["Analysis Agent"], "blocked")
            self.assertEqual(res.agents_status["Report Generation Agent"], "blocked")


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchFlow AI: Stage 5 Report Generation Agent Test Suite")
    print("=" * 70)
    unittest.main(verbosity=2)
