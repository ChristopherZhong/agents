# Review STE100 Prompt

Audit the technical prose in a document for ASD-STE100 Issue 9 compliance.

Workflow reference:

- `.agents/skills/review-ste100/SKILL.md`

Requirements:

- Read `.agents/references/asd-ste100.reference.md` first.
- Check words, terms, multi-word nouns, verb forms, tenses, `-ing` forms,
  voice, sentence limits, articles, punctuation, word count, procedures, notes,
  safety instructions, descriptive writing, and consistent style.
- Cite the relevant Issue 9 Part 1 rule number for each finding.
- Keep EARS keywords and `SHALL` in behavioral requirements.
- Propose rewrites that preserve the meaning.
- Do not remove requirements, conditions, or warnings.

Output format:

1. Findings by severity
1. Proposed rewrites
1. Pass or fail summary
