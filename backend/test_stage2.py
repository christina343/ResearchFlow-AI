import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

# Ensure backend package can be imported from parent directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from backend.academic_retriever import (
    parse_crossref_item,
    parse_openalex_work,
    parse_semantic_scholar_paper,
    reconstruct_openalex_abstract,
    retrieve_academic_papers_for_plan,
    search_crossref,
    search_openalex,
    search_semantic_scholar,
)
from backend.main import ResearchStartRequest, app, start_research
from backend.planner_schema import ResearchPlan
from backend.research_schema import ResearchCollection, ResearchSource
from backend.source_processor import (
    calculate_source_relevance,
    deduplicate_sources,
    generate_source_id,
    normalize_doi,
    normalize_title,
    normalize_url,
    rank_and_filter_sources,
)
from backend.web_researcher_agent import (
    build_full_research_workflow,
    run_stage2_web_research,
    source_processing_node,
)
from backend.web_retriever import (
    parse_web_search_result,
    retrieve_web_sources_for_plan,
    search_duckduckgo_html,
    search_duckduckgo_library,
    search_serper,
    search_tavily,
    search_web_multi_provider,
)

# Mocked Plan for Deterministic Testing
SAMPLE_PLAN_DATA = {
    "research_topic": "Impact of Artificial Intelligence on Employment Opportunities and Future Job Skills",
    "research_objective": "To empirically investigate how artificial intelligence and generative models impact task automation, occupational exposure, wage polarization, and worker reskilling demands.",
    "research_questions": [
        "How does task automation by generative AI affect employment displacement across knowledge-intensive versus manual occupations?",
        "What empirical evidence demonstrates skill-biased technological change and wage polarization driven by enterprise AI adoption?",
        "To what extent do institutional reskilling initiatives mitigate structural unemployment in AI-displaced worker cohorts?",
        "Which emerging occupational categories and job skill competencies are expanding most rapidly due to generative AI integration?",
    ],
    "search_keywords": [
        "Task-Biased Automation",
        "Occupational Exposure Index",
        "Skill-Biased Technological Change",
        "Wage Distribution Disparities",
        "Workforce Reskilling Policy",
        "Labor Market Polarization",
        "Generative AI Employment",
    ],
    "search_queries": [
        "artificial intelligence task automation employment displacement",
        "generative AI occupational exposure labor market wage polarization",
        "skill biased technological change labor demand reskilling",
        "workforce reskilling future job skills AI adoption",
    ],
    "research_subtopics": [
        "Task Automation and Displacement Dynamics",
        "Skill-Biased Change and Wage Distribution",
        "Institutional Reskilling Policies",
        "Emerging Job Skills and Occupations",
    ],
    "research_scope": "Examines labor economics and workforce transitions in OECD nations from 2018 to 2026, focusing on firm-level AI adoption and worker retraining.",
}

SAMPLE_PLAN = ResearchPlan.model_validate(SAMPLE_PLAN_DATA)

# Sample Semantic Scholar API payload
SAMPLE_S2_PAPER = {
    "paperId": "abcdef1234567890",
    "title": "Generative AI and the Labor Market: Task Automation, Job Displacement, and Wage Polarization",
    "authors": [
        {"authorId": "101", "name": "Dr. Daron Acemoglu"},
        {"authorId": "102", "name": "Dr. Pascual Restrepo"},
    ],
    "year": 2024,
    "publicationDate": "2024-03-15",
    "abstract": "We evaluate how task-biased automation by generative AI alters labor market demand, wage polarization, and workforce skill requirements across diverse occupations.",
    "url": "https://www.semanticscholar.org/paper/abcdef1234567890",
    "venue": "Quarterly Journal of Economics",
    "citationCount": 184,
    "openAccessPdf": {
        "url": "https://nber.org/papers/w31234.pdf",
        "status": "GREEN",
    },
    "externalIds": {
        "DOI": "10.1093/qje/qje2024",
        "CorpusId": 268500123,
    },
}

# Sample OpenAlex API payload
SAMPLE_OPENALEX_WORK = {
    "id": "https://openalex.org/W312567890",
    "doi": "https://doi.org/10.1093/qje/qje2024",
    "title": "Generative AI and the Labor Market: Task Automation, Job Displacement, and Wage Polarization",
    "publication_year": 2024,
    "publication_date": "2024-03-15",
    "primary_location": {
        "landing_page_url": "https://doi.org/10.1093/qje/qje2024",
        "source": {"display_name": "Quarterly Journal of Economics"},
        "pdf_url": "https://nber.org/papers/w31234.pdf",
    },
    "authorships": [
        {"author": {"display_name": "Daron Acemoglu"}},
        {"author": {"display_name": "Pascual Restrepo"}},
    ],
    "abstract_inverted_index": {
        "We": [0],
        "evaluate": [1],
        "how": [2],
        "task-biased": [3],
        "automation": [4],
        "by": [5],
        "generative": [6],
        "AI": [7],
        "alters": [8],
        "labor": [9],
        "market": [10],
        "demand.": [11],
    },
    "cited_by_count": 184,
}

# Sample Crossref API payload
SAMPLE_CROSSREF_ITEM = {
    "DOI": "10.1093/qje/qjaa040",
    "title": ["Tasks, Automation, and the Rise in U.S. Wage Inequality"],
    "author": [
        {"given": "Daron", "family": "Acemoglu"},
        {"given": "Pascual", "family": "Restrepo"},
    ],
    "published-print": {
        "date-parts": [[2022, 5, 1]]
    },
    "URL": "https://doi.org/10.1093/qje/qjaa040",
    "container-title": ["The Quarterly Journal of Economics"],
    "is-referenced-by-count": 450,
    "link": [
        {
            "URL": "https://academic.oup.com/qje/article-pdf/137/2/805/43794403/qjaa040.pdf",
            "content-type": "application/pdf",
        }
    ],
}


class TestStage2MultiProviderRetrieval(unittest.TestCase):
    """
    Comprehensive unit and regression test suite for Stage 2 Multi-Provider Retrieval.
    Covers Semantic Scholar, OpenAlex, Crossref, DuckDuckGo HTML, Tavily, Serper,
    cross-provider deduplication, source count reconciliation, and agent status.
    """

    # --------------------------------------------------------------------------
    # Test 1: Semantic Scholar 429 fallback to OpenAlex
    # --------------------------------------------------------------------------
    @patch("time.sleep")
    def test_semantic_scholar_429_fallback_to_openalex(self, mock_sleep):
        """
        Verify that when Semantic Scholar returns HTTP 429 on all attempts,
        the retriever falls back to OpenAlex and retrieves academic papers successfully.
        """
        mock_client = MagicMock()

        def mock_get(url, *args, **kwargs):
            resp = MagicMock()
            if "api.semanticscholar.org" in url:
                resp.status_code = 429
                resp.headers = {"Retry-After": "1"}
            elif "api.openalex.org" in url:
                resp.status_code = 200
                resp.json.return_value = {"results": [SAMPLE_OPENALEX_WORK]}
            else:
                resp.status_code = 404
            return resp

        mock_client.get.side_effect = mock_get

        papers, errors, warnings, providers = retrieve_academic_papers_for_plan(
            queries=["ai labor market automation"],
            keywords=[],
            limit_per_query=2,
            min_sufficient_papers=1,
            client=mock_client,
        )

        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0].title, SAMPLE_OPENALEX_WORK["title"])
        self.assertEqual(papers[0].source_provider, "openalex")
        self.assertIn("openalex", providers)
        self.assertTrue(any("semantic scholar" in w.lower() for w in warnings))

    # --------------------------------------------------------------------------
    # Test 2: OpenAlex failure fallback to Crossref
    # --------------------------------------------------------------------------
    @patch("time.sleep")
    def test_openalex_failure_fallback_to_crossref(self, mock_sleep):
        """
        Verify that when both Semantic Scholar and OpenAlex fail or return 0,
        the retriever activates Fallback 2: Crossref, recovering valid papers.
        """
        mock_client = MagicMock()

        def mock_get(url, *args, **kwargs):
            resp = MagicMock()
            if "api.semanticscholar.org" in url:
                resp.status_code = 429
                resp.headers = {}
            elif "api.openalex.org" in url:
                resp.status_code = 500
                resp.text = "Internal Server Error"
            elif "api.crossref.org" in url:
                resp.status_code = 200
                resp.json.return_value = {
                    "message": {
                        "items": [SAMPLE_CROSSREF_ITEM]
                    }
                }
            else:
                resp.status_code = 404
            return resp

        mock_client.get.side_effect = mock_get

        papers, errors, warnings, providers = retrieve_academic_papers_for_plan(
            queries=["tasks automation wage inequality"],
            keywords=[],
            limit_per_query=2,
            min_sufficient_papers=1,
            client=mock_client,
        )

        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0].title, "Tasks, Automation, and the Rise in U.S. Wage Inequality")
        self.assertEqual(papers[0].source_provider, "crossref")
        self.assertIn("crossref", providers)

    # --------------------------------------------------------------------------
    # Test 3: Crossref response parsing
    # --------------------------------------------------------------------------
    def test_crossref_response_parsing(self):
        """
        Verify that Crossref JSON records are accurately parsed into ResearchSource
        with authors, DOI, year, publication date, PDF URL, and venue.
        """
        source = parse_crossref_item(SAMPLE_CROSSREF_ITEM, "tasks automation")
        self.assertIsNotNone(source)
        self.assertEqual(source.title, "Tasks, Automation, and the Rise in U.S. Wage Inequality")
        self.assertEqual(source.authors, ["Daron Acemoglu", "Pascual Restrepo"])
        self.assertEqual(source.doi, "10.1093/qje/qjaa040")
        self.assertEqual(source.year, 2022)
        self.assertEqual(source.publication_date, "2022-05-01")
        self.assertEqual(source.venue, "The Quarterly Journal of Economics")
        self.assertEqual(source.citation_count, 450)
        self.assertEqual(source.source_type, "academic_paper")
        self.assertEqual(source.source_provider, "crossref")
        self.assertTrue(source.open_access_pdf_url.endswith(".pdf"))

    # --------------------------------------------------------------------------
    # Test 4: Cross-provider deduplication
    # --------------------------------------------------------------------------
    def test_cross_provider_deduplication(self):
        """
        Verify that a paper returned by both Semantic Scholar and OpenAlex/Crossref
        is cleanly deduplicated by DOI or title and enriched into one single record.
        """
        s2_paper = parse_semantic_scholar_paper(SAMPLE_S2_PAPER, "ai labor")
        openalex_paper = parse_openalex_work(SAMPLE_OPENALEX_WORK, "ai labor")

        self.assertIsNotNone(s2_paper)
        self.assertIsNotNone(openalex_paper)

        # Both represent DOI 10.1093/qje/qje2024
        deduped = deduplicate_sources([s2_paper, openalex_paper])

        self.assertEqual(len(deduped), 1)
        # Should preserve citation count and enriched fields
        self.assertEqual(deduped[0].doi, "10.1093/qje/qje2024")
        self.assertEqual(deduped[0].year, 2024)

    # --------------------------------------------------------------------------
    # Test 5: Missing abstracts and metadata handling
    # --------------------------------------------------------------------------
    def test_missing_abstracts_and_metadata_handling(self):
        """
        Verify that papers with missing abstracts, missing dates, or missing authors
        are handled gracefully without throwing exceptions or corrupting pipelines.
        """
        # Test OpenAlex linear abstract reconstruction
        reconstructed = reconstruct_openalex_abstract({
            "The": [0],
            "impact": [1],
            "of": [2],
            "automation": [3],
        })
        self.assertEqual(reconstructed, "The impact of automation")

        # Test empty inverted index returns None
        self.assertIsNone(reconstruct_openalex_abstract({}))
        self.assertIsNone(reconstruct_openalex_abstract(None))

        # Bare minimum Crossref item
        bare_crossref = {
            "title": ["Bare Minimum Working Paper"],
            "DOI": "10.1000/182",
        }
        parsed = parse_crossref_item(bare_crossref, "query")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.title, "Bare Minimum Working Paper")
        self.assertEqual(parsed.authors, [])
        self.assertIsNone(parsed.abstract)
        self.assertIsNone(parsed.year)

    # --------------------------------------------------------------------------
    # Test 6: DuckDuckGo failure handling
    # --------------------------------------------------------------------------
    def test_duckduckgo_failure_handling(self):
        """
        Verify that when DuckDuckGo HTML returns a 429 rate limit or network error,
        it logs a warning, does NOT crash, and returns an empty list with error message.
        """
        mock_client = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_client.post.return_value = mock_resp

        sources, err = search_duckduckgo_html("ai future jobs", client=mock_client)
        self.assertEqual(len(sources), 0)
        self.assertIsNotNone(err)
        self.assertIn("rate limit", err.lower())

    # --------------------------------------------------------------------------
    # Test 7: Optional web provider configuration (Tavily & Serper adapter)
    # --------------------------------------------------------------------------
    def test_optional_web_provider_configuration(self):
        """
        Verify that Tavily and Serper search adapters properly call their APIs
        and construct ResearchSource records with source_provider tagged.
        """
        mock_client = MagicMock()

        # Test Tavily
        mock_tavily_resp = MagicMock()
        mock_tavily_resp.status_code = 200
        mock_tavily_resp.json.return_value = {
            "results": [
                {
                    "title": "OECD Employment Outlook AI",
                    "url": "https://www.oecd.org/employment/ai.htm",
                    "content": "Analysis of job market changes.",
                }
            ]
        }
        mock_client.post.return_value = mock_tavily_resp

        tavily_sources, err = search_tavily("oecd ai jobs", api_key="test-tavily-key", client=mock_client)
        self.assertEqual(len(tavily_sources), 1)
        self.assertEqual(tavily_sources[0].source_provider, "tavily")
        self.assertIsNone(err)

        # Test Serper
        mock_serper_resp = MagicMock()
        mock_serper_resp.status_code = 200
        mock_serper_resp.json.return_value = {
            "organic": [
                {
                    "title": "ILO AI and Future Work Report",
                    "link": "https://www.ilo.org/report",
                    "snippet": "Global employment trends.",
                }
            ]
        }
        mock_client.post.return_value = mock_serper_resp

        serper_sources, err = search_serper("ilo ai report", api_key="test-serper-key", client=mock_client)
        self.assertEqual(len(serper_sources), 1)
        self.assertEqual(serper_sources[0].source_provider, "serper")
        self.assertIsNone(err)

    # --------------------------------------------------------------------------
    # Test 8: Preservation of successful academic results when web search fails
    # --------------------------------------------------------------------------
    def test_preservation_of_successful_academic_results_when_web_fails(self):
        """
        Verify that successful academic papers (e.g. from OpenAlex/Crossref) are
        preserved in full when web search fails completely.
        """
        acad_src = parse_crossref_item(SAMPLE_CROSSREF_ITEM, "ai automation")

        state = {
            "research_topic": SAMPLE_PLAN.research_topic,
            "plan": SAMPLE_PLAN,
            "error": None,
            "raw_academic_papers": [acad_src],
            "raw_web_sources": [],  # Web search failed completely
            "retrieval_errors": ["DuckDuckGo HTML search error: connection timed out"],
            "retrieval_warnings": [],
            "academic_providers_used": ["crossref"],
        }

        output = source_processing_node(state)
        collection: ResearchCollection = output["collection"]

        self.assertIsNotNone(collection)
        self.assertEqual(len(collection.academic_papers), 1)
        self.assertEqual(len(collection.web_sources), 0)
        self.assertEqual(collection.total_retrieved, 1)
        self.assertEqual(collection.unique_sources, 1)
        self.assertEqual(collection.academic_retrieval_status, "completed")
        self.assertEqual(collection.web_search_status, "failed")
        self.assertIn("crossref", collection.academic_providers_used)

    # --------------------------------------------------------------------------
    # Test 9: Accurate partial status reporting
    # --------------------------------------------------------------------------
    def test_accurate_partial_status(self):
        """
        Verify that when academic retrieval succeeds and web fails (or vice versa),
        the Web Research Agent status in start_research is PARTIAL, not COMPLETED or FAILED.
        """
        with patch("backend.main.run_stage2_web_research") as mock_run:
            acad_paper = parse_crossref_item(SAMPLE_CROSSREF_ITEM, "ai labor")
            mock_collection = ResearchCollection(
                research_topic=SAMPLE_PLAN.research_topic,
                academic_papers=[acad_paper],
                web_sources=[],  # Web retrieval failed
                all_sources=[acad_paper],
                total_retrieved=1,
                unique_sources=1,
                academic_retrieval_status="completed",
                web_search_status="failed",
                errors=["Web search unavailable"],
                academic_providers_used=["crossref"],
            )
            mock_run.return_value = {
                "plan": SAMPLE_PLAN,
                "collection": mock_collection,
                "error": None,
            }

            req = ResearchStartRequest(research_topic=SAMPLE_PLAN.research_topic)
            response = start_research(req)

            self.assertEqual(response.agents_status["Web Research Agent"], "partial")
            self.assertEqual(response.academic_retrieval_status, "completed")
            self.assertEqual(response.web_search_status, "failed")
            self.assertIn("partial", response.message.lower())
            self.assertEqual(response.academic_providers_used, ["crossref"])

    # --------------------------------------------------------------------------
    # Test 10: Accurate source count reconciliation
    # --------------------------------------------------------------------------
    def test_accurate_source_count_reconciliation(self):
        """
        Verify exact mathematical reconciliation:
          Total raw retrieved = sum of raw items across APIs before deduplication
          Unique sources = len(academic_papers) + len(web_sources)
        """
        acad_src1 = parse_semantic_scholar_paper(SAMPLE_S2_PAPER, "ai employment")
        acad_src2 = parse_openalex_work(SAMPLE_OPENALEX_WORK, "ai employment")  # duplicate of S2 paper
        web_valid = ResearchSource(
            source_id="web-1",
            title="OECD Employment Outlook: Artificial Intelligence and the Labor Market",
            url="https://www.oecd.org/employment/outlook/",
            source_type="web_source",
            abstract="OECD analysis of workforce reskilling, wage inequality, and employment exposure to AI technologies.",
        )
        web_irrelevant = ResearchSource(
            source_id="web-2",
            title="OpenAI General Platform Documentation",
            url="https://platform.openai.com/docs",
            source_type="web_source",
            abstract="Quickstart guide for artificial intelligence API models.",
        )

        state = {
            "research_topic": SAMPLE_PLAN.research_topic,
            "plan": SAMPLE_PLAN,
            "error": None,
            "raw_academic_papers": [acad_src1, acad_src2],  # 2 raw academic
            "raw_web_sources": [web_valid, web_irrelevant],   # 2 raw web
            "retrieval_errors": [],
            "retrieval_warnings": [],
            "academic_providers_used": ["semantic_scholar", "openalex"],
        }

        output = source_processing_node(state)
        collection: ResearchCollection = output["collection"]

        # Raw total = 2 academic + 2 web = 4
        self.assertEqual(collection.total_retrieved, 4)
        # Deduplication merges the two identical papers into 1; web_irrelevant is dropped (<0.20)
        self.assertEqual(len(collection.academic_papers), 1)
        self.assertEqual(len(collection.web_sources), 1)
        # Strict reconciliation
        self.assertEqual(collection.unique_sources, len(collection.academic_papers) + len(collection.web_sources))
        self.assertEqual(collection.unique_sources, 2)
        self.assertEqual(len(collection.all_sources), 2)


if __name__ == "__main__":
    print("=" * 70)
    print("ResearchFlow AI: Stage 2 Multi-Provider Retrieval Test Suite")
    print("=" * 70)
    unittest.main(verbosity=2)
