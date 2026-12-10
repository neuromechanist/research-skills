# Presentation

The `presentation` plugin creates interactive Reveal.js presentations from a JavaScript Object Notation (JSON) definition, using the [Agentic Presentation Builder](https://github.com/neuromechanist/agentic-presentation-builder) engine.
Use it for conference talks, lectures, and lab meetings when you want a deck that lives in version control as text, renders Mermaid diagrams, LaTeX math, and highlighted code, and reveals content step by step.

The skill teaches the agent the JSON schema and the authoring workflow; the builder renders, serves, and exports the deck.
You describe the talk, and the agent writes the JSON, validates it, and opens it in the browser.

## How a deck is made

The skill follows five steps:

1. **Plan**: topic and audience, slide count (8 to 12 for a short talk, 15 to 25 for a full session), theme, the slides that need diagrams, images, code, or tables, and speaker notes.
2. **Author** the `presentation.json`: deck metadata, then slides, each with a `layout` and a list of `elements` placed in areas such as `header`, `content`, and `footer`.
3. **Validate** with `apb validate presentation.json --json`, which returns `valid`, error and warning counts, and each issue with its `code`, `path`, `message`, and `suggestion`.
   Schema errors block; advisory warnings such as `dense-bullets` (more than six bullets) and `fragment-overuse` flag quality problems.
4. **Present** with `apb present presentation.json --open`, or **export** a Portable Document Format (PDF) file with `apb export presentation.json --format pdf` (PowerPoint `pptx` is also available).
5. **Check every slide** with `apb shoot presentation.json --out ./qc`, which drives headless Chrome through the deck and writes one 1920x1080 Portable Network Graphics (PNG) image per slide.
   Validation cannot see rendered output, so this step catches a blank diagram or clipped code before an audience does.

While presenting, `P` toggles between authoring and presentation modes, `S` opens speaker notes, and `O` shows the slide overview.
Adding `&role=audience&mode=presentation` to the printed address opens a synced audience screen.

## Running the builder

The builder ships an `apb` command with four subcommands: `validate`, `present`, `export`, and `shoot`.
The skill runs it in one of two ways, both with the same flags:

- **No setup (the default):** run it straight from GitHub with Bun, pinned to a release tag for reproducibility:
  `bunx github:neuromechanist/agentic-presentation-builder#v0.1.8 validate deck.json --json`.
- **A managed cache clone**, for repeated validation or offline work: the skill clones the builder once into `$APB_HOME` (default `~/.cache/agentic-presentation-builder`), runs `bun install`, and then calls `bun run validate -- <deck> --json` and the other scripts from there.

## Slides, elements, and themes

Four layouts cover most decks: `title` for the title slide and section dividers, `single-column` for most content, `two-column` for side-by-side material, and `blank` for free positioning.

| Element | Use it for |
| --- | --- |
| `text` | Markdown text and LaTeX math |
| `bullets` | lists, with each item optionally revealed on its own click |
| `image` | figures, with `alt` text and a caption |
| `mermaid` | diagrams written as Mermaid code |
| `callout` | a tip, warning, important point, note, or info box |
| `code` | highlighted code with a language and optional line numbers |
| `table` | headers and rows, with a caption |

Five themes are built in: `default`, `light`, `dark`, `academic`, and `minimal`; `customTheme.colors` and `customTheme.fonts` in the metadata add custom branding.
Any element can take an `animation` with `fragment: true` and an `index` to control reveal order.
The skill's `references/schema-reference.md` lists every field, and `references/authoring-guide.md` covers layout areas, content density, and the full warning list.

## The course house style

The skill's `references/course-style.md` records the style of the ten Open Science Collective (OSC) Agentic Research Course decks, for decks that should match that look:

- the `default` theme at 16:9, with slide numbers and the progress bar on;
- `single-column` for about 90% of slides, and a `table` instead of two columns for comparisons;
- bullets as objects at `fontSize: "xl"`, each a full sentence with a bold lead-in, fading in one at a time, with the last item sliding up;
- one hero image per slide at about 50 to 70% width, with `alt` text;
- a punchline `callout` pinned in the `footer` area, revealed last;
- speaker notes that start with the reveal cue, then the talking points.

It also lists rendering problems found by checking slides at full resolution: Mermaid diagrams can render blank in this engine (use a `table` or a Scalable Vector Graphics (SVG) image instead), code blocks clip silently beyond about six lines, and tables are the most robust content block.

## Skills

The [presentation reference](../reference/presentation.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- [**presentation-builder**](../reference/presentation.md#skill-presentation-builder): JSON authoring for Reveal.js decks, validation, presenting, export, and per-slide screenshots through the `apb` command, with the course house style.

## Try it

```
"Create a 10-slide academic presentation on electroencephalography (EEG) signal processing"
"Build a conference talk on brain-computer interfaces in the course house style"
"Validate presentation.json and fix the warnings"
"Export my deck to PDF and screenshot every slide for a check"
```

## Learn more

There's no dedicated course week for `presentation-builder`; instead, the [Agentic Research Course](https://courses.osc.earth/agentic-research/) itself is built with it. Every slide deck across all ten weeks of the course is a `presentation-builder` JSON spec rendered through the same engine this plugin ships, so the course site is itself a working example of the plugin end to end.
