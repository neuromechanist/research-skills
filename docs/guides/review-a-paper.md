# Review a paper

This guide is for anyone who wants a rigorous peer review of a manuscript: your own draft before submission, a co-author's paper, or a submission you were asked to referee.
You get a structured review with a synopsis, numbered Critical, Major, and Minor comments that each cite a page and line, the references that support them, and, on request, a note to the editor.

Grant proposals have their own review workflow with funder scoring; see [Write a grant](write-a-grant.md#6-run-a-mock-study-section).

## Before you start

- Install the `manuscript` plugin, plus `opencite`, which the reviewer uses to convert the Portable Document Format (PDF) file and to check the literature ([Install](../install.md)).
- For a PDF, install poppler (`brew install poppler` on macOS, `apt install poppler-utils` on Linux) so the reviewer can render page images for exact page and line citations.
- Know the target journal and the manuscript type (article, conference paper, preprint), and whether this is a revision.

## Steps

### 1. Ask for a review

```text
Review this manuscript at paper.pdf as a peer reviewer. Target journal: Journal of Neural Engineering, original article, first submission.
```

The [`paper-review`](../reference/manuscript.md#skill-paper-review) skill sends the manuscript to an independent reviewer in a fresh context.
It passes only the framing (manuscript path, target journal, manuscript type, revision status), never the conversation that produced the paper, because a reviewer that shares that conversation is biased toward the paper.
On Claude Code the reviewer is the bundled [`paper-review` agent](../reference/manuscript.md#agent-paper-review).

### 2. What the reviewer does

The reviewer follows the skill's review procedure:

1. **Intake.** A PDF is converted to Markdown with `uvx opencite convert` for searchable text, and to page images for layout, line numbers, and figure positions.
   Markdown and LaTeX sources are read directly.
2. **Read** the whole manuscript, including supplementary material and figures.
3. **Assess** methodology, statistics, logical consistency, literature coverage (with `uvx opencite search` and `canonical` when coverage is in question), reproducibility and transparency, figures and tables, and writing quality.
4. **Write** the review in the fixed output format.

### 3. Ask for a panel when the paper needs more lenses

```text
Run a review panel on paper.pdf with a reproducibility reviewer; it is a hardware methods paper.
```

Panel mode starts independent reviewers in parallel, one per lens: methods and design, statistics, and novelty and significance, plus reproducibility for methods-heavy or hardware papers.
Each reads the whole manuscript but weights its own lens, and a final synthesis pass merges them into one Critical, Major, and Minor review that keeps genuine disagreement visible instead of averaging it away.

### 4. Audit the prose for artificial intelligence (AI) writing tells (optional)

```text
Audit paper.md for AI-writing tells; do not rewrite it.
```

The [`humanizer`](../reference/manuscript.md#skill-humanizer) skill in audit mode reports each pattern hit from its 45-pattern catalog of AI-writing tells with the quoted span and a suggested fix, without editing the file.
The peer reviewer flags these patterns too; the audit gives the full list.

### 5. Act on the findings

Critical and Major findings usually mean going back to an earlier stage, not editing the sentence they point at.
The [manuscript review boomerang](../plugins/manuscript.md#the-manuscript-pipeline) shows which stage each kind of finding returns to: unsupported claims to the literature or the draft, figure mismatches to the figures.

## Check the result

The review follows the template in the skill's `references/review-output-template.md`:

- **Synopsis**: one paragraph on what the paper does, its methods, findings, and strengths, ending with a calibrated readiness statement such as "requires major revision".
- **Critical Issues**: problems that would prevent publication, such as a design that cannot test the hypothesis, an invalid statistical approach, or claims the methods cannot support.
- **Major Concerns**: incomplete analyses, missing comparisons, overreached conclusions, or missing literature that changes the interpretation.
- **Minor Concerns**: clarity, definitions, figure labels, and reporting details.
- **References**: full citations for any literature the review uses to argue a point.
- **Editor Note** (optional): a short summary with a recommendation of accept, minor revision, major revision, or reject.

Every comment should cite a location (for example "p4 l23", a figure, or a section), explain why it matters, and suggest a fix.
A comment without a location or a suggestion is a sign the review needs another pass.

## Common problems

- **The review opens with a PARTIAL REVIEW banner.** Only part of the manuscript was provided; the reviewer reviews what is present and does not guess the missing sections.
- **The intake says Markdown conversion was not run.** `uvx opencite convert` failed or is unavailable, so the reviewer read the PDF directly and page or line citations may be imprecise.
- **No page images.** poppler is missing; install it, or accept citations by section instead of by line.
- **The skill stops and asks you to install the manuscript plugin.** In the inline fallback, the reviewer could not find the skill's `references/` folder, and it will not review from memory.
- **The review sounds like the author.** You ran it in the same conversation that wrote the paper with no subagent available; start a new session, or install the agent template for your platform (below).

## Platform differences

- **Claude Code** runs the bundled `manuscript:paper-review` agent; panel mode issues one agent call per lens in parallel, then a synthesis call.
- **Codex** exposes the skill only; copy [`plugins/manuscript/agents/templates/paper-review.toml`](https://github.com/neuromechanist/research-skills/tree/main/plugins/manuscript/agents/templates/paper-review.toml) into `~/.codex/agents/` or `.codex/agents/` for a fresh-context reviewer, and make sure `max_threads` covers the panel size.
  Without it, the review runs inline.
- **GitHub Copilot command-line interface (CLI)** loads the `.agent.md` reviewer through the plugin manifest and uses `/fleet` for panel mode when available.
- **Antigravity** runs each reviewer as a headless read-only `agy -p` process in plan mode, one per lens for a panel, then synthesizes in your session.
  Run the PDF conversions in your session before dispatch, because the read-only reviewer may run only commands that write nothing.

## See also

- [Manuscript plugin page](../plugins/manuscript.md) for the manuscript pipeline and the literature review modes.
- [Manuscript reference](../reference/manuscript.md): [`paper-review` skill](../reference/manuscript.md#skill-paper-review), [`paper-review` agent](../reference/manuscript.md#agent-paper-review), and [`humanizer` agent](../reference/manuscript.md#agent-humanizer).
- [Opencite plugin page](../plugins/opencite.md) for the conversion and search commands the reviewer uses.
