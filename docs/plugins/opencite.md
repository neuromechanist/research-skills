# Opencite

The `opencite` plugin searches academic literature, explores citation graphs, downloads PDFs, and exports BibTeX. It wraps the [`opencite`](https://github.com/neuromechanist/opencite) CLI, aggregating Semantic Scholar, OpenAlex, PubMed, arXiv, and bioRxiv into one interface.

## Three search strategies

`opencite` picks a search strategy based on what you're actually looking for:

![Opencite search strategies: query for canonical high-citation search, recent/specific search, and citation-graph traversal](../assets/diagrams/opencite-strategies.svg)

- **Query** (`opencite canonical`): canonical, high-citation search for foundational papers on a topic
- **Recent / specific** (`opencite search`): targeted search for a known paper or a narrow, recent result
- **Cite graph** (`opencite cite`): traversal of citation links (what cites this, what this cites)

## Batch fetch, two parallel output trees

A batch fetch-and-convert run always produces two parallel structures, one for PDFs, one for markdown, because PDFs are sometimes paywalled but a markdown conversion from abstract/metadata is always available:

![Opencite output tree: papers/pdf/ (open or paywall per file) and papers/markdown/ (always present) plus img/ for figures](../assets/diagrams/opencite-output-tree.svg)

- **Open** badge: the PDF was retrieved successfully and stored under `pdf/`
- **Paywall** badge: the PDF was blocked; a markdown conversion was still made from the abstract/metadata

This is also the corpus format that `manuscript:lit-review`'s multi-phase mode builds paper-cards from.

## Skills

The [opencite reference](../reference/opencite.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- **opencite**: literature search across the aggregated sources above, canonical-paper search for the most-cited foundational work on a topic, citation-graph exploration, single-paper lookup, PDF download (single or batch), PDF-to-markdown conversion, identifier conversion between Digital Object Identifier (DOI), PubMed identifier (PMID), and PubMed Central identifier (PMCID), BibTeX export, and configuration management

## Configuration

`uvx opencite config init` writes a template to `~/.opencite/config.toml`, and `uvx opencite config show` prints the resolved settings with keys masked.
Application programming interface (API) keys can also come from environment variables: `SEMANTIC_SCHOLAR_API_KEY`, `PUBMED_API_KEY`, `OPENALEX_API_KEY` (required by OpenAlex since February 2026), and the optional `MISTRAL_API_KEY` for enhanced PDF-to-markdown conversion.
The skill's `references/api-keys-and-config.md` covers publisher tokens and the loading priority.

## Try it

```
"Find the top 10 most cited papers on brain-computer interfaces"
"Look up DOI 10.1038/nature12373 and download the PDF"
"Convert this PDF to markdown"
"Convert this PMID to a DOI"
"Find the canonical papers on predictive coding"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 5, "Literature Search and Review," covers this plugin hands-on.

!!! note
    The `opencite` plugin here is a snapshot of the standalone [`neuromechanist/opencite`](https://github.com/neuromechanist/opencite) plugin. If you've already installed that standalone plugin, don't install it again from this marketplace; having both installed creates duplicate skills.
