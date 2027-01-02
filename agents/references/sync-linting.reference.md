# Sync Linting Templates

Read this reference when upstream ships a `linting/` tree, or when
`.agents/config.yaml` records a `linting:` section. It holds the linting
parts of Steps 3, 4, 5, and 7 of the `sync-agents` skill. Step 1 detects
the consumer tooling, Step 6 resolves unsupported components, and Step 10
records the state; those stay in the skill.

The linting tree ships lint, format, hook, and CI templates that install
at the consumer repository root (ADR 0024). Version one supports GitHub
Actions, Bun or npm, and Husky.

## Step 3 — Map the linting tree

The linting mapping installs at the repository root, path unchanged:

```text
linting/package.json                  -> package.json
linting/bun.lock                      -> bun.lock
linting/prettier.config.ts            -> prettier.config.ts
linting/.markdownlint-cli2.jsonc      -> .markdownlint-cli2.jsonc
linting/lint-staged.config.ts         -> lint-staged.config.ts
linting/.prettierignore               -> .prettierignore
linting/.husky/pre-commit             -> .husky/pre-commit
linting/.github/workflows/agents-lint.yml
                                      -> .github/workflows/agents-lint.yml
```

Install only the file sets that the Step 1 detection resolved as
supported:

| Component        | Files                                             |
| ---------------- | ------------------------------------------------- |
| `ci` is `github` | `.github/workflows/agents-lint.yml`               |
| `pm` is `bun`    | `package.json`, `bun.lock`, `prettier.config.ts`, |
|                  | `.markdownlint-cli2.jsonc`, `.prettierignore`     |
| hook is `husky`  | `.husky/pre-commit`, `lint-staged.config.ts`      |

When `pm` is `npm`, install the npm variant files in place of their
bun counterparts: `linting/npm/package.json`, `linting/npm/.husky/pre-commit`,
`linting/npm/lint-staged.config.ts`, and
`linting/npm/.github/workflows/agents-lint.yml`. The npm variant
ships no lockfile.

## Resolve the linting base

Resolve the linting base the same way as the optional base, when
`linting.tree` exists and is not null: prefer `commit` when it exists in
the clone and `git -C <tmpdir> rev-parse <commit>:linting` equals
`linting.tree`, otherwise use `linting.tree` when it reports type `tree`.

Call the resolved base `<base_linting>` and the target `<new_linting>`
(the target is `git -C <tmpdir> rev-parse <head>:linting`, or empty when
the clone has no `linting/` tree). When the clone has no `linting/` tree,
`<new_linting>` is empty and linting sync is skipped for this run. When
`linting.tree` is absent, resolution fails and `<base_linting>` is empty;
treat every linting file as a first run.

## Step 4 and Step 5 — Classify and detect renames

Skip every path in `exclude`. For a linting file, the entry is
`linting/<path>`, for example `linting/.husky/pre-commit`. Never create,
modify, or report an excluded path, even if it changes or disappears
upstream.

Classify each linting path with the table in
`.agents/references/sync-classification.reference.md`, using
`<base_linting>` and `<new_linting>` as the trees and each mapped root
path as the local file. Two paths classify normally but merge specially
in Step 7: `package.json` (JSON merge) and `bun.lock` (generated output,
never text-merged). A linting path outside the supported file sets is not
a candidate at all; Step 6 handles the unsupported resolution.

Repeat rename detection for the linting tree with `<base_linting>` and
`<new_linting>` in place of the payload trees. The installed paths are
rootward, so a rename moves the local file between root paths. Never
textual-merge `bun.lock` across a rename; treat it under the Step 7
generated-file rule.

## Step 7 — Merge a linting file

Merge with `<base_linting>` and `<new_linting>` in place of the payload
trees, with two exceptions:

- **`package.json` merges as JSON, not text.** Parse the base, theirs,
  and local documents. Start from the local document so the consumer's
  name, scripts, and dependencies survive. Set each `devDependencies`
  entry from theirs; when the local pin for the same dependency differs
  from both base and theirs, that is an ambiguous case for Step 6, not a
  silent overwrite. When the hook is supported, ensure `scripts.prepare`
  is `husky`; a different local `prepare` value is likewise a Step 6
  decision. A local file that is not valid JSON is an ambiguous case.
  Write the result with two-space indentation and a trailing newline.
  Never run `bun install` to validate the merge.
- **`bun.lock` is generated output. Never merge it textually.** Write
  the template lockfile only when neither a local `package.json` nor a
  local `bun.lock` exists (a wholesale create). In every other case,
  leave the local lockfile byte-identical (or absent), and present
  `bun install` in the summary as the regeneration command for the user
  to run.

For a merged `package.json`, verify the result by re-parsing it in the
Step 8 completeness check: every key outside a resolved decision must
match the local document, and every resolved `devDependencies` entry
must match the decision.
