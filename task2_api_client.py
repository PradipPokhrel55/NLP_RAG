"""Fetch and transform posts from a JSON HTTP API with safe fallbacks."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import requests

DEFAULT_API_URL = "https://jsonplaceholder.typicode.com/posts"
REQUEST_TIMEOUT_SECONDS = 10
POST_LIMIT = 5
LOGGER = logging.getLogger(__name__)


def _transform_post(post: dict[str, Any]) -> dict[str, Any]:
    """Validate one API post and transform it into a RAG-friendly document."""
    post_id = post.get("id")
    title = post.get("title")
    body = post.get("body")

    if isinstance(post_id, bool) or not isinstance(post_id, int):
        raise ValueError("post id must be an integer")
    if not isinstance(title, str) or not isinstance(body, str):
        raise ValueError("post title and body must be strings")

    return {
        "doc_id": post_id,
        "title": title.strip(),
        "content": body.replace("\n", " ").strip(),
        "word_count": len(body.split()),
    }


def _fallback_documents() -> list[dict[str, Any]]:
    """Return fresh mock documents so consumers always receive a stable shape."""
    return [
        {
            "doc_id": -1,
            "title": "Service temporarily unavailable",
            "content": "Live posts could not be retrieved. Please try again later.",
            "word_count": 10,
        },
        {
            "doc_id": -2,
            "title": "Offline sample document",
            "content": "This mock document keeps downstream processing available offline.",
            "word_count": 8,
        },
    ]


def fetch_posts(api_url: str | None = None) -> list[dict[str, Any]]:
    """Fetch, validate, and return up to five transformed posts.

    The endpoint may be supplied directly or through ``POSTS_API_URL``. Any
    request or payload failure is logged and returns two clearly labeled mock
    documents, allowing downstream code to continue without real API data.
    """
    url = api_url or os.getenv("POSTS_API_URL", DEFAULT_API_URL)
    if not isinstance(url, str) or not url.strip():
        LOGGER.warning("API request failed: URL must be non-empty; using mock fallback")
        return _fallback_documents()

    LOGGER.info("Starting API request: %s", url)
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        LOGGER.warning("API request timed out for %s: %s; using mock fallback", url, exc)
        return _fallback_documents()
    except requests.ConnectionError as exc:
        LOGGER.warning("API connection failed for %s: %s; using mock fallback", url, exc)
        return _fallback_documents()
    except requests.HTTPError as exc:
        LOGGER.warning("API returned an HTTP error for %s: %s; using mock fallback", url, exc)
        return _fallback_documents()
    except (requests.RequestException, ValueError) as exc:
        LOGGER.warning("API request or JSON parsing failed for %s: %s; using mock fallback", url, exc)
        return _fallback_documents()

    if not isinstance(payload, list):
        LOGGER.warning("API validation failed: expected a list; using mock fallback")
        return _fallback_documents()
    if not all(isinstance(item, dict) for item in payload):
        LOGGER.warning("API validation failed: every post must be an object; using mock fallback")
        return _fallback_documents()

    try:
        documents = [_transform_post(post) for post in payload[:POST_LIMIT]]
    except ValueError as exc:
        LOGGER.warning("API post validation failed: %s; using mock fallback", exc)
        return _fallback_documents()

    LOGGER.info("API request succeeded: fetched %d post document(s)", len(documents))
    return documents


def configure_logging() -> None:
    """Configure timestamped, leveled logging for command-line execution."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> None:
    """Fetch transformed posts and print them as JSON."""
    configure_logging()
    print(json.dumps(fetch_posts(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
