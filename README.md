# NLP_RAG Take-Home Assignment

A compact Python submission covering deterministic support-ticket NLP cleanup and a validated HTTP API client.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Run Part 1

```bash
python3 task1_nlp_cleaner.py
```

The script reads `data/support_tickets.json`, prints category counts and the Top 5 keywords, and writes `data/cleaned_tickets.json`.

Expected cleaned category counts are IT: 3, HR: 2, and Finance: 1. The duplicate and invalid-query records are excluded.

## Run Part 2

```bash
python3 task2_api_client.py
```

The API base is `https://jsonplaceholder.typicode.com/posts`. To use a test endpoint without changing code:

```bash
export POSTS_API_URL="http://127.0.0.1:PORT/posts"
python3 task2_api_client.py
```

The client requests with a 10-second timeout, validates the response, transforms the first five posts, and prints JSON. Timeout, connection, HTTP, JSON, and validation failures are logged and return two clearly labeled mock documents so downstream code can continue. The mock documents are fallback availability data, not factual source material for RAG.

## Project layout

- `task1_nlp_cleaner.py` — ticket cleaning, tokenization, aggregation, and atomic output.
- `task2_api_client.py` — configured HTTP request, validation, transformation, and fallback logging.
- `data/support_tickets.json` — exact assignment dataset.
- `data/cleaned_tickets.json` — generated tokenized records (not required as source input).
- `ANSWERS.md` — Part 3 prompt-engineering, RAG, and AI-safety responses.

## Assumptions and challenges

- The assignment dataset is stored exactly as provided, including the duplicate `T-101`, blank query, and `null` query.
- Unicode alphanumeric words are retained. No optional stemming/lemmatization dependency is used because that bonus is unnecessary and simple suffix rules can be misleading.
- Deterministic Top 5 ordering uses frequency descending and then the keyword alphabetically for ties.
- The external API can be unavailable, so the required fallback returns two mock records while preserving the document schema.
- The API and HTML input are untrusted. Responses are type-checked, and HTML is parsed only as text; it is never rendered or executed.

## Git submission

The repository and its `main` branch are configured with a remote. Keep `.venv/`, `.env`, caches, and temporary files out of commits through `.gitignore`. A clean submission should include logical commits describing setup, Part 1, Part 2, and Part 3/documentation work.

To review pending files before committing:

```bash
git status
git diff --stat
```

## Validation

```bash
python3 -m py_compile task1_nlp_cleaner.py task2_api_client.py
python3 task1_nlp_cleaner.py
python3 task2_api_client.py
```

No credentials are required or hardcoded. The API endpoint override is non-secret configuration; secrets for future work should be supplied via environment variables and kept out of source control.