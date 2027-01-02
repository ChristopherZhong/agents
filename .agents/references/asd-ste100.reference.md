# ASD-STE100 (Simplified Technical English)

Canonical prose style for durable technical documentation in this repository.

Source: [ASD-STE100](https://www.asd-ste100.org/), Issue 9 (2025-01-15),
"Standard for technical documentation". DOI:
<https://doi.org/10.5281/zenodo.23666005>. The standard has two parts:

1. Writing rules (Part 1).
1. A controlled dictionary (Part 2).

This file is a repository guide for agents. It is not a copy of the standard.
If this guide and the official issue disagree, the official issue wins. Do not
paste large parts of the copyrighted dictionary or rule text into the
repository. Download the official Issue 9 PDF for the full rule text and
dictionary.

Read this file before drafting or reviewing a technical document. For an audit,
use `.agents/skills/review-ste100/SKILL.md`.

## How STE works with EARS

| Content                                                    | Standard   | Source of truth                        |
| ---------------------------------------------------------- | ---------- | -------------------------------------- |
| Behavioral requirements and behavioral acceptance criteria | EARS first | `.agents/references/ears.reference.md` |
| All other technical prose                                  | STE        | This file                              |

Precedence for one EARS requirement:

1. Keep the EARS shape: `WHILE`, `WHEN`, `WHERE`, `IF ... THEN`, a named system,
   and `SHALL`.
1. Write the rest of the sentence in STE style.
1. Prefer a shorter EARS sentence. Split it into numbered requirements when you
   can.
1. Do not remove `SHALL` or EARS keywords to chase dictionary purity.

The Issue 9 dictionary does not approve `shall (v)`; its alternative is
`MUST (v)`. This repository keeps `SHALL` only as a required EARS keyword and
treats it as an intentional exception to the STE dictionary. In all other
prose, use `MUST` for obligation, `CAN` for possibility, ability, or permission,
and `RECOMMEND (v)` for a recommendation. Do not use `should` or `shall` in
ordinary STE prose.

## Scope

In scope:

- Product requirements, design documents, and architecture decision records.
- Plans, runbooks, and operator procedures.
- Durable notes that explain architecture, operations, or decisions.
- Documentation written for humans to read later.

Out of scope:

- Source code and identifiers, including paths, package names, and API names.
- Commit messages and change titles.
- Ephemeral scratch notes unless the user asks for STE.
- Chat replies that are not documentation artifacts.

STE does not give rules for abbreviations, text formatting, or units of
measurement. It is intended for use with applicable style guides and official
directives. Repository Markdown rules and local conventions apply in addition
to STE.

## Words and terms (Part 1, Section 1)

### Approved words

- Rule 1.1: Use words that are approved in the dictionary, technical nouns, or
  technical verbs.
- Rule 1.2: Use an approved word only as the part of speech given in the
  dictionary.
- Rule 1.3: Use an approved word only with its approved meaning. The dictionary
  can restrict the meaning of a common English word.
- Rule 1.4: Use only the approved forms of verbs and adjectives. The dictionary
  gives the verb forms and the comparative and superlative forms of adjectives.

### Technical nouns

- Rule 1.5: You can use a technical noun when you can include it in one of the
  22 Issue 9 categories:
  1. Official parts information.
  1. Vehicles or machines, and locations on them.
  1. Tools and support equipment, their parts, and locations on them.
  1. Materials, consumables, and unwanted material.
  1. Facilities, infrastructure, and logistic procedures.
  1. Systems, components and circuits, their functions, configurations, and
     parts.
  1. Mathematical, scientific, engineering terms, and formulas.
  1. Navigation and geographic terms.
  1. Numbers, units of measurement and time, and their symbols.
  1. Quoted text.
  1. Professional roles, individuals, groups, organizations, and geopolitical
     entities.
  1. Parts of the body.
  1. Common personal effects, food, and beverages.
  1. Medical terms.
  1. Official documents, parts of documentation, standards, and guidelines.
  1. Environmental and operational conditions.
  1. Colors. Colors are technical nouns; do not use comparative or superlative
     forms.
  1. Damage terms.
  1. Computer science, information and communication technology.
  1. Civil and military operations.
  1. Law and regulations. New in Issue 9.
  1. Animals, plants, and other life forms. New in Issue 9.
- Rule 1.6: Use a word that is not approved in the dictionary only when it is a
  technical noun or part of a technical noun.
- Rule 1.7: Do not use a technical noun as a verb. The same word can be a
  technical noun in one context and a technical verb in another context.
- Rule 1.8: Use the technical noun approved in your company, industry, or
  subject field.
- Rule 1.9: When you must select a technical noun, use a short one of no more
  than three words that is easy to understand.
- Rule 1.10: Do not use regional, slang, or jargon words as technical nouns.
- Rule 1.11: Do not use different technical nouns for the same item in one
  document.

### Technical verbs

- Rule 1.12: You can use a technical verb only when you can include it in one
  of these four Issue 9 categories:
  1. Manufacturing processes.
  1. Computer processes and applications.
  1. Instructions and information for applicable subject fields: engineering,
     mathematical, and scientific; medical; civil and military operations;
     navigation; automotive and railway; energy, oil, and gas.
  1. Law and regulations. New in Issue 9.
- Use an approved dictionary verb when it accurately gives the meaning. Do not
  use a technical verb when an approved verb and a technical noun give the same
  information. Technical verbs obey the verb rules in Section 3.
- Rule 1.13: Do not use technical verbs as nouns. You can use the past
  participle form of a technical verb as an adjective.

### Spelling and word checks

- Rule 1.14: Use American English spelling unless other official directives tell
  you differently. Keep the spelling of quoted text as it is.
- Use the dictionary forms of common words. For example, `soon (adv)` is not
  approved; give the time or use `TIME (n)`. `fast (adv)` is not approved; use
  `QUICKLY (adv)`. `support (n)` and `support (v)` are not approved; use
  `SUPPORT (TN)` as a technical noun or `HOLD (v)` as a verb, as applicable.
  `EASY (adj)` and `FAST (adj)` are approved adjectives.
- Do not use unapproved general words such as `seamless`, `robust`, `powerful`,
  `simple`, or `nice` unless they are technical nouns or technical verbs.

## Multi-word nouns (Part 1, Section 2)

- Rule 2.1: Write multi-word nouns of no more than three words. Use
  prepositions or a different sentence construction to break a longer group of
  modifiers.
- Rule 2.2: When a technical noun has more than three words, write it in full
  the first time it occurs. Then use a shorter form or an approved abbreviation.
  You can also use hyphens between words that operate as one unit. Do not use
  hyphens to make a group of more than three words. Do not change a hyphen that
  is part of an approved technical noun.
- Issue 9 moved the old Rule 2.3 to Rule 4.5. Use Rule 4.5 for articles and
  demonstrative adjectives.

## Verbs and voice (Part 1, Section 3)

- Rule 3.1: Use only the verb forms that the dictionary gives for the verb.
- Rule 3.2: Use only these forms and tenses: infinitive, imperative, simple
  present, simple past, simple future, and past participle as an adjective. Do
  not use the present perfect, past perfect, progressive tenses, or other
  complex verb constructions.
- Rule 3.3: Use the past participle form as an adjective before a noun or after
  a form of `to be`, `to become`, or `to stay`. It shows the condition of
  something; it is not passive voice. Use only a past participle that the
  dictionary approves as an adjective.
- Rule 3.4: Do not use auxiliary verbs to make complex verb constructions.
  Rewrite passive or complex forms as active or imperative sentences.
- Rule 3.5: Use the `-ing` form of a verb only as a technical noun or as a
  modifier in a technical noun. Do not use it as a progressive verb or a
  general adjective. Only a small set of approved words have an `-ing` form:
  nouns `lighting`, `opening`, `routing`, `servicing`; adjectives `mating`,
  `missing`, `remaining`; pronoun `something`; preposition `during`.
- Rule 3.6: Use the active voice. In descriptive writing, you can use the
  passive voice only when the agent is unknown. Convert a passive sentence with
  a known agent to active voice, or use the imperative, `you`, `we`, or
  `something` as the subject when applicable.
- Rule 3.7: Use an approved verb to describe an action, not a noun or another
  part of speech. If a word is not approved as a verb, use a different sentence
  construction.
- Approved modals: `MUST` shows obligation; `CAN` shows possibility, ability,
  or permission; `WILL` shows simple future tense. `SHALL` and `should` are not
  approved in ordinary prose. Keep `SHALL` only for EARS requirements.

## Sentences (Part 1, Section 4)

- Rule 4.1: Write short and clear sentences. In procedures, give direct
  instructions in the imperative form. In descriptive writing, make each
  sentence contain one topic or subject and do not use the imperative form.
  Make each statement accurate and concrete.
- Rule 4.2: Do not omit words or use contractions. Write all words in full. Do
  not omit nouns, verbs, subjects, articles, or parts of words.
- Rule 4.3: Use a vertical list for complex text. Put a colon at the end of the
  lead-in sentence. Identify each item with a number, letter, dash, bullet, or
  other applicable mark. Start each item with an uppercase letter. Use an
  article before the subject noun where applicable. End a full-sentence item
  with a period. Do not put a comma or semicolon at the end of an item. Put a
  period at the end of the last item. Do not mix procedural and descriptive
  writing in one list. Repeat a negative command in each applicable item of a
  safety list.
- Rule 4.4: Use connecting words and phrases for sentences with related
  topics. Approved examples include `and`, `but`, `then`, `thus`, `as a
result`, and `at the same time`.
- Rule 4.5: When applicable, use an article (`the`, `a`, `an`) or a
  demonstrative adjective (`this`, `these`) before a noun or a multi-word noun.
  Do not omit articles to make the text shorter. Do not use an article for
  general statements or concepts. Do not use a definite article before a noun
  that has an alphanumeric identifier after it.

## Procedural writing (Part 1, Section 5)

- Rule 5.1: Write short sentences with a maximum of 20 words. This limit also
  applies to warnings, cautions, and other safety instructions.
- Rule 5.2: Write only one instruction in each sentence unless two or more
  actions occur at the same time. A work step can have more than one sentence
  when actions occur at the same time or a result immediately follows an
  action. Use numbers or letters to show the sequence of steps.
- Rule 5.3: Write instructions in the imperative form. Do not use `must` before
  an imperative verb unless the instruction is important for safety or gives an
  important condition.
- Rule 5.4: When the reader must know a condition first, start the instruction
  with a descriptive statement for the condition. Then put a comma and write
  the command.
- Rule 5.5: Write notes only to give information. Notes must not give
  instructions, requirements, or limits. A note uses descriptive writing, has
  no imperative form, and has a maximum of 25 words per sentence. Do not use a
  note for the limits, tolerances, or results of a work step. Use notes in
  procedures; in descriptions, use them only for illustrations or tables that
  are part of the description.

## Descriptive writing (Part 1, Section 6)

- Rule 6.1: Give information gradually. Make each sentence contain one subject
  or idea. Do not use the imperative form.
- Rule 6.2: Use key words and key phrases to give the text a logical structure.
  Use the same key words and phrases consistently.
- Rule 6.3: Write short sentences with a maximum of 25 words.
- Rule 6.4: Use paragraphs to show related information. Start a paragraph with
  a topic sentence.
- Rule 6.5: Make sure that each paragraph has only one topic.
- Rule 6.6: Make sure that no paragraph has more than six sentences.

## Safety instructions (Part 1, Section 7)

- A warning tells the reader that there is a risk of injury or death. A caution
  tells the reader that there is a risk of damage to objects. If both risks
  apply, use a warning.
- Rule 7.1: Use an applicable word, such as `warning` or `caution`, or an
  applicable symbol to identify the level of risk. Other words, such as
  `danger`, `attention`, or `notice`, must also obey Rules 7.1 to 7.3.
- Rule 7.2: Start a safety instruction with a clear and accurate command or
  condition. Put the condition first when the reader must know it first.
- Rule 7.3: Give an explanation that shows the risk or possible result.
- STE does not give formatting rules for safety instructions. Follow the
  applicable publication specification or style guide.

## Punctuation and word count (Part 1, Section 8)

- Rule 8.1: Use standard English punctuation marks, but do not use a semicolon
  (`;`). Write two sentences instead.
- Rule 8.2: Use hyphens (`-`) to connect words that are directly related. Use
  them for compound adjectives before a noun, two-word fractions or numbers,
  shape or configuration terms with a letter or number, verbs with a noun or
  other part of speech as their first part, and terms where a vowel-ending
  prefix meets a vowel-starting root. A dash is different from a hyphen.
- Rule 8.3: Use parentheses to make references to illustrations or text, to
  identify items or work steps, to include abbreviations, to give singular and
  plural forms together, to explain words or part of a sentence, or to include
  an alternative.
- Rule 8.4: In a vertical list, a colon has the same effect on word count as a
  period and shows the end of a sentence. The limit before the colon is 20
  words for procedural text and 25 words for descriptive text. Each item after
  the colon is a new sentence with the same limit.
- Rule 8.5: Text in parentheses counts as one word in that sentence. The words
  in parentheses also form a new sentence and count in that sentence.
  Identifiers and abbreviations in parentheses count as one word.
- Rule 8.6: Count each of these elements as one word: numbers; numbers together
  with units of measurement (symbol, word, or abbreviation); abbreviations,
  acronyms, and initialisms; alphanumeric identifiers; quoted text; titles,
  headings, and text on placards and labels; proper nouns of individuals,
  groups, organizations, and geopolitical entities. Do not count numbers that
  identify paragraphs or work steps.
- Rule 8.7: Hyphenated words count as one word.

## Writing practices (Part 1, Section 9)

- Rule 9.1: Use a different sentence construction when a word-for-word
  replacement is not sufficient, changes the meaning, uses a different part of
  speech, or is not in the dictionary. Keep the original meaning.
- Rule 9.2: Use each approved word correctly, with its approved meaning and
  part of speech.
- Rule 9.3: Do not use phrasal verbs made from approved words. Use a precise
  approved verb instead. Only a small number of approved phrasal verbs, such as
  `put on` and `come on`, are permitted with restricted meanings.
- Rule 9.4: Use a consistent style. Use the same terminology and wording each
  time the same type of work step or context occurs.

### General recommendations (GR-1 to GR-8)

These recommendations are not STE rules. Use them to prevent common errors.

- GR-1: Use the conjunction `that` after verbs such as `make sure`, `show`, and
  `recommend` to show where the subordinate clause starts.
- GR-2: Check the preposition `with` for ambiguity. It can show association,
  help or sharing, or a means or instrument.
- GR-3: Use approved pronouns from the dictionary. Do not use unapproved
  pronouns such as `he` or `she`. Replace an ambiguous pronoun with the noun it
  refers to.
- GR-4: Make sure that the pronoun `this` has a clear referent. Repeat the
  context when it can refer to more than one item.
- GR-5: Check false friends. Use an English word with its English meaning, not
  the meaning of a similar word in another language.
- GR-6: Avoid Latin abbreviations such as `e.g.`, `i.e.`, and `etc.` Use
  English words such as `for example`, `that is`, and `other colors`.
- GR-7: Use inclusive, gender-neutral language. Do not use gender-specific
  pronouns such as `he` or `she`. Do not use `man` or `woman` unless the
  applicable context, such as a medical text, makes the word necessary.
- GR-8: The possessive form is permitted, but use it correctly. If you are not
  sure that the sentence is correct, do not use the possessive form.

## Repository conventions

These conventions are local guidance. They are not Issue 9 rules.

- Define an abbreviation at first use and use the abbreviation after that.
  STE gives no rules for abbreviations.
- State the expected result when the result is not obvious.
- Put a warning before the action that it protects.
- Keep the order of fields, labels, and steps stable.
- Use examples only when they clarify a rule that is hard to state.

## Review checks

- Are all words approved, technical nouns, or technical verbs in an applicable
  category?
- Is each word used with its approved part of speech and meaning?
- Are multi-word nouns no more than three words, or handled by Rule 2.2?
- Are verb forms and tenses limited to Rule 3.2, with no complex auxiliaries?
- Are `-ing` forms used only under Rule 3.5?
- Is the voice active, or is a descriptive passive justified because the agent
  is unknown?
- Are sentences within 20 words for procedures and 25 words for descriptive
  text?
- Does each sentence have the applicable articles or demonstrative adjectives?
- Are there contractions or omitted words?
- Are vertical lists, punctuation, and word count correct?
- Are notes information only, with no instructions, requirements, or limits?
- Are safety instructions classified and structured by Rules 7.1 to 7.3?
- Are paragraphs limited to one topic and six sentences?
- Are terminology and wording consistent through the document?
- Does the text avoid phrasal verbs, unclear pronouns, Latin abbreviations, and
  non-inclusive language?
- Does every EARS requirement keep its EARS keywords and `SHALL`?

For a full written audit, follow `.agents/skills/review-ste100/SKILL.md`. Cite
the relevant Issue 9 Part 1 rule number when you report a defect.
