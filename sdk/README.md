# claritybench SDK

TypeScript/Node.js SDK for ClarityBench, providing Claude-powered Clarity audit, optimization, and Solidity→Clarity translation workflows.

## Install

```bash
npm install claritybench
```

Set your API key:

```bash
export ANTHROPIC_API_KEY="your_api_key"
```

## Basic audit example

```ts
import { audit } from 'claritybench';

const code = `(define-public (set-admin (p principal))
  (begin
    (var-set admin p)
    (ok true)))`;

const report = await audit(code);
console.log(report.summary);
console.log(report.vulnerabilities.map((v) => `${v.severity}: ${v.title}`));
```

## Optimization example

```ts
import { optimize } from 'claritybench';

const report = await optimize(`(define-public (foo (x uint)) (ok (+ x u1)))`);
console.log(report.optimizedCode);
console.log(report.optimizations);
```

## Translation example

```ts
import { translate } from 'claritybench';

const solidity = `contract C { function inc(uint x) external pure returns(uint){ return x + 1; } }`;
const report = await translate(solidity);
console.log(report.clarityCode);
console.log(report.notes);
```

## Error handling example

```ts
import { audit } from 'claritybench';

try {
  const report = await audit('(define-public (unsafe) (ok true))');
  console.log(report.score);
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  console.error('ClarityBench SDK error:', message);
}
```

## Using with custom model

```ts
import { audit } from 'claritybench';

const report = await audit('(define-public (ping) (ok true))', {
  model: 'claude-sonnet-4-20250514',
  apiKey: process.env.ANTHROPIC_API_KEY,
});

console.log(report.summary);
```

