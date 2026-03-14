# Contributing

## Add a benchmark case

1. Create `bench/vulnerabilities/NNN-slug/`
2. Add `vulnerable.clar` and `patched.clar`
3. Add `description.md`
4. Add `metadata.json`

## Skill authoring rules

- Skill folder names must be kebab-case.
- Use `SKILL.md` (exact casing) with YAML frontmatter.
- Keep the `description` field explicit about purpose and usage trigger.
- Keep detailed material in `references/` and examples in `examples/`.
- Do not include `README.md` in skill folders.

## Contract quality baseline

- Use explicit `(ok ...)` and `(err ...)` responses.
- Prefer `asserts!` for fail-closed guard checks.
- Always handle `contract-call?` / transfer responses with `try!`, `unwrap!`, or `match`.

