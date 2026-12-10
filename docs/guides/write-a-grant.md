# Write a grant

This guide is for a principal investigator (PI) or trainee drafting a National Institutes of Health (NIH) or National Science Foundation (NSF) proposal with an artificial intelligence (AI) coding agent.
You end with a proposal folder that holds the funding requirements, the drafted sections, a readability report, a scored mock review, and a figure compliance report.

The `grant` plugin covers research (R01, R21, R03), career (K99, K08, K23), fellowship (F31, F32), NSF standard and CAREER, and small business mechanisms.
The steps below use an R21; the other mechanisms follow the same order with different page limits.

## Before you start

- Install the `grant` plugin, plus `manuscript` for the natural-writing pass and `opencite` for literature searches ([Install](../install.md)).
- Have the Notice of Funding Opportunity (NOFO) as a link or a file.
- For reviewing a Portable Document Format (PDF) file, `uvx opencite` converts it to Markdown, and poppler (`brew install poppler` on macOS) renders page images for the layout check.

## Steps

### 1. Read the funding announcement

```text
I am writing an NIH R21 on cortical oscillations during walking. Here is the NOFO: <link or file>.
Set up the proposal folder and extract the requirements.
```

The [`grant-writing`](../reference/grant.md#skill-grant-writing) skill starts from the NOFO before anything else.
It records the mechanism, objectives, page limits, review criteria, special requirements, eligibility, budget caps, and deadline in `NOFO.md`, and flags anything that departs from the standard mechanism template.
New proposals follow the skill's folder layout: `proposals/{mechanism}/{year}-{short-name}/`, with `submission/`, `drafts/`, `reviews/`, and `figures/` inside.

### 2. Plan the page budget and draft the Specific Aims

```text
Plan the page budget for the R21 strategy, then draft the Specific Aims page.
```

For an R21, the skill starts from about 1 page of Significance, 0.75 of Innovation, and 4.25 of Approach within the 6-page strategy.
The Specific Aims page stays under 650 words: an opening problem and gap, a bold overarching goal, two or three aims with italic hypothesis labels, and an Expected Impact list.

For a Small Business Innovation Research (SBIR) or Small Business Technology Transfer (STTR) application, the skill switches to the milestone-driven aims template, where each aim ends in a quantitative acceptance threshold and a go/no-go condition.
The [Grant plugin page](../plugins/grant.md#small-business-applications) explains the small business differences.

### 3. Draft the Research Strategy and supporting documents

```text
Draft Significance, Innovation, and Approach from the aims, then the Data Management and Sharing Plan and the budget justification.
```

The Approach goes aim by aim: rationale, methods, hypothesis, analyses, expected outcomes, and problems and alternatives, followed by rigor and reproducibility and a timeline.
Supporting documents include Facilities, Equipment, the Data Management and Sharing (DMS) Plan, the budget justification, and letters of support; career and fellowship mechanisms add the candidate, mentoring, and sponsor sections.

### 4. Remove AI-writing tells

```text
Run a final natural-writing pass on submission/specific-aims.md and the research strategy.
```

The `grant-writing` skill hands off to [`manuscript:humanizer`](../reference/manuscript.md#skill-humanizer), which sends the text to a fresh-context editor.
For grants it watches for significance inflation, promotional words in Innovation, stacked hedges, and the research-prose patterns 30 to 45, including hidden actors and unanchored pronouns.
The editor writes to a named output file or returns the text; it edits your source file only when you ask for an in-place edit.

### 5. Run a readability review

```text
Run a readability review on my R21 proposal at drafts/r21-full.pdf.
```

The [`grant-review`](../reference/grant.md#skill-grant-review) skill runs in readability mode, which assigns no scores.
One fresh-context reviewer reports long chained sentences, ambiguous pronouns, terms used before they are introduced, and similar first-read problems, each with a severity, an anchor, and a length-neutral rewrite.
When the `manuscript` plugin is installed, the humanizer runs in audit mode alongside it, and its hits are merged in as an "AI-writing tells" section.

### 6. Run a mock study section

```text
Run a mock study section on drafts/r21-full.pdf.
```

Panel mode starts three independent NIH reviewers in parallel (two or three panelists for NSF), then a synthesis pass that reconciles them and surfaces real disagreement.
A single review is the default when you just ask to "review my R21".
Each reviewer sees only the framing (path, mechanism, resubmission status), never how the proposal was written.
For NIH research project grants, the review follows the Simplified Review Framework: Factor 1 (Importance) and Factor 2 (Rigor and Feasibility) are scored 1 to 9, and Factor 3 (Expertise and Resources) is assessed, not scored.

### 7. Check the figures

```text
Check the grant figures in this proposal for NIH requirements.
```

The [`grant-figure-qa`](../reference/grant.md#skill-grant-figure-qa) skill sends the proposal folder to a read-only reviewer.
It checks resolution (300 dots per inch (DPI) for photographs, 600 for line art), size, fonts of at least 8 pt, grayscale and colorblind readability, labels, and captions.

### 8. Format and run the pre-submission checklist

```text
Format the proposal for NIH and walk through the pre-submission checklist.
```

The skill applies the agency format (for NIH in LaTeX: Arial 11 pt, with Helvetica from the `helvet` package as the accepted substitute, and 0.5 inch margins) and fits page limits by trimming content, not spacing.

## Check the result

- The NIH review opens with a summary of the proposal, then the overall impact score and the factor scores, and ends with Actionable Improvements ranked Critical, Important, and Suggested; a PDF review adds a Layout and Space Utilization section.
- The figure report gives a PASS or FAIL per check for every figure and a summary of critical and recommended fixes.
- Every item of the `grant-writing` pre-submission checklist is ticked: sections, page limits, aims consistent between the aims page and the Approach, budget matching the narrative, and agency formatting.
- Review findings go back to an earlier stage by severity, as the [proposal pipeline](../plugins/grant.md#the-proposal-pipeline) shows, rather than being patched in place.

## Common problems

- **The review opens with a PARTIAL REVIEW banner.** You gave it only some sections, so scores that depend on the missing ones are not predictive; pass the full proposal.
- **The reviewer asks which mechanism this is.** It infers the mechanism from the document structure and asks only when that stays ambiguous; name the mechanism in the prompt.
- **The readability report says the AI-writing audit was skipped.** The `manuscript` plugin is not installed.
- **PDF conversion failed.** The reviewer falls back to reading the PDF directly and notes this in the intake; install poppler for page images.
- **Hypothesis-driven aims on an SBIR or STTR application.** This loses points on Approach; ask for the milestone-driven template, and leave out the Commercialization Plan in a standalone Phase I, where it is not allowed.
- **Figure checks marked as not run.** The reviewer reports checks it could not run when `identify` (ImageMagick) or Pillow is missing, instead of guessing dots per inch.

## Platform differences

- **Claude Code** runs the reviewers as bundled agents (`grant:grant-review`, `grant:grant-figure-qa`) in their own context.
- **Codex** exposes the skills; for a fresh-context reviewer, copy [`plugins/grant/agents/templates/grant-review.toml`](https://github.com/neuromechanist/research-skills/tree/main/plugins/grant/agents/templates/grant-review.toml) into `~/.codex/agents/` or `.codex/agents/`, otherwise the review runs inline.
- **GitHub Copilot command-line interface (CLI)** loads the `.agent.md` reviewers through the plugin manifest, and uses `/fleet` for panel mode when available.
- **Antigravity** runs each reviewer as a headless read-only `agy -p` process in plan mode; convert PDFs in your session first, because the read-only reviewer may run only commands that write nothing.

## See also

- [Grant plugin page](../plugins/grant.md) for the pipeline, the NIH scoring diagram, and small business applications.
- [Grant reference](../reference/grant.md): [`grant-review` agent](../reference/grant.md#agent-grant-review), [`grant-figure-qa` agent](../reference/grant.md#agent-grant-figure-qa), and the [`fetch-niaid-samples.sh`](../reference/grant.md#script-fetch-niaid-samples-sh) script for funded small business samples.
- [Review a paper](review-a-paper.md) for the matching manuscript workflow.
