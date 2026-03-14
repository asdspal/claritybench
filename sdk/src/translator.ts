import { callClaudeForJson, ensureRecord, loadSkillPrompt } from './internal';
import type { ClarityBenchOptions, TranslationNote, TranslationReport } from './types';

function asString(value: unknown, field: string): string {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`Invalid translation response: '${field}' must be a non-empty string.`);
  }
  return value;
}

function asStringArray(value: unknown, field: string): string[] {
  if (value === undefined) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === 'string')) {
    throw new Error(`Invalid translation response: '${field}' must be an array of strings.`);
  }
  return value;
}

function parseNote(value: unknown, index: number): TranslationNote {
  const record = ensureRecord(value, `Invalid translation response: notes[${index}] must be an object.`);
  return {
    topic: asString(record.topic, `notes[${index}].topic`),
    details: asString(record.details, `notes[${index}].details`),
    solidityPattern: typeof record.solidityPattern === 'string' ? record.solidityPattern : undefined,
    clarityPattern: typeof record.clarityPattern === 'string' ? record.clarityPattern : undefined
  };
}

function parseTranslationReport(value: unknown, rawText: string): TranslationReport {
  const record = ensureRecord(value, 'Invalid translation response: expected top-level JSON object.');
  const notesRaw = record.notes;

  if (!Array.isArray(notesRaw)) {
    throw new Error("Invalid translation response: 'notes' must be an array.");
  }

  return {
    summary: asString(record.summary, 'summary'),
    clarityCode: asString(record.clarityCode, 'clarityCode'),
    notes: notesRaw.map(parseNote),
    assumptions: asStringArray(record.assumptions, 'assumptions'),
    warnings: asStringArray(record.warnings, 'warnings'),
    raw: rawText
  };
}

export async function translate(
  solidityCode: string,
  options?: ClarityBenchOptions
): Promise<TranslationReport> {
  if (!solidityCode.trim()) {
    throw new Error('solidityCode cannot be empty.');
  }

  const systemPrompt = await loadSkillPrompt('clarity-translator', options);
  const userPrompt = [
    'Translate the following Solidity code to idiomatic and secure Clarity 2 patterns.',
    'Return ONLY valid JSON (no markdown, no prose).',
    'Use this exact schema:',
    '{',
    '  "summary": "string",',
    '  "clarityCode": "string",',
    '  "notes": [',
    '    {',
    '      "topic": "string",',
    '      "details": "string",',
    '      "solidityPattern": "string",',
    '      "clarityPattern": "string"',
    '    }',
    '  ],',
    '  "assumptions": ["string"],',
    '  "warnings": ["string"]',
    '}',
    '',
    'Solidity input:',
    '```solidity',
    solidityCode,
    '```'
  ].join('\n');

  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseTranslationReport(parsed, rawText);
}

