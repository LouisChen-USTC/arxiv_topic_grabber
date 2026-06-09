import os
import re

SEPARATOR = "=" * 60
INNER_SEP = "-" * 60
ADS_URL_PREFIX = "https://ui.adsabs.harvard.edu/abs/"
DOI_URL_PREFIX = "https://doi.org/"


def read_existing_bibcodes(filepath):
    if not os.path.isfile(filepath):
        return []

    bibcodes = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^Bibcode:\s*(\S+)", line)
            if m:
                bibcodes.append(m.group(1))
    return bibcodes


def _format_paper_entry(paper, index):
    lines = []
    lines.append(f"{SEPARATOR}")
    lines.append(f"Paper #{index}")
    lines.append(f"{SEPARATOR}")
    lines.append(f"Title: {paper['title']}")

    authors_str = ", ".join(paper["authors"]) if paper["authors"] else "N/A"
    lines.append(f"Authors: {authors_str}")

    year = paper.get("year", "N/A")
    pub = paper.get("pub", "N/A")
    citations = paper.get("citation_count", 0)
    reads = paper.get("read_count", 0)
    lines.append(f"Year: {year}  |  Published in: {pub}  |  Citations: {citations}  |  Reads: {reads}")

    bibcode = paper.get("bibcode", "")
    if bibcode:
        lines.append(f"Link: {ADS_URL_PREFIX}{bibcode}/abstract")

    doi = paper.get("doi", "")
    if doi:
        lines.append(f"DOI: {DOI_URL_PREFIX}{doi}")

    lines.append(f"Bibcode: {bibcode}")
    lines.append(f"{INNER_SEP}")
    lines.append(f"Summary:")
    lines.append(paper["summary"])
    lines.append(f"{SEPARATOR}")
    return "\n".join(lines) + "\n\n"


def write_report(papers, output_path):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("SciX Topic Grabber Report\n")
        f.write(f"Total papers: {len(papers)}\n")
        f.write(f"{SEPARATOR}\n\n")

        for i, paper in enumerate(papers, 1):
            f.write(_format_paper_entry(paper, i))

    return output_path


def append_report(new_papers, existing_path, existing_count):
    with open(existing_path, "a", encoding="utf-8") as f:
        for i, paper in enumerate(new_papers, existing_count + 1):
            f.write(_format_paper_entry(paper, i))

    with open(existing_path, "r", encoding="utf-8") as f:
        content = f.read()

    total = existing_count + len(new_papers)
    content = re.sub(
        r"^Total papers: \d+",
        f"Total papers: {total}",
        content,
        count=1,
        flags=re.MULTILINE,
    )

    with open(existing_path, "w", encoding="utf-8") as f:
        f.write(content)

    return existing_path
