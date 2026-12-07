#!/usr/bin/env python3
"""Retrieve current abstracts and compare digests without saving their text."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
FIELDS = ("record_key", "status", "provider", "expected_sha256",
          "observed_sha256", "expected_filter_hit", "observed_filter_hit",
          "failed_requests")


def download(url, headers):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=25) as response:
                return json.load(response), False
        except HTTPError as error:
            if error.code == 404:
                return {}, False
            if error.code not in {429, 500, 502, 503, 504}:
                return {}, True
        except (URLError, TimeoutError, ValueError):
            pass
        if attempt < 2:
            time.sleep(2 ** attempt)
    return {}, True


def openalex_text(payload):
    index = payload.get("abstract_inverted_index") or {}
    return " ".join(word for _, word in sorted(
        (position, word) for word, positions in index.items() for position in positions
    ))


def retrieve(record, key, email):
    agent = "LAK27-abstract-check/1.0"
    if email:
        agent += f" (mailto:{email})"
    headers = {"User-Agent": agent, "Accept": "application/json"}
    doi = record["doi"]
    work_id = record["openalex_id"].rsplit("/", 1)[-1]
    work = work_id if re.fullmatch(r"W[0-9]+", work_id) else f"https://doi.org/{doi}"
    if doi or re.fullmatch(r"W[0-9]+", work_id):
        auth = {"Authorization": f"Bearer {key}"} if key else {}
        url = f"https://api.openalex.org/works/{quote(work, safe=':/')}?select=abstract_inverted_index"
        payload, failed = download(url, headers | auth)
        yield "openalex", openalex_text(payload), failed
    if doi:
        query = "?" + urlencode({"mailto": email}) if email else ""
        payload, failed = download(f"https://api.crossref.org/works/{quote(doi, safe='/')}{query}", headers)
        markup = (payload.get("message") or {}).get("abstract") or ""
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()
        yield "crossref", text, failed


def compare(record, candidates, pattern):
    expected = record["abstract_sha256"]
    result = dict(record_key=record["record_key"], expected_sha256=expected,
                  expected_filter_hit=record["filter_hit"], status="missing")
    failures = []
    observed = None
    for provider, text, failed in candidates:
        if failed:
            failures.append(provider)
        if not text.strip():
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        hit = int(bool(pattern.search(f"{record['title']} {text}")))
        candidate = dict(provider=provider, observed_sha256=digest, observed_filter_hit=hit)
        if digest == expected:
            observed = candidate
            result["status"] = "match" if str(hit) == record["filter_hit"] else "filter_mismatch"
            break
        if observed is None:
            observed = candidate
    if result["status"] == "missing":
        if observed:
            result["status"] = "different"
        elif failures:
            result["status"] = "request_error"
        elif record["abstract_present"] == "0":
            result["status"] = "missing_as_archived"
    result.update(observed or {})
    result["failed_requests"] = "|".join(failures)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output CSV for checksums and statuses only")
    parser.add_argument("--limit", type=int, help="Check only the first N manifest rows")
    parser.add_argument("--mailto", help="Optional provider contact email")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    manifest = HERE / "records.csv"
    if args.out.resolve() in {manifest.resolve(), (HERE / "filter_spec.json").resolve()}:
        parser.error("--out must not overwrite an input file")
    spec = json.loads((HERE / "filter_spec.json").read_text(encoding="utf-8"))
    pattern = re.compile("|".join(spec["regex_terms"]), re.I if spec["case_insensitive"] else 0)
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not key:
        print("OPENALEX_API_KEY is unset; anonymous OpenAlex limits may apply.", file=sys.stderr)
    with manifest.open(newline="", encoding="utf-8") as file:
        records = list(csv.DictReader(file))[:args.limit]
    counts = Counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        for record in records:
            result = compare(record, retrieve(record, key, args.mailto), pattern)
            writer.writerow(result)
            counts[result["status"]] += 1
    print(json.dumps({"records_checked": len(records), "statuses": dict(sorted(counts.items()))}))
    return int(any(status not in {"match", "missing_as_archived"} for status in counts))


if __name__ == "__main__":
    sys.exit(main())
