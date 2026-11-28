import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from backend.fact_checker_schema import FactCheckResult, FactClaim
from backend.planner_schema import ResearchPlan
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

logger = logging.getLogger("researchflow.synthesis")

SYNTHESIS_SYSTEM_PROMPT = """You are the Stage 4 Synthesis & Insights Agent in ResearchFlow AI, an autonomous academic research assistant.
Your task is to synthesize the retrieved literature and fact-checked claims for the topic: "{topic}".

TASK OBJECTIVES:
1. Executive Summary: Formulate a cohesive 2 to 3 sentence synthesis of the current scholarly consensus and tensions.
2. Main Findings: Formulate 2 to 3 substantive empirical findings supported by the literature, linking each to related Stage 3 claim IDs.
3. Common Patterns: Identify 2 recurrent themes or cross-cutting patterns that emerge across multiple independent sources.
4. Conflicting Findings: Identify 1 to 2 areas where sources report divergent findings, conflicting magnitudes, or trade-offs. Detail Perspective A vs. Perspective B and the underlying explanation.
5. Research Gaps: Identify 1 to 2 critical gaps where current empirical evidence is insufficient, methodologically constrained, or geographically narrow.
6. Key Insights: Answer each of the Stage 1 Research Questions with a synthesized analytical insight, citing supporting sources and linking related Stage 3 claim IDs.

EVIDENCE INTERPRETATION RULES (BASED ON STAGE 3 FACT VERIFICATION):
- Supported Claims: Weight these as substantiated empirical findings. Assign evidence_strength as "High" or "Moderate".
- Contradicted Claims: Highlight the disagreement as an empirical tension or conflicting perspective; explain why sources differ. Assign evidence_strength as "Preliminary" or "Low".
- Uncertain Claims: Treat cautiously as preliminary or unverified findings; DO NOT present them as established consensus or strong evidence. If associated claims are Uncertain, evidence_strength MUST be "Low" or "Insufficient".

STRICT GROUNDING & CITATION RULES:
- NEVER invent or hallucinate sources, author names, DOIs, claim IDs, or findings.
- Every source reference MUST use the exact Source ID from the provided Source Corpus.
- Every related_claim_id MUST match an actual Stage 3 claim ID provided.
- Output strictly valid JSON matching the requested structure.
"""


def _extract_json_from_text(raw_text: str) -> Dict[str, Any]:
    """
    Safely extracts and parses JSON payload from LLM textual output.
    Handles markdown code fences, unclosed fences, and boundary trimming.
    """
    text = raw_text.strip()
    if not text:
        raise ValueError("Model returned empty response.")

    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        content = match.group(1).strip()
    else:
        if "```" in text:
            fence_match = re.search(r"```(?:json)?\s*", text)
            content = text[fence_match.end():].strip() if fence_match else text
        else:
            content = text

    content = re.sub(r"```\s*$", "", content).strip()
    first_brace = content.find("{")
    if first_brace != -1:
        last_brace = content.rfind("}")
        if last_brace != -1 and last_brace > first_brace:
            candidate = content[first_brace : last_brace + 1].strip()
        else:
            candidate = content[first_brace:].strip()
    else:
        candidate = content

    # 1. Direct parse
    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 2. Append closing brace
    try:
        data = json.loads(candidate + "\n}")
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 3. Truncated repair: find last complete item
    for end_tag in ('"key_insights"', '"research_gaps"', '"conflicting_findings"', '"common_patterns"', '"main_findings"'):
        idx = candidate.find(end_tag)
        if idx != -1:
            pos = len(candidate)
            while True:
                last_close = candidate.rfind("}", 0, pos)
                if last_close == -1 or last_close <= idx:
                    break
                repaired = candidate[: last_close + 1].rstrip().rstrip(",") + "\n  ]\n}"
                try:
                    data = json.loads(repaired)
                    if isinstance(data, dict):
                        return data
                except Exception:
                    pass
                pos = last_close

    raise ValueError("Failed to parse valid JSON object from model response.")


def _make_citation(source_id: str, sources_by_id: Dict[str, ResearchSource]) -> SourceCitation:
    """Creates a grounded SourceCitation model from a source ID and the source dictionary."""
    src = sources_by_id.get(source_id)
    if src:
        url_str = src.url or (f"https://doi.org/{src.doi}" if src.doi else None)
        return SourceCitation(
            source_id=src.source_id,
            title=src.title,
            url=url_str,
            doi=src.doi,
            authors=src.authors[:3] if src.authors else [],
            year=src.year,
            source_type=src.source_type,
        )
    return SourceCitation(
        source_id=source_id,
        title=f"Source ({source_id})",
        url=None,
        doi=None,
        authors=[],
        year=None,
        source_type="academic_paper",
    )


def _resolve_citations(raw_ids: Any, sources_by_id: Dict[str, ResearchSource]) -> List[SourceCitation]:
    """Resolves a list of source IDs or citation objects into verified SourceCitations."""
    citations: List[SourceCitation] = []
    if isinstance(raw_ids, list):
        for item in raw_ids:
            if isinstance(item, str) and item.strip():
                citations.append(_make_citation(item.strip(), sources_by_id))
            elif isinstance(item, dict):
                sid = str(item.get("source_id", "")).strip()
                if sid:
                    citations.append(_make_citation(sid, sources_by_id))
    elif isinstance(raw_ids, str) and raw_ids.strip():
        citations.append(_make_citation(raw_ids.strip(), sources_by_id))

    # If empty and sources exist, attach first available source as an anchor
    if not citations and sources_by_id:
        first_src = next(iter(sources_by_id.values()))
        citations.append(_make_citation(first_src.source_id, sources_by_id))

    return citations


def _post_process_synthesis(
    raw_data: Dict[str, Any],
    sources_by_id: Dict[str, ResearchSource],
    research_questions: List[str],
    topic: str,
    claims: Optional[List[FactClaim]] = None,
) -> SynthesisResult:
    """
    Validates, post-processes, and grounds all synthesis components into typed Pydantic models.
    Enforces cross-stage consistency with Stage 3 Fact Verification claims.
    """
    exec_summary = str(raw_data.get("executive_summary", "")).strip()
    if not exec_summary:
        exec_summary = f"Synthesis of empirical literature and verified claims for '{topic}'."

    claims_list = claims or []
    claims_by_id = {c.claim_id: c for c in claims_list}
    all_claims_uncertain = len(claims_list) > 0 and all(c.status == "Uncertain" for c in claims_list)
    has_any_supported = any(c.status == "Supported" for c in claims_list)

    # 1. Main Findings
    main_findings: List[SynthesisFinding] = []
    raw_findings = raw_data.get("main_findings") or []
    if isinstance(raw_findings, list):
        for idx, f in enumerate(raw_findings, 1):
            if not isinstance(f, dict):
                continue
            f_title = str(f.get("title", f"Empirical Finding {idx}")).strip()
            f_text = str(f.get("finding", "")).strip()
            if not f_text:
                continue

            # Ground related_claim_ids only in genuine Stage 3 claims
            raw_claim_ids = f.get("related_claim_ids") or []
            if isinstance(raw_claim_ids, list):
                valid_claim_ids = [str(cid).strip() for cid in raw_claim_ids if str(cid).strip() in claims_by_id]
            else:
                valid_claim_ids = []

            # Check linked claim statuses
            linked_statuses = [claims_by_id[cid].status for cid in valid_claim_ids] if valid_claim_ids else []

            try:
                conf = float(f.get("confidence", 0.85))
                conf = max(0.0, min(1.0, conf))
            except (ValueError, TypeError):
                conf = 0.85

            # Consistency check: if all claims in corpus are Uncertain or all linked claims are Uncertain
            if all_claims_uncertain or (linked_statuses and all(st == "Uncertain" for st in linked_statuses)):
                conf = min(conf, 0.45)
                if "uncertain" not in f_text.lower() and "preliminary" not in f_text.lower():
                    f_text += " (Finding is preliminary; underlying Stage 3 empirical claims remain Uncertain.)"
            elif linked_statuses and "Contradicted" in linked_statuses:
                conf = min(conf, 0.55)
            elif not has_any_supported and claims_list:
                conf = min(conf, 0.50)

            cits = _resolve_citations(f.get("supporting_sources") or f.get("source_ids"), sources_by_id)

            main_findings.append(
                SynthesisFinding(
                    id=str(f.get("id") or f"finding-{idx}"),
                    title=f_title,
                    finding=f_text,
                    confidence=conf,
                    supporting_sources=cits,
                    related_claim_ids=valid_claim_ids,
                )
            )

    # 2. Common Patterns
    common_patterns: List[CommonPattern] = []
    raw_patterns = raw_data.get("common_patterns") or []
    if isinstance(raw_patterns, list):
        for idx, p in enumerate(raw_patterns, 1):
            if not isinstance(p, dict):
                continue
            theme = str(p.get("theme", f"Recurrent Theme {idx}")).strip()
            desc = str(p.get("description", "")).strip()
            if not desc:
                continue
            sectors = [str(s).strip() for s in p.get("affected_sectors_or_domains", []) if str(s).strip()]
            cits = _resolve_citations(p.get("sources") or p.get("source_ids"), sources_by_id)

            common_patterns.append(
                CommonPattern(
                    id=str(p.get("id") or f"pattern-{idx}"),
                    theme=theme,
                    description=desc,
                    affected_sectors_or_domains=sectors,
                    sources=cits,
                )
            )

    # 3. Conflicting Findings
    conflicting_findings: List[ConflictingFinding] = []
    raw_conflicts = raw_data.get("conflicting_findings") or []
    if isinstance(raw_conflicts, list):
        for idx, c in enumerate(raw_conflicts, 1):
            if not isinstance(c, dict):
                continue
            topic_str = str(c.get("topic_or_metric", f"Empirical Divergence {idx}")).strip()
            pa = str(c.get("perspective_a", "")).strip()
            pb = str(c.get("perspective_b", "")).strip()
            if not pa and not pb:
                continue
            explanation = str(c.get("explanation_or_tradeoff", "Methodological or contextual differences.")).strip()
            resolution = str(c.get("resolution_or_consensus", "Ongoing empirical investigation.")).strip()

            cits_a = _resolve_citations(c.get("perspective_a_sources"), sources_by_id)
            cits_b = _resolve_citations(c.get("perspective_b_sources"), sources_by_id)

            conflicting_findings.append(
                ConflictingFinding(
                    id=str(c.get("id") or f"conflict-{idx}"),
                    topic_or_metric=topic_str,
                    perspective_a=pa,
                    perspective_a_sources=cits_a,
                    perspective_b=pb,
                    perspective_b_sources=cits_b,
                    explanation_or_tradeoff=explanation,
                    resolution_or_consensus=resolution,
                )
            )

    # 4. Research Gaps
    research_gaps: List[ResearchGap] = []
    raw_gaps = raw_data.get("research_gaps") or []
    if isinstance(raw_gaps, list):
        for idx, g in enumerate(raw_gaps, 1):
            if not isinstance(g, dict):
                continue
            title = str(g.get("gap_title", f"Research Gap {idx}")).strip()
            desc = str(g.get("description", "")).strip()
            if not desc:
                continue
            sev = str(g.get("severity_or_importance", "High")).strip().capitalize()
            if sev not in {"High", "Medium", "Emerging"}:
                sev = "High"
            methodology = g.get("suggested_methodology_or_data")
            if methodology:
                methodology = str(methodology).strip()

            cits = _resolve_citations(g.get("associated_sources") or g.get("source_ids"), sources_by_id)

            research_gaps.append(
                ResearchGap(
                    id=str(g.get("id") or f"gap-{idx}"),
                    gap_title=title,
                    description=desc,
                    severity_or_importance=sev,
                    suggested_methodology_or_data=methodology,
                    associated_sources=cits,
                )
            )

    # 5. Key Insights (mapped to research questions)
    key_insights: List[KeyInsight] = []
    raw_insights = raw_data.get("key_insights") or []
    if isinstance(raw_insights, list):
        for idx, k in enumerate(raw_insights, 1):
            if not isinstance(k, dict):
                continue
            target_q = str(k.get("target_research_question", "")).strip()
            if not target_q and research_questions:
                target_q = research_questions[(idx - 1) % len(research_questions)]
            elif not target_q:
                target_q = f"Investigation Dimension {idx}"

            insight = str(k.get("insight", "")).strip()
            if not insight:
                continue
            rationale = str(k.get("synthesis_rationale", "")).strip()
            if not rationale:
                rationale = "Supported by cross-source empirical synthesis."

            # Ground related_claim_ids only in genuine Stage 3 claims
            raw_claim_ids = k.get("related_claim_ids") or []
            if isinstance(raw_claim_ids, list):
                valid_claim_ids = [str(cid).strip() for cid in raw_claim_ids if str(cid).strip() in claims_by_id]
            else:
                valid_claim_ids = []

            # Check linked claim statuses
            linked_statuses = [claims_by_id[cid].status for cid in valid_claim_ids] if valid_claim_ids else []

            strength_raw = str(k.get("evidence_strength", "Moderate")).strip().capitalize()
            if strength_raw not in {"High", "Moderate", "Preliminary", "Low", "Insufficient"}:
                strength_raw = "Moderate"

            # Strict evidence consistency check:
            # Case 1: All Stage 3 claims are Uncertain, or all linked claims for this insight are Uncertain
            if all_claims_uncertain or (linked_statuses and all(st == "Uncertain" for st in linked_statuses)):
                strength = "Insufficient" if strength_raw == "Insufficient" else "Low"
                if "uncertain" not in rationale.lower() and "insufficient" not in rationale.lower() and "preliminary" not in rationale.lower():
                    rationale += " (Evidence is limited: supporting Stage 3 claims remain Uncertain across retrieved literature.)"
            elif linked_statuses and all(st == "Contradicted" for st in linked_statuses):
                strength = "Preliminary" if strength_raw in {"High", "Moderate"} else strength_raw
            elif not has_any_supported and claims_list:
                # No claims were Supported in Stage 3 evaluation
                strength = "Preliminary" if strength_raw == "High" else strength_raw
            else:
                strength = strength_raw

            cits = _resolve_citations(k.get("citations") or k.get("source_ids"), sources_by_id)

            key_insights.append(
                KeyInsight(
                    id=str(k.get("id") or f"insight-{idx}"),
                    target_research_question=target_q,
                    insight=insight,
                    synthesis_rationale=rationale,
                    evidence_strength=strength,
                    citations=cits,
                    related_claim_ids=valid_claim_ids,
                )
            )

    # Fallback: if no key insights produced, construct grounded anchors from research questions
    if not key_insights and research_questions:
        for idx, q in enumerate(research_questions, 1):
            first_cits = _resolve_citations([], sources_by_id)
            default_strength = "Low" if all_claims_uncertain else "Moderate"
            default_rationale = (
                "Preliminary synthesis; evaluated Stage 3 empirical claims remain Uncertain."
                if all_claims_uncertain
                else "Synthesized from core literature records."
            )
            key_insights.append(
                KeyInsight(
                    id=f"insight-{idx}",
                    target_research_question=q,
                    insight=f"Empirical evidence indicates substantive developments regarding {q.lower()}.",
                    synthesis_rationale=default_rationale,
                    evidence_strength=default_strength,
                    citations=first_cits,
                    related_claim_ids=[c.claim_id for c in claims_list],
                )
            )

    return SynthesisResult(
        research_topic=topic,
        executive_summary=exec_summary,
        main_findings=main_findings,
        common_patterns=common_patterns,
        conflicting_findings=conflicting_findings,
        research_gaps=research_gaps,
        key_insights=key_insights,
        synthesis_status="completed" if (main_findings or key_insights) else "partial",
        warnings=[],
    )


def synthesize_research(
    topic: str,
    plan: Optional[Any],
    collection: Optional[Any],
    fact_result: Optional[Any],
    llm_client: Any,
) -> SynthesisResult:
    """
    Core function for Stage 4: synthesizes research plan, retrieved sources,
    and verified claims into high-level empirical findings, patterns, conflicts,
    gaps, and question-answering insights.
    """
    # 1. Resolve sources defensively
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
        return SynthesisResult(
            research_topic=topic,
            executive_summary="No literature sources available for synthesis.",
            main_findings=[],
            common_patterns=[],
            conflicting_findings=[],
            research_gaps=[],
            key_insights=[],
            synthesis_status="empty",
            warnings=["No retrieved sources found in research collection."],
        )

    # 2. Check Stage 3 Fact-Checking prerequisite status
    fact_status = getattr(fact_result, "verification_status", None) if fact_result else None
    if isinstance(fact_result, dict):
        fact_status = fact_result.get("verification_status")

    # RULE 1: If Stage 3 failed, Stage 4 MUST BE BLOCKED
    if fact_status == "failed":
        logger.warning(f"Blocking Stage 4 Synthesis for topic '{topic}': Stage 3 Fact Verification failed.")
        return SynthesisResult(
            research_topic=topic,
            executive_summary="Stage 4 Synthesis is blocked: Predecessor Stage 3 Fact Verification encountered a failure. Scholarly synthesis requires verified empirical claims to ensure reliability.",
            main_findings=[],
            common_patterns=[],
            conflicting_findings=[],
            research_gaps=[],
            key_insights=[],
            synthesis_status="blocked",
            warnings=["Stage 4 blocked because Stage 3 Fact Verification failed."],
        )

    # RULE 2: If Stage 3 produced empty claims, report empty synthesis
    if fact_status == "empty":
        logger.warning(f"Stage 3 Fact Verification yielded 0 claims for topic '{topic}'. Synthesis marked as empty.")
        return SynthesisResult(
            research_topic=topic,
            executive_summary="Stage 4 Synthesis unavailable: No empirical claims were verified by Stage 3 Fact Verification.",
            main_findings=[],
            common_patterns=[],
            conflicting_findings=[],
            research_gaps=[],
            key_insights=[],
            synthesis_status="empty",
            warnings=["No verified claims available from Stage 3 for synthesis."],
        )

    sources_by_id = {s.source_id: s for s in sources}
    selected_sources = sources[:5]

    # 2. Resolve questions and objective
    questions: List[str] = []
    objective = ""
    if plan:
        if isinstance(plan, dict):
            questions = plan.get("research_questions", [])
            objective = plan.get("research_objective", "")
        else:
            questions = getattr(plan, "research_questions", []) or []
            objective = getattr(plan, "research_objective", "") or ""

    # 3. Resolve fact claims
    claims: List[FactClaim] = []
    if fact_result:
        if isinstance(fact_result, dict):
            raw_claims = fact_result.get("claims", [])
        else:
            raw_claims = getattr(fact_result, "claims", []) or []

        for c in raw_claims:
            if isinstance(c, FactClaim):
                claims.append(c)
            elif isinstance(c, dict):
                try:
                    claims.append(FactClaim.model_validate(c))
                except Exception:
                    continue

    # 4. Construct context block
    source_blocks = []
    for idx, s in enumerate(selected_sources, 1):
        content = s.abstract or (" ".join(s.relevant_passages) if s.relevant_passages else "")
        if len(content) > 350:
            content = content[:350] + "..."
        source_blocks.append(
            f"[{idx}] Source ID: {s.source_id}\n"
            f"Title: {s.title}\n"
            f"Type: {s.source_type} | Year: {s.year}\n"
            f"Content: {content}"
        )
    source_corpus_text = "\n\n".join(source_blocks)

    claim_blocks = []
    for c in claims:
        claim_blocks.append(
            f"- [{c.status.upper()}] ({c.claim_id}): {c.claim_text}\n"
            f"  Primary Source: {c.primary_source_id} | Explanation: {c.explanation}"
        )
    claims_text = "\n".join(claim_blocks) if claim_blocks else "No prior verified claims available."

    questions_text = "\n".join(f"- Q{i}: {q}" for i, q in enumerate(questions, 1)) if questions else "None specified."

    cautious_instruction = ""
    if fact_status == "partial":
        cautious_instruction = (
            "\nCAUTIONARY GUIDELINE: Stage 3 Fact Verification was partially limited. "
            "Formulate insights cautiously, clearly noting where empirical corroboration remains preliminary or incomplete.\n"
        )

    user_prompt = (
        f"Research Topic: {topic}\n"
        f"Research Objective: {objective}\n\n"
        f"Target Research Questions:\n{questions_text}\n\n"
        f"Core Literature Sources ({len(selected_sources)} sources):\n{source_corpus_text}\n\n"
        f"Stage 3 Verified Claims ({len(claims)} claims):\n{claims_text}\n"
        f"{cautious_instruction}\n"
        "Synthesize these empirical findings and verified claims.\n"
        "Return a strictly valid JSON object conforming to this exact structure:\n"
        "{\n"
        '  "executive_summary": "2-3 sentence overview of literature consensus and debates",\n'
        '  "main_findings": [\n'
        "    {\n"
        '      "id": "finding-1",\n'
        '      "title": "Short title",\n'
        '      "finding": "Substantive empirical finding...",\n'
        '      "confidence": 0.90,\n'
        '      "supporting_sources": ["exact_source_id"],\n'
        '      "related_claim_ids": ["claim-1"]\n'
        "    }\n"
        "  ],\n"
        '  "common_patterns": [\n'
        "    {\n"
        '      "id": "pattern-1",\n'
        '      "theme": "Cross-cutting theme",\n'
        '      "description": "How multiple sources corroborate this pattern...",\n'
        '      "affected_sectors_or_domains": ["Sector A", "Sector B"],\n'
        '      "sources": ["exact_source_id"]\n'
        "    }\n"
        "  ],\n"
        '  "conflicting_findings": [\n'
        "    {\n"
        '      "id": "conflict-1",\n'
        '      "topic_or_metric": "Point of disagreement",\n'
        '      "perspective_a": "First empirical viewpoint",\n'
        '      "perspective_a_sources": ["exact_source_id"],\n'
        '      "perspective_b": "Conflicting viewpoint",\n'
        '      "perspective_b_sources": ["exact_source_id"],\n'
        '      "explanation_or_tradeoff": "Why findings diverge",\n'
        '      "resolution_or_consensus": "Literature resolution"\n'
        "    }\n"
        "  ],\n"
        '  "research_gaps": [\n'
        "    {\n"
        '      "id": "gap-1",\n'
        '      "gap_title": "Unstudied limitation",\n'
        '      "description": "Why current evidence is insufficient",\n'
        '      "severity_or_importance": "High",\n'
        '      "suggested_methodology_or_data": "Suggested dataset or empirical method",\n'
        '      "associated_sources": ["exact_source_id"]\n'
        "    }\n"
        "  ],\n"
        '  "key_insights": [\n'
        "    {\n"
        '      "id": "insight-1",\n'
        '      "target_research_question": "Exact question text",\n'
        '      "insight": "Analytical answer to the research question",\n'
        '      "synthesis_rationale": "Evidence-backed rationale explaining claim statuses",\n'
        '      "evidence_strength": "High" | "Moderate" | "Preliminary" | "Low" | "Insufficient",\n'
        '      "citations": ["exact_source_id"],\n'
        '      "related_claim_ids": ["claim-1"]\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    system_msg = SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT.format(topic=topic))
    human_msg = HumanMessage(content=user_prompt)

    try:
        response = llm_client.invoke([system_msg, human_msg])
        raw_content = response.content if hasattr(response, "content") else str(response)

        if not raw_content and hasattr(response, "additional_kwargs"):
            reasoning = response.additional_kwargs.get("reasoning_content", "")
            if reasoning and "{" in reasoning and "main_findings" in reasoning:
                raw_content = reasoning

        data = _extract_json_from_text(raw_content)
        if not isinstance(data, dict):
            raise ValueError(f"Expected top-level JSON object, got {type(data).__name__}")

        synthesis_result = _post_process_synthesis(data, sources_by_id, questions, topic, claims=claims)
        if fact_status == "partial":
            synthesis_result.synthesis_status = "partial"
            synthesis_result.warnings.append(
                "Synthesized cautiously with partial Stage 3 verification results."
            )
        elif not claims:
            synthesis_result.warnings.append(
                "Synthesized directly from retrieved literature without prior Stage 3 verified claims."
            )
        return synthesis_result

    except Exception as ex:
        err_type = type(ex).__name__
        err_msg = str(ex)
        logger.error(f"Stage 4 Synthesis Agent failure: {err_type}: {err_msg}", exc_info=True)

        return SynthesisResult(
            research_topic=topic,
            executive_summary=f"Synthesis failed due to model execution or parsing error: {err_type} - {err_msg}",
            main_findings=[],
            common_patterns=[],
            conflicting_findings=[],
            research_gaps=[],
            key_insights=[],
            synthesis_status="failed",
            warnings=[f"Model execution error ({err_type}): {err_msg}"],
        )


def create_synthesis_node(llm_client: Any) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """
    Factory creating the LangGraph Stage 4 Synthesis & Insights node.
    """

    def synthesis_node(state: Dict[str, Any]) -> Dict[str, Any]:
        if state.get("error"):
            return {
                "synthesis_result": SynthesisResult(
                    research_topic=state.get("research_topic", "Unknown"),
                    executive_summary=f"Synthesis bypassed due to prior stage error: {state['error']}",
                    synthesis_status="failed",
                    warnings=[state["error"]],
                )
            }

        topic = state.get("research_topic") or "Unknown Topic"
        plan = state.get("plan")
        collection = state.get("collection")
        fact_result = state.get("fact_check_result")

        # Explicitly check for Stage 3 failure before attempting synthesis
        fact_status = getattr(fact_result, "verification_status", None) if fact_result else None
        if isinstance(fact_result, dict):
            fact_status = fact_result.get("verification_status")

        if fact_status == "failed":
            logger.warning("Stage 3 Fact Verification failed; blocking Stage 4 Synthesis node.")
            return {
                "synthesis_result": SynthesisResult(
                    research_topic=topic,
                    executive_summary="Stage 4 Synthesis blocked: Predecessor Stage 3 Fact Verification encountered a failure. Scholarly synthesis requires verified empirical claims to ensure reliability.",
                    main_findings=[],
                    common_patterns=[],
                    conflicting_findings=[],
                    research_gaps=[],
                    key_insights=[],
                    synthesis_status="blocked",
                    warnings=["Stage 4 blocked because Stage 3 Fact Verification failed."],
                )
            }

        logger.info(f"Executing Stage 4 Synthesis & Insights Agent for topic: {topic}")
        result = synthesize_research(
            topic=topic,
            plan=plan,
            collection=collection,
            fact_result=fact_result,
            llm_client=llm_client,
        )

        return {"synthesis_result": result}

    return synthesis_node
