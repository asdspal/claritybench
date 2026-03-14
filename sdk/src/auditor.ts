import { callClaudeForJson, ensureRecord, loadSkillPrompt } from './internal';
import type { AuditReport, AuditVulnerability, ClarityBenchOptions, Severity } from './types';

const ALLOWED_SEVERITIES: ReadonlyArray<Severity> = ['critical', 'high', 'medium', 'low', 'info'];

function asString(value: unknown, field: string): string {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`Invalid audit response: '${field}' must be a non-empty string.`);
  }
  return value;
}

function asNumber(value: unknown, field: string): number {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    throw new Error(`Invalid audit response: '${field}' must be a number.`);
  }
  return value;
}

function asStringArray(value: unknown, field: string): string[] {
  if (value === undefined) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === 'string')) {
    throw new Error(`Invalid audit response: '${field}' must be an array of strings.`);
  }
  return value;
}

function parseVulnerability(value: unknown, index: number): AuditVulnerability {
  const record = ensureRecord(value, `Invalid audit response: vulnerabilities[${index}] must be an object.`);
  const severity = asString(record.severity, `vulnerabilities[${index}].severity`) as Severity;

  if (!ALLOWED_SEVERITIES.includes(severity)) {
    throw new Error(
      `Invalid audit response: vulnerabilities[${index}].severity must be one of ${ALLOWED_SEVERITIES.join(', ')}.`
    );
  }

  let location: AuditVulnerability['location'];
  if (record.location !== undefined) {
    const loc = ensureRecord(record.location, `Invalid audit response: vulnerabilities[${index}].location must be an object.`);
    location = {
      function: typeof loc.function === 'string' ? loc.function : undefined,
      lineStart: typeof loc.lineStart === 'number' ? loc.lineStart : undefined,
      lineEnd: typeof loc.lineEnd === 'number' ? loc.lineEnd : undefined,
      snippet: typeof loc.snippet === 'string' ? loc.snippet : undefined
    };
  }

  return {
    id: asString(record.id, `vulnerabilities[${index}].id`),
    title: asString(record.title, `vulnerabilities[${index}].title`),
    severity,
    category: asString(record.category, `vulnerabilities[${index}].category`),
    description: asString(record.description, `vulnerabilities[${index}].description`),
    impact: asString(record.impact, `vulnerabilities[${index}].impact`),
    confidence: asNumber(record.confidence, `vulnerabilities[${index}].confidence`),
    location,
    recommendation: asString(record.recommendation, `vulnerabilities[${index}].recommendation`),
    references: asStringArray(record.references, `vulnerabilities[${index}].references`)
  };
}

function parseAuditReport(value: unknown, rawText: string): AuditReport {
  const record = ensureRecord(value, 'Invalid audit response: expected top-level JSON object.');
  const vulnerabilitiesRaw = record.vulnerabilities;

  if (!Array.isArray(vulnerabilitiesRaw)) {
    throw new Error("Invalid audit response: 'vulnerabilities' must be an array.");
  }

  return {
    summary: asString(record.summary, 'summary'),
    score: asNumber(record.score, 'score'),
    vulnerabilities: vulnerabilitiesRaw.map(parseVulnerability),
    securePatterns: asStringArray(record.securePatterns, 'securePatterns'),
    notes: asStringArray(record.notes, 'notes'),
    raw: rawText
  };
}

export async function audit(
  clarityCode: string,
  options?: ClarityBenchOptions
): Promise<AuditReport> {
  if (!clarityCode.trim()) {
    throw new Error('clarityCode cannot be empty.');
  }

  const systemPrompt = await loadSkillPrompt('clarity-auditor', options);
  const userPrompt = [
    'Audit the following Clarity contract for vulnerabilities.',
    'Return ONLY valid JSON (no markdown, no prose).',
    'Use this exact schema:',
    '{',
    '  "summary": "string",',
    '  "score": number,',
    '  "vulnerabilities": [',
    '    {',
    '      "id": "string",',
    '      "title": "string",',
    '      "severity": "critical|high|medium|low|info",',
    '      "category": "string",',
    '      "description": "string",',
    '      "impact": "string",',
    '      "confidence": number,',
    '      "location": {"function": "string", "lineStart": number, "lineEnd": number, "snippet": "string"},',
    '      "recommendation": "string",',
    '      "references": ["string"]',
    '    }',
    '  ],',
    '  "securePatterns": ["string"],',
    '  "notes": ["string"]',
    '}',
    '',
    'Contract:',
    '```clarity',
    clarityCode,
    '```'
  ].join('\n');

  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseAuditReport(parsed, rawText);
}

