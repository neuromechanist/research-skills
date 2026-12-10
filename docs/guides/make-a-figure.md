# Make a figure

This guide is for researchers who need a journal-ready figure: data plots, a schematic, or a pictorial panel, composed at the journal's exact width and checked before it goes anywhere near a submission.
You end with one project theme that every figure shares, the panel files, a composed Scalable Vector Graphics (SVG) figure exported to Portable Document Format (PDF) and Portable Network Graphics (PNG), and a quality assurance (QA) report from an independent reviewer.

## Before you start

- Install the `figures` plugin ([Install](../install.md)); every script runs through `uv run --with ...`, so nothing else is installed permanently.
- For artificial intelligence (AI) image panels: the Codex command-line interface (CLI) logged in (`codex login status`), or an `OPENAI_API_KEY` for the OpenAI Images API path.
- For the best PDF export: Inkscape (`brew install inkscape`); without it, the exporter falls back to `cairosvg`.
- Know your target journal (Nature, Science, Cell, PNAS, or a poster or slide) and the panel grid.

## Steps

### 1. Make the figure bible

```text
Set up a figure bible for my Nature paper, colorblind-safe palette, Helvetica.
```

The [`figure-bible`](../reference/figures.md#skill-figure-bible) skill writes one `figures/theme.json` for the project with its [`init_theme.py`](../reference/figures.md#script-init-theme-py) script: palette, typography, composition rules, text limits, and image-model settings.
`--journal` sets the page width and minimum text size; the default palette preset `okabe-ito` is colorblind-safe.
Every other figures skill and the QA scripts read this file, so a project keeps exactly one, in version control.

### 2. Build each panel with the right skill

Pick the builder by what the panel shows:

| Panel | Skill | Output |
| --- | --- | --- |
| Data plot with axes and numerals | [`plot-styling`](../reference/figures.md#skill-plot-styling) | a Python plot script that saves an SVG panel |
| Boxes, arrows, and labels driven from Python | [`svg-primitives`](../reference/figures.md#skill-svg-primitives) | an SVG panel with auto-fit text |
| Pictorial scene (headset, apparatus, anatomy) | [`ai-full-figure`](../reference/figures.md#skill-ai-full-figure) | a PNG panel rendered by gpt-image-2 |
| Flat icon to drop into a panel | [`transparent-icons`](../reference/figures.md#skill-transparent-icons) | a transparent PNG |

Example prompts, for an electroencephalography (EEG) study:

```text
Plot the power spectra in data/psd.csv as a Nature one-column panel with SciencePlots.
Build a schematic of the preprocessing pipeline: raw EEG, bandpass filter, independent component analysis, with a feedback arrow.
Generate an AI panel of an EEG headset on a head silhouette, panel letter a, title "EEG recording".
```

- `plot-styling` chooses the library by chart type (matplotlib, seaborn, plotnine, plotly, or PyVista) and applies a SciencePlots style such as `["science", "nature", "no-latex"]`.
- `svg-primitives` sizes each box to its measured text and snaps arrows to box edges; saving with `validate="strict"` raises an error when text overflows its box or an arrow misses its target.
- `ai-full-figure` lets the model render only panel letters, titles, and short labels (up to four words by default); dense labels go to an SVG overlay, and numerals and equations go to the plot or vector skills.
  For a whole multi-panel figure it takes a JavaScript Object Notation (JSON) spec, generates the first panel, then the rest in parallel with the first as a style reference, and composes them.

### 3. Compose at journal width

```text
Compose panels a to c into a Nature two-column figure, 183 mm wide.
```

The [`scientific-figure`](../reference/figures.md#skill-scientific-figure) skill places the panels at exact millimeter coordinates with its [`compose.py`](../reference/figures.md#script-compose-py) script, keeping text as SVG `<text>` so font sizes stay measurable.
Then [`validate_fonts.py`](../reference/figures.md#script-validate-fonts-py) computes each label's effective point size after scaling and reports any below the journal minimum (5 pt for Nature, 6 pt for Science, Cell, and PNAS).
When a label is too small, the fix is mechanical: scale that panel up, raise the source font size, or widen the canvas.
[`export.py`](../reference/figures.md#script-export-py) then writes the PDF and PNG.

### 4. Run figure QA and iterate

```text
QA figures/fig1/figure.svg for Nature, theme figures/theme.json.
```

The [`figure-qa`](../reference/figures.md#skill-figure-qa) skill sends the figure to an independent reviewer, the [`figure-qa` agent](../reference/figures.md#agent-figure-qa).
It detects the input type and runs the matching check script: geometry, fonts, and palette for SVG; resolution, transparency, palette, and optical character recognition (OCR) of the expected text for raster images; and export settings for plot scripts.
A vision rubric pass then judges hierarchy, alignment, and balance.

For AI panels, `ai-full-figure` runs this loop for you: it generates two candidates by default (at most four), QAs all of them in one parallel dispatch, picks the best, applies exactly one targeted change from the top finding, re-checks, and stops at `ship` or after three iterations.

## Check the result

- `validate_fonts.py` exits 0 with `issue_count` 0.
- The QA report ends with a JSON block whose `status` is `ship`; `revise` and `block` come with `findings[]`, each naming an `action` (`regenerate`, `edit`, `overlay`, `rescale`, `recolor`, or `none`) and a `hint`.
- For AI panels, `manifest.json` records every prompt and path, so the result can be reproduced.

## Common problems

- **QA passes but the text is wrong.** The raster text check only runs when the reviewer is told which strings to expect; pass every title, letter, and label you asked for, or the check is silently off.
- **Palette findings on colors you chose.** Pass the theme path so palette compliance is judged against your bible, not a fixed preset.
- **The AI generator refuses a text item.** The text ladder rejects labels that belong on another rung and says which one; move the string to the overlay or to a plot or vector skill.
- **`codex --version` hangs.** The backend's 10 second preflight catches this, and its error names the two fixes (approve the binary once from Terminal.app, or copy it to a folder you own, clear its quarantine attribute, and set `CODEX_BIN`).
- **Fonts become paths in the PDF.** `cairosvg` was used without the font installed; install Inkscape, which keeps text as text.
- **Matplotlib text is paths.** The style list left out `no-latex`, so system LaTeX rendered the text as paths and `validate_fonts.py` cannot read its font sizes.

## Platform differences

- **Claude Code** runs `figures:figure-qa` as a bundled agent, one dispatch per candidate in parallel.
- **Codex and Copilot CLI** run the same scripts; Copilot loads the `.agent.md` reviewer through the plugin manifest, and Codex uses it after you copy [`plugins/figures/agents/templates/figure-qa.toml`](https://github.com/neuromechanist/research-skills/tree/main/plugins/figures/agents/templates/figure-qa.toml) into `~/.codex/agents/` or `.codex/agents/`.
  Otherwise the QA procedure runs inline, one candidate at a time.
- **Antigravity** runs the reviewer as a headless read-only `agy -p` process whose allow-list names the three check scripts.

## See also

- [Figures plugin page](../plugins/figures.md) for the pipeline, the plugin map, and the QA dispatch diagram.
- [Figures reference](../reference/figures.md), including the [`check_svg.py`](../reference/figures.md#script-check-svg-py) and [`check_raster.py`](../reference/figures.md#script-check-raster-py) scripts.
- [Write a grant](write-a-grant.md#7-check-the-figures) for the grant-specific figure check.
