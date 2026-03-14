# Solidity to Clarity Patterns

- `require(cond, "msg")` -> `(asserts! cond (err uX))`
- `mapping(address => T)` -> `define-map` keyed by `principal`
- `onlyOwner` modifier -> explicit guard in each public function
- constructor owner assignment -> `define-data-var owner principal tx-sender`
- transfer bool checks -> `try!` / `match` response handling

