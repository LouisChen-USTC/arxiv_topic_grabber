import logging
from pathlib import Path

from scix_grabber.config import load_config
from scix_grabber.api_client import search_papers
from scix_grabber.summarizer import create_summarizer
from scix_grabber.writer import write_report, append_report, read_existing_bibcodes

logger = logging.getLogger(__name__)


def grab(
    keyword,
    output=None,
    config_path=None,
    max_results=None,
    sort_by="relevance",
    verbose=False,
):
    """Search SciX for papers, summarize them, and write a report.

    A one-line wrapper around the full pipeline: search → summarize → write.
    If the output file already exists, only new papers are appended.

    Args:
        keyword:       Keyword to search for in abstract and title.
        output:        Output .txt file path. Defaults to ``output/<keyword>.txt``.
        config_path:   Path to config.yaml. Defaults to auto-discovery.
        max_results:   Max papers to retrieve. ``None`` means all.
        sort_by:       Sort order — ``"relevance"`` (default), ``"date_new"``,
                       ``"date_old"``, ``"citations"``, ``"citations_asc"``,
                       ``"reads"``, ``"reads_asc"``.
        verbose:       Enable debug logging.

    Returns:
        dict with keys:
        - ``output_path``: path to the written report
        - ``papers``:      list of paper dicts (with ``summary`` added)
        - ``new_count``:   number of new papers written this run
        - ``total_count``: total papers in the file after this run

    Raises:
        ValueError: if ADS or Zhipu API tokens are missing.

    Example::

        from scix_grabber import grab

        result = grab("little red dots", sort_by="citations", max_results=10)
        print(f"Wrote {result['new_count']} papers to {result['output_path']}")
    """
    if verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s: %(message)s")
    else:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    cfg = load_config(config_path)

    if not cfg["ads_api_token"]:
        raise ValueError(
            "ADS API token not found. Set ads_api_token in config.yaml or ADS_API_TOKEN env var."
        )
    if not cfg["zhipu_api_key"]:
        raise ValueError(
            "Zhipu API key not found. Set zhipu_api_key in config.yaml or ZHIPU_API_KEY env var."
        )

    if output is None:
        output_dir = cfg.get("default_output_dir", "output")
        safe_keyword = "".join(
            c if c.isalnum() or c in " -_" else "_" for c in keyword
        ).strip()
        output = str(Path(output_dir) / f"{safe_keyword}.txt")

    existing_bibcodes = read_existing_bibcodes(output)
    existing_count = len(existing_bibcodes)

    papers = search_papers(
        keyword,
        cfg["ads_api_token"],
        max_results=max_results,
        sort_by=sort_by,
        exclude_bibcodes=existing_bibcodes,
    )

    if not papers:
        logger.info(
            "No new papers found." if existing_count > 0 else "No papers found."
        )
        return {
            "output_path": output,
            "papers": [],
            "new_count": 0,
            "total_count": existing_count,
        }

    summarize = create_summarizer(
        cfg["zhipu_api_key"], cfg["zhipu_base_url"], cfg["zhipu_model"]
    )

    for i, paper in enumerate(papers, 1):
        logger.info("[%d/%d] %s", i, len(papers), paper["title"][:70])
        paper["summary"] = summarize(paper["abstract"])

    if existing_count > 0:
        append_report(papers, output, existing_count)
    else:
        write_report(papers, output)

    total = existing_count + len(papers)
    logger.info("Report written to %s (%d total papers)", output, total)

    return {
        "output_path": output,
        "papers": papers,
        "new_count": len(papers),
        "total_count": total,
    }
