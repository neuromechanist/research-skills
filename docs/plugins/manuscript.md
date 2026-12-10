# Manuscript

The `manuscript` plugin covers the full manuscript lifecycle: literature review, writing (the introduction, methods, results, and discussion (IMRAD) structure, with section templates), peer review (methodology, statistics, reproducibility), journal-specific formatting, guarded semantic line breaks for source readability, Word (DOCX) draft templates with inline or end-of-document figures, and a final humanizer pass that strips artificial intelligence (AI) writing tells.
Use it to build a citation-traceable literature corpus, draft a paper section by section, get an independent peer review before submission, and format the result for a journal.
The [Review a paper](../guides/review-a-paper.md) guide walks through a peer review step by step.

## The manuscript pipeline

Like the grant pipeline, a manuscript moves through five managed stages, but it crosses a loop boundary partway through: the first four stages are an agent + author co-writing loop inside the repo (GitHub-native: epics, sub-issues, worktrees, `pr-review-toolkit`, the `manuscript:*` and `figures:*` skills), and the last stage hands off to a human co-author review loop in Overleaf.

![Manuscript pipeline: Lit review, Draft, Figures, Self-review as an agent loop inside GitHub, then Format & submit as a human loop in Overleaf, with a boomerang from review findings](../assets/diagrams/manuscript-pipeline.svg)

1. **Lit review**: paper-cards (see below)
2. **Draft**: IMRAD sections
3. **Figures**: sourced in-repo
4. **Self-review**: `paper-review`
5. **Format & submit**: zip export, then Overleaf; co-authors review the Overleaf copy and changes get cloned back to the repo

As with grants, `paper-review` findings are severity-tagged and cycle back to a specific earlier stage rather than being patched wherever they surface:

![Manuscript review boomerang: critical findings on unsupported claims cycle to lit review or the draft, major findings on figure mismatches cycle to figures, minor prose findings are edited in place](../assets/diagrams/manuscript-boomerang.svg)

Convergence in one review pass is treated as a red flag, not a good sign: critical findings should cycle back to collection or drafting, major findings back to figures, and only minor prose issues (like a stray em dash the humanizer missed) get edited in place.

## Literature review, in two modes

`manuscript:lit-review` covers two workflows: a rigorous, citation-traceable multi-phase protocol, and an express single-pass synthesis for writing an Introduction or Background section. The multi-phase mode is itself a five-stage pipeline that can delegate its epic/sub-issue/worktree orchestration to `project:epic-dev`:

![Literature review pipeline: Direction, Collect, Synthesize, Draft, Review, with gaps found in review boomeranging back to collection, not just the prose](../assets/diagrams/lit-review-pipeline.svg)

Every claim in a multi-phase review must trace back to a paper-card on disk: a Markdown file with YAML Ain't Markup Language (YAML) front matter (slug, type, year, Digital Object Identifier (DOI), license, relevance, and Portable Document Format (PDF) status) and six required sections, defined by the paper-card schema in `manuscript:lit-review`:

![Paper-card anatomy: YAML front matter plus TL;DR, Summary, Relevance, Notable details, Open questions, and Citations sections, the same shape across every card](../assets/diagrams/paper-card-anatomy.svg)

The same shape across every card is what lets synthesis scan the corpus quickly instead of re-reading full papers.

## Skills

The [manuscript reference](../reference/manuscript.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- [**lit-review**](../reference/manuscript.md#skill-lit-review): both literature-review modes described above; Phase 1 runs one `lit-strand-collector` agent per strand in parallel, each from its brief alone.
- [**manuscript-writing**](../reference/manuscript.md#skill-manuscript-writing): IMRAD structure and section templates, titles, abstracts, and responses to reviewers.
- [**paper-review**](../reference/manuscript.md#skill-paper-review): the peer-review simulation described above, as a single reviewer or a panel of complementary lenses.
- [**manuscript-formatting**](../reference/manuscript.md#skill-manuscript-formatting): journal-specific formatting (Institute of Electrical and Electronics Engineers (IEEE), Nature, PNAS, Elsevier, LaTeX/BibTeX management), a polished Pandoc reference DOCX, and inline or end-of-document figure placement.
- [**humanizer**](../reference/manuscript.md#skill-humanizer): a final natural-writing pass that removes AI-writing tells while preserving meaning and discipline conventions, including 16 research- and grant-prose patterns (sentence-shape tells, hidden actors, and unanchored pronouns) and a quick scan that counts them; it rewrites, or in audit mode reports each hit with a suggested fix.

## Agents

- [**paper-review**](../reference/manuscript.md#agent-paper-review): the fresh-context peer reviewer behind `paper-review`.
- [**humanizer**](../reference/manuscript.md#agent-humanizer): the fresh-context editor behind `humanizer`, in rewrite or audit mode; long documents can be split into parallel per-section editors on request.
- [**lit-strand-collector**](../reference/manuscript.md#agent-lit-strand-collector): the Phase 1 corpus collector, one per strand, which builds paper-cards, sources, BibTeX, and the strand index from its brief alone.

Claude Code runs the bundled agents; Codex uses the agent templates once copied to `~/.codex/agents/`; Copilot CLI loads the `.agent.md` templates through its plugin manifest; Antigravity runs each agent as a headless `agy -p` process, with native templates in `antigravity/agents/`.
When no agent is available, `paper-review` and `humanizer` run the same reference procedure inline.

## Helper scripts

`manuscript-formatting` ships two scripts: [`create_docx_template.py`](../reference/manuscript.md#script-create-docx-template-py) builds the clean, editable Pandoc reference Word document for drafts, and [`semantic_breaks.py`](../reference/manuscript.md#script-semantic-breaks-py) applies semantic line breaks to source files with conservative guards.

## Try it

```
"Review this manuscript at paper.pdf as a peer reviewer"
"Format my paper for Nature Neuroscience"
"Create a polished Word draft with figures inline or grouped before References"
"Start a multi-phase lit review on electroencephalography (EEG)-based brain-computer interfaces with strands tools, data, science"
"Write a single-pass literature review on motor cortex oscillations"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 7, "Manuscript Preparation and Peer Review," and week 5, "Literature Search and Review," cover this plugin hands-on.
