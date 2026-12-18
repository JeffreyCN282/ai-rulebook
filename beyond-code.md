<sub>[AI Rulebook](README.md) › Beyond code</sub>

# Beyond code

The rulebook grew out of a software project, so its words are software words: a pull request, CI, a
merge, a test machine. The lessons aren't. Used for websites and their content, the same rows needed
only a few swaps, and the worst miss there became a new [principle](principles.md) (judge siblings
against each other). This page is those swaps, so you don't have to work them out again.

## The words, swapped

| In the rows | In a website, content, design or translation project |
|---|---|
| The pull request | The delivered thing (a site, a page set, a theme, a document) plus a change record: what changed, where, before and after, and how it was checked. Keep the record where the next session will find it. |
| The base branch | The version before the change: the live site, the approved design, the source text. Rules that judge the change are read from there. |
| CI | The checks every delivery passes, run the same way each time: links, HTML and accessibility validators, spelling, page weight, forms that submit, structured data, a visual diff. Script them; a check run by hand is skipped on the busy day. |
| Merge | Publish, go live, hand over to the client. It's the coordinator's or the owner's act, as merging is. |
| The test machine (VM) | A staging copy on the real hosting, or a fresh browser profile. Never the live site, never the owner's own browser profile. |
| The review checklist | A short list of checks triggered by what the change touches: a new page, a theme edit, a plugin, a language. |

## What "verified" means here

- **A website:** checked at the address its visitors use, on the real hosting, not only on a local copy.
  Desktop and phone widths, real fonts, the real character encoding (a local copy can be clean while the
  host garbles accents), forms submitted, headers and redirects read from the live response.
- **Content:** every fact checked against a source you actually read; every link opened; names, prices
  and dates confirmed, not remembered.
- **A design:** looked at in the real page at the size it ships at, with real content (no placeholder
  text), light and dark if both exist, and next to its siblings (principle 4).
- **A translation:** read back in context, where the text appears, by a fluent reader when one exists.
  Placeholders and markup intact, nothing cut off by a longer word, right-to-left languages looked at.
  Machine-made rows are marked as such.
- **Research or a report:** every number recomputed from its source, every quote found again.
- **Operations** (accounts, DNS, settings, listings): the state read back after the change, from the
  system itself, not from the confirmation message.

## Checks first, here too

[Checks](checks.md) applies outside code with the same shape: say what "done" is before the work, as
checks someone else can run, and don't let the worker change them afterwards.

- **A website:** before the build, the pages that must exist, the journeys that must work (find a price,
  send the contact form, switch the language), and the scripted checks every page passes. A journey
  checked at the live address is the end-to-end test.
- **Content and research:** the questions the piece must answer and the sources it must use, agreed first.
- **A translation:** the glossary and the placeholders, frozen; a round trip (translate, then back) on
  a sample is a cheap property check for lost meaning.
- **A redesign or a migration** (a new theme, a new host): record the old pages first (their text,
  links, headings, structured data) and compare the new ones against them: a differential check.

## Which rows fit as they are

- **Any work, as written:** [Coordinator](agents/roles/coordinator.md),
  [Claim verifier](agents/roles/claim-verifier.md), [Web researcher](agents/roles/web-researcher.md),
  [Docs and website writer](agents/roles/docs-writer.md), [Translator](agents/roles/translator.md),
  [UI designer](agents/roles/ui-designer.md), [Public-reply drafter](agents/roles/reply-drafter.md),
  [Outreach operator](agents/roles/outreach-operator.md), [Video producer](agents/roles/media-producer.md),
  [Screenshot taker](agents/roles/shot-taker.md), [Issue triager](agents/roles/triager.md),
  [Spec observer](agents/roles/spec-observer.md), [Clone watcher](agents/roles/clone-watcher.md).
  Swap the words in the table above.
- **Fits with a swap of the object:** [Code reviewer](agents/roles/code-reviewer.md) reviews any change
  against the version before it (a theme, a page set, a config). [Security reviewer](agents/roles/security-reviewer.md)
  fits any outside contribution: a plugin, a theme, a template, a script someone sends.
  [Performance measurer](agents/roles/perf-measurer.md) fits page speed and weight.
  [VM and lab operator](agents/roles/vm-lab-operator.md) fits staging servers.
- **Code-shaped:** [Feature builder](agents/roles/feature-builder.md), [Bug fixer](agents/roles/bug-fixer.md),
  [Flaky-test hunter](agents/roles/flake-hunter.md), [Merge integrator](agents/roles/merge-integrator.md),
  [CI and release engineer](agents/roles/ci-release-engineer.md). For a site, the builder and fixer rows
  still work if "the PR" is read as the change record above and "tests" as the checks.

## The Work Rules on high-volume work

The [Work Rules](rules/work-rules.md) ask for approval of a plan on every task. That suits one assistant on
one codebase. On repeatable, high-volume work (many sites, many pages a day) it stalls the work. The
[rule-fit table](rules/README.md#which-rules-fit-which-work) says which rules are for code, and the
[Standing autonomy](rules/session-controls.md#standing-autonomy) control keeps approval for what deserves it.
