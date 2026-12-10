# Convert to BIDS

This guide is for neuroscientists who want to share or reuse recordings in the Brain Imaging Data Structure (BIDS): a fixed folder layout, file names, and metadata files that tools such as EEGLAB, MNE-Python, and the BIDS validator read without dataset-specific code.
You end with a BIDS dataset that passes validation, a validation report that says whether it is ready for submission to OpenNeuro or NEMAR, and event annotations whose Hierarchical Event Descriptors (HED) strings were checked by the public HED engine.

The `bids-conversion` skill covers electroencephalography (EEG), electromyography (EMG), magnetoencephalography (MEG), functional magnetic resonance imaging (fMRI), and behavioral data; the examples below use EEG.

## Before you start

- Install the `neuroinformatics` plugin ([Install](../install.md)).
- [Bun](https://bun.sh) for the default validator path: `bunx bids-validator <dataset>` runs the validator with no global install.
- HED checks call `https://hedtools.org/hed-lsp/v1` with `curl`, so the agent needs network access to `hedtools.org`; nothing is installed.
- Know your source format (BrainVision `.vhdr`, EEGLAB `.set`, European Data Format (EDF) `.edf`, BioSemi Data Format (BDF) `.bdf`, or NIfTI `.nii.gz`), the subjects and sessions, the task names, and the channel types.

## Steps

### 1. Ask for the conversion

```text
Convert ./raw-data to BIDS in ./bids-dataset: EEG, 12 subjects, task rest, BrainVision files, 60 Hz line frequency.
```

The [`bids-conversion`](../reference/neuroinformatics.md#skill-bids-conversion) skill runs a fixed sequence:

1. **Inventory** the source data: formats, subjects, sessions, tasks, channel types, events, and the electrode coordinate system.
2. **Scaffold** the dataset: `dataset_description.json`, `participants.tsv`, and one folder per subject and modality.
3. **Convert files** by copying and renaming them to the pattern `sub-<label>[_ses-<label>]_task-<label>[_acq-<label>][_run-<index>]_<suffix>.<extension>`.
   EEGLAB `.set` files are used as they are; a BrainVision triplet (`.vhdr`, `.vmrk`, `.eeg`) is renamed together, with the references inside `.vhdr` and `.vmrk` updated to the new names.
4. **Write JSON sidecars** (JavaScript Object Notation files beside each recording) with the required fields, such as `TaskName`, `SamplingFrequency`, `PowerLineFrequency`, and `EEGReference`.
5. **Write the tab-separated value (TSV) tables**: `channels.tsv`, `events.tsv`, `electrodes.tsv`, and `coordsystem.json` for electrode positions.
6. **Validate** with `bunx bids-validator`.

The [Neuroinformatics plugin page](../plugins/neuroinformatics.md#one-request-six-steps-to-a-validated-dataset) shows the same six steps as a diagram.

### 2. Validate and fix

```text
Validate the BIDS dataset at ./bids-dataset and fix what you can.
```

On Claude Code this request starts the [`bids-validator` agent](../reference/neuroinformatics.md#agent-bids-validator), which works in its own context.
It finds the dataset root and runs the first validator that works: `bids-validator` on your `PATH`, then `bunx bids-validator`, then the Python `bids_validator` package for filename-level checks.
It sorts the results into errors (must fix), warnings (should fix), and info, and proposes a specific fix for each.
For each fixable issue it shows the change, applies it, and validates again to confirm.
The skill's `references/bids-common-errors.md` lists the usual fixes, such as adding a missing `PowerLineFrequency` or replacing empty table cells with `n/a`.

### 3. Annotate events with HED

```text
Validate the HED column of bids-dataset/sub-01/eeg/sub-01_task-rest_events.tsv and fix any errors.
```

The [`hed-annotation`](../reference/neuroinformatics.md#skill-hed-annotation) skill checks that the engine is reachable, reads the schema list for this session, and validates the strings, at most 100 per request.
To find a tag, it asks the engine for candidates ("button press", "eye blink"), assembles a string, and validates it again; a candidate is never reported until the engine accepts it.
For clinical EEG it can use library schemas such as SCORE (`sc:` tags) by passing the matching schema `spec`.

```text
Which HED tags describe a participant pressing the left mouse button?
```

## Check the result

- The validation report lists subjects, sessions, modalities, the errors fixed, the remaining warnings, and "Ready for Submission: YES" or "NO".
- A fresh `bunx bids-validator ./bids-dataset` run shows no errors.
- Every HED string you keep was reported valid by the engine, with the schema `spec` it was checked against.

## Common problems

- **`TaskName` does not match.** The `TaskName` in each sidecar must match the `task-<label>` in the file name.
- **Subject folders fail the name check.** Labels are alphanumeric only: `sub-01`, not `sub-01_john`.
- **The channel count does not match.** Count the channels in the data file and update the sidecar.
- **BrainVision files no longer open.** The `.vhdr` and `.vmrk` still point to the old file names; the internal references must be renamed too.
- **The HED engine cannot be reached.** A sandbox, firewall, or proxy blocks `hedtools.org`; the skill stops rather than guessing tags from memory, and offers local options (the hed-lsp language server or HED-MCP) that need Node.js and a local build.
- **HED strings pass, but the dataset still fails.** String validation does not check definitions (`Def/Name` without a `Definition/Name`) or the values that fill `#` placeholders from `events.tsv` columns; run a full HED or BIDS validation before sharing.
- **Sensitive text in HED strings.** The strings go to `hedtools.org`; the skill asks before sending identifying or confidential free text.

## Platform differences

- **Claude Code** loads the bundled `bids-validator` agent automatically.
- **Codex** uses the agent after you copy [`plugins/neuroinformatics/agents/templates/bids-validator.toml`](https://github.com/neuromechanist/research-skills/tree/main/plugins/neuroinformatics/agents/templates/bids-validator.toml) into `~/.codex/agents/` or `.codex/agents/`.
- **GitHub Copilot command-line interface (CLI)** loads `agents/templates/bids-validator.agent.md` through the plugin manifest.
- **Antigravity** uses the native template once the project plugin's [`project-install-agy-agents`](../reference/project.md#script-project-install-agy-agents) script has installed it.

The two skills work the same on every platform.

## See also

- [Neuroinformatics plugin page](../plugins/neuroinformatics.md) for the BIDS tree, why the layout is fixed, and the HED pipeline.
- [Neuroinformatics reference](../reference/neuroinformatics.md), including the [`experiment-design`](../reference/neuroinformatics.md#skill-experiment-design) skill for collecting data that converts cleanly.
