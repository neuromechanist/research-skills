# Neuroinformatics

The `neuroinformatics` plugin covers neuroscience data standards (Brain Imaging Data Structure (BIDS), Hierarchical Event Descriptors (HED)), experiment design (PsychoPy, Lab Streaming Layer (LSL)), and dataset validation.
Use it to design an experiment whose output converts cleanly, to turn raw electroencephalography (EEG), electromyography (EMG), magnetoencephalography (MEG), or functional magnetic resonance imaging (fMRI) recordings into a shareable BIDS dataset, and to annotate its events with checked HED strings.
The [Convert to BIDS](../guides/convert-to-bids.md) guide walks through a conversion step by step.

## The plugin map

A conversion skill sits at the center; a validator agent defends its output; experiment design covers the data-collection side that happens before conversion:

![Neuroinformatics plugin map: bids-conversion at the center, defended by the bids-validator agent, with experiment-design covering data collection](../assets/diagrams/neuro-plugin-map.svg)

## One request, six steps, to a validated dataset

Converting raw recordings into a shareable BIDS dataset is a fixed sequence:

![BIDS conversion flow: Inventory, Scaffold, Convert files, JSON sidecars, TSV tables, Validate](../assets/diagrams/bids-conversion-flow.svg)

1. **Inventory**: source data formats, subjects, channels
2. **Scaffold**: `dataset_description.json`, `participants.tsv`
3. **Convert files**: BrainVision, EEGLAB `.set`, EDF, BDF, and others
4. **JavaScript Object Notation (JSON) sidecars**: `SamplingFrequency`, `EEGReference`, and other required metadata
5. **Tab-separated value (TSV) tables**: channels, events, electrodes
6. **Validate**: `bids-validator`

## Why the layout is fixed

BIDS's predictable folders and filenames are what let EEGLAB, MNE-Python, `bids-validator`, BIDS Apps, OpenNeuro, and NEMAR all read a dataset without dataset-specific glue code:

![BIDS tree: predictable dataset_description.json, participants.tsv, and per-subject eeg/ folders with .set signals, .json sidecars, and .tsv tables](../assets/diagrams/bids-tree.svg)

![Why BIDS: one predictable layout with machine-readable sidecars lets EEGLAB, MNE-Python, bids-validator, BIDS Apps, OpenNeuro, and NEMAR all read the same data unchanged](../assets/diagrams/bids-why.svg)

A standard structure turns "my data" into "reusable data": the same folder and filename conventions apply to every BIDS dataset, anywhere, which is what makes cross-dataset tools and mega-analysis pooling possible in the first place.

## HED annotation

HED annotation, tagging events with a standardized, machine-readable vocabulary for the *what* of an event, not just its timing, has its own skill, `hed-annotation`, which validates HED strings and looks up tags through the public HED engine at `https://hedtools.org/hed-lsp/v1` with nothing to install; the `experiment-design` skill shows where a `HED` column fits in event markers. Conceptually, going from a plain-English event description to a schema-valid HED tag string is a parse → tag → validate pipeline:

![HEDit pipeline: parse natural language into structured facts, tag by retrieving HED schema nodes, then validate against the official HED validator with feedback looped back into re-tagging](../assets/diagrams/hedit-pipeline.svg)

The HED schema is the contract; nothing in that pipeline invents vocabulary outside it.

## Skills

The [neuroinformatics reference](../reference/neuroinformatics.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- [**bids-conversion**](../reference/neuroinformatics.md#skill-bids-conversion): guided conversion to BIDS for EEG, EMG, MEG, fMRI, and behavioral data.
- [**experiment-design**](../reference/neuroinformatics.md#skill-experiment-design): PsychoPy and LSL experiment scaffolding, feeding BIDS-compatible output back into conversion.
- [**hed-annotation**](../reference/neuroinformatics.md#skill-hed-annotation): validate HED strings and look up schema tags, library schemas included, through the public HED engine; string validation does not check definitions or sidecar placeholders.

## Agents

- [**bids-validator**](../reference/neuroinformatics.md#agent-bids-validator): autonomous validate-and-fix: runs `bids-validator`, diagnoses errors, and applies corrections after showing each change; bundled for Claude Code, with Codex and Copilot templates in `agents/templates/` and a native Antigravity template in `antigravity/agents/`.

## Try it

```
"Convert ./raw-data to BIDS format, modality EEG, task rest"
"Validate the BIDS dataset at ./bids-dataset"
"Design a visual oddball event-related potential (ERP) paradigm with 2 conditions"
"Validate the HED column of events.tsv"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 9, "Neuroinformatics," covers BIDS, HED, and experiment design hands-on.
