# Markdown Guidelines

- For numbered/ordered lists, always use `1.` for each item. Do not change `1.` to explicit numbers (e.g., `2.`, `3.`) to preserve Markdown auto-numbering. Explicit numbering breaks auto-numbering and requires manual renumbering when inserting items.
- For unordered lists, always use `-` (hyphen) instead of `*` (asterisk).
- For command-line examples, follow the long-form option standard in
  `.agents/rules/shell-commands.rule.md`.
- For terminal transcripts that mix commands and output, prefix each command
  with `$` to distinguish commands from output.

## Templates

- Name a template file `<name>.template.md`.
- Start every template with a top-level heading. A reader orients from the
  heading before placeholders.
- Use `<angle brackets>` for placeholders a human or an agent fills in by
  editing the text.
- Use `$NAME` for placeholders a script substitutes. The name matches the
  environment variable exactly, such as `$HEAD_SHA`.
- Treat backticks around a `$NAME` token as formatting for the reader, not
  as part of the token syntax. A renderer matches `$NAME` inside and outside
  code spans. Surrounding backticks stay in the rendered output.
- Put commands the reader copies in fenced code blocks. A fence gives the
  reader a copy button; an inline span does not.
- Tag a fence by the closest existing block that does the same job: `shell`
  for generic commands an agent or human runs, `bash` for worked examples.

## Documentation Writing Standards

### ASD-STE100 Simplified Technical English

- Apply ASD-STE100 Issue 9 to durable technical prose. Read
  `.agents/references/asd-ste100.reference.md` before writing or reviewing a technical
  document.
- Use approved words and forms, the active voice, allowed verb forms and
  tenses, short sentences, and one topic per sentence.

### EARS (Easy Approach to Requirements Syntax)

- Use EARS for behavioral requirements. Read `.agents/references/ears.reference.md` before
  writing or reviewing requirements.
- Every requirement names one system, contains one `SHALL`, and states one
  testable obligation.

### Issues

- Apply both standards to an issue body: ASD-STE100 prose, and EARS syntax for
  each behavioral requirement.
