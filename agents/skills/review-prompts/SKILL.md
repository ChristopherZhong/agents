---
name: review-prompts
description: Use when reusable prompts in `.agents/prompts` need analysis for contradictions, inconsistencies, and gaps.
---

# Review Prompts

Use this skill to audit the repository's reusable prompts for quality, consistency, and coverage. This skill supports both general audits and pre-commit checkpoints.

For the complete AI asset review, use
`.agents/skills/review-ai-assets/SKILL.md`. It combines these prompt checks with
the six dedicated semantic checks for contradictions, ambiguity, persona,
cognitive load, coverage, and composition.

User-facing prompt reference:

- `.agents/prompts/review-prompts.prompt.md`

Use that prompt when you want a short reusable invocation for this workflow. Treat this skill as the procedural source of truth and keep the prompt concise.

## Use Cases

- **General audit:** Review all prompts in `.agents/prompts/` to establish a baseline of quality and consistency.
- **Pre-commit checkpoint:** Validate new or modified prompts before merging changes to the repository.
- **Alignment check:** Ensure prompts are linked to their corresponding skills and reflect actual repository workflows.

## Inputs to inspect

- `.agents/prompts/` (all prompt files)
- `.agents/skills/` (to verify prompt-skill linkage and procedural accuracy)
- `.agents/agents/` (to check if agents duplicate prompt content instead of referencing it)
- `AGENTS.md` (to validate workflow descriptions against repository guidance)
- `README.md` (to catch documentation drift between prompts and reality)
- `QUESTIONS.md` and `SUGGESTIONS.md`, when present (to identify unresolved decisions that should inform prompts)

## Workflow

### Phase 1: Technical Correctness & Consistency

1. **Verify skill linkage:** For each prompt, check that it references the correct skill file and that the skill file actually exists.
1. **Check structure:** Ensure each prompt has an H1 title, a `Workflow reference:` list, requirements, and an output format. Prompts have no frontmatter.
1. **Validate repository references:** Confirm that any files, directories, or commands mentioned in prompts actually exist.
1. **Compare output formats:** Identify inconsistencies in how prompts structure their expected outputs (e.g., some use "Findings" vs "Risks").
1. **Detect duplication:** Identify prompts that describe overlapping workflows without clear differentiation or explicit variants.

### Phase 2: Tone, Voice & Style Alignment

1. **Check verb consistency:** Ensure prompts use consistent language for similar actions (e.g., "Review" vs "Analyze" vs "Audit").
1. **Assess requirement clarity:** Identify vague or subjective language that could lead to ambiguous interpretations.
1. **Validate focus areas:** Ensure the requirements section stays narrow and actionable (not diluted across too many concerns).
1. **Examine examples:** If prompts include examples, verify they reflect the repository's actual patterns and current state.

### Phase 3: Coverage & Gaps

1. **Map existing workflows:** Cross-reference `.agents/skills/` and `AGENTS.md` to identify key repository workflows.
1. **Find coverage gaps:** Identify workflows (especially in scripts, manifests, or maintenance tasks) that lack corresponding reusable prompts.
1. **Detect redundancy:** Note where multiple prompts could be consolidated or where clear variants are intentionally kept.
1. **Check agent coverage:** Verify that agents in `.agents/agents/` have corresponding prompts and are not replicating prompt content.

## Output Expectations

### Structured Report

1. **Technical issues found**
   - Missing or incorrect skill references
   - Non-existent files or directories mentioned
   - Inconsistent or missing structure
   - Duplication (with specific prompts named)

1. **Consistency issues**
   - Tone or verb inconsistencies (with before/after examples)
   - Unclear or overly broad focus areas
   - Conflicting guidance between related prompts

1. **Coverage gaps**
   - Workflows that lack prompts
   - Opportunities to consolidate or differentiate variants
   - Agents that duplicate prompt content

1. **Recommended actions**
   - Specific prompt rewrites or clarifications (with suggested wording)
   - Consolidations or deduplication targets
   - New prompts to create (for uncovered workflows)
   - Links to establish between related assets

1. **Ready-to-merge checkpoint**
   - Passes technical correctness: Yes/No
   - Passes consistency audit: Yes/No
   - Gaps identified for later: Yes/No (with list)
   - Safe to merge: Yes/No (with reasoning)

## Validation Checklist

Use this checklist when reviewing prompts:

- [ ] All skill references point to files that exist
- [ ] All repository file/directory references match current structure
- [ ] Structure is consistent with other prompts (H1, workflow reference, requirements, output format, no frontmatter)
- [ ] Output format is specific and actionable
- [ ] Terminology aligns with repository conventions (from `AGENTS.md`)
- [ ] No conflicting guidance with related prompts
- [ ] Does not duplicate content from linked skill
- [ ] Reflects current repository state (no outdated examples)
- [ ] Workflow is distinct or intentionally variant from other prompts
- [ ] Use cases and triggering conditions are clear
