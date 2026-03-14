---
name: clarity-auditor
description: Audits Clarity smart contracts for security vulnerabilities and produces structured, line-referenced findings with actionable Clarity-native fixes; use when you need a pre-deploy security review, vulnerability triage, or confidence checks before mainnet upgrades.
license: MIT
metadata:
  author: claritybench
  version: 0.1.0
  category: security
  tags: [clarity, stacks, security, audit, smart-contracts]
---

# Clarity Auditor

This skill reviews a Clarity contract end-to-end, identifies security issues, assigns severity, and outputs a strict JSON audit report with exact line locations and concrete remediation guidance in Clarity syntax.

## When to use

- audit this contract
- check for vulnerabilities
- review my .clar file
- is this contract safe to deploy
- security review
- find bugs in this Clarity contract

## Audit Process

1. Read the full contract before flagging anything.
2. Build a function map: public/read-only/private functions, state vars, maps, traits, and external calls.
3. Check each vulnerability type systematically across all code paths:
   - 001 access-control
   - 002 unchecked-return
   - 003 principal-confusion
   - 004 post-condition-bypass
   - 005 unauthorized-minting
   - 006 oracle-price-manipulation
   - 007 stx-transfer-unchecked
   - 008 map-authorization
   - 009 trait-reentrancy
   - 010 admin-key-exposure
4. Note line numbers for every finding.
5. Assess severity for each finding.
6. Suggest specific fixes in Clarity syntax.
7. Return the report in the exact JSON schema below.

## Vulnerability Checklist

### Missing Authorization Check on Admin Functions
- What to look for: Privileged state mutation (admin, treasury, recipient, config) without strict caller checks.
- Dangerous pattern:
  ```clarity
  (define-public (set-admin (new-admin principal))
    (begin
      (var-set admin new-admin)
      (ok true)))
  ```
- Severity level: high to critical.

### Ignoring (err) Return Values from Contract Calls
- What to look for: `contract-call?`, `ft-transfer?`, `nft-transfer?`, `stx-transfer?` responses ignored.
- Dangerous pattern:
  ```clarity
  (contract-call? notifier on-reward-distributed recipient amount)
  ```
- Severity level: medium to high.

### Misuse of tx-sender vs contract-caller
- What to look for: Authorization based on `tx-sender` where `contract-caller` is required, or vice versa.
- Dangerous pattern:
  ```clarity
  (asserts! (is-eq tx-sender (var-get owner)) err-not-owner)
  ```
- Severity level: high.

### Insufficient Post-conditions on Token Transfers
- What to look for: Contract-mediated asset outflows without bounded allowances/guarded execution semantics.
- Dangerous pattern:
  ```clarity
  (as-contract (contract-call? swap execute amount recipient))
  ```
- Severity level: medium to high.

### Missing owner check on ft-mint?
- What to look for: Mint/burn functions callable by non-authorized principals.
- Dangerous pattern:
  ```clarity
  (define-public (mint (to principal) (amount uint))
    (ft-mint? token amount to))
  ```
- Severity level: critical.

### No staleness check on price oracle data
- What to look for: Oracle reads without block-height freshness windows or confidence validation.
- Dangerous pattern:
  ```clarity
  (let ((p (unwrap! (contract-call? oracle get-price pair) err-oracle)))
    (ok p))
  ```
- Severity level: high.

### Not checking stx-transfer? return value
- What to look for: STX transfer response unused before state updates continue.
- Dangerous pattern:
  ```clarity
  (stx-transfer? amount tx-sender recipient)
  (map-set balances tx-sender (- current amount))
  ```
- Severity level: high.

### Map entries modifiable by wrong principal
- What to look for: Role/allowance/config maps keyed by user-controlled principals without ownership binding.
- Dangerous pattern:
  ```clarity
  (define-public (set-allowance (owner principal) (spender principal) (amount uint))
    (map-set allowances { owner: owner, spender: spender } amount))
  ```
- Severity level: high.

### Reentrancy via trait dispatch
- What to look for: External trait calls before internal state effects are committed.
- Dangerous pattern:
  ```clarity
  (try! (contract-call? hook before-withdraw tx-sender amount))
  (try! (as-contract (stx-transfer? amount tx-sender tx-sender)))
  (map-set balances tx-sender (- current amount))
  ```
- Severity level: high.

### Contract owner stored in modifiable data var
- What to look for: Single-key admin model with weak rotation protections and mutable ownership state.
- Dangerous pattern:
  ```clarity
  (define-data-var admin principal tx-sender)
  (define-public (set-admin (new-admin principal)) (var-set admin new-admin))
  ```
- Severity level: critical.

## Output Format

CRITICAL: Always respond with this exact JSON structure:

```json
{
  "contract_name": "",
  "overall_risk": "critical|high|medium|low|safe",
  "vulnerability_count": 0,
  "vulnerabilities": [
    {
      "id": "AUD-001",
      "name": "",
      "type": "",
      "severity": "critical|high|medium|low",
      "line_start": 0,
      "line_end": 0,
      "code_snippet": "",
      "description": "",
      "recommendation": "",
      "clarity_specific_note": ""
    }
  ],
  "gas_observations": "",
  "positive_findings": [],
  "summary": "",
  "audited_at": ""
}
```

## Important Rules

- Always check ALL 10 vulnerability types, even if some seem unlikely.
- Line numbers are mandatory for every finding.
- `clarity_specific_note` must explain why this matters in Clarity specifically (not generic EVM guidance).
- If the contract appears safe, say so explicitly and justify why.
- Keep findings deterministic, minimally invasive, and reproducible.
- See `references/` for detailed patterns and context.
