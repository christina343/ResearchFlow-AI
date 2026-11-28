import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure backend package can be imported from parent directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import ValidationError

from backend.fact_checker_agent import (
    _build_source_corpus_text,
    _clean_json_response,
    _post_process_claims,
    create_fact_checker_node,
    verify_facts_for_collection,
)
from backend.fact_checker_schema import (
    ClaimEvidence,
    FactCheckResult,
    FactCheckSummary,
    FactClaim,
)
from backend.main import ResearchStartRequest, app, start_research
from backend.planner_schema import ResearchPlan
from backend.research_schema import ResearchCollection, ResearchSource
from backend.web_researcher_agent import (
    build_full_research_workflow,
    run_stage2_web_research,
)

SAMPLE_TOPIC = "Impact of Artificial Intelligence on Employment Opportunities and Future Job Skills"

SAMPLE_ACADEMIC_SOURCE = ResearchSource(
    source_id="acad-acemoglu-2024",
    title="Generative AI and the Labor Market: Task Automation, Job Displacement, and Wage Polarization",
    authors=["Dr. Daron Acemoglu", "Dr. Pascual Restrepo"],
    year=2024,
    publication_date="2024-03-15",
    url="https://doi.org/10.1093/qje/qje2024",
    doi="10.1093/qje/qje2024",
    source_type="academic_paper",
    abstract="We evaluate how task-biased automation by generative AI alters labor market demand, wage polarization, and workforce skill requirements across occupations. Empirical modeling indicates a 14% displacement in routine cognitive roles.",
    relevant_passages=["Empirical modeling indicates a 14% displacement in routine cognitive roles."],
    venue="Quarterly Journal of Economics",
    citation_count=184,
    source_provider="openalex",
    relevance_score=0.92,
)

SAMPLE_WEB_SOURCE = ResearchSource(
    source_id="web-oecd-2024",
    title="OECD Employment Outlook 2024: Artificial Intelligence and Future Skills",
    authors=[],
    year=2024,
    url="https://www.oecd.org/employment/outlook/",
    source_type="web_source",
    abstract="The OECD finds that while generative AI automates routine tasks, net employment effects remain positive in industries that pair automation with workforce reskilling initiatives, expanding high-skill technical occupations.",
    relevant_passages=["Net employment effects remain positive in industries that pair automation with workforce reskilling."],
    venue="OECD Publishing",
    citation_count=None,
    source_provider="duckduckgo",
    relevance_score=0.88,
)

SAMPLE_COLLECTION = ResearchCollection(
    research_topic=SAMPLE_TOPIC,
    academic_papers=[SAMPLE_ACADEMIC_SOURCE],
    web_sources=[SAMPLE_WEB_SOURCE],
    all_sources=[SAMPLE_ACADEMIC_SOURCE, SAMPLE_WEB_SOURCE],
    total_retrieved=2,
    unique_sources=2,
    academic_retrieval_status="completed",
    web_search_status="completed",
    academic_providers_used=["openalex"],
)

SAMPLE_VALID_PLAN = ResearchPlan.model_validate({
    "research_topic": SAMPLE_TOPIC,
    "research_objective": "Evaluate AI labor market impacts on employment and job skills.",
    "research_questions": [
        "How does AI affect employment displacement across occupations?",
        "What wage disparities emerge from skill-biased technological change?",
        "How do reskilling programs mitigate structural displacement?",
        "What new occupational skills are expanding most rapidly?",
    ],
    "search_keywords": [
        "Task Automation",
        "Wage Polarization",
        "Reskilling Policy",
        "Skill-Biased Change",
        "Labor Market Transitions",
    ],
    "search_queries": [
        "ai employment displacement",
        "task automation wage inequality",
        "skill biased technological change labor",
        "workforce reskilling policy AI adoption",
    ],
    "research_subtopics": [
        "Task Automation Dynamics",
        "Wage Inequality Impact",
        "Institutional Reskilling Policies",
    ],
    "research_scope": "Examines OECD nation labor market transitions between 2020 and 2026.",
})


class TestStage3FactVerification(unittest.TestCase):
    """
    Offline test suite for Stage 3 Fact Verification Agent using mocked LLM responses.
    Directly tests:
      1. Supported claims
      2. Contradicted claims
      3. Uncertain claims
      4. Empty Stage 2 results
      5. Missing source information
      6. Invalid LLM output
      7. LangGraph workflow integration
      8. FastAPI start_research response serialization
    """

    # --------------------------------------------------------------------------
    # 1. Test Supported Claims
    # --------------------------------------------------------------------------
    def test_1_supported_claims(self):
        """Verify extraction and processing of Supported claims with backing evidence."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "Empirical studies agree that AI automates cognitive sub-tasks.",
            "claims": [
                {
                    "claim_id": "claim-1",
                    "claim_text": "Generative AI automates routine cognitive sub-tasks in knowledge professions.",
                    "status": "Supported",
                    "confidence": 0.92,
                    "explanation": "Corroborated by Acemoglu & Restrepo (2024) and OECD (2024) workforce analyses.",
                    "primary_source_id": "acad-acemoglu-2024",
                    "evidence": [
                        {
                            "source_id": "acad-acemoglu-2024",
                            "snippet": "Empirical modeling indicates a 14% displacement in routine cognitive roles.",
                            "stance": "SUPPORTS",
                        },
                        {
                            "source_id": "web-oecd-2024",
                            "snippet": "The OECD finds that while generative AI automates routine tasks, net effects depend on reskilling.",
                            "stance": "SUPPORTS",
                        },
                    ],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        claim = result.claims[0]
        self.assertEqual(claim.status, "Supported")
        self.assertGreaterEqual(claim.confidence, 0.90)
        self.assertEqual(claim.primary_source_id, "acad-acemoglu-2024")
        self.assertEqual(claim.primary_source_url, SAMPLE_ACADEMIC_SOURCE.url)
        self.assertEqual(len(claim.evidence), 2)
        self.assertEqual(claim.evidence[0].stance, "SUPPORTS")
        self.assertEqual(claim.evidence[0].source_url, SAMPLE_ACADEMIC_SOURCE.url)
        self.assertEqual(claim.evidence[1].stance, "SUPPORTS")
        self.assertEqual(claim.evidence[1].source_url, SAMPLE_WEB_SOURCE.url)
        # Summary counts
        self.assertEqual(result.summary.total_claims, 1)
        self.assertEqual(result.summary.supported_claims, 1)
        self.assertEqual(result.summary.contradicted_claims, 0)
        self.assertEqual(result.summary.uncertain_claims, 0)

    # --------------------------------------------------------------------------
    # 2. Test Contradicted Claims
    # --------------------------------------------------------------------------
    def test_2_contradicted_claims(self):
        """Verify extraction of Contradicted claims where empirical findings diverge."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "Active disagreement regarding net global employment trajectories.",
            "claims": [
                {
                    "claim_id": "claim-2",
                    "claim_text": "Enterprise generative AI adoption leads to permanent net job loss across all sectors.",
                    "status": "Contradicted",
                    "confidence": 0.88,
                    "explanation": "Contradicted by OECD (2024) empirical findings showing positive net employment in reskilled cohorts.",
                    "primary_source_id": "acad-acemoglu-2024",
                    "evidence": [
                        {
                            "source_id": "web-oecd-2024",
                            "snippet": "Net employment effects remain positive in industries that pair automation with workforce reskilling.",
                            "stance": "CONTRADICTS",
                        }
                    ],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        claim = result.claims[0]
        self.assertEqual(claim.status, "Contradicted")
        self.assertIn("OECD", claim.explanation)
        self.assertEqual(len(claim.evidence), 1)
        self.assertEqual(claim.evidence[0].stance, "CONTRADICTS")
        self.assertEqual(claim.evidence[0].source_url, SAMPLE_WEB_SOURCE.url)
        # Summary counts
        self.assertEqual(result.summary.total_claims, 1)
        self.assertEqual(result.summary.supported_claims, 0)
        self.assertEqual(result.summary.contradicted_claims, 1)
        self.assertEqual(result.summary.uncertain_claims, 0)

    # --------------------------------------------------------------------------
    # 3. Test Uncertain Claims
    # --------------------------------------------------------------------------
    def test_3_uncertain_claims(self):
        """Verify extraction of Uncertain claims with preliminary or inconclusive evidence."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "Preliminary projections lack consensus.",
            "claims": [
                {
                    "claim_id": "claim-3",
                    "claim_text": "Quantum neural models will displace 50% of software engineers by 2026.",
                    "status": "Uncertain",
                    "confidence": 0.45,
                    "explanation": "Isolated preliminary assertion without empirical corroboration in peer-reviewed literature.",
                    "primary_source_id": "web-oecd-2024",
                    "evidence": [
                        {
                            "source_id": "web-oecd-2024",
                            "snippet": "Long-term projections on advanced computing paradigms remain uncertain.",
                            "stance": "MENTIONS",
                        }
                    ],
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        claim = result.claims[0]
        self.assertEqual(claim.status, "Uncertain")
        # Summary counts
        self.assertEqual(result.summary.total_claims, 1)
        self.assertEqual(result.summary.supported_claims, 0)
        self.assertEqual(result.summary.contradicted_claims, 0)
        self.assertEqual(result.summary.uncertain_claims, 1)

    # --------------------------------------------------------------------------
    # 4. Test Empty Stage 2 Results
    # --------------------------------------------------------------------------
    def test_4_empty_stage2_results(self):
        """Verify that when Stage 2 returns 0 sources, Stage 3 returns empty status without crashing."""
        mock_llm = MagicMock()
        empty_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=[],
            web_sources=[],
            all_sources=[],
            total_retrieved=0,
            unique_sources=0,
        )

        result = verify_facts_for_collection(SAMPLE_TOPIC, empty_collection, mock_llm)

        self.assertEqual(result.verification_status, "empty")
        self.assertEqual(len(result.claims), 0)
        self.assertEqual(result.summary.total_claims, 0)
        self.assertEqual(result.summary.supported_claims, 0)
        self.assertEqual(result.summary.contradicted_claims, 0)
        self.assertEqual(result.summary.uncertain_claims, 0)
        self.assertTrue(len(result.warnings) > 0)
        # LLM must not be called when source corpus is empty
        self.assertFalse(mock_llm.invoke.called)

        # Test with None collection as well
        result_none = verify_facts_for_collection(SAMPLE_TOPIC, None, mock_llm)
        self.assertEqual(result_none.verification_status, "empty")

    # --------------------------------------------------------------------------
    # 5. Test Missing Source Information
    # --------------------------------------------------------------------------
    def test_5_missing_source_information(self):
        """Verify robust handling when sources lack abstracts, URLs, or when model invents source IDs."""
        sparse_source = ResearchSource(
            source_id="sparse-1",
            title="Sparse Literature Record",
            authors=[],
            year=None,
            url=None,
            doi=None,
            source_type="academic_paper",
            abstract=None,
            relevant_passages=[],  # No abstract, no passages, no url
        )
        sparse_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=[sparse_source],
            web_sources=[],
            all_sources=[sparse_source],
            total_retrieved=1,
            unique_sources=1,
        )

        mock_llm = MagicMock()
        mock_resp = MagicMock()
        # Model returns a claim with hallucinated source_id and missing evidence fields
        mock_resp.content = json.dumps({
            "claims": [
                {
                    "claim_id": "claim-missing",
                    "claim_text": "Finding based on minimal metadata.",
                    "status": "Inconclusive",  # Non-standard status, must normalize to 'Uncertain'
                    "primary_source_id": "nonexistent-id-999",  # Hallucinated ID
                    "evidence": [
                        {
                            "source_id": "unknown-evidence-id",
                            "snippet": "",  # Empty snippet
                        }
                    ],
                }
            ]
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, sparse_collection, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        claim = result.claims[0]
        # Non-standard status was safely normalized to Uncertain
        self.assertEqual(claim.status, "Uncertain")
        # Hallucinated primary_source_id fell back safely to existing sparse source
        self.assertEqual(claim.primary_source_id, sparse_source.source_id)
        self.assertEqual(claim.primary_source_title, sparse_source.title)
        self.assertIsNone(claim.primary_source_url)
        # Evidence snippet fell back to title rather than empty string
        self.assertEqual(len(claim.evidence), 1)
        self.assertEqual(claim.evidence[0].snippet, sparse_source.title)

    # --------------------------------------------------------------------------
    # 6. Test Invalid LLM Output
    # --------------------------------------------------------------------------
    def test_6_invalid_llm_output(self):
        """Verify that malformed JSON, non-JSON text, or list responses are caught without crashing."""
        mock_llm = MagicMock()

        # Case A: Syntax error in JSON
        mock_resp_a = MagicMock()
        mock_resp_a.content = "This is plain conversational text without any JSON structure."
        mock_llm.invoke.return_value = mock_resp_a

        result_a = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)
        self.assertEqual(result_a.verification_status, "failed")
        self.assertEqual(len(result_a.claims), 0)
        self.assertTrue(len(result_a.warnings) > 0)

        # Case B: Top-level JSON is a list instead of a dict
        mock_resp_b = MagicMock()
        mock_resp_b.content = json.dumps(["claim 1", "claim 2"])
        mock_llm.invoke.return_value = mock_resp_b

        result_b = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)
        self.assertEqual(result_b.verification_status, "failed")
        self.assertEqual(len(result_b.claims), 0)

        # Case C: Empty string response
        mock_resp_c = MagicMock()
        mock_resp_c.content = ""
        mock_llm.invoke.return_value = mock_resp_c

        result_c = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)
        self.assertEqual(result_c.verification_status, "failed")
        self.assertEqual(len(result_c.claims), 0)

    # --------------------------------------------------------------------------
    # 7. LangGraph Workflow Integration Test
    # --------------------------------------------------------------------------
    def test_7_langgraph_workflow_integration(self):
        """Verify end-to-end LangGraph state graph executes fact_checker node cleanly."""
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "All sources analyzed.",
            "claims": [
                {
                    "claim_id": "c-1",
                    "claim_text": "Routine cognitive tasks face automation.",
                    "status": "Supported",
                    "confidence": 0.90,
                    "primary_source_id": SAMPLE_ACADEMIC_SOURCE.source_id,
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        mock_search_fn = MagicMock(return_value=([SAMPLE_WEB_SOURCE], None))

        with patch("backend.web_researcher_agent.retrieve_academic_papers_for_plan") as mock_acad:
            mock_acad.return_value = ([SAMPLE_ACADEMIC_SOURCE], [], [], ["openalex"])

            result = run_stage2_web_research(
                topic=SAMPLE_TOPIC,
                existing_plan=SAMPLE_VALID_PLAN,
                custom_llm=mock_llm,
                custom_web_search_fn=mock_search_fn,
            )

            self.assertIsNotNone(result.get("plan"))
            self.assertIsNotNone(result.get("collection"))
            self.assertIsNotNone(result.get("fact_check_result"))

            fact_res: FactCheckResult = result["fact_check_result"]
            self.assertEqual(fact_res.verification_status, "completed")
            self.assertEqual(len(fact_res.claims), 1)
            self.assertEqual(fact_res.claims[0].status, "Supported")

    # --------------------------------------------------------------------------
    # 8. FastAPI start_research Serialization
    # --------------------------------------------------------------------------
    def test_8_fastapi_start_research_response(self):
        """Verify start_research response model includes fact_check_result and updates agent status."""
        with patch("backend.main.run_stage2_web_research") as mock_run:
            fact_result = FactCheckResult(
                research_topic=SAMPLE_TOPIC,
                claims=[
                    FactClaim(
                        claim_id="claim-1",
                        claim_text="AI automates routine cognitive tasks.",
                        status="Supported",
                        confidence=0.9,
                        explanation="Corroborated across multiple studies.",
                        primary_source_id=SAMPLE_ACADEMIC_SOURCE.source_id,
                        primary_source_title=SAMPLE_ACADEMIC_SOURCE.title,
                        primary_source_url=SAMPLE_ACADEMIC_SOURCE.url,
                        evidence=[],
                    )
                ],
                summary=FactCheckSummary(
                    total_claims=1,
                    supported_claims=1,
                    contradicted_claims=0,
                    uncertain_claims=0,
                    consensus_summary="Consensus is established.",
                ),
                verification_status="completed",
            )

            mock_run.return_value = {
                "plan": SAMPLE_VALID_PLAN,
                "collection": SAMPLE_COLLECTION,
                "fact_check_result": fact_result,
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_TOPIC)
            response = start_research(req)

            self.assertEqual(response.status, "success")
            self.assertEqual(response.agents_status["Research Planner Agent"], "completed")
            self.assertEqual(response.agents_status["Web Research Agent"], "completed")
            self.assertEqual(response.agents_status["Fact-Checking Agent"], "completed")
            self.assertIsNotNone(response.fact_check_result)
            self.assertEqual(len(response.fact_check_result.claims), 1)
            self.assertEqual(response.fact_check_result.claims[0].status, "Supported")
            self.assertIn("Fact-Checking Agent", response.message)

    # --------------------------------------------------------------------------
    # 9. Test Actual Stage 2 Source Format Integration (5 Sources)
    # --------------------------------------------------------------------------
    def test_9_actual_stage2_source_format_integration(self):
        """
        Verify that Stage 3 accepts a realistic 5-source Stage 2 collection
        (3 academic papers + 2 web sources with full metadata) without rejection.
        """
        sources_5 = [
            ResearchSource(
                source_id="openalex-W2145892",
                title="Automation, Task Displacement, and Labor Dynamics in the 21st Century",
                authors=["Daron Acemoglu", "Pascual Restrepo"],
                year=2023,
                publication_date="2023-05-10",
                url="https://doi.org/10.1086/724123",
                doi="10.1086/724123",
                source_type="academic_paper",
                abstract="Empirical econometric modeling demonstrates task displacement in routine cognitive occupations.",
                relevant_passages=["Routine cognitive jobs experience net displacement of approximately 14%."],
                venue="Journal of Political Economy",
                citation_count=412,
                source_provider="openalex",
                relevance_score=0.96,
                credibility_score=0.95,
            ),
            ResearchSource(
                source_id="s2-45812984",
                title="Generative AI at Work: Productivity and Skill Acquisition Across Cohorts",
                authors=["Erik Brynjolfsson", "Danielle Li", "Lindsey R. Raymond"],
                year=2024,
                publication_date="2024-02-15",
                url="https://www.nber.org/papers/w31161",
                doi="10.3386/w31161",
                source_type="academic_paper",
                abstract="Studying 5,000 customer support agents, we find AI assistance increases worker productivity by 14% on average.",
                relevant_passages=["Productivity gains are concentrated among novice and low-skill workers."],
                venue="NBER Working Paper Series",
                citation_count=310,
                source_provider="semantic_scholar",
                relevance_score=0.93,
                credibility_score=0.92,
            ),
            ResearchSource(
                source_id="openalex-W3912048",
                title="Wage Polarization and Technological Disruption: A Cross-National Comparative Study",
                authors=["David H. Autor", "Anna Salomons"],
                year=2022,
                publication_date="2022-11-01",
                url="https://doi.org/10.1257/aer.20221045",
                doi="10.1257/aer.20221045",
                source_type="academic_paper",
                abstract="Cross-country evidence shows employment growth polarized into high-wage and low-wage service tiers.",
                relevant_passages=["Middle-skill occupations face continuous contraction across OECD economies."],
                venue="American Economic Review",
                citation_count=520,
                source_provider="openalex",
                relevance_score=0.91,
                credibility_score=0.94,
            ),
            ResearchSource(
                source_id="web-wef-2024",
                title="Future of Jobs Report 2024: Reskilling and Occupational Transformations",
                authors=["World Economic Forum Research Team"],
                year=2024,
                publication_date=None,
                url="https://www.weforum.org/reports/future-of-jobs-2024",
                doi=None,
                source_type="web_source",
                abstract="44% of workers' core skills are expected to change by 2027 due to technological adoption.",
                relevant_passages=["Analytical thinking and tech literacy remain the highest priority skills."],
                venue="World Economic Forum",
                citation_count=None,
                source_provider="duckduckgo",
                relevance_score=0.89,
                credibility_score=0.88,
            ),
            ResearchSource(
                source_id="web-ilo-2023",
                title="Generative AI and Jobs: A Global Analysis of Potential Effects on Quantity and Quality",
                authors=["Pawel Gmyrek", "Justine Berg", "David Bescond"],
                year=2023,
                publication_date="2023-08-21",
                url="https://www.ilo.org/global/publications/working-papers/WCMS_890761",
                doi=None,
                source_type="web_source",
                abstract="Most jobs are partially exposed to automation and more likely to be augmented than substituted.",
                relevant_passages=["The greatest impact of generative AI is likely to be task augmentation."],
                venue="ILO Working Paper",
                citation_count=None,
                source_provider="duckduckgo",
                relevance_score=0.87,
                credibility_score=0.85,
            ),
        ]

        stage2_collection = ResearchCollection(
            research_topic=SAMPLE_TOPIC,
            academic_papers=sources_5[:3],
            web_sources=sources_5[3:],
            all_sources=sources_5,
            total_retrieved=5,
            unique_sources=5,
            academic_retrieval_status="completed",
            web_search_status="completed",
            academic_providers_used=["openalex", "semantic_scholar"],
        )

        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "Empirical studies converge on task augmentation rather than full occupational displacement.",
            "claims": [
                {
                    "claim_id": "claim-1",
                    "claim_text": "Generative AI increases productivity predominantly through task augmentation.",
                    "status": "Supported",
                    "confidence": 0.94,
                    "explanation": "Corroborated by Brynjolfsson et al. (2024) and ILO (2023) cross-national empirical analyses.",
                    "primary_source_id": "s2-45812984",
                    "evidence": [
                        {
                            "source_id": "s2-45812984",
                            "snippet": "Productivity gains are concentrated among novice and low-skill workers.",
                            "stance": "SUPPORTS",
                        },
                        {
                            "source_id": "web-ilo-2023",
                            "snippet": "The greatest impact of generative AI is likely to be task augmentation.",
                            "stance": "SUPPORTS",
                        },
                    ],
                },
                {
                    "claim_id": "claim-2",
                    "claim_text": "Routine cognitive occupations face 14% structural displacement without reskilling.",
                    "status": "Supported",
                    "confidence": 0.89,
                    "explanation": "Empirical modeling from Acemoglu & Restrepo (2023) aligns with Autor & Salomons (2022).",
                    "primary_source_id": "openalex-W2145892",
                    "evidence": [
                        {
                            "source_id": "openalex-W2145892",
                            "snippet": "Routine cognitive jobs experience net displacement of approximately 14%.",
                            "stance": "SUPPORTS",
                        }
                    ],
                },
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, stage2_collection, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 2)
        self.assertEqual(result.summary.total_claims, 2)
        self.assertEqual(result.summary.supported_claims, 2)
        self.assertEqual(result.summary.contradicted_claims, 0)
        self.assertEqual(result.summary.uncertain_claims, 0)
        # Ensure all source IDs match genuine corpus items
        self.assertEqual(result.claims[0].primary_source_id, "s2-45812984")
        self.assertEqual(result.claims[0].primary_source_url, "https://www.nber.org/papers/w31161")
        self.assertEqual(result.claims[1].primary_source_id, "openalex-W2145892")

    # --------------------------------------------------------------------------
    # 10. Test Unclosed Markdown Fence and Truncated JSON Recovery
    # --------------------------------------------------------------------------
    def test_10_unclosed_fence_and_truncated_output_recovery(self):
        """
        Verify that model outputs with unclosed markdown fences or outputs truncated
        midway through a subsequent claim are safely repaired and recovered.
        """
        mock_llm = MagicMock()
        mock_resp = MagicMock()
        # Truncated response missing closing fence, closing bracket and brace, cut off inside claim-2
        mock_resp.content = (
            "```json\n"
            "{\n"
            '  "consensus_summary": "Empirical studies converge on task augmentation.",\n'
            '  "claims": [\n'
            "    {\n"
            '      "claim_id": "claim-1",\n'
            '      "claim_text": "Generative AI augments knowledge worker tasks.",\n'
            '      "status": "Supported",\n'
            '      "confidence": 0.91,\n'
            '      "explanation": "Supported by multiple independent studies.",\n'
            '      "primary_source_id": "acad-acemoglu-2024",\n'
            '      "evidence": [\n'
            "        {\n"
            '          "source_id": "acad-acemoglu-2024",\n'
            '          "snippet": "Empirical modeling indicates a 14% displacement in routine cognitive roles.",\n'
            '          "stance": "SUPPORTS"\n'
            "        }\n"
            "      ]\n"
            "    },\n"
            "    {\n"
            '      "claim_id": "claim-2",\n'
            '      "claim_text": "Net job displacement is offset by reskill'
        )
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        # Truncated repair recovered claim-1 and kept verification status completed
        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].claim_id, "claim-1")
        self.assertEqual(result.claims[0].status, "Supported")

    # --------------------------------------------------------------------------
    # 11. Test Dict Collection and Fallback Sources Support
    # --------------------------------------------------------------------------
    def test_11_dict_collection_and_fallback_sources(self):
        """
        Verify that passing collection as a dictionary or with sources in academic_papers/web_sources
        rather than all_sources works seamlessly without raising AttributeError.
        """
        dict_collection = {
            "research_topic": SAMPLE_TOPIC,
            "academic_papers": [SAMPLE_ACADEMIC_SOURCE],
            "web_sources": [SAMPLE_WEB_SOURCE],
            # all_sources deliberately omitted to test fallback resolution
        }

        mock_llm = MagicMock()
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "consensus_summary": "Consensus reached.",
            "claims": [
                {
                    "claim_id": "claim-dict-1",
                    "claim_text": "Test claim from dict collection.",
                    "status": "Supported",
                    "confidence": 0.88,
                    "primary_source_id": SAMPLE_ACADEMIC_SOURCE.source_id,
                }
            ],
        })
        mock_llm.invoke.return_value = mock_resp

        result = verify_facts_for_collection(SAMPLE_TOPIC, dict_collection, mock_llm)

        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].claim_text, "Test claim from dict collection.")

    # --------------------------------------------------------------------------
    # 12. Regression Test: Incomplete Claim Cut Off at "evidence" & Empty Content Recovery
    # --------------------------------------------------------------------------
    def test_12_regression_incomplete_claim_and_empty_content_recovery(self):
        """
        Direct regression test for the exact live failure:
        1. Model cut off midway through an incomplete claim (e.g. at '"primary_source_id": "...", "e')
           before closing brace, bracket, or fence.
        2. Model content='' with JSON located in reasoning_content.
        """
        mock_llm = MagicMock()

        # Case A: Truncated inside unclosed claim before closing brace
        truncated_at_evidence = (
            '```json\n'
            '{\n'
            '  "consensus_summary": "The literature converges on task displacement effects.",\n'
            '  "claims": [\n'
            '    {\n'
            '      "claim_id": "claim-1",\n'
            '      "claim_text": "AI automation causes task displacement in routine cognitive roles.",\n'
            '      "status": "Supported",\n'
            '      "confidence": 0.90,\n'
            '      "explanation": "Multiple empirical studies confirm task-biased displacement.",\n'
            '      "primary_source_id": "acad-acemoglu-2024",\n'
            '      "e'
        )
        mock_resp_a = MagicMock()
        mock_resp_a.content = truncated_at_evidence
        mock_resp_a.additional_kwargs = {}
        mock_llm.invoke.return_value = mock_resp_a

        result_a = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)
        self.assertEqual(result_a.verification_status, "completed")
        self.assertEqual(len(result_a.claims), 1)
        self.assertEqual(result_a.claims[0].claim_id, "claim-1")
        self.assertEqual(result_a.claims[0].status, "Supported")
        self.assertEqual(result_a.claims[0].primary_source_id, "acad-acemoglu-2024")
        self.assertEqual(result_a.claims[0].primary_source_title, SAMPLE_ACADEMIC_SOURCE.title)

        # Case B: Empty content with JSON located in reasoning_content
        mock_resp_b = MagicMock()
        mock_resp_b.content = ""
        mock_resp_b.additional_kwargs = {
            "reasoning_content": (
                'Analyzing the sources...\n'
                '{\n'
                '  "consensus_summary": "Literature confirms productivity gains.",\n'
                '  "claims": [\n'
                '    {\n'
                '      "claim_id": "claim-b1",\n'
                '      "claim_text": "Generative AI increases knowledge worker productivity.",\n'
                '      "status": "Supported",\n'
                '      "confidence": 0.92,\n'
                '      "explanation": "Demonstrated across empirical enterprise trials.",\n'
                '      "primary_source_id": "acad-acemoglu-2024"\n'
                '    }\n'
                '  ]\n'
                '}'
            )
        }
        mock_llm.invoke.return_value = mock_resp_b

        result_b = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)
        self.assertEqual(result_b.verification_status, "completed")
        self.assertEqual(len(result_b.claims), 1)
        self.assertEqual(result_b.claims[0].claim_id, "claim-b1")
        self.assertEqual(result_b.claims[0].status, "Supported")

    # --------------------------------------------------------------------------
    # 13. Empty Response Triggers Compact Retry
    # --------------------------------------------------------------------------
    def test_13_empty_response_triggers_compact_retry_success(self):
        """
        Verify that when Attempt 1 returns empty content (e.g. reasoning tokens consumed
        or finish_reason=length), Stage 3 retries once with a compact prompt and succeeds.
        """
        mock_llm = MagicMock()

        # Attempt 1: Empty response with finish_reason length
        resp1 = MagicMock()
        resp1.content = ""
        resp1.additional_kwargs = {}
        resp1.response_metadata = {
            "finish_reason": "length",
            "token_usage": {"prompt_tokens": 1500, "completion_tokens": 4096, "total_tokens": 5596},
        }

        # Attempt 2: Compact retry returns valid JSON
        resp2 = MagicMock()
        resp2.content = json.dumps({
            "consensus_summary": "Compact retry consensus established.",
            "claims": [
                {
                    "claim_id": "claim-retry-1",
                    "claim_text": "AI assistance compresses skill variance.",
                    "status": "Supported",
                    "confidence": 0.88,
                    "explanation": "Corroborated by empirical studies.",
                    "primary_source_id": SAMPLE_ACADEMIC_SOURCE.source_id,
                }
            ],
        })
        resp2.additional_kwargs = {}
        resp2.response_metadata = {
            "finish_reason": "stop",
            "token_usage": {"prompt_tokens": 400, "completion_tokens": 120, "total_tokens": 520},
        }

        mock_llm.invoke.side_effect = [resp1, resp2]

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        self.assertEqual(mock_llm.invoke.call_count, 2)
        self.assertEqual(result.verification_status, "completed")
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].claim_id, "claim-retry-1")
        self.assertEqual(result.claims[0].status, "Supported")

    def test_14_empty_response_both_attempts_fails_safely(self):
        """
        Verify that when both primary attempt and compact retry return empty responses,
        Stage 3 returns verification_status='failed' with diagnostics without fabricating claims.
        """
        mock_llm = MagicMock()

        resp1 = MagicMock()
        resp1.content = ""
        resp1.additional_kwargs = {}
        resp1.response_metadata = {"finish_reason": "length", "token_usage": {"completion_tokens": 4096}}

        resp2 = MagicMock()
        resp2.content = "   "
        resp2.additional_kwargs = {}
        resp2.response_metadata = {"finish_reason": "length", "token_usage": {"completion_tokens": 4096}}

        mock_llm.invoke.side_effect = [resp1, resp2]

        result = verify_facts_for_collection(SAMPLE_TOPIC, SAMPLE_COLLECTION, mock_llm)

        self.assertEqual(mock_llm.invoke.call_count, 2)
        self.assertEqual(result.verification_status, "failed")
        self.assertEqual(len(result.claims), 0)
        self.assertTrue(any("empty response" in w.lower() for w in result.warnings))


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchFlow AI: Stage 3 Fact Verification Test Suite")
    print("=" * 70)
    unittest.main(verbosity=2)
