import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from backend.fact_checker_schema import FactCheckResult, FactClaim
from backend.planner_schema import ResearchPlan
from backend.report_schema import ReportReference, ResearchReport
from backend.research_schema import ResearchCollection, ResearchSource
from backend.synthesis_schema import SynthesisResult

logger = logging.getLogger("researchflow.report_agent")


def format_reference_entry(src: ResearchSource) -> ReportReference:
    """
    Constructs a grounded, standardized APA-style reference model from a ResearchSource.
    """
    authors_str = ", ".join(src.authors) if src.authors else "Unknown Authors"
    year_str = f"({src.year})" if src.year else "(n.d.)"
    venue_str = f" {src.venue}." if src.venue else ""
    url_str = src.url or (f"https://doi.org/{src.doi}" if src.doi else None)
    link_part = f" Available at: {url_str}" if url_str else ""

    citation_text = f"{authors_str} {year_str}. {src.title}.{venue_str}{link_part}"

    return ReportReference(
        source_id=src.source_id,
        title=src.title,
        authors=src.authors,
        year=src.year,
        venue=src.venue,
        url=url_str,
        doi=src.doi,
        source_type=src.source_type,
        citation_text=citation_text.strip(),
    )


def compile_report_to_markdown(report: ResearchReport) -> str:
    """
    Compiles all 12 scholarly report sections into a cohesive, structured Markdown document.
    """
    sections = [
        f"# {report.report_title}",
        f"\n**Investigation Topic:** {report.research_topic}  ",
        f"**Document Status:** `{report.report_status.upper()}`  ",
        "**Prepared By:** ResearchFlow AI — Autonomous Multi-Agent Academic Pipeline  ",
        "**Target Review:** University Research Supervisor / Project Review Committee  ",
        "\n---\n",
        "## 1. Executive Summary\n",
        report.executive_summary.strip(),
        "\n---\n",
        "## 2. Research Objectives and Questions\n",
        report.objectives_and_questions.strip(),
        "\n---\n",
        "## 3. Research Methodology\n",
        report.methodology.strip(),
        "\n---\n",
        "## 4. Literature Review\n",
        report.literature_review.strip(),
        "\n---\n",
        "## 5. Verified Findings\n",
        report.verified_findings.strip(),
        "\n---\n",
        "## 6. Synthesis and Key Insights\n",
        report.synthesis_and_key_insights.strip(),
        "\n---\n",
        "## 7. Conflicting Evidence\n",
        report.conflicting_evidence.strip(),
        "\n---\n",
        "## 8. Research Gaps\n",
        report.research_gaps.strip(),
        "\n---\n",
        "## 9. Limitations\n",
        report.limitations.strip(),
        "\n---\n",
        "## 10. Conclusion\n",
        report.conclusion.strip(),
        "\n---\n",
        "## 11. References\n",
    ]

    if report.references:
        for idx, ref in enumerate(report.references, 1):
            if ref.url:
                ref_line = f"{idx}. **[{ref.title}]({ref.url})**  \n   *{', '.join(ref.authors) if ref.authors else 'Authors unlisted'}* ({ref.year or 'n.d.'}). {ref.venue or ''}  \n   [Link / DOI]({ref.url})"
            else:
                ref_line = f"{idx}. **{ref.title}**  \n   *{', '.join(ref.authors) if ref.authors else 'Authors unlisted'}* ({ref.year or 'n.d.'}). {ref.venue or ''}"
            sections.append(ref_line + "\n")
    else:
        sections.append("No bibliographic citations recorded for this investigation.\n")

    return "\n".join(sections)


def build_grounded_report_sections(
    topic: str,
    plan: Optional[ResearchPlan],
    sources: List[ResearchSource],
    claims: List[FactClaim],
    synthesis: Optional[SynthesisResult],
    report_status: str = "completed",
    custom_narratives: Optional[Dict[str, str]] = None,
) -> ResearchReport:
    """
    Deterministically builds all 12 required sections directly from the verified
    typed outputs of Stages 1 through 4, ensuring zero hallucination.
    """
    narratives = custom_narratives or {}

    # 1. Report Title
    report_title = narratives.get("report_title") or f"Executive Research Report: {topic}"

    # 2. Executive Summary
    if narratives.get("executive_summary"):
        executive_summary = narratives["executive_summary"]
    elif synthesis and synthesis.executive_summary:
        executive_summary = synthesis.executive_summary
    else:
        executive_summary = (
            f"This academic report presents an autonomous multi-stage investigation into '{topic}'. "
            f"Synthesizing {len(sources)} core empirical sources across academic databases and authoritative repositories, "
            f"the investigation evaluates key findings, resolves literature consensus and debates, and outlines critical research gaps."
        )

    # 3. Research Objectives and Questions
    obj_lines = []
    if plan:
        if plan.research_objective:
            obj_lines.append(f"### Primary Research Objective\n{plan.research_objective}\n")
        if plan.research_questions:
            obj_lines.append("### Target Investigative Questions")
            for idx, q in enumerate(plan.research_questions, 1):
                obj_lines.append(f"- **Q{idx}:** {q}")
            obj_lines.append("")
        if plan.research_scope:
            obj_lines.append(f"### Research Scope & Boundaries\n{plan.research_scope}\n")
        if plan.research_subtopics:
            obj_lines.append(f"### Decomposed Sub-Topics\n" + ", ".join(plan.research_subtopics) + "\n")
    else:
        obj_lines.append(f"Investigate empirical developments, evidence consensus, and scholarly debates regarding '{topic}'.")
    objectives_and_questions = "\n".join(obj_lines)

    # 4. Research Methodology
    methodology = narratives.get("methodology") or (
        "This project employs the ResearchFlow AI autonomous multi-agent academic workflow:\n\n"
        "1. **Stage 1 (Research Planner Agent):** Formulates formal research objectives, target questions, search keywords, and decomposed sub-topics.\n"
        "2. **Stage 2 (Web Research Agent):** Queries academic graphs (Semantic Scholar, OpenAlex, Crossref) and authoritative web sources; applies cross-attribute deduplication and strict relevance thresholding (min score 0.20).\n"
        "3. **Stage 3 (Fact-Checking Agent):** Extracts empirical claims from the retrieved corpus, cross-examines findings across independent studies, and classifies each claim as Supported, Contradicted, or Uncertain.\n"
        "4. **Stage 4 (Synthesis & Insights Agent):** Maps verified claims against Stage 1 research questions, models overarching patterns, documents empirical divergences, and identifies open research gaps.\n"
        "5. **Stage 5 (Report Generation Agent):** Compiles an end-to-end executive supervisor report grounded in verified empirical citations with strict uncertainty transparency."
    )

    # 5. Literature Review
    if narratives.get("literature_review"):
        literature_review = narratives["literature_review"]
    else:
        lit_lines = [
            f"The literature corpus comprises {len(sources)} qualifying peer-reviewed and authoritative sources retrieved and relevance-ranked for this study:\n"
        ]
        for idx, s in enumerate(sources[:8], 1):
            authors_str = ", ".join(s.authors[:3]) if s.authors else "Authors unlisted"
            year_str = str(s.year) if s.year else "n.d."
            venue_str = f" in *{s.venue}*" if s.venue else ""
            summary_text = s.abstract or (" ".join(s.relevant_passages) if s.relevant_passages else "No abstract provided.")
            if len(summary_text) > 280:
                summary_text = summary_text[:280] + "..."

            link_md = f"[{s.title}]({s.url})" if s.url else s.title
            lit_lines.append(
                f"- **[{idx}] {link_md}** ({authors_str}, {year_str}{venue_str}):\n"
                f"  {summary_text}\n"
            )
        literature_review = "\n".join(lit_lines)

    # 6. Verified Findings (Distinguishing Supported, Contradicted, Uncertain)
    supported_claims = [c for c in claims if c.status == "Supported"]
    contradicted_claims = [c for c in claims if c.status == "Contradicted"]
    uncertain_claims = [c for c in claims if c.status == "Uncertain"]

    vf_lines = [
        f"Stage 3 Fact Verification evaluated {len(claims)} empirical claims extracted from the literature:\n"
    ]

    if supported_claims:
        vf_lines.append("### Supported Empirical Claims")
        for c in supported_claims:
            vf_lines.append(f"- **[SUPPORTED] (Confidence: {int(c.confidence * 100)}%)** &ldquo;{c.claim_text}&rdquo;")
            vf_lines.append(f"  *Synthesis:* {c.explanation}")
            if c.primary_source_title:
                vf_lines.append(f"  *Primary Source:* {c.primary_source_title}")
            vf_lines.append("")

    if contradicted_claims:
        vf_lines.append("### Contradicted Empirical Claims (Active Disagreements)")
        for c in contradicted_claims:
            vf_lines.append(f"- **[CONTRADICTED] (Confidence: {int(c.confidence * 100)}%)** &ldquo;{c.claim_text}&rdquo;")
            vf_lines.append(f"  *Synthesis:* {c.explanation}")
            if c.primary_source_title:
                vf_lines.append(f"  *Primary Source:* {c.primary_source_title}")
            vf_lines.append("")

    if uncertain_claims:
        vf_lines.append("### Uncertain / Preliminary Claims (Requires Further Empirical Validation)")
        for c in uncertain_claims:
            vf_lines.append(f"- **[UNCERTAIN] (Confidence: {int(c.confidence * 100)}%)** &ldquo;{c.claim_text}&rdquo;")
            vf_lines.append(f"  *Synthesis / Caution:* {c.explanation}")
            if c.primary_source_title:
                vf_lines.append(f"  *Primary Source:* {c.primary_source_title}")
            vf_lines.append("")

    if not claims:
        vf_lines.append("No individual factual claims were evaluated during this investigation session.")

    verified_findings = "\n".join(vf_lines)

    # 7. Synthesis and Key Insights (Mapped to Research Questions)
    syn_lines = []
    if synthesis and synthesis.key_insights:
        syn_lines.append("### Core Analytical Insights Addressing Research Questions\n")
        for idx, k in enumerate(synthesis.key_insights, 1):
            syn_lines.append(f"#### Insight {idx}: {k.target_research_question}")
            syn_lines.append(f"**Insight:** {k.insight}\n")
            syn_lines.append(f"**Evidence Strength:** `{k.evidence_strength}`  ")
            syn_lines.append(f"**Synthesis Rationale:** {k.synthesis_rationale}")
            if k.citations:
                cits_str = ", ".join(f"[{c.source_id}] {c.title}" for c in k.citations)
                syn_lines.append(f"**Grounded Citations:** {cits_str}")
            syn_lines.append("")

    if synthesis and synthesis.main_findings:
        syn_lines.append("### Key Synthesized Findings\n")
        for idx, f in enumerate(synthesis.main_findings, 1):
            syn_lines.append(f"- **{f.title} (Confidence: {int(f.confidence * 100)}%):** {f.finding}")
        syn_lines.append("")

    if not syn_lines:
        syn_lines.append("Direct synthesis was not generated for this session.")

    synthesis_and_key_insights = "\n".join(syn_lines)

    # 8. Conflicting Evidence
    if synthesis and synthesis.conflicting_findings:
        cf_lines = ["Empirical literature demonstrates distinct areas of disagreement and divergence:\n"]
        for idx, c in enumerate(synthesis.conflicting_findings, 1):
            cf_lines.append(f"### Tension {idx}: {c.topic_or_metric}")
            cf_lines.append(f"- **Perspective A:** {c.perspective_a}")
            cf_lines.append(f"- **Perspective B:** {c.perspective_b}")
            cf_lines.append(f"- **Underlying Tradeoff / Explanation:** {c.explanation_or_tradeoff}")
            if c.resolution_or_consensus:
                cf_lines.append(f"- **Consensus Outlook:** {c.resolution_or_consensus}")
            cf_lines.append("")
        conflicting_evidence = "\n".join(cf_lines)
    else:
        conflicting_evidence = "No major conflicting empirical findings were detected across the examined core sources."

    # 9. Research Gaps
    if synthesis and synthesis.research_gaps:
        rg_lines = ["Identified limitations in current scholarly literature warranting future investigation:\n"]
        for idx, g in enumerate(synthesis.research_gaps, 1):
            rg_lines.append(f"### Gap {idx}: {g.gap_title} (`{g.severity_or_importance} Priority`)")
            rg_lines.append(f"{g.description}")
            if g.suggested_methodology_or_data:
                rg_lines.append(f"**Suggested Future Methodology / Data:** {g.suggested_methodology_or_data}")
            rg_lines.append("")
        research_gaps = "\n".join(rg_lines)
    else:
        research_gaps = "No open research gaps were explicitly extracted from the retrieved literature corpus."

    # 10. Limitations
    limitations_list = [
        "1. **Retrieval Boundary:** Literature collection is bounded by public academic API rate limits and queried keyword horizons.",
        "2. **Publication Recency:** Rapidly evolving topics may exhibit lags between emerging industry benchmarks and peer-reviewed journal publication cycles.",
    ]
    if uncertain_claims:
        limitations_list.append(
            f"3. **Empirical Uncertainty:** {len(uncertain_claims)} evaluated claim(s) exhibited limited or preliminary support and must not be interpreted as definitive consensus."
        )
    if report_status == "partial":
        limitations_list.append(
            "4. **Partial Workflow Execution:** The multi-agent pipeline operated with partial predecessor stage data; supervisor review should inspect diagnostic notices."
        )
    limitations = "\n".join(limitations_list)

    # 11. Conclusion
    if narratives.get("conclusion"):
        conclusion = narratives["conclusion"]
    elif synthesis and synthesis.main_findings:
        top_findings = "; ".join(f.finding for f in synthesis.main_findings[:2])
        conclusion = (
            f"In conclusion, the autonomous multi-agent analysis for '{topic}' confirms that {top_findings.lower()} "
            f"While current literature demonstrates substantive progress, unresolved tensions and research gaps highlight the necessity "
            f"for continued empirical longitudinal studies. This report provides a structured foundation for academic review and project progression."
        )
    else:
        conclusion = (
            f"In conclusion, this investigation provides structured academic orientation on '{topic}'. "
            f"Findings should be cross-examined against emerging literature as subsequent empirical studies become available."
        )

    # 12. References
    references = [format_reference_entry(s) for s in sources]

    report = ResearchReport(
        research_topic=topic,
        report_title=report_title,
        executive_summary=executive_summary,
        objectives_and_questions=objectives_and_questions,
        methodology=methodology,
        literature_review=literature_review,
        verified_findings=verified_findings,
        synthesis_and_key_insights=synthesis_and_key_insights,
        conflicting_evidence=conflicting_evidence,
        research_gaps=research_gaps,
        limitations=limitations,
        conclusion=conclusion,
        references=references,
        report_status=report_status,
        warnings=[],
    )

    report.markdown_content = compile_report_to_markdown(report)
    return report


def generate_research_report(
    topic: str,
    plan: Optional[Any],
    collection: Optional[Any],
    fact_result: Optional[Any],
    synthesis_result: Optional[Any],
    llm_client: Any,
) -> ResearchReport:
    """
    Stage 5 Core Function: generates the comprehensive Executive Research Report
    using the outputs from Stages 1, 2, 3, and 4.
    """
    cleaned_topic = topic.strip() or "Unknown Topic"

    # 1. Check predecessor dependencies (Requirement 7)
    fact_status = getattr(fact_result, "verification_status", None) if fact_result else None
    if isinstance(fact_result, dict):
        fact_status = fact_result.get("verification_status")

    synth_status = getattr(synthesis_result, "synthesis_status", None) if synthesis_result else None
    if isinstance(synthesis_result, dict):
        synth_status = synthesis_result.get("synthesis_status")

    if fact_status == "failed" or synth_status in ("failed", "blocked"):
        logger.warning(
            f"Stage 5 Report Generation blocked for '{cleaned_topic}': "
            f"fact_status={fact_status}, synth_status={synth_status}"
        )
        return ResearchReport(
            research_topic=cleaned_topic,
            report_title=f"Executive Research Report: {cleaned_topic} (BLOCKED)",
            executive_summary=(
                "Report Generation is blocked: Predecessor Stage 3 Fact Verification encountered a failure "
                "or Stage 4 Synthesis was blocked. An academic research report cannot be compiled without verified findings."
            ),
            objectives_and_questions="N/A - Report compilation blocked due to predecessor stage failure.",
            methodology="Multi-agent pipeline execution was halted before Stage 5 report synthesis.",
            literature_review="Literature review unavailable due to prior stage blocking.",
            verified_findings="Fact verification failed in Stage 3.",
            synthesis_and_key_insights="Synthesis blocked in Stage 4.",
            conflicting_evidence="N/A",
            research_gaps="N/A",
            limitations="Stage 5 blocked due to failure in predecessor stages.",
            conclusion="Report generation blocked.",
            references=[],
            markdown_content=(
                f"# Executive Research Report: {cleaned_topic} (BLOCKED)\n\n"
                "**Status:** `BLOCKED`\n\n"
                "Stage 5 Report Generation is blocked because Stage 3 Fact Verification encountered a failure "
                "or Stage 4 Synthesis was blocked. Please resolve predecessor stage errors before compiling the report."
            ),
            report_status="blocked",
            warnings=["Stage 5 blocked because predecessor stage failed or was blocked."],
        )

    # 2. Resolve sources defensively
    raw_sources: List[Any] = []
    if collection:
        if isinstance(collection, dict):
            raw_sources = collection.get("all_sources") or (
                collection.get("academic_papers", []) + collection.get("web_sources", [])
            )
        elif hasattr(collection, "all_sources") and collection.all_sources:
            raw_sources = collection.all_sources
        elif hasattr(collection, "academic_papers") or hasattr(collection, "web_sources"):
            raw_sources = (getattr(collection, "academic_papers", []) or []) + (getattr(collection, "web_sources", []) or [])

    sources: List[ResearchSource] = []
    for s in raw_sources:
        if isinstance(s, ResearchSource):
            sources.append(s)
        elif isinstance(s, dict):
            try:
                sources.append(ResearchSource.model_validate(s))
            except Exception:
                continue

    if not sources:
        logger.warning(f"Stage 5 Report Generation empty: 0 sources available for topic '{cleaned_topic}'.")
        return ResearchReport(
            research_topic=cleaned_topic,
            report_title=f"Executive Research Report: {cleaned_topic} (EMPTY)",
            executive_summary="No literature sources available to compile an academic research report.",
            objectives_and_questions="No qualifying sources available.",
            methodology="Multi-agent pipeline found 0 qualifying sources meeting relevance thresholds.",
            literature_review="",
            verified_findings="",
            synthesis_and_key_insights="",
            conflicting_evidence="",
            research_gaps="",
            limitations="No literature sources available.",
            conclusion="Investigation concluded with empty source corpus.",
            references=[],
            markdown_content=f"# Executive Research Report: {cleaned_topic} (EMPTY)\n\nNo literature sources available.",
            report_status="empty",
            warnings=["No retrieved sources found in research collection."],
        )

    # 3. Resolve plan
    parsed_plan: Optional[ResearchPlan] = None
    if plan:
        if isinstance(plan, ResearchPlan):
            parsed_plan = plan
        elif isinstance(plan, dict):
            try:
                parsed_plan = ResearchPlan.model_validate(plan)
            except Exception:
                pass

    # 4. Resolve claims
    claims: List[FactClaim] = []
    if fact_result:
        raw_claims = fact_result.get("claims", []) if isinstance(fact_result, dict) else (getattr(fact_result, "claims", []) or [])
        for c in raw_claims:
            if isinstance(c, FactClaim):
                claims.append(c)
            elif isinstance(c, dict):
                try:
                    claims.append(FactClaim.model_validate(c))
                except Exception:
                    continue

    # 5. Resolve synthesis
    parsed_synth: Optional[SynthesisResult] = None
    if synthesis_result:
        if isinstance(synthesis_result, SynthesisResult):
            parsed_synth = synthesis_result
        elif isinstance(synthesis_result, dict):
            try:
                parsed_synth = SynthesisResult.model_validate(synthesis_result)
            except Exception:
                pass

    # Determine report status based on predecessor status and evidence quality
    is_partial = (
        fact_status == "partial"
        or synth_status == "partial"
        or (claims and all(c.status == "Uncertain" for c in claims))
    )
    final_report_status = "partial" if is_partial else "completed"

    # 6. Try LLM synthesis for narrative polish, with guaranteed deterministic fallback
    custom_narratives: Dict[str, str] = {}
    try:
        user_prompt = (
            f"Research Topic: {cleaned_topic}\n"
            f"Core Sources: {len(sources)} sources\n"
            f"Verified Claims: {len(claims)} claims\n"
            f"Main Findings: {len(parsed_synth.main_findings) if parsed_synth else 0} findings\n\n"
            "Formulate scholarly narratives for an Executive Research Report.\n"
            "Return valid JSON:\n"
            "{\n"
            '  "report_title": "Professional Academic Report Title",\n'
            '  "executive_summary": "Comprehensive 2-3 paragraph academic executive summary",\n'
            '  "conclusion": "Formal academic conclusion and recommendations for supervisor review"\n'
            "}"
        )
        sys_msg = SystemMessage(
            content=(
                "You are the Stage 5 Report Generation Agent in ResearchFlow AI. "
                "Synthesize professional academic narratives. NEVER hallucinate sources, statistics, or URLs. "
                "Output strictly valid JSON immediately."
            )
        )
        response = llm_client.invoke([sys_msg, HumanMessage(content=user_prompt)])
        raw_text = response.content if hasattr(response, "content") else str(response)

        # Handle reasoning content if raw text is empty
        if not (raw_text and raw_text.strip()) and hasattr(response, "additional_kwargs"):
            reasoning = response.additional_kwargs.get("reasoning_content", "")
            if reasoning and "{" in reasoning and "report_title" in reasoning:
                raw_text = reasoning

        if raw_text and "{" in raw_text:
            match = re.search(r"\{[\s\S]*\}", raw_text)
            if match:
                parsed_data = json.loads(match.group(0))
                if isinstance(parsed_data, dict):
                    if parsed_data.get("report_title"):
                        custom_narratives["report_title"] = str(parsed_data["report_title"]).strip()
                    if parsed_data.get("executive_summary"):
                        custom_narratives["executive_summary"] = str(parsed_data["executive_summary"]).strip()
                    if parsed_data.get("conclusion"):
                        custom_narratives["conclusion"] = str(parsed_data["conclusion"]).strip()
    except Exception as ex:
        logger.info(f"Report agent LLM narrative generation note ({type(ex).__name__}); using grounded synthesis assembler.")

    # 7. Build complete grounded 12-section report
    report = build_grounded_report_sections(
        topic=cleaned_topic,
        plan=parsed_plan,
        sources=sources,
        claims=claims,
        synthesis=parsed_synth,
        report_status=final_report_status,
        custom_narratives=custom_narratives,
    )

    if is_partial:
        report.warnings.append("Report generated with partial or preliminary evidence from prior stages.")

    return report


def create_report_generator_node(llm_client: Any) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """
    Factory creating the LangGraph Stage 5 Report Generation node.
    """

    def report_generator_node(state: Dict[str, Any]) -> Dict[str, Any]:
        if state.get("error"):
            return {
                "report_result": ResearchReport(
                    research_topic=state.get("research_topic", "Unknown"),
                    report_title="Research Report: Error",
                    executive_summary=f"Report bypassed due to prior stage error: {state['error']}",
                    objectives_and_questions="",
                    methodology="",
                    literature_review="",
                    verified_findings="",
                    synthesis_and_key_insights="",
                    conflicting_evidence="",
                    research_gaps="",
                    limitations="",
                    conclusion="",
                    references=[],
                    report_status="failed",
                    warnings=[state["error"]],
                )
            }

        topic = state.get("research_topic") or "Unknown Topic"
        plan = state.get("plan")
        collection = state.get("collection")
        fact_result = state.get("fact_check_result")
        synthesis_result = state.get("synthesis_result")

        logger.info(f"Executing Stage 5 Report Generation Agent for topic: {topic}")
        report = generate_research_report(
            topic=topic,
            plan=plan,
            collection=collection,
            fact_result=fact_result,
            synthesis_result=synthesis_result,
            llm_client=llm_client,
        )

        return {"report_result": report}

    return report_generator_node
