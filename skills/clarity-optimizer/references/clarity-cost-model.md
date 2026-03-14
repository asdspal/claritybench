# Clarity Cost Model Notes

- Repeated map reads and writes can dominate cost.
- External `contract-call?` adds overhead and failure surface.
- Reusing `let` bindings reduces repeated evaluation.
- Early fail guards prevent unnecessary downstream work.

