"""Clean and summarize support-ticket text for the take-home assignment."""

from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "data" / "support_tickets.json"
OUTPUT_PATH = BASE_DIR / "data" / "cleaned_tickets.json"
TOP_KEYWORD_LIMIT = 5

STOP_WORDS = frozenset(
    {
        "the",
        "is",
        "on",
        "and",
        "do",
        "i",
        "my",
        "to",
        "from",
        "or",
        "can",
        "how",
        "what",
        "after",
        "a",
        "an",
        "in",
        "of",
        "for",
        "with",
        "get",
    }
)
WORD_PATTERN = re.compile(r"[^\W_]+", flags=re.UNICODE)


class _TextExtractor(HTMLParser):
    """Collect visible text while excluding HTML tags and comments."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        """Return parser data with whitespace normalized in one expression."""
        return " ".join(" ".join(self.parts).split())


def _remove_html(text: str) -> str:
    """Remove markup and normalize the remaining whitespace."""
    parser = _TextExtractor()
    parser.feed(text)
    parser.close()
    return parser.text()


def clean_tickets(tickets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate tickets by ID and retain only non-empty string queries.

    Records are copied so cleaning does not mutate caller-owned dictionaries.
    A ticket's first occurrence determines whether later duplicates are retained.
    """
    if not isinstance(tickets, list):
        raise TypeError("tickets must be a list")

    cleaned: list[dict[str, Any]] = []
    seen_ticket_ids: set[Any] = set()

    for ticket in tickets:
        if not isinstance(ticket, dict):
            raise TypeError("each ticket must be a dictionary")

        ticket_id = ticket.get("ticket_id")
        try:
            if ticket_id in seen_ticket_ids:
                continue
            seen_ticket_ids.add(ticket_id)
        except TypeError as exc:
            raise TypeError("ticket_id must be hashable") from exc

        query = ticket.get("query")
        if not isinstance(query, str):
            continue

        normalized_query = _remove_html(query.strip())
        if not normalized_query:
            continue

        cleaned_ticket = dict(ticket)
        cleaned_ticket["query"] = normalized_query
        cleaned.append(cleaned_ticket)

    return cleaned


def preprocess_text(text: str) -> list[str]:
    """Lowercase and tokenize alphanumeric words, excluding defined stop words.

    No stemmer or lemmatizer is enabled: retaining original word forms avoids
    opaque suffix changes and keeps this compact baseline easy to explain.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return [word for word in WORD_PATTERN.findall(text.lower()) if word not in STOP_WORDS]


def _write_json_atomic(path: Path, records: list[dict[str, Any]]) -> None:
    """Write UTF-8 JSON atomically so an interrupted write leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(f"{path.suffix}.tmp")
    try:
        with temporary_path.open("w", encoding="utf-8") as output_file:
            json.dump(records, output_file, ensure_ascii=False, indent=2)
            output_file.write("\n")
        temporary_path.replace(path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def analyze_tickets(cleaned_tickets: list[dict[str, Any]]) -> dict[str, Any]:
    """Count categories and keywords, persist tokenized records, and return stats."""
    if not isinstance(cleaned_tickets, list):
        raise TypeError("cleaned_tickets must be a list")

    category_counts: Counter[str] = Counter()
    keyword_counts: Counter[str] = Counter()
    tokenized_records: list[dict[str, Any]] = []

    for ticket in cleaned_tickets:
        if not isinstance(ticket, dict):
            raise TypeError("each cleaned ticket must be a dictionary")

        category = ticket.get("category")
        query = ticket.get("query")
        if not isinstance(category, str) or not isinstance(query, str):
            raise ValueError("cleaned tickets require string category and query values")

        tokens = preprocess_text(query)
        category_counts[category] += 1
        keyword_counts.update(tokens)

        tokenized_record = dict(ticket)
        tokenized_record["tokens"] = tokens
        tokenized_records.append(tokenized_record)

    ranked_keywords = sorted(keyword_counts.items(), key=lambda item: (-item[1], item[0]))
    top_keywords = ranked_keywords[:TOP_KEYWORD_LIMIT]

    print(f"Top {TOP_KEYWORD_LIMIT} keywords:")
    for rank, (keyword, count) in enumerate(top_keywords, start=1):
        print(f"{rank}. {keyword}: {count}")

    _write_json_atomic(OUTPUT_PATH, tokenized_records)
    return {
        "category_counts": dict(sorted(category_counts.items())),
        "top_keywords": [{"keyword": word, "count": count} for word, count in top_keywords],
    }


def _load_tickets(path: Path) -> list[dict[str, Any]]:
    """Load and validate the support-ticket JSON document."""
    with path.open("r", encoding="utf-8") as input_file:
        payload = json.load(input_file)
    if not isinstance(payload, list):
        raise ValueError("support ticket input must be a JSON list")
    return payload


def main() -> None:
    """Run the ticket-cleaning workflow and print its aggregate results."""
    tickets = _load_tickets(INPUT_PATH)
    cleaned_tickets = clean_tickets(tickets)
    analysis = analyze_tickets(cleaned_tickets)
    print("Category counts:", json.dumps(analysis["category_counts"], sort_keys=True))


if __name__ == "__main__":
    main()
