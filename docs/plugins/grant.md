# Grant

The `grant` plugin drafts and reviews National Institutes of Health (NIH) and National Science Foundation (NSF) grant proposals with mechanism-specific templates (R01, R21, K99, CAREER, Small Business Innovation Research and Small Business Technology Transfer (SBIR/STTR), and more), plus a figure quality assurance (QA) skill scoped to grant-specific compliance checks.
Use it from the first read of a funding announcement to the last check before submission: drafting aims and strategy, a non-scoring readability pass, a mock study section, and figure compliance.
The [Write a grant](../guides/write-a-grant.md) guide walks through the whole sequence with sample prompts.

## The proposal pipeline

Writing a proposal is a five-stage managed pipeline, with review findings boomeranging back to an earlier stage rather than being patched in place:

![Grant pipeline: NOFO, Aims, Strategy, Self-review, Figure QA, with a boomerang from review findings back to an earlier stage](../assets/diagrams/grant-pipeline.svg)

1. **NOFO**: read the Notice of Funding Opportunity as a contract
2. **Aims**: one page, three aims
3. **Strategy**: significance, innovation, and approach, scored 1-9
4. **Self-review**: a study-section simulation via `grant-review`
5. **Figure QA**: resolution, fonts, colorblind-safe palettes via `grant-figure-qa`

Order is enforced; a self-review that cycles back to an earlier stage is the rigor signal working as intended, not a setback.

Findings from the self-review stage are severity-tagged, and the severity determines where they cycle back to:

![Grant review boomerang: critical findings cycle back to Aims, major findings to Strategy, minor findings get an in-place edit with no cycle](../assets/diagrams/grant-boomerang.svg)

- **Critical**: revise the Aims
- **Major**: tighten the Approach
- **Minor**: edit in place, no cycle needed

## How NIH scores a proposal

`grant-review`'s NIH rubric mirrors how an actual study section scores a proposal: five criteria, each 1-9, rolled into one integrated impact score.

![NIH study section scoring: Significance, Investigator, Innovation, Approach, Environment, each scored 1 (exceptional) to 9 (poor), rolled into an integrated impact score](../assets/diagrams/nih-scoring.svg)

A 1 in any single criterion does not save a 5 in Approach; reviewers tie everything back to the integrated impact score, not the best individual criterion. (As of the 2025 Simplified Review Framework, research project grant (RPG) mechanisms use three factors instead of the five shown here: Importance and Rigor & Feasibility, each scored 1-9, and Expertise & Resources, assessed but not scored; F fellowships and T training grants follow their own separately revised frameworks. SBIR/STTR mechanisms are outside that framework and keep the five scored criteria shown here, with commercial-potential questions inside each. See the [`grant-review` skill](../reference/grant.md#skill-grant-review) for the current mechanism-specific rubric.)

## Small business applications

SBIR and STTR applications are a different genre from a research grant, and the plugin treats them as one.

- **Milestones, not hypotheses**: `examples/sbir-specific-aims-template.md` closes each aim with a quantitative acceptance threshold and a go/no-go condition, and contrasts itself line by line against the hypothesis-driven template.
- **The 12-page Commercialization Plan**: required for Phase II, Direct to Phase II, Phase IIB, and Fast-Track, forbidden in a standalone Phase I, and scored. `references/commercialization-plan-guide.md` walks its six prescribed sections.
- **Small business review criteria**: commercial potential is scored inside all five criteria, and additional criteria cover Phase I milestones, Phase I progress, and Fast-Track acceptability.
- **Funded samples**: `references/niaid-sample-applications.md` indexes the National Institute of Allergy and Infectious Diseases (NIAID) sample applications and summary statements with what to study in each, and [`scripts/fetch-niaid-samples.sh`](../reference/grant.md#script-fetch-niaid-samples-sh) downloads them on demand. The samples are copyrighted and licensed for nonprofit educational use, so they are referenced rather than redistributed.

## Skills

The [grant reference](../reference/grant.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- [**grant-writing**](../reference/grant.md#skill-grant-writing): research strategy guidelines, writing style, budget justification, and resubmission response, with mechanism-specific templates, including a milestone-driven aims template and Commercialization Plan guide for small business applications.
- [**grant-review**](../reference/grant.md#skill-grant-review): the NIH/NSF study-section simulation described above, as a single reviewer or a mock panel, plus a non-scoring `readability` mode for anchored clarity rewrites before merit review.
- [**grant-figure-qa**](../reference/grant.md#skill-grant-figure-qa): checks figures for resolution, accessibility, and NIH/NSF compliance.

## Agents

- [**grant-review**](../reference/grant.md#agent-grant-review): the fresh-context reviewer behind `grant-review`; it sees only the proposal and its framing, never the conversation that wrote it.
- [**grant-figure-qa**](../reference/grant.md#agent-grant-figure-qa): the read-only reviewer behind `grant-figure-qa`.

Both skills are thin dispatchers: Claude Code runs the bundled agents, Codex uses the agent templates once copied to `~/.codex/agents/`, Copilot CLI loads the `.agent.md` templates through its plugin manifest, and Antigravity runs each reviewer as a headless read-only `agy -p` process, with native templates in `antigravity/agents/`.
When no agent is available, the skill runs the same reference procedure inline.

## Try it

```
"Write the significance section for an R01 on motor cortex"
"Review my R21 proposal at proposal.pdf as an NIH study section"
"Run a readability review on my R21 proposal before the panel"
"Draft milestone-driven specific aims for an SBIR Phase I"
"Write the commercialization plan for my Phase II application"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 6, "Grant Proposal Writing," walks through NIH/NSF proposals hands-on.
