/**
 * Safely counts pattern occurrences in a string.
 */
export function countOccurrences(text, regex) {
  if (!text || typeof text !== 'string') return 0;
  const matches = text.match(regex);
  return matches ? matches.length : 0;
}

/**
 * Normalizes any report object (from live backend, localStorage, or tests)
 * into a safe, reliable schema where no array method can fail.
 */
export function normalizeReport(rawReport, researchData) {
  if (!rawReport || typeof rawReport !== 'object') {
    return null;
  }

  // Title & Metadata
  const report_title = typeof rawReport.report_title === 'string' && rawReport.report_title.trim()
    ? rawReport.report_title
    : (typeof rawReport.title === 'string' && rawReport.title.trim() ? rawReport.title : 'Executive Research Dossier');

  const executive_summary = typeof rawReport.executive_summary === 'string'
    ? rawReport.executive_summary
    : (typeof rawReport.summary === 'string' ? rawReport.summary : '');

  const objectives_and_questions = typeof rawReport.objectives_and_questions === 'string'
    ? rawReport.objectives_and_questions
    : '';

  const research_objectives = Array.isArray(rawReport.research_objectives)
    ? rawReport.research_objectives.filter(item => item != null && String(item).trim() !== '')
    : (Array.isArray(researchData?.plan?.objectives) ? researchData.plan.objectives : []);

  const research_questions = Array.isArray(rawReport.research_questions)
    ? rawReport.research_questions.filter(item => item != null && String(item).trim() !== '')
    : (Array.isArray(researchData?.plan?.research_questions) ? researchData.plan.research_questions : []);

  const methodology = typeof rawReport.methodology === 'string' && rawReport.methodology.trim()
    ? rawReport.methodology
    : (typeof rawReport.research_methodology === 'string' ? rawReport.research_methodology : '');

  const literature_review = typeof rawReport.literature_review === 'string'
    ? rawReport.literature_review
    : '';

  // 5. Verified Findings: Handle both array (structured/legacy) and string (live backend)
  let verified_findings_array = [];
  let verified_findings_text = '';

  if (Array.isArray(rawReport.verified_findings)) {
    verified_findings_array = rawReport.verified_findings
      .filter(item => item != null)
      .map((item, idx) => {
        if (typeof item === 'object') {
          return {
            claim_id: item.claim_id || item.id || `C${idx + 1}`,
            status: item.status || 'UNCERTAIN',
            confidence: item.confidence || '',
            claim_text: item.claim_text || item.claim || item.text || '',
            verification_summary: item.verification_summary || item.explanation || item.summary || '',
            evidence_quote: item.evidence_quote || item.quote || ''
          };
        }
        return {
          claim_id: `C${idx + 1}`,
          status: 'VERIFIED',
          confidence: '',
          claim_text: String(item),
          verification_summary: '',
          evidence_quote: ''
        };
      });
  } else if (typeof rawReport.verified_findings === 'string') {
    verified_findings_text = rawReport.verified_findings;
  }

  // If array is not in rawReport, but researchData has fact_result.claims, make structured claims available
  if (
    verified_findings_array.length === 0 &&
    Array.isArray(researchData?.fact_result?.claims) &&
    researchData.fact_result.claims.length > 0
  ) {
    verified_findings_array = researchData.fact_result.claims.map((c, idx) => ({
      claim_id: c.claim_id || `C${idx + 1}`,
      status: c.status || 'UNCERTAIN',
      confidence: typeof c.confidence === 'number' ? `${Math.round(c.confidence * 100)}%` : (c.confidence || ''),
      claim_text: c.claim_text || '',
      verification_summary: c.explanation || '',
      evidence_quote: c.evidence_quote || ''
    }));
  }

  // 6. Synthesis and Key Insights: Handle both array and string
  let synthesis_insights_array = [];
  let synthesis_insights_text = '';

  if (Array.isArray(rawReport.synthesis_and_key_insights)) {
    synthesis_insights_array = rawReport.synthesis_and_key_insights
      .filter(item => item != null)
      .map((item, idx) => {
        if (typeof item === 'object') {
          return {
            theme: item.theme || item.title || item.target_research_question || `Theme ${idx + 1}`,
            evidence_strength: item.evidence_strength || '',
            synthesis_statement: item.synthesis_statement || item.insight || item.description || String(item)
          };
        }
        return {
          theme: `Theme ${idx + 1}`,
          evidence_strength: '',
          synthesis_statement: String(item)
        };
      });
  } else if (typeof rawReport.synthesis_and_key_insights === 'string') {
    synthesis_insights_text = rawReport.synthesis_and_key_insights;
  }

  // 7. Conflicting Evidence: Handle both array and string
  let conflicting_evidence_array = [];
  let conflicting_evidence_text = '';

  if (Array.isArray(rawReport.conflicting_evidence)) {
    conflicting_evidence_array = rawReport.conflicting_evidence
      .filter(item => item != null)
      .map((item, idx) => {
        if (typeof item === 'object') {
          return {
            topic: item.topic || item.topic_or_metric || item.title || `Debate Point ${idx + 1}`,
            description: item.description || item.explanation_or_tradeoff || `${item.perspective_a || ''} vs ${item.perspective_b || ''}`.trim()
          };
        }
        return {
          topic: `Debate Point ${idx + 1}`,
          description: String(item)
        };
      });
  } else if (typeof rawReport.conflicting_evidence === 'string') {
    conflicting_evidence_text = rawReport.conflicting_evidence;
  }

  // 8. Research Gaps: Handle both array and string
  let research_gaps_array = [];
  let research_gaps_text = '';

  if (Array.isArray(rawReport.research_gaps)) {
    research_gaps_array = rawReport.research_gaps
      .filter(item => item != null)
      .map(item => (typeof item === 'object' ? (item.description || item.gap_title || JSON.stringify(item)) : String(item)));
  } else if (typeof rawReport.research_gaps === 'string') {
    research_gaps_text = rawReport.research_gaps;
  }

  // 9. Limitations & 10. Conclusion
  const limitations = typeof rawReport.limitations === 'string'
    ? rawReport.limitations
    : (Array.isArray(rawReport.limitations) ? rawReport.limitations.join('\n') : '');

  const conclusion = typeof rawReport.conclusion === 'string'
    ? rawReport.conclusion
    : '';

  // 11. References
  const references = Array.isArray(rawReport.references)
    ? rawReport.references.filter(item => item != null)
    : [];

  const markdown_content = typeof rawReport.markdown_content === 'string'
    ? rawReport.markdown_content
    : '';

  const report_status = typeof rawReport.report_status === 'string'
    ? rawReport.report_status
    : 'completed';

  return {
    report_title,
    executive_summary,
    objectives_and_questions,
    research_objectives,
    research_questions,
    methodology,
    literature_review,
    verified_findings_array,
    verified_findings_text,
    synthesis_insights_array,
    synthesis_insights_text,
    conflicting_evidence_array,
    conflicting_evidence_text,
    research_gaps_array,
    research_gaps_text,
    limitations,
    conclusion,
    references,
    markdown_content,
    report_status
  };
}

/**
 * Compiles fallback Markdown if markdown_content is missing on an existing report.
 */
export function generateFallbackMarkdown(report, query) {
  if (!report) return '';
  const lines = [
    `# ${report.report_title}`,
    `**Target Inquiry:** ${query || 'Academic Investigation'}`,
    `**Authoring Agent:** Stage 5 Report Generation Agent\n`,
    `## 1. Executive Summary\n${report.executive_summary}\n`,
    `## 2. Research Objectives and Questions\n${report.objectives_and_questions || report.research_objectives.map(o => `- ${o}`).join('\n')}\n`,
    `## 3. Research Methodology\n${report.methodology}\n`,
    `## 4. Literature Review\n${report.literature_review}\n`,
    `## 5. Verified Findings\n${report.verified_findings_text || report.verified_findings_array.map(f => `- **[${f.status}]** ${f.claim_text}\n  *Analysis:* ${f.verification_summary}`).join('\n')}\n`,
    `## 6. Synthesis and Key Insights\n${report.synthesis_insights_text || report.synthesis_insights_array.map(i => `### ${i.theme}\n${i.synthesis_statement}`).join('\n')}\n`,
    `## 7. Conflicting Evidence\n${report.conflicting_evidence_text || report.conflicting_evidence_array.map(c => `### ${c.topic}\n${c.description}`).join('\n')}\n`,
    `## 8. Research Gaps\n${report.research_gaps_text || report.research_gaps_array.map(g => `- ${g}`).join('\n')}\n`,
    `## 9. Limitations\n${report.limitations}\n`,
    `## 10. Conclusion\n${report.conclusion}\n`,
    `## 11. References\n`
  ];

  if (Array.isArray(report.references) && report.references.length > 0) {
    report.references.forEach((ref, idx) => {
      if (typeof ref === 'string') {
        lines.push(`[${idx + 1}] ${ref}`);
      } else if (ref) {
        const authors = Array.isArray(ref.authors) ? ref.authors.join(', ') : (ref.authors || 'Unknown');
        lines.push(`[${idx + 1}] ${authors} (${ref.year || 'n.d.'}). *${ref.title || 'Untitled'}*. ${ref.venue || ''} ${ref.url || ''}`);
      }
    });
  }

  return lines.join('\n');
}
