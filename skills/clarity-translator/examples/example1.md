# Example Translation Task

Solidity pattern:

```solidity
require(msg.sender == owner, "not owner");
```

Clarity pattern:

```clarity
(asserts! (is-eq contract-caller (var-get owner)) (err u100))
```

