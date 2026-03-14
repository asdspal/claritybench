type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
interface AuditVulnerability {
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
interface AuditReport {
    summary: string;
    score: number;
    vulnerabilities: AuditVulnerability[];
    securePatterns?: string[];
    notes?: string[];
    raw?: string;
}
interface Optimization {
    id: string;
    title: string;
    rationale: string;
    expectedCostReduction: string;
    beforeSnippet?: string;
    afterSnippet?: string;
    tradeoffs?: string[];
}
interface OptimizationReport {
    summary: string;
    optimizedCode: string;
    optimizations: Optimization[];
    estimatedImpact?: string;
    notes?: string[];
    raw?: string;
}
interface TranslationNote {
    topic: string;
    details: string;
    solidityPattern?: string;
    clarityPattern?: string;
}
interface TranslationReport {
    summary: string;
    clarityCode: string;
    notes: TranslationNote[];
    assumptions?: string[];
    warnings?: string[];
    raw?: string;
}
interface BenchResult {
    task: 'audit' | 'optimize' | 'translate';
    model: string;
    durationMs: number;
    success: boolean;
    report?: AuditReport | OptimizationReport | TranslationReport;
    error?: string;
}
interface ClarityBenchOptions {
    model?: string;
    apiKey?: string;
    maxTokens?: number;
    temperature?: number;
    skillsDir?: string;
}

declare function audit(clarityCode: string, options?: ClarityBenchOptions): Promise<AuditReport>;

declare function optimize(clarityCode: string, options?: ClarityBenchOptions): Promise<OptimizationReport>;

declare function translate(solidityCode: string, options?: ClarityBenchOptions): Promise<TranslationReport>;

export { type AuditReport, type AuditVulnerability, type BenchResult, type ClarityBenchOptions, type Optimization, type OptimizationReport, type Severity, type TranslationNote, type TranslationReport, audit, optimize, translate };
