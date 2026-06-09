import json
import logging
import os
import ssl
import time
import urllib.parse
import urllib.request

logger = logging.getLogger(__name__)

ADS_SEARCH_URL = "https://api.adsabs.harvard.edu/v1/search/query"
PAGE_SIZE = 2000
REQUEST_FIELDS = "title,author,abstract,bibcode,pub,year,citation_count,read_count,doi"

SORT_MAP = {
    "relevance": "score desc",
    "date_new": "date desc",
    "date_old": "date asc",
    "citations": "citation_count desc",
    "citations_asc": "citation_count asc",
    "reads": "read_count desc",
    "reads_asc": "read_count asc",
}
MAX_RETRIES = 3
RETRY_BACKOFF = 2


def _build_ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def _get_http_proxy_handler():
    proxy = None
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        val = os.environ.get(var)
        if val and val.startswith(("http://", "https://")):
            proxy = val
            break

    if proxy:
        return urllib.request.ProxyHandler({"http": proxy, "https": proxy}), True
    return urllib.request.ProxyHandler({}), False


def _ads_get(params, headers):
    url = ADS_SEARCH_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=headers)

    ssl_ctx = _build_ssl_context()
    https_handler = urllib.request.HTTPSHandler(context=ssl_ctx)

    proxy_handler, has_proxy = _get_http_proxy_handler()
    opener = urllib.request.build_opener(proxy_handler, https_handler)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with opener.open(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except ssl.SSLError as exc:
            if has_proxy and "UNEXPECTED_EOF" in str(exc):
                logger.warning("SSL error via proxy, retrying direct connection...")
                direct_opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({}), https_handler
                )
                with direct_opener.open(req, timeout=30) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            raise
        except Exception as exc:
            if attempt == MAX_RETRIES:
                raise
            wait = RETRY_BACKOFF ** attempt
            logger.warning("Request failed (%s), retrying in %ds...", exc, wait)
            time.sleep(wait)


def search_papers(keyword, token, max_results=None, sort_by="relevance", exclude_bibcodes=None):
    papers = []
    start = 0
    rows = PAGE_SIZE
    exclude = set(exclude_bibcodes or [])

    headers = {"Authorization": f"Bearer {token}"}
    sort_param = SORT_MAP.get(sort_by, "score desc")

    while True:
        if max_results is not None:
            rows = min(PAGE_SIZE, max_results - len(papers))
            if rows <= 0:
                break

        params = {
            "q": f'abs:"{keyword}" AND title:"{keyword}"',
            "fl": REQUEST_FIELDS,
            "start": start,
            "rows": rows,
            "sort": sort_param,
        }

        data = _ads_get(params, headers)
        response = data.get("response", {})
        docs = response.get("docs", [])
        num_found = response.get("numFound", 0)

        for doc in docs:
            if not doc.get("abstract"):
                continue
            if not _keyword_in_field(doc.get("title", ""), keyword):
                continue
            bibcode = doc.get("bibcode", "")
            if bibcode in exclude:
                logger.debug("Skipping existing bibcode: %s", bibcode)
                continue
            papers.append(_normalize_paper(doc))

        start += len(docs)

        if start >= num_found:
            break
        if max_results is not None and len(papers) >= max_results:
            break

    if max_results is not None:
        papers = papers[:max_results]

    logger.info("Found %d papers for keyword '%s'", len(papers), keyword)
    return papers


def _keyword_in_field(field_value, keyword):
    if isinstance(field_value, list):
        return any(keyword.lower() in str(v).lower() for v in field_value)
    return keyword.lower() in str(field_value).lower()


def _normalize_paper(doc):
    title = doc.get("title", "")
    if isinstance(title, list):
        title = title[0]

    authors = doc.get("author", [])
    if isinstance(authors, str):
        authors = [authors]

    pub = doc.get("pub", "")
    if isinstance(pub, list):
        pub = pub[0]

    doi = doc.get("doi", "")
    if isinstance(doi, list):
        doi = doi[0] if doi else ""

    return {
        "bibcode": doc.get("bibcode", ""),
        "title": title,
        "authors": authors,
        "abstract": doc.get("abstract", ""),
        "year": doc.get("year", ""),
        "pub": pub,
        "citation_count": doc.get("citation_count", 0),
        "read_count": doc.get("read_count", 0),
        "doi": doi,
    }
