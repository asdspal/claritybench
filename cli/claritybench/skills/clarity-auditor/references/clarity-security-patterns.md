# Clarity Security Patterns Reference

This guide summarizes Clarity-specific secure design patterns for audits and patch recommendations.

## 1) Safe principal checking patterns

### A. Guard privileged writes with explicit role checks

```clarity
(define-public (set-fee-recipient (who principal))
  (begin
    (asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
    (var-set fee-recipient who)
    (ok true)))
```

**Why:** privileged configuration should bind to a trusted principal before any state mutation.

### B. Choose the correct principal source intentionally

- Use `contract-caller` for frame-level authorization in contract-composed flows.
- Use `tx-sender` only when origin-level policy is explicitly intended.
- Avoid mixing both across similar admin paths without clear rationale.

### C. Use fail-closed guards first

```clarity
(asserts! (< amount max-limit) err-limit)
(asserts! (is-eq contract-caller (var-get admin)) err-unauthorized)
;; then mutate state
```

---

## 2) Post-condition best practices

### A. Bound contract-initiated outflows

When execution may trigger asset movement from contract context, constrain outflow scope with post-condition style allowances and narrow transfer envelopes.

```clarity
(as-contract?
  ((with-ft 'SP...token.token "token-name" amount))
  (try! (contract-call? 'SP...token.token transfer amount current-contract recipient none)))
```

### B. Keep allowances minimal

- Scope allowances to exact asset, amount, and operation.
- Avoid broad “catch-all” external calls for settlement paths.
- Couple allowance usage with strong function-level authorization.

### C. Treat post-conditions as defense-in-depth

Post-conditions reduce outflow risk but do not replace missing role checks, business invariants, or response handling.

---

## 3) Safe token transfer patterns

### A. Never ignore response values

```clarity
(try! (stx-transfer? amount tx-sender recipient))
(try! (ft-transfer? my-token amount sender recipient))
(try! (nft-transfer? my-nft id sender recipient))
```

### B. Check preconditions before transfer

- Validate amount > 0.
- Validate balances/allowances first.
- Commit to consistent check-ordering across functions.

### C. Update state in safe sequence

Use checks → effects → interactions where possible. If external interaction is required early, document and guard re-entry/callback implications explicitly.

---

## 4) Oracle safety patterns

### A. Enforce freshness/staleness windows

```clarity
(let ((price (try! (contract-call? oracle read-price pair))))
  (asserts! (< (- burn-block-height (get updated-at price)) max-staleness) err-stale-oracle)
  (ok price))
```

### B. Validate execution flow for multi-contract plans

Production patterns often verify allowed contract routing before consuming oracle data.

```clarity
(try! (contract-call? .governance check-execution-flow contract-caller (some execution-plan)))
```

### C. Fail closed on uncertainty

- Reject stale/invalid feed data.
- Avoid fallback to unsafe defaults for pricing-critical operations.

---

## 5) Admin function protection patterns

### A. Protect all governance/config endpoints

```clarity
(asserts! (is-eq contract-caller (var-get admin)) err-not-admin)
```

Apply consistently to admin rotation, treasury changes, pause toggles, oracle pointers, minting rights, and fee controls.

### B. Use safer key-rotation workflows

Prefer two-step rotation:

1. current admin nominates `pending-admin`
2. `pending-admin` accepts role

Optional hardening: timelocks, rotation events, emergency pause with separate authority.

### C. Minimize blast radius of key compromise

- Avoid single mutable super-admin without constraints.
- Separate powers across role maps (e.g., pauser, risk-admin, treasury-admin).
- Keep sensitive operational keys in hardware wallets and enforce strict signing hygiene.

---

## Quick audit checks

- Every privileged mutation has explicit caller binding.
- Every external call/transfer response is checked.
- Oracle reads include freshness validation.
- Contract-mediated transfers use bounded outflow controls.
- Admin rotation and role changes are resistant to accidental or hostile takeover.
