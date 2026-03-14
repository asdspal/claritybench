"use strict";
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/index.ts
var index_exports = {};
__export(index_exports, {
  audit: () => audit,
  optimize: () => optimize,
  translate: () => translate
});
module.exports = __toCommonJS(index_exports);

// src/internal.ts
var import_sdk = __toESM(require("@anthropic-ai/sdk"));
var import_fs = __toESM(require("fs"));
var import_path = __toESM(require("path"));
var DEFAULT_MODEL = "claude-sonnet-4-20250514";
function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function stripCodeFence(text) {
  const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
  return fenced?.[1]?.trim() ?? text.trim();
}
function ensureRecord(value, message) {
  if (!isRecord(value)) {
    throw new Error(message);
  }
  return value;
}
async function loadSkillPrompt(skillName, options) {
  if (options?.skillsDir) {
    const overridePath = import_path.default.join(options.skillsDir, skillName, "SKILL.md");
    if (import_fs.default.existsSync(overridePath)) {
      return import_fs.default.readFileSync(overridePath, "utf-8");
    }
  }
  const skillPath = import_path.default.join(__dirname, "..", "skills", skillName, "SKILL.md");
  if (!import_fs.default.existsSync(skillPath)) {
    throw new Error(
      `Skill not found: ${skillName}. Expected at: ${skillPath}. Try running npm run build first.`
    );
  }
  return import_fs.default.readFileSync(skillPath, "utf-8");
}
async function callClaudeForJson(skillPrompt, userPrompt, options) {
  const apiKey = options?.apiKey ?? process.env.ANTHROPIC_API_KEY;
  if (!apiKey) {
    throw new Error("Missing Anthropic API key. Set process.env.ANTHROPIC_API_KEY or pass options.apiKey.");
  }
  const client = new import_sdk.default({ apiKey });
  const response = await client.messages.create({
    model: options?.model ?? DEFAULT_MODEL,
    max_tokens: options?.maxTokens ?? 2200,
    temperature: options?.temperature ?? 0,
    system: skillPrompt,
    messages: [
      {
        role: "user",
        content: userPrompt
      }
    ]
  });
  const rawText = response.content.map((block) => {
    if (block.type === "text") {
      return block.text ?? "";
    }
    return "";
  }).join("\n").trim();
  if (!rawText) {
    throw new Error("Anthropic returned an empty response.");
  }
  const jsonText = stripCodeFence(rawText);
  let parsed;
  try {
    parsed = JSON.parse(jsonText);
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown parse failure";
    throw new Error(`Model output was not valid JSON: ${reason}`);
  }
  return { parsed, rawText };
}

// src/auditor.ts
var ALLOWED_SEVERITIES = ["critical", "high", "medium", "low", "info"];
function asString(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`Invalid audit response: '${field}' must be a non-empty string.`);
  }
  return value;
}
function asNumber(value, field) {
  if (typeof value !== "number" || Number.isNaN(value)) {
    throw new Error(`Invalid audit response: '${field}' must be a number.`);
  }
  return value;
}
function asStringArray(value, field) {
  if (value === void 0) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === "string")) {
    throw new Error(`Invalid audit response: '${field}' must be an array of strings.`);
  }
  return value;
}
function parseVulnerability(value, index) {
  const record = ensureRecord(value, `Invalid audit response: vulnerabilities[${index}] must be an object.`);
  const severity = asString(record.severity, `vulnerabilities[${index}].severity`);
  if (!ALLOWED_SEVERITIES.includes(severity)) {
    throw new Error(
      `Invalid audit response: vulnerabilities[${index}].severity must be one of ${ALLOWED_SEVERITIES.join(", ")}.`
    );
  }
  let location;
  if (record.location !== void 0) {
    const loc = ensureRecord(record.location, `Invalid audit response: vulnerabilities[${index}].location must be an object.`);
    location = {
      function: typeof loc.function === "string" ? loc.function : void 0,
      lineStart: typeof loc.lineStart === "number" ? loc.lineStart : void 0,
      lineEnd: typeof loc.lineEnd === "number" ? loc.lineEnd : void 0,
      snippet: typeof loc.snippet === "string" ? loc.snippet : void 0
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
function parseAuditReport(value, rawText) {
  const record = ensureRecord(value, "Invalid audit response: expected top-level JSON object.");
  const vulnerabilitiesRaw = record.vulnerabilities;
  if (!Array.isArray(vulnerabilitiesRaw)) {
    throw new Error("Invalid audit response: 'vulnerabilities' must be an array.");
  }
  return {
    summary: asString(record.summary, "summary"),
    score: asNumber(record.score, "score"),
    vulnerabilities: vulnerabilitiesRaw.map(parseVulnerability),
    securePatterns: asStringArray(record.securePatterns, "securePatterns"),
    notes: asStringArray(record.notes, "notes"),
    raw: rawText
  };
}
async function audit(clarityCode, options) {
  if (!clarityCode.trim()) {
    throw new Error("clarityCode cannot be empty.");
  }
  const systemPrompt = await loadSkillPrompt("clarity-auditor", options);
  const userPrompt = [
    "Audit the following Clarity contract for vulnerabilities.",
    "Return ONLY valid JSON (no markdown, no prose).",
    "Use this exact schema:",
    "{",
    '  "summary": "string",',
    '  "score": number,',
    '  "vulnerabilities": [',
    "    {",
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
    "    }",
    "  ],",
    '  "securePatterns": ["string"],',
    '  "notes": ["string"]',
    "}",
    "",
    "Contract:",
    "```clarity",
    clarityCode,
    "```"
  ].join("\n");
  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseAuditReport(parsed, rawText);
}

// src/optimizer.ts
function asString2(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`Invalid optimization response: '${field}' must be a non-empty string.`);
  }
  return value;
}
function asStringArray2(value, field) {
  if (value === void 0) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === "string")) {
    throw new Error(`Invalid optimization response: '${field}' must be an array of strings.`);
  }
  return value;
}
function parseOptimization(value, index) {
  const record = ensureRecord(value, `Invalid optimization response: optimizations[${index}] must be an object.`);
  return {
    id: asString2(record.id, `optimizations[${index}].id`),
    title: asString2(record.title, `optimizations[${index}].title`),
    rationale: asString2(record.rationale, `optimizations[${index}].rationale`),
    expectedCostReduction: asString2(
      record.expectedCostReduction,
      `optimizations[${index}].expectedCostReduction`
    ),
    beforeSnippet: typeof record.beforeSnippet === "string" ? record.beforeSnippet : void 0,
    afterSnippet: typeof record.afterSnippet === "string" ? record.afterSnippet : void 0,
    tradeoffs: asStringArray2(record.tradeoffs, `optimizations[${index}].tradeoffs`)
  };
}
function parseOptimizationReport(value, rawText) {
  const record = ensureRecord(value, "Invalid optimization response: expected top-level JSON object.");
  const optimizationsRaw = record.optimizations;
  if (!Array.isArray(optimizationsRaw)) {
    throw new Error("Invalid optimization response: 'optimizations' must be an array.");
  }
  return {
    summary: asString2(record.summary, "summary"),
    optimizedCode: asString2(record.optimizedCode, "optimizedCode"),
    optimizations: optimizationsRaw.map(parseOptimization),
    estimatedImpact: typeof record.estimatedImpact === "string" ? record.estimatedImpact : void 0,
    notes: asStringArray2(record.notes, "notes"),
    raw: rawText
  };
}
async function optimize(clarityCode, options) {
  if (!clarityCode.trim()) {
    throw new Error("clarityCode cannot be empty.");
  }
  const systemPrompt = await loadSkillPrompt("clarity-optimizer", options);
  const userPrompt = [
    "Optimize the following Clarity contract for cost/performance while preserving behavior and security assumptions.",
    "Return ONLY valid JSON (no markdown, no prose).",
    "Use this exact schema:",
    "{",
    '  "summary": "string",',
    '  "optimizedCode": "string",',
    '  "optimizations": [',
    "    {",
    '      "id": "string",',
    '      "title": "string",',
    '      "rationale": "string",',
    '      "expectedCostReduction": "string",',
    '      "beforeSnippet": "string",',
    '      "afterSnippet": "string",',
    '      "tradeoffs": ["string"]',
    "    }",
    "  ],",
    '  "estimatedImpact": "string",',
    '  "notes": ["string"]',
    "}",
    "",
    "Contract:",
    "```clarity",
    clarityCode,
    "```"
  ].join("\n");
  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseOptimizationReport(parsed, rawText);
}

// src/translator.ts
function asString3(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`Invalid translation response: '${field}' must be a non-empty string.`);
  }
  return value;
}
function asStringArray3(value, field) {
  if (value === void 0) return [];
  if (!Array.isArray(value) || !value.every((v) => typeof v === "string")) {
    throw new Error(`Invalid translation response: '${field}' must be an array of strings.`);
  }
  return value;
}
function parseNote(value, index) {
  const record = ensureRecord(value, `Invalid translation response: notes[${index}] must be an object.`);
  return {
    topic: asString3(record.topic, `notes[${index}].topic`),
    details: asString3(record.details, `notes[${index}].details`),
    solidityPattern: typeof record.solidityPattern === "string" ? record.solidityPattern : void 0,
    clarityPattern: typeof record.clarityPattern === "string" ? record.clarityPattern : void 0
  };
}
function parseTranslationReport(value, rawText) {
  const record = ensureRecord(value, "Invalid translation response: expected top-level JSON object.");
  const notesRaw = record.notes;
  if (!Array.isArray(notesRaw)) {
    throw new Error("Invalid translation response: 'notes' must be an array.");
  }
  return {
    summary: asString3(record.summary, "summary"),
    clarityCode: asString3(record.clarityCode, "clarityCode"),
    notes: notesRaw.map(parseNote),
    assumptions: asStringArray3(record.assumptions, "assumptions"),
    warnings: asStringArray3(record.warnings, "warnings"),
    raw: rawText
  };
}
async function translate(solidityCode, options) {
  if (!solidityCode.trim()) {
    throw new Error("solidityCode cannot be empty.");
  }
  const systemPrompt = await loadSkillPrompt("clarity-translator", options);
  const userPrompt = [
    "Translate the following Solidity code to idiomatic and secure Clarity 2 patterns.",
    "Return ONLY valid JSON (no markdown, no prose).",
    "Use this exact schema:",
    "{",
    '  "summary": "string",',
    '  "clarityCode": "string",',
    '  "notes": [',
    "    {",
    '      "topic": "string",',
    '      "details": "string",',
    '      "solidityPattern": "string",',
    '      "clarityPattern": "string"',
    "    }",
    "  ],",
    '  "assumptions": ["string"],',
    '  "warnings": ["string"]',
    "}",
    "",
    "Solidity input:",
    "```solidity",
    solidityCode,
    "```"
  ].join("\n");
  const { parsed, rawText } = await callClaudeForJson(systemPrompt, userPrompt, options);
  return parseTranslationReport(parsed, rawText);
}
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  audit,
  optimize,
  translate
});
