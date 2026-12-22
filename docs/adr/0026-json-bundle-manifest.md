# 0026 — JSON dependency manifest for optional bundles

**Status:** Accepted · 2026-12-22

## Context

ADR 0017 made `optional/README.md` the index. The install helper later parsed
that file's Markdown table to learn bundle dependencies. The parser was
positional: it read the third cell of each table row. Its separator-row guard
matched only a cell of exactly `---`, so the real padded separator parsed as a
bundle named `----------`. Column order, padding, and prose rows could change
the result without an error.

The table also repeated the bundle list that the `optional/` directory tree
already defines. Two sources for one list drift.

Python has no standard-library YAML parser. It has `json` and, since 3.11,
`tomllib` (read only).

## Decision

`optional/bundles.json` records only the dependency edges:

```json
{
  "dependencies": {
    "jira": ["issues"]
  }
}
```

- The bundle list is the `optional/` directory tree. The manifest never lists a bundle without a dependency.
- A dependency value is one bundle name or a list of names.
- The helper parses the file with `json`. It refuses invalid JSON and a non-object `dependencies` value.
- The validator checks that each dependency source and target has a bundle directory.
- `optional/README.md` keeps the prose and the install instructions. It no longer lists the bundles.
- Neutral markers and bundle descriptions are gone. Each bundle README describes the bundle, and neutrality is documented there.

## Consequences

- One source for membership (the directory tree) and one for edges (`bundles.json`).
- A malformed manifest is a clear error, not a silent misparse.
- The helper needs no neutral-marker parsing; the marker was unused outside tests.
- Consumers need no config change. Recorded bundle names do not change.
- This supersedes the "top-level `optional/README.md` is the index" sentence in ADR 0017.

## Alternatives rejected

- **Keep the Markdown table and harden the parser:** It stays positional and sensitive to prose.
- **Keep the full bundle list in the manifest:** It duplicates the directory tree and takes two edits per new bundle.
- **Per-bundle metadata files:** They distribute the graph and need one git read per bundle. Revisit if bundles are authored independently.
- **YAML:** No standard-library parser.
- **TOML:** Standard library for reads only. The manifest may later be generated, and `json` writes as well as reads.
