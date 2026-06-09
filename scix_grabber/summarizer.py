import logging
import os
import re

import httpx
from openai import OpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a scientific paper summarizer. "
    "Given a paper abstract, produce 3-5 concise bullet points "
    "that capture the main content, methodology, and key findings. "
    "Write each bullet point on its own line, starting with '- '. "
    "Do not add any introduction or conclusion text."
)

USER_PROMPT_TEMPLATE = "Abstract:\n{abstract}"


def _strip_preamble(text):
    lines = text.split("\n")
    bullet_start = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped and re.match(r"^[-*•]\s", stripped):
            bullet_start = i
            break
    if bullet_start is not None and bullet_start > 0:
        return "\n".join(lines[bullet_start:])
    return text


def _normalize_bullets(text):
    lines = text.split("\n")
    result = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            result.append("")
            continue
        if re.match(r"^[-*•]\s", stripped):
            content = re.sub(r"^[-*•]\s*", "", stripped)
            content = re.sub(r"^\*\*(.+?)\*\*\s*:?\s*", r"\1: ", content)
            result.append(f"• {content}")
        else:
            result.append(f"• {stripped}")
    return "\n".join(result)


def _build_http_client():
    proxy = None
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        val = os.environ.get(var)
        if val and val.startswith(("http://", "https://")):
            proxy = val
            break

    if proxy:
        return httpx.Client(proxy=proxy, verify=False, timeout=60.0, trust_env=False)
    return httpx.Client(verify=False, timeout=60.0, trust_env=False)


def create_summarizer(zhipu_api_key, zhipu_base_url, zhipu_model):
    http_client = _build_http_client()
    client = OpenAI(
        api_key=zhipu_api_key,
        base_url=zhipu_base_url,
        http_client=http_client,
    )
    model = zhipu_model

    def summarize(abstract):
        if not abstract or not abstract.strip():
            return "• No abstract available."

        try:
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": USER_PROMPT_TEMPLATE.format(abstract=abstract)},
                ],
                temperature=0.3,
                max_tokens=2048,
                stream=True,
                extra_body={"enable_thinking": False},
            )
            chunks = []
            for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunks.append(delta.content)
            summary = "".join(chunks).strip()
            if not summary:
                return "• Summarization returned empty result."
            summary = _strip_preamble(summary)
            summary = _normalize_bullets(summary)
            return summary
        except Exception as exc:
            logger.error("Summarization failed: %s", exc)
            return f"• Summarization failed: {exc}"

    return summarize
