import { createServer } from 'vite';
import React from 'react';
import { renderToString } from 'react-dom/server';

function assert(condition, message) {
  if (!condition) {
    console.error(`❌ ASSERTION FAILED: ${message}`);
    process.exit(1);
  }
}

async function runTests() {
  console.log('--- TEST SUITE: ReportsPage Data Normalization & Rendering ---');
  console.log('Initializing Vite dev environment for ReportsPage test execution...');

  const isFrontendCwd = process.cwd().endsWith('frontend');
  const viteRoot = isFrontendCwd ? '.' : 'frontend';

  const vite = await createServer({
    root: viteRoot,
    server: { middlewareMode: true },
    appType: 'custom'
  });

  // Mock global window and location for router
  global.window = {
    location: {
      pathname: '/reports',
      hash: '',
      search: ''
    },
    addEventListener: () => {},
    removeEventListener: () => {},
    history: { pushState: () => {} },
    scrollTo: () => {},
    print: () => {}
  };

  // Load modules via Vite SSR loader
  const { normalizeReport } = await vite.ssrLoadModule('/src/reportUtils.js');
  const { default: ReportsPage } = await vite.ssrLoadModule('/src/pages/ReportsPage.jsx');
  const { default: App } = await vite.ssrLoadModule('/src/App.jsx');

  // 1. Test normalizeReport with Live Backend Report Format (verified_findings is a string)
  console.log('Test 1: normalizeReport with Live Backend format (verified_findings is string)...');
  const liveBackendReport = {
    report_title: 'Empirical Study on Artificial Intelligence and Labor Economics',
    executive_summary: 'This executive summary synthesizes key labor market developments.',
    objectives_and_questions: '### Objectives\nEvaluate displacement versus augmentation.\n### Questions\nWhich sectors show highest net job creation?',
    methodology: 'Autonomous 5-stage investigation pipeline querying academic APIs.',
    literature_review: 'Prior literature indicates significant variance across skill levels.',
    verified_findings: '### Verified Findings\n- **[SUPPORTED] (Confidence: 94%)** “AI automates cognitive tasks.”\n  *Synthesis:* Broad scholarly consensus.\n- **[UNCERTAIN] (Confidence: 45%)** “Net employment declines by 2030.”\n  *Synthesis:* Insufficient longitudinal data.',
    synthesis_and_key_insights: '### Core Insights\n#### Insight 1: Task Reallocation\nJob tasks are reorganized rather than occupations eliminated.\n**Evidence Strength:** `High`',
    conflicting_evidence: '### Tension 1: Wage Polarization\n- **Perspective A:** Increases wage disparity.\n- **Perspective B:** Democratizes advanced technical skills.',
    research_gaps: '### Gap 1: Informal Sector Effects (`High Priority`)\nLimited data exists on informal economy labor adjustments.',
    limitations: '1. Retrieval bounded by API queries.\n2. Recency lag.',
    conclusion: 'AI will substantially reshape employment profiles.',
    references: [
      {
        source_id: 'ref1',
        title: 'Automation and New Tasks: How Technology Displaces and Reinstates Labor',
        authors: ['Acemoglu, D.', 'Restrepo, P.'],
        year: 2019,
        venue: 'Journal of Economic Perspectives',
        url: 'https://doi.org/10.1257/jep.33.2.3'
      }
    ],
    markdown_content: '# Report Markdown...',
    report_status: 'completed'
  };

  const norm1 = normalizeReport(liveBackendReport);
  assert(norm1 !== null, 'norm1 should not be null');
  assert(norm1.verified_findings_text.includes('[SUPPORTED]'), 'verified_findings_text should contain SUPPORTED');
  assert(Array.isArray(norm1.verified_findings_array), 'verified_findings_array must be an array');
  assert(Array.isArray(norm1.references), 'references must be an array');
  assert(norm1.references.length === 1, 'references length should be 1');
  console.log('✅ Test 1 Passed: Live backend format normalized correctly.');

  // 2. Test normalizeReport with Mock/Legacy Array Format (verified_findings is array of objects)
  console.log('Test 2: normalizeReport with Array format (verified_findings is array of objects)...');
  const arrayReport = {
    report_title: 'Synthetic Evaluation of Quantum Computing Algorithms',
    executive_summary: 'Executive summary text.',
    verified_findings: [
      {
        claim_id: 'C1',
        claim_text: 'Shor algorithm achieves polynomial factoring.',
        status: 'SUPPORTED',
        confidence: '99%',
        verification_summary: 'Theoretically proven by Peter Shor (1994).',
        evidence_quote: 'Polynomial time prime factorization on quantum computers.'
      },
      {
        claim_id: 'C2',
        claim_text: 'Fault-tolerant hardware exists at scale today.',
        status: 'CONTRADICTED',
        confidence: '92%',
        verification_summary: 'Current systems are NISQ with high error rates.',
        evidence_quote: 'Commercial physical qubits remain noisy.'
      }
    ],
    synthesis_and_key_insights: [
      {
        theme: 'Cryptographic Vulnerability',
        evidence_strength: 'High',
        synthesis_statement: 'RSA-2048 encryption will require post-quantum transition.'
      }
    ],
    conflicting_evidence: [
      {
        topic: 'Qubit Modality Scalability',
        description: 'Superconducting versus trapped ion architectures exhibit trade-offs.'
      }
    ],
    research_gaps: ['Logical qubit error correction threshold scalability'],
    references: [
      {
        title: 'Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms on a Quantum Computer',
        authors: ['Shor, P. W.'],
        year: 1997,
        venue: 'SIAM Journal on Computing',
        url: 'https://doi.org/10.1137/s0097539795293172'
      }
    ],
    markdown_content: '# Markdown content'
  };

  const norm2 = normalizeReport(arrayReport);
  assert(norm2 !== null, 'norm2 should not be null');
  assert(Array.isArray(norm2.verified_findings_array), 'verified_findings_array must be an array');
  assert(norm2.verified_findings_array.length === 2, 'verified_findings_array should have 2 claims');
  assert(norm2.verified_findings_array[0].status === 'SUPPORTED', 'First claim status should be SUPPORTED');
  assert(norm2.synthesis_insights_array.length === 1, 'synthesis_insights_array should have 1 item');
  console.log('✅ Test 2 Passed: Array format normalized correctly.');

  // 3. Test normalizeReport with Malformed / Unexpected Data Types
  console.log('Test 3: normalizeReport with Malformed Data (null, numbers, boolean, object)...');
  const malformedReport = {
    report_title: 12345,
    executive_summary: null,
    verified_findings: { unexpected_object: true },
    synthesis_and_key_insights: 42,
    conflicting_evidence: false,
    research_gaps: null,
    references: 'Not an array!',
    markdown_content: null
  };

  const norm3 = normalizeReport(malformedReport);
  assert(norm3 !== null, 'norm3 should not be null even with malformed fields');
  assert(Array.isArray(norm3.verified_findings_array), 'verified_findings_array must be safe empty array');
  assert(typeof norm3.verified_findings_text === 'string', 'verified_findings_text must be string');
  assert(Array.isArray(norm3.synthesis_insights_array), 'synthesis_insights_array must be safe empty array');
  assert(Array.isArray(norm3.conflicting_evidence_array), 'conflicting_evidence_array must be safe empty array');
  assert(Array.isArray(norm3.research_gaps_array), 'research_gaps_array must be safe empty array');
  assert(Array.isArray(norm3.references), 'references must be safe empty array');
  console.log('✅ Test 3 Passed: Malformed data normalized safely without throwing exceptions.');

  // 4. Test normalizeReport with null / undefined input
  console.log('Test 4: normalizeReport with null and undefined inputs...');
  assert(normalizeReport(null) === null, 'null input should return null');
  assert(normalizeReport(undefined) === null, 'undefined input should return null');
  assert(normalizeReport('not an object') === null, 'string input should return null');
  console.log('✅ Test 4 Passed: Boundary checks passed.');

  // 5. Test React Rendering of ReportsPage with Live Backend Report
  console.log('Test 5: React rendering of ReportsPage with Live Backend Report...');
  const html1 = renderToString(React.createElement(ReportsPage, {
    researchData: { report_result: liveBackendReport },
    activeQuery: 'Impact of AI on Labor Markets'
  }));

  assert(html1.includes('Empirical Study on Artificial Intelligence'), 'Rendered HTML must include report title');
  assert(!html1.includes('error-boundary-card'), 'Rendered HTML must NOT trigger error boundary');
  assert(html1.includes('Verified Findings'), 'Rendered HTML must include Verified Findings heading');
  assert(html1.includes('Automation and New Tasks'), 'Rendered HTML must include reference title');
  console.log(`✅ Test 5 Passed: ReportsPage rendered live backend report (${html1.length} chars HTML).`);

  // 6. Test React Rendering of ReportsPage with Array Report Format
  console.log('Test 6: React rendering of ReportsPage with Array Report Format...');
  const html2 = renderToString(React.createElement(ReportsPage, {
    researchData: { report_result: arrayReport },
    activeQuery: 'Quantum Computing'
  }));

  assert(html2.includes('Synthetic Evaluation of Quantum Computing'), 'Rendered HTML must include report title');
  assert(!html2.includes('error-boundary-card'), 'Rendered HTML must NOT trigger error boundary');
  assert(html2.includes('Shor algorithm achieves polynomial factoring'), 'Rendered HTML must include claim text');
  assert(html2.includes('Cryptographic Vulnerability'), 'Rendered HTML must include synthesis theme');
  console.log(`✅ Test 6 Passed: ReportsPage rendered array report (${html2.length} chars HTML).`);

  // 7. Test React Rendering of ReportsPage with Malformed Report (The original crash trigger!)
  console.log('Test 7: React rendering of ReportsPage with Malformed / Unexpected Data...');
  const html3 = renderToString(React.createElement(ReportsPage, {
    researchData: {
      report_result: {
        report_title: 'Resilient Report',
        executive_summary: 'Summary with weird nested types.',
        verified_findings: 'This was a string that previously caused verifiedFindings.map is not a function!',
        synthesis_and_key_insights: 'String synthesis',
        conflicting_evidence: 'String conflict',
        research_gaps: 'String gaps',
        references: null
      }
    },
    activeQuery: 'Testing Error Handling'
  }));

  assert(html3.includes('Resilient Report'), 'Rendered HTML must include report title');
  assert(!html3.includes('error-boundary-card'), 'Rendered HTML must NOT trigger error boundary');
  assert(html3.includes('This was a string that previously caused verifiedFindings.map is not a function!'), 'String verified findings must be rendered');
  console.log(`✅ Test 7 Passed: Successfully rendered without crashing on string verified_findings (${html3.length} chars HTML).`);

  // 8. Test React Rendering of ReportsPage with Empty State
  console.log('Test 8: React rendering of ReportsPage with Empty State...');
  const html4 = renderToString(React.createElement(ReportsPage, {
    researchData: null,
    activeQuery: ''
  }));

  assert(html4.includes('No Executive Reports Compiled Yet'), 'Rendered HTML must show empty state');
  assert(html4.includes('Launch Research Workspace'), 'Rendered HTML must include CTA button');
  assert(!html4.includes('error-boundary-card'), 'Rendered HTML must NOT trigger error boundary');
  console.log(`✅ Test 8 Passed: ReportsPage empty state rendered cleanly (${html4.length} chars HTML).`);

  // 9. Test Full App Component on /reports Route
  console.log('Test 9: Full App component rendering on /reports route...');
  const htmlApp = renderToString(React.createElement(App));
  assert(htmlApp.includes('ResearchFlow AI'), 'Rendered App must include brand name');
  assert(!htmlApp.includes('error-boundary-card'), 'Full App must NOT trigger ErrorBoundary on /reports route');
  console.log(`✅ Test 9 Passed: Full App rendered cleanly on /reports route (${htmlApp.length} chars HTML).`);

  await vite.close();
  console.log('\n🎉 ALL 9 TEST CASES PASSED SUCCESSFULLY!');
}

runTests().catch((err) => {
  console.error('Fatal test error:', err);
  process.exit(1);
});
