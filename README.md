# scix-grabber

Search [SciX](https://scixplorer.org/) (NASA ADS) for academic papers by keyword and generate a `.txt` report with each paper's title, authors, links, and an LLM-summarized bullet-point breakdown of its main content.

## Installation

```bash
# From source
pip install .

# Or in editable (development) mode
pip install -e .
```

Dependencies (`requests`, `openai`, `pyyaml`) are installed automatically.

## Prerequisites

- **Python 3.10+**
- **ADS API token** — create a free account at [ui.adsabs.harvard.edu](https://ui.adsabs.harvard.edu), then generate a token under [User Settings → Token](https://ui.adsabs.harvard.edu/#user/settings/token)
- **Zhipu API key** — get one at [open.bigmodel.cn](https://open.bigmodel.cn/) (used for GLM-5.1 summarization)

Create a `config.yaml` (copy from `config.yaml.example`) in your working directory:

```yaml
ads_api_token: "your-ads-api-token-here"
zhipu_api_key: "your-zhipu-api-key-here"
```

You can also provide tokens via environment variables:

```bash
export ADS_API_TOKEN="your-ads-api-token"
export ZHIPU_API_KEY="your-zhipu-api-key"
```

## Quick Start

### Python — one line

```python
from scix_grabber import grab

result = grab("little red dots", sort_by="citations", max_results=10)
print(f"Wrote {result['new_count']} papers to {result['output_path']}")
```

### Command line

```bash
scix-grabber -k "little red dots" -s citations -m 10 -o results.txt
```

## Usage

### Command Line

After installation, the `scix-grabber` command is available globally:

```bash
# Basic search
scix-grabber -k "dark matter"

# Limit results and custom output path
scix-grabber -k "gravitational waves" -m 20 -o results.txt

# Sort by most cited
scix-grabber -k "little red dots" -s citations -m 10 -o ./LRD_papers/summary.txt

# Sort by newest first
scix-grabber -k "exoplanet" -s date_new

# Verbose mode (debug logging)
scix-grabber -k "black hole" -v
```

#### CLI Options

| Flag | Short | Description |
|------|-------|-------------|
| `--keyword` | `-k` | Keyword to search for in paper abstracts and titles (required) |
| `--max-results` | `-m` | Maximum number of papers to retrieve (default: all) |
| `--output` | `-o` | Output `.txt` file path (default: `output/<keyword>.txt`) |
| `--sort` | `-s` | Sort order for results (default: `relevance`) |
| `--config` | `-c` | Path to `config.yaml` |
| `--verbose` | `-v` | Enable debug logging |

### Python API

#### `grab()` — one-line full pipeline

Search, summarize, and write a report in a single call. If the output file already exists, only new papers are appended.

```python
from scix_grabber import grab

result = grab(
    keyword="little red dots",
    sort_by="citations",
    max_results=10,
    output="output/report.txt",       # optional, defaults to output/<keyword>.txt
    config_path="config.yaml",        # optional, auto-discovered
    verbose=False,
)

print(result["new_count"])     # number of new papers written
print(result["total_count"])   # total papers in file after this run
print(result["output_path"])   # path to the written file
print(result["papers"])        # list of new paper dicts (with summary)
```

#### Step-by-step usage

For custom workflows, use the individual functions:

```python
from scix_grabber import load_config, search_papers, create_summarizer, write_report

cfg = load_config()

papers = search_papers(
    keyword="dark energy",
    token=cfg["ads_api_token"],
    max_results=10,
    sort_by="citations",
)

summarize = create_summarizer(cfg["zhipu_api_key"], cfg["zhipu_base_url"], cfg["zhipu_model"])

for paper in papers:
    paper["summary"] = summarize(paper["abstract"])

write_report(papers, "output.txt")
```

#### All Available Functions

| Function | Description |
|----------|-------------|
| `grab(keyword, output, config_path, max_results, sort_by, verbose)` | Full pipeline: search → summarize → write. Returns result dict. |
| `load_config(path=None)` | Load config from YAML file + env var fallback |
| `search_papers(keyword, token, max_results, sort_by, exclude_bibcodes)` | Search ADS API, returns list of paper dicts |
| `create_summarizer(zhipu_api_key, zhipu_base_url, zhipu_model)` | Returns a `summarize(abstract) -> str` callable |
| `write_report(papers, output_path)` | Write papers to a new `.txt` file |
| `append_report(new_papers, existing_path, existing_count)` | Append new papers to an existing file |
| `read_existing_bibcodes(filepath)` | Extract bibcodes from an existing report file |

### Sort Options

| Value | Description |
|-------|-------------|
| `relevance` | ADS relevance score (default) |
| `date_new` | Newest papers first |
| `date_old` | Oldest papers first |
| `citations` | Most cited papers first |
| `citations_asc` | Least cited first |
| `reads` | Most read papers first |
| `reads_asc` | Least read first |

Sorting is done server-side by the ADS API, so `--max-results` caps are applied on already-sorted results.

### Incremental Updates

If the output file already exists, the tool **only adds new papers** that aren't already in the file. Re-run the same command periodically to pick up newly published papers without duplicating entries.

```bash
# First run: writes 20 papers
scix-grabber -k "little red dots" -s citations -m 20 -o ./LRD_papers/summary.txt

# A week later — only new papers are fetched and appended
scix-grabber -k "little red dots" -s citations -m 25 -o ./LRD_papers/summary.txt
```

Existing papers are matched by bibcode, so re-sorting or changing `--max-results` won't create duplicates.

Works identically in Python:

```python
# Run once — writes new papers
result = grab("little red dots", output="report.txt")

# Run again later — only appends papers not already in report.txt
result = grab("little red dots", output="report.txt")
```

## Output Format

The generated `.txt` file looks like:

```
SciX Topic Grabber Report
Total papers: 1
============================================================

============================================================
Paper #1
============================================================
Title: X-ray properties of radio-selected star forming galaxies
Authors: Ranalli, P., Comastri, A., Zamorani, G.
Year: 2012  |  Published in: Astronomy and Astrophysics  |  Citations: 142  |  Reads: 530
Link: https://ui.adsabs.harvard.edu/abs/2012A&A...542A..16R/abstract
DOI: https://doi.org/10.1051/0004-6361/201118723
Bibcode: 2012A&A...542A..16R
------------------------------------------------------------
Summary:
• Key finding about main contribution
• Methodology used in the study
• Important results and conclusions
============================================================
```

## Project Structure

```
arxiv_topic_grabber/
├── pyproject.toml           # Package config, dependencies, CLI entry point
├── config.yaml.example      # Config template
├── README.md
├── examples/
│   └── tutorial.ipynb       # Jupyter notebook walkthrough
└── scix_grabber/
    ├── __init__.py           # Public API exports
    ├── cli.py                # CLI entry point (scix-grabber command)
    ├── config.py             # Config loader (file + env var fallback)
    ├── api_client.py         # ADS Search API client with pagination
    ├── summarizer.py         # GLM-5.1 abstract summarizer
    ├── grab.py               # One-line pipeline (grab function)
    └── writer.py             # .txt report formatter + incremental update
```
