# Opencite

The `opencite` plugin searches academic literature, explores citation graphs, downloads Portable Document Format (PDF) files, and exports BibTeX.
It wraps the [`opencite`](https://github.com/neuromechanist/opencite) command-line interface (CLI), which queries Semantic Scholar, OpenAlex, PubMed, arXiv, and bioRxiv in one search and removes duplicate results.
Use it to find the papers behind a claim, collect a reading list for a review, fetch and convert papers for an agent to read, or build a `.bib` file; other skills also call it, such as `paper-review` to convert a manuscript and `grant-writing` to search the literature.

Every command runs as `uvx opencite <command>`, so nothing needs a permanent install.

## Three search strategies

`opencite` picks a search strategy based on what you're actually looking for:

![Opencite search strategies: query for canonical high-citation search, recent/specific search, and citation-graph traversal](../assets/diagrams/opencite-strategies.svg)

- **Foundational papers** (`opencite canonical "topic" --max 10`): the most-cited papers on a topic, with a default floor of 100 citations.
- **Recent or specific papers** (`opencite search "query" --max 20 --sort citations`): a targeted search, filtered with `--year-from`, `--year-to`, `--oa-only` for open access, or `--source` for a single database.
- **Citation graph** (`opencite cite "DOI" --direction both`): what cites a paper, what it cites, or both.

The skill often combines them, for example `canonical` for background and `search` for recent work.
After a search, the agent summarizes the results by citation count, relevance, recency, and open access, and confirms which papers to retrieve before downloading.

## What you get back

| Output | Command |
| --- | --- |
| A list in the terminal, or `json`, `bibtex`, or `csv` in a file | `search ... -f <format> -o <file>` |
| BibTeX appended to your bibliography | `lookup "DOI" -f bibtex --append-bib refs.bib` |
| One PDF, optionally converted to Markdown beside it | `pdf "DOI" -o papers/pdf/ --convert` |
| Many PDFs and their Markdown in two folders, plus a JavaScript Object Notation (JSON) report | `batch-fetch --from-json results.json --convert -o ./papers --summary report.json` |
| Markdown from a local PDF | `convert paper.pdf -o paper.md` |
| An identifier converted between Digital Object Identifier (DOI), PubMed identifier (PMID), and PubMed Central identifier (PMCID) | `ids <identifier>` |

`lookup` accepts a DOI, `pmid:`, `pmc:`, or `arxiv:` identifier, a Semantic Scholar identifier, or an OpenAlex identifier, and detects the type itself.

## Batch fetch, two parallel output trees

For several papers, the skill saves the search results as JSON and passes them to `batch-fetch --convert`, which writes two parallel folders:

![Opencite output tree: papers/pdf/ holds each downloaded PDF and papers/markdown/ one Markdown file per downloaded PDF, with img/ figures from the Mistral converter only; a paper whose PDF was not found gets no file, and opencite reports the sources it tried; --summary writes an optional JSON report of the run](../assets/diagrams/opencite-output-tree.svg)

- `papers/pdf/` holds the downloaded PDFs.
- `papers/markdown/` holds the converted Markdown, ready for the agent to read.
- `papers/markdown/img/` holds figures extracted per paper, only with the Mistral converter.

`pdf` tries publisher application programming interfaces (APIs) when you have tokens, then OpenAlex and Semantic Scholar PDF locations, PubMed Central Open Access, direct arXiv and bioRxiv links, and DOI content negotiation.
When it cannot find a PDF, it reports which sources it tried and why each failed.
This folder layout is also the corpus format that `manuscript:lit-review`'s multi-phase mode builds paper-cards from.

## Skills

The [opencite reference](../reference/opencite.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- [**opencite**](../reference/opencite.md#skill-opencite): literature search, canonical-paper search, citation graphs, single-paper lookup, PDF download (single or batch), PDF-to-Markdown conversion, identifier conversion, BibTeX export, and configuration.

## Configuration

`uvx opencite config init` writes a template to `~/.opencite/config.toml`, and `uvx opencite config show` prints the resolved settings with keys masked.
API keys can also come from environment variables: `SEMANTIC_SCHOLAR_API_KEY`, `PUBMED_API_KEY`, `OPENALEX_API_KEY` (required by OpenAlex since February 2026), and the optional `MISTRAL_API_KEY`.
With `MISTRAL_API_KEY` set, conversion uses markit-mistral, which handles math, tables, and complex layouts; without it, conversion uses the free local markitdown.
Missing keys produce warnings, and the search still uses the other sources.
Semantic Scholar limits requests to about one per second, so a rate-limit error means wait and retry.
The skill's `references/api-keys-and-config.md` covers publisher tokens and the loading priority.

## Try it

```
"Find the top 10 most cited papers on brain-computer interfaces"
"Look up DOI 10.1038/nature12373 and download the PDF"
"Find recent open-access papers on mobile electroencephalography (EEG) since 2022, download them, and convert them to markdown"
"What papers cite 10.1038/nature12373? Show the twenty most cited"
"Convert this PMID to a DOI"
"Add BibTeX for these three DOIs to refs.bib"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 5, "Literature Search and Review," covers this plugin hands-on.

!!! note
    The `opencite` plugin here is a snapshot of the standalone [`neuromechanist/opencite`](https://github.com/neuromechanist/opencite) plugin. If you've already installed that standalone plugin, don't install it again from this marketplace; having both installed creates duplicate skills.
