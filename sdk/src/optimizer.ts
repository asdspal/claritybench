import { callClaudeForJson, ensureRecord, loadSkillPrompt } from './internal';
import type { ClarityBenchOptions, Optimization, OptimizationReport } from './types';

function asString(value: unknown, field: string): string {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`Invalid optimization response: '${field}' must be a non-empty string.`);
  }
  return value;
}

function asStringArray(value: unknown, field: string): string[] {
  if (value === undefined) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === 'string')) {
    throw new Error(`Invalid optimization response: '${field}' must be an array of strings.`);
  }
  return value;
}

function parseOptimization(value: unknown, index: number): Optimization {
  const record = ensureRecord(value, `Invalid optimization response: optimizations[${index}] must be an object.`);

  return {
    id: asString(record.id, `optimizations[${index}].id`),
    title: asString(record.title, `optimizations[${index}].title`),
    rationale: asString(record.rationale, `optimizations[${index}].rationale`),
    expectedCostReduction: asString(
      record.expectedCostReduction,
      `optimizations[${index}].expectedCostReduction`
    ),
    beforeSnippet: typeof record.beforeSnippet === 'string' ? record.beforeSnippet : undefined,
    afterSnippet: typeof record.afterSnippet === 'string' ? record.afterSnippet : undefined,
    tradeoffs: asStringArray(record.tradeoffs, `optimizations[${index}].tradeoffs`)
  };
}

function parseOptimizationReport(value: unknown, rawText: string): OptimizationReport {
  const record = ensureRecord(value, 'Invalid optimization response: expected top-level JSON object.');
  const optimizationsRaw = record.optimizations;

  if (!Array.isArray(optimizationsRaw)) {
    throw new Error("Invalid optimization response: 'optimizations' must be an array.");
  }

  return {
    summary: asString(record.summary, 'summary'),
    optimizedCode: asString(record.optimizedCode, 'optimizedCode'),
    optimizations: optimizationsRaw.map(parseOptimization),
    estimatedImpact: typeof record.estimatedImpact === 'string' ? record.estimatedImpact : undefined,
    notes: asStringArray(record.notes, 'notes'),
    raw: rawText
  };
}

export async function optimize(
  clarityCode: string,
  options?: ClarityBenchOptions
): Promise<OptimizationReport> {
  if (!clarityCode.trim()) {
    throw new Error('clarityCode cannot be empty.');
  }

  const systemPrompt = await loadSkillPrompt('clarity-optimizer', options);
  const userPrompt = [
    'Optimize the following Clarity contract for cost/performance while preserving behavior and security assumptions.',
    'Return ONLY valid JSON (no markdown, no prose).',
    'Use this exact schema:',
    '{',
    '  "summary": "string",',
    '  "optimizedCode": "string",',
    '  "optimizations": [',
    '    {',
    '      "id": "string",',
    '      "title": "string",',
    '      "rationale": "string",',
    '      "expectedCostReduction": "string",',
    '      "beforeSnippet": "string",',
    '      "afterSnippet": "string",',
    '      "tradeoffs": ["string"]',
    '    }',
    '  ],',
    '  "estimatedImpact": "string",',
    '  "notes": ["string"]',
    '}',
    '',
    'Contract:',
    '```clarity',
    clarityCode,
    '```'
  ].join('\n');

  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseOptimizationReport(parsed, rawText);
}

