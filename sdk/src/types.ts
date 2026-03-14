export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';

export interface AuditVulnerability {
  id: string;
  title: string;
  severity: Severity;
  category: string;
  description: string;
  impact: string;
  confidence: number;
  location?: {
    function?: string;
    lineStart?: number;
    lineEnd?: number;
    snippet?: string;
  };
  recommendation: string;
  references?: string[];
}

export interface AuditReport {
  summary: string;
  score: number;
  vulnerabilities: AuditVulnerability[];
  securePatterns?: string[];
  notes?: string[];
  raw?: string;
}

export interface Optimization {
  id: string;
  title: string;
  rationale: string;
  expectedCostReduction: string;
  beforeSnippet?: string;
  afterSnippet?: string;
  tradeoffs?: string[];
}

export interface OptimizationReport {
  summary: string;
  optimizedCode: string;
  optimizations: Optimization[];
  estimatedImpact?: string;
  notes?: string[];
  raw?: string;
}

export interface TranslationNote {
  topic: string;
  details: string;
  solidityPattern?: string;
  clarityPattern?: string;
}

export interface TranslationReport {
  summary: string;
  clarityCode: string;
  notes: TranslationNote[];
  assumptions?: string[];
  warnings?: string[];
  raw?: string;
}

export interface BenchResult {
  task: 'audit' | 'optimize' | 'translate';
  model: string;
  durationMs: number;
  success: boolean;
  report?: AuditReport | OptimizationReport | TranslationReport;
  error?: string;
}

export interface ClarityBenchOptions {
  model?: string;
  apiKey?: string;
  maxTokens?: number;
  temperature?: number;
  skillsDir?: string;
}

