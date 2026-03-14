# Example Optimization Task

Given a function with repeated `(map-get? balances who)` calls:

- bind once with `let`,
- reuse value across checks and updates,
- preserve exact `(ok ...)` / `(err ...)` behavior.

