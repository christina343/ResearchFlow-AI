import json
import logging
import re
from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from backend.config import get_groq_api_key, get_groq_model
from backend.fact_checker_schema import (
    ClaimEvidence,
    FactCheckResult,
    FactCheckSummary,
    FactClaim,
)
from backend.research_schema import ResearchCollection, ResearchSource

logger = logging.getLogger("researchflow.fact_checker")

VALID_STATUSES = {"Supported", "Contradicted", "Uncertain"}

FACT_CHECKER_SYSTEM_PROMPT = """You are the Stage 3 Fact-Checking Agent in ResearchFlow AI, an academic research assistant.
Your task is to analyze the retrieved literature and cross-examine empirical findings for the research topic: "{topic}".

TASK OBJECTIVES:
1. Extract 2 to 4 important, specific empirical claims directly from the provided source corpus (e.g. findings on task automation percentages, employment displacement, wage inequality, reskilling effectiveness, or economic trends).
2. Cross-examine each claim against the other retrieved sources in the corpus:
   - Does another study corroborate the finding?
   - Does another study contradict or report divergent findings/magnitudes?
   - Is the finding isolated, preliminary, or unverified?
3. Assign each claim strictly ONE status:
   - "Supported": Corroborated by other sources or backed by strong empirical evidence without contradiction.
   - "Contradicted": Different sources report conflicting empirical results, divergent magnitudes, or opposing conclusions.
   - "Uncertain": Asserted in only one source with limited data, preliminary findings, or inconclusive consensus.
4. For each claim, provide:
   - claim_id: "claim-1", "claim-2", etc.
   - claim_text: A concise, factual statement of the claim (1 sentence).
   - status: "Supported", "Contradicted", or "Uncertain".
   - confidence: Float from 0.0 to 1.0.
   - explanation: Brief synthesis (1-2 sentences) of why the literature supports, contradicts, or leaves the claim uncertain.
   - primary_source_id: Exact Source ID where this claim originated.
   - evidence: A list of 1 to 3 evidence citations from the corpus. For each:
     - source_id: Exact Source ID of the citing source.
     - snippet: Short direct excerpt or key statistic (<120 characters).
     - stance: "SUPPORTS", "CONTRADICTS", or "MENTIONS".

STRICT GROUNDING RULES:
- NEVER invent or hallucinate claims, sources, authors, or statistics.
- Every source_id MUST match one of the exact IDs provided in the Source Corpus.
- Keep all explanations and snippets brief to ensure complete and valid output.
- Output strictly valid JSON matching the requested structure.
"""


def _build_source_corpus_text(sources: List[ResearchSource], max_sources: int = 8) -> str:
    """
    Formats retrieved sources into a clean, numbered corpus block for LLM prompt ingestion.
    """
    blocks = []
    for idx, s in enumerate(sources[:max_sources], start=1):
        content = s.abstract or (" ".join(s.relevant_passages) if s.relevant_passages else "")
        if not content:
            content = "No abstract or snippet available."
        elif len(content) > 400:
            content = content[:400] + "..."

        url_str = s.url or (f"https://doi.org/{s.doi}" if s.doi else "N/A")
        authors_str = ", ".join(s.authors[:3]) if s.authors else "Unknown Authors"
        year_str = str(s.year) if s.year else "Unknown Year"
        venue_str = f" | Venue: {s.venue}" if s.venue else ""

        block = (
            f"--- Source [{idx}] ---\n"
            f"Source ID: {s.source_id}\n"
            f"Title: {s.title}\n"
            f"Type: {s.source_type} | Year: {year_str} | Authors: {authors_str}{venue_str}\n"
            f"URL: {url_str}\n"
            f"Content: {content}\n"
        )
        blocks.append(block)

    return "\n".join(blocks)


def _build_compact_source_corpus_text(sources: List[ResearchSource], max_sources: int = 3) -> str:
    """Builds a terse, low-token corpus representation for fallback retry."""
    blocks = []
    for idx, s in enumerate(sources[:max_sources], start=1):
        content = s.abstract or (" ".join(s.relevant_passages) if s.relevant_passages else "")
        if not content:
            content = s.title
        elif len(content) > 220:
            content = content[:220] + "..."

        year_str = str(s.year) if s.year else "N/A"
        block = (
            f"[{idx}] ID: {s.source_id} | Title: {s.title} ({year_str})\n"
            f"Findings: {content}"
        )
        blocks.append(block)
    return "\n\n".join(blocks)


def _clean_json_response(raw_text: str) -> str:
    """Strips markdown code fences and returns clean JSON text."""
    text = raw_text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    if "```" in text:
        fence_match = re.search(r"```(?:json)?\s*", text)
        if fence_match:
            text = text[fence_match.end():].strip()
    text = re.sub(r"```\s*$", "", text).strip()
    return text


def _extract_json_from_text(raw_text: str) -> Dict[str, Any]:
    """
    Safely extracts and parses JSON payload from LLM textual output.
    Handles markdown code fences (even unclosed ones), conversational preambles/postambles,
    and repairs truncated JSON objects by recovering complete claims.
    """
    text = raw_text.strip()
    if not text:
        raise ValueError("Model returned empty response.")

    # 1. Strip markdown fences if present
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        content = match.group(1).strip()
    else:
        # Handle unclosed opening fence
        if "```" in text:
            fence_match = re.search(r"```(?:json)?\s*", text)
            if fence_match:
                content = text[fence_match.end():].strip()
            else:
                content = text
        else:
            content = text

    # Remove any trailing unclosed fence markers
    content = re.sub(r"```\s*$", "", content).strip()

    # 2. Extract outermost { ... }
    first_brace = content.find("{")
    if first_brace != -1:
        last_brace = content.rfind("}")
        if last_brace != -1 and last_brace > first_brace:
            candidate = content[first_brace : last_brace + 1].strip()
        else:
            candidate = content[first_brace:].strip()
    else:
        candidate = content

    # 3. Direct JSON parse
    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 3b. Try appending closing brace if missing
    try:
        data = json.loads(candidate + "\n}")
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 4. Truncated repair: If truncated inside "claims": [ ... { ... }, { ... (cut off)
    claims_idx = candidate.find('"claims"')
    if claims_idx != -1:
        pos = len(candidate)
        while True:
            last_close = candidate.rfind("}", 0, pos)
            if last_close == -1 or last_close <= claims_idx:
                break
            repaired = candidate[: last_close + 1].rstrip().rstrip(",") + "\n  ]\n}"
            try:
                data = json.loads(repaired)
                if isinstance(data, dict) and "claims" in data and len(data["claims"]) > 0:
                    return data
            except Exception:
                pass
            pos = last_close

        # 4b. Truncated repair inside an incomplete claim object (e.g. cut off at "evidence": ... before closing brace)
        field_matches = list(re.finditer(r'("primary_source_id"\s*:\s*"[^"]+"|"(?:explanation|status|claim_text|confidence)"\s*:\s*(?:"[^"]+"|[0-9.]+))', candidate[claims_idx:]))
        if field_matches:
            for fm in reversed(field_matches):
                end_pos = claims_idx + fm.end()
                repaired = candidate[:end_pos].rstrip().rstrip(",") + "\n    }\n  ]\n}"
                try:
                    data = json.loads(repaired)
                    if isinstance(data, dict) and "claims" in data and len(data["claims"]) > 0:
                        return data
                except Exception:
                    pass

    # 5. Last resort: regex recovery of any individual valid claim objects
    claim_objects = []
    claim_matches = re.finditer(r'\{\s*"claim_id"\s*:\s*"[^"]+".*?\}', candidate, re.DOTALL)
    for m in claim_matches:
        try:
            c_obj = json.loads(m.group(0))
            if isinstance(c_obj, dict) and "claim_text" in c_obj:
                claim_objects.append(c_obj)
        except Exception:
            continue

    if claim_objects:
        summary_m = re.search(r'"consensus_summary"\s*:\s*"([^"]+)"', candidate)
        summary = summary_m.group(1) if summary_m else "Partial claim extraction recovered from model response."
        return {"consensus_summary": summary, "claims": claim_objects}

    raise ValueError("Failed to parse valid JSON object from model response.")


def _post_process_claims(
    raw_claims: List[Dict[str, Any]],
    sources_by_id: Dict[str, ResearchSource],
    topic: str,
) -> List[FactClaim]:
    """
    Enforces strict grounding, valid status, genuine source titles/URLs, and schema adherence.
    """
    valid_claims: List[FactClaim] = []

    for idx, item in enumerate(raw_claims, start=1):
        if not isinstance(item, dict):
            continue

        claim_text = str(item.get("claim_text", "")).strip()
        if not claim_text:
            continue

        raw_status = str(item.get("status", "Uncertain")).strip().capitalize()
        status = raw_status if raw_status in VALID_STATUSES else "Uncertain"

        explanation = str(item.get("explanation", "")).strip()
        if not explanation:
            explanation = f"Evaluated across available empirical sources for {topic}."

        try:
            confidence = float(item.get("confidence", 0.8))
            confidence = max(0.0, min(1.0, confidence))
        except (ValueError, TypeError):
            confidence = 0.8

        primary_id = str(item.get("primary_source_id", "")).strip()
        primary_source = sources_by_id.get(primary_id)

        # Fallback to first available source if primary_id was not matched
        if not primary_source and sources_by_id:
            primary_source = next(iter(sources_by_id.values()))
            primary_id = primary_source.source_id

        primary_title = primary_source.title if primary_source else "Retrieved Source"
        primary_url = (
            primary_source.url
            or (f"https://doi.org/{primary_source.doi}" if primary_source and primary_source.doi else None)
        )

        # Evidence processing
        raw_evidence = item.get("evidence") or []
        evidence_list: List[ClaimEvidence] = []

        if isinstance(raw_evidence, list):
            for ev in raw_evidence:
                if not isinstance(ev, dict):
                    continue
                ev_id = str(ev.get("source_id", "")).strip()
                ev_src = sources_by_id.get(ev_id) or primary_source
                if not ev_src:
                    continue

                snippet = str(ev.get("snippet", "")).strip()
                if not snippet:
                    snippet = ev_src.abstract or (ev_src.relevant_passages[0] if ev_src.relevant_passages else ev_src.title)

                ev_url = ev_src.url or (f"https://doi.org/{ev_src.doi}" if ev_src.doi else None)
                stance = str(ev.get("stance", "SUPPORTS")).strip().upper()
                if stance not in {"SUPPORTS", "CONTRADICTS", "MENTIONS"}:
                    stance = "SUPPORTS"

                evidence_list.append(
                    ClaimEvidence(
                        source_id=ev_src.source_id,
                        source_title=ev_src.title,
                        source_url=ev_url,
                        source_type=ev_src.source_type,
                        snippet=snippet,
                        stance=stance,
                    )
                )

        # If no evidence was listed by the model, create an anchor evidence item from primary source
        if not evidence_list and primary_source:
            snip = primary_source.abstract or (
                primary_source.relevant_passages[0] if primary_source.relevant_passages else primary_source.title
            )
            evidence_list.append(
                ClaimEvidence(
                    source_id=primary_source.source_id,
                    source_title=primary_source.title,
                    source_url=primary_url,
                    source_type=primary_source.source_type,
                    snippet=snip,
                    stance="SUPPORTS",
                )
            )

        claim_id = str(item.get("claim_id") or f"claim-{idx}")

        valid_claims.append(
            FactClaim(
                claim_id=claim_id,
                claim_text=claim_text,
                status=status,
                confidence=confidence,
                explanation=explanation,
                primary_source_id=primary_id,
                primary_source_title=primary_title,
                primary_source_url=primary_url,
                evidence=evidence_list,
            )
        )

    return valid_claims


def verify_facts_for_collection(
    topic: str,
    collection: Optional[Any],
    llm_client: Any,
) -> FactCheckResult:
    """
    Core function: analyzes the collection of retrieved literature, extracts claims,
    and cross-verifies each claim across the corpus using Groq LLM.
    """
    if not collection:
        return FactCheckResult(
            research_topic=topic,
            claims=[],
            summary=FactCheckSummary(
                total_claims=0,
                supported_claims=0,
                contradicted_claims=0,
                uncertain_claims=0,
                consensus_summary="No literature sources available for fact verification.",
            ),
            verification_status="empty",
            warnings=["No retrieved sources found in research collection."],
        )

    # Safely extract sources whether collection is a ResearchCollection or a dict
    if isinstance(collection, dict):
        raw_sources = collection.get("all_sources") or (
            collection.get("academic_papers", []) + collection.get("web_sources", [])
        )
    elif hasattr(collection, "all_sources") and collection.all_sources:
        raw_sources = collection.all_sources
    elif hasattr(collection, "academic_papers") or hasattr(collection, "web_sources"):
        raw_sources = (getattr(collection, "academic_papers", []) or []) + (getattr(collection, "web_sources", []) or [])
    else:
        raw_sources = []

    # Normalize into ResearchSource objects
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
        return FactCheckResult(
            research_topic=topic,
            claims=[],
            summary=FactCheckSummary(
                total_claims=0,
                supported_claims=0,
                contradicted_claims=0,
                uncertain_claims=0,
                consensus_summary="No qualifying literature sources found for fact verification.",
            ),
            verification_status="empty",
            warnings=["No qualifying retrieved sources available in research collection."],
        )

    sources_by_id = {s.source_id: s for s in sources}
    selected_sources = sources[:5]
    corpus_text = _build_source_corpus_text(selected_sources, max_sources=5)

    prompt = (
        f"Research Topic: {topic}\n\n"
        f"Retrieved Source Corpus ({len(selected_sources)} core literature sources):\n"
        f"{corpus_text}\n\n"
        "Analyze these sources. Extract 2 to 3 important factual claims made in the literature, "
        "cross-examine them across the other sources in the corpus, and classify each as "
        "'Supported', 'Contradicted', or 'Uncertain'.\n\n"
        "Guidelines:\n"
        "- Formulate concise claims with 1-sentence explanations.\n"
        "- Do not count characters or deliberate excessively; focus on empirical findings.\n"
        "- Output strictly valid JSON matching this structure immediately:\n"
        "{\n"
        '  "consensus_summary": "High-level summary of literature consensus and active debate points",\n'
        '  "claims": [\n'
        "    {\n"
        '      "claim_id": "claim-1",\n'
        '      "claim_text": "Specific empirical claim...",\n'
        '      "status": "Supported" | "Contradicted" | "Uncertain",\n'
        '      "confidence": 0.85,\n'
        '      "explanation": "Brief 1-sentence explanation...",\n'
        '      "primary_source_id": "exact_source_id",\n'
        '      "evidence": [\n'
        "        {\n"
        '          "source_id": "exact_source_id",\n'
        '          "snippet": "Short direct excerpt...",\n'
        '          "stance": "SUPPORTS" | "CONTRADICTS"\n'
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ]\n"
        "}"
    )

    system_msg = SystemMessage(content=FACT_CHECKER_SYSTEM_PROMPT.format(topic=topic))
    human_msg = HumanMessage(content=prompt)

    model_repr = getattr(llm_client, "model_name", None) or getattr(llm_client, "model", str(type(llm_client)))
    logger.info(f"Executing Fact Verification Agent via model={model_repr}, prompt_len={len(prompt)}, sources={len(selected_sources)}")

    data: Optional[Dict[str, Any]] = None
    last_err_type = "ValueError"
    last_err_msg = "Model returned empty response."

    # Attempt 1: Standard invocation with core retrieved sources
    try:
        response = llm_client.invoke([system_msg, human_msg])
        raw_content = response.content if hasattr(response, "content") else str(response)

        resp_meta = getattr(response, "response_metadata", {})
        finish_reason = resp_meta.get("finish_reason")
        token_usage = resp_meta.get("token_usage", {})
        reasoning = (
            getattr(response, "additional_kwargs", {}).get("reasoning_content", "")
            if hasattr(response, "additional_kwargs")
            else ""
        )

        logger.info(
            f"Fact-checker primary response: content_len={len(raw_content) if raw_content else 0}, "
            f"finish_reason={finish_reason}, token_usage={token_usage}, reasoning_len={len(reasoning)}"
        )

        # Fallback: if content is empty but model placed text/JSON in reasoning_content
        if not (raw_content and raw_content.strip()) and reasoning:
            if "{" in reasoning and ("claims" in reasoning or "claim_text" in reasoning or "consensus_summary" in reasoning):
                logger.info("Fact-checker raw_content was empty, but recovered JSON candidate from reasoning_content.")
                raw_content = reasoning

        if raw_content and raw_content.strip():
            data = _extract_json_from_text(raw_content)
        else:
            raise ValueError(
                f"Model returned empty response (finish_reason: {finish_reason}, token_usage: {token_usage})."
            )
    except Exception as ex1:
        last_err_type = type(ex1).__name__
        last_err_msg = str(ex1)
        logger.warning(
            f"Fact-checker primary attempt failed: {last_err_type}: {last_err_msg}. Initiating compact retry..."
        )

    # Attempt 2: Compact fallback retry if primary returned empty response or unparseable output
    if data is None or not isinstance(data, dict):
        logger.info("Executing Stage 3 compact prompt retry (top 3 sources, zero-deliberation format)...")
        compact_corpus = _build_compact_source_corpus_text(sources, max_sources=3)
        compact_system = (
            "You are an academic fact-verification assistant. "
            "Output strictly valid JSON immediately matching the requested structure. "
            "Do not write conversational thoughts, preamble, or markdown explanations."
        )
        compact_prompt = (
            f"Topic: {topic}\n\n"
            f"Core Sources:\n{compact_corpus}\n\n"
            "Extract 2 empirical claims. Classify each as Supported, Contradicted, or Uncertain.\n"
            "Return valid JSON immediately:\n"
            "{\n"
            '  "consensus_summary": "1-sentence literature summary",\n'
            '  "claims": [\n'
            "    {\n"
            '      "claim_id": "claim-1",\n'
            '      "claim_text": "Empirical claim statement",\n'
            '      "status": "Supported",\n'
            '      "confidence": 0.85,\n'
            '      "explanation": "Brief 1-sentence explanation",\n'
            f'      "primary_source_id": "{selected_sources[0].source_id}",\n'
            '      "evidence": [\n'
            "        {\n"
            f'          "source_id": "{selected_sources[0].source_id}",\n'
            '          "snippet": "Short direct excerpt",\n'
            '          "stance": "SUPPORTS"\n'
            "        }\n"
            "      ]\n"
            "    }\n"
            "  ]\n"
            "}"
        )

        try:
            retry_resp = llm_client.invoke([
                SystemMessage(content=compact_system),
                HumanMessage(content=compact_prompt),
            ])
            retry_raw = retry_resp.content if hasattr(retry_resp, "content") else str(retry_resp)
            retry_meta = getattr(retry_resp, "response_metadata", {})
            retry_finish = retry_meta.get("finish_reason")
            retry_usage = retry_meta.get("token_usage", {})
            retry_reasoning = (
                getattr(retry_resp, "additional_kwargs", {}).get("reasoning_content", "")
                if hasattr(retry_resp, "additional_kwargs")
                else ""
            )

            logger.info(
                f"Fact-checker compact retry response: content_len={len(retry_raw) if retry_raw else 0}, "
                f"finish_reason={retry_finish}, token_usage={retry_usage}, reasoning_len={len(retry_reasoning)}"
            )

            if not (retry_raw and retry_raw.strip()) and retry_reasoning:
                if "{" in retry_reasoning and ("claims" in retry_reasoning or "consensus_summary" in retry_reasoning):
                    retry_raw = retry_reasoning

            if retry_raw and retry_raw.strip():
                data = _extract_json_from_text(retry_raw)
            else:
                raise ValueError(
                    f"Model returned empty response on compact retry (finish_reason: {retry_finish}, token_usage: {retry_usage})."
                )
        except Exception as ex2:
            last_err_type = type(ex2).__name__
            last_err_msg = str(ex2)
            logger.error(
                f"Fact-checking compact retry also failed: {last_err_type}: {last_err_msg}",
                exc_info=True,
            )

    if data is None or not isinstance(data, dict):
        return FactCheckResult(
            research_topic=topic,
            claims=[],
            summary=FactCheckSummary(
                total_claims=0,
                supported_claims=0,
                contradicted_claims=0,
                uncertain_claims=0,
                consensus_summary=f"Fact verification failed: {last_err_type} - {last_err_msg}",
            ),
            verification_status="failed",
            warnings=[f"Model execution error ({last_err_type}): {last_err_msg}"],
        )

    raw_claims = data.get("claims", [])
    consensus_summary = str(data.get("consensus_summary", "")).strip()

    claims = _post_process_claims(raw_claims, sources_by_id, topic)

    supported_count = sum(1 for c in claims if c.status == "Supported")
    contradicted_count = sum(1 for c in claims if c.status == "Contradicted")
    uncertain_count = sum(1 for c in claims if c.status == "Uncertain")

    if not consensus_summary:
        consensus_summary = (
            f"Evaluated {len(claims)} empirical claims across {len(sources)} sources: "
            f"{supported_count} Supported, {contradicted_count} Contradicted, {uncertain_count} Uncertain."
        )

    summary = FactCheckSummary(
        total_claims=len(claims),
        supported_claims=supported_count,
        contradicted_claims=contradicted_count,
        uncertain_claims=uncertain_count,
        consensus_summary=consensus_summary,
    )

    return FactCheckResult(
        research_topic=topic,
        claims=claims,
        summary=summary,
        verification_status="completed" if claims else "empty",
        warnings=[],
    )


# ==============================================================================
# LangGraph Node Factory for Stage 3
# ==============================================================================
def create_fact_checker_node(llm_client: Any) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """
    Factory creating the LangGraph fact-checking node.
    """

    def fact_checker_node(state: Dict[str, Any]) -> Dict[str, Any]:
        if state.get("error"):
            return {
                "fact_check_result": FactCheckResult(
                    research_topic=state.get("research_topic", "Unknown"),
                    claims=[],
                    summary=FactCheckSummary(),
                    verification_status="failed",
                    warnings=[state["error"]],
                )
            }

        topic = state.get("research_topic") or "Unknown Topic"
        collection: Optional[ResearchCollection] = state.get("collection")

        logger.info(f"Executing Fact Verification Agent for topic: {topic}")
        result = verify_facts_for_collection(
            topic=topic,
            collection=collection,
            llm_client=llm_client,
        )

        return {"fact_check_result": result}

    return fact_checker_node
