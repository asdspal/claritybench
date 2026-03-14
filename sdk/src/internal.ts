import Anthropic from '@anthropic-ai/sdk';
import fs from 'fs';
import path from 'path';
import type { ClarityBenchOptions } from './types';

const DEFAULT_MODEL = 'claude-sonnet-4-20250514';
declare const __dirname: string;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function stripCodeFence(text: string): string {
  const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  return fenced?.[1]?.trim() ?? text.trim();
}

export function ensureRecord(value: unknown, message: string): Record<string, unknown> {
  if (!isRecord(value)) {
    throw new Error(message);
  }
  return value;
}

export async function loadSkillPrompt(skillName: string, options?: ClarityBenchOptions): Promise<string> {
  if (options?.skillsDir) {
    const overridePath = path.join(options.skillsDir, skillName, 'SKILL.md');
    if (fs.existsSync(overridePath)) {
      return fs.readFileSync(overridePath, 'utf-8');
    }
  }

  const skillPath = path.join(__dirname, '..', 'skills', skillName, 'SKILL.md');
  if (!fs.existsSync(skillPath)) {
    throw new Error(
      `Skill not found: ${skillName}. Expected at: ${skillPath}. Try running npm run build first.`
    );
  }
  return fs.readFileSync(skillPath, 'utf-8');
}

export async function callClaudeForJson(
  skillPrompt: string,
  userPrompt: string,
  options?: ClarityBenchOptions
): Promise<{ parsed: unknown; rawText: string }> {
  const apiKey = options?.apiKey ?? process.env.ANTHROPIC_API_KEY;
  if (!apiKey) {
    throw new Error('Missing Anthropic API key. Set process.env.ANTHROPIC_API_KEY or pass options.apiKey.');
  }

  const client = new Anthropic({ apiKey });
  const response = await client.messages.create({
    model: options?.model ?? DEFAULT_MODEL,
    max_tokens: options?.maxTokens ?? 2200,
    temperature: options?.temperature ?? 0,
    system: skillPrompt,
    messages: [
      {
        role: 'user',
        content: userPrompt
      }
    ]
  });

  const rawText = response.content
    .map((block: { type: string; text?: string }) => {
      if (block.type === 'text') {
        return block.text ?? '';
      }
      return '';
    })
    .join('\n')
    .trim();

  if (!rawText) {
    throw new Error('Anthropic returned an empty response.');
  }

  const jsonText = stripCodeFence(rawText);
  let parsed: unknown;
  try {
    parsed = JSON.parse(jsonText);
  } catch (error) {
    const reason = error instanceof Error ? error.message : 'Unknown parse failure';
    throw new Error(`Model output was not valid JSON: ${reason}`);
  }

  return { parsed, rawText };
}
