"""Collect Reddit posts and comments for OSN Lab 1.

The default collector uses Project Arctic Shift's public REST API. It searches
target AI companion subreddits with safety-review and update-related keywords,
then writes raw JSONL files plus a normalized combined file.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlencode

import requests


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"


@dataclass(frozen=True)
class SearchTask:
    source_type: str
    subreddit: str
    keyword: str


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)


def request_json(session: requests.Session, url: str, params: dict[str, Any], retries: int = 3) -> Any:
    last_error: Exception | None = None
    timeout = int(params.pop("_timeout", 20))
    for attempt in range(1, retries + 1):
        try:
            response = session.get(url, params=params, timeout=timeout)
            if response.status_code >= 400:
                print(f"[warn] response body: {response.text[:500]}")
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # pragma: no cover - network behavior
            last_error = exc
            sleep_for = 1.5 * attempt
            print(f"[warn] request failed on attempt {attempt}/{retries}: {exc}")
            time.sleep(sleep_for)
    raise RuntimeError(f"request failed after {retries} retries: {last_error}")


def extract_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("data", "results", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def utc_to_iso(value: Any) -> str:
    try:
        timestamp = int(value)
    except (TypeError, ValueError):
        return ""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def normalize_post(item: dict[str, Any], keyword: str) -> dict[str, Any]:
    post_id = str(item.get("id", "")).strip()
    permalink = item.get("permalink") or ""
    url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else item.get("url", "")
    return {
        "record_id": f"post_{post_id}",
        "source_type": "post",
        "post_id": post_id,
        "comment_id": "",
        "title": item.get("title") or "",
        "body": item.get("selftext") or "",
        "timestamp": utc_to_iso(item.get("created_utc")),
        "created_utc": item.get("created_utc"),
        "user": item.get("author") or "",
        "subreddit": item.get("subreddit") or "",
        "url": url,
        "keyword": keyword,
        "score": item.get("score"),
        "num_comments": item.get("num_comments"),
        "raw": item,
    }


def normalize_comment(item: dict[str, Any], keyword: str) -> dict[str, Any]:
    comment_id = str(item.get("id", "")).strip()
    link_id = str(item.get("link_id", "")).replace("t3_", "")
    url = f"https://www.reddit.com/comments/{link_id}/_/{comment_id}/" if link_id and comment_id else ""
    return {
        "record_id": f"comment_{comment_id}",
        "source_type": "comment",
        "post_id": link_id,
        "comment_id": comment_id,
        "title": "",
        "body": item.get("body") or "",
        "timestamp": utc_to_iso(item.get("created_utc")),
        "created_utc": item.get("created_utc"),
        "user": item.get("author") or "",
        "subreddit": item.get("subreddit") or "",
        "url": url,
        "keyword": keyword,
        "score": item.get("score"),
        "num_comments": "",
        "raw": item,
    }


def iter_tasks(config: dict[str, Any]) -> Iterable[SearchTask]:
    source_types = set(config.get("source_types", ["post", "comment"]))
    for subreddit in config["subreddits"]:
        for keyword in config["keywords"]:
            if "post" in source_types:
                yield SearchTask("post", subreddit, keyword)
            if "comment" in source_types:
                yield SearchTask("comment", subreddit, keyword)


def collect_task(session: requests.Session, config: dict[str, Any], task: SearchTask) -> list[dict[str, Any]]:
    base = config.get("api_base_url", "https://arctic-shift.photon-reddit.com").rstrip("/")
    common = {
        "subreddit": task.subreddit,
        "after": config.get("after"),
        "before": config.get("before"),
        "limit": config.get("limit_per_query", 100),
        "sort": "desc",
        "_timeout": config.get("request_timeout_seconds", 20),
    }
    if task.source_type == "post":
        endpoint = f"{base}/api/posts/search"
        params = {
            **common,
            "query": task.keyword,
        }
        payload = request_json(session, endpoint, params)
        return [normalize_post(item, task.keyword) for item in extract_items(payload)]

    endpoint = f"{base}/api/comments/search"
    params = {
        **common,
        "body": task.keyword,
    }
    params["limit"] = min(int(config.get("comment_limit_per_query", 25)), int(common["limit"]))
    payload = request_json(session, endpoint, params)
    return [normalize_comment(item, task.keyword) for item in extract_items(payload)]


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / "config.example.json"), help="Path to collection config JSON")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    ensure_dirs()

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "zju-osn-lab1-ai-companion-research/1.0 (course project; public archive API)"
        }
    )

    all_records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen: set[str] = set()
    post_records: list[dict[str, Any]] = []
    comment_records: list[dict[str, Any]] = []

    tasks = list(iter_tasks(config))
    for index, task in enumerate(tasks, start=1):
        print(f"[{index:03d}/{len(tasks):03d}] {task.source_type}: r/{task.subreddit} keyword={task.keyword!r}")
        try:
            records = collect_task(session, config, task)
        except Exception as exc:
            print(f"    [error] skipped task: {exc}")
            errors.append(
                {
                    "source_type": task.source_type,
                    "subreddit": task.subreddit,
                    "keyword": task.keyword,
                    "error": str(exc),
                }
            )
            time.sleep(float(config.get("request_delay_seconds", 0.35)))
            continue
        print(f"    fetched {len(records)} records")
        for record in records:
            key = record["record_id"]
            if not key or key in seen:
                continue
            seen.add(key)
            all_records.append(record)
            if record["source_type"] == "post":
                post_records.append(record)
            else:
                comment_records.append(record)
        time.sleep(float(config.get("request_delay_seconds", 0.35)))

    write_jsonl(RAW_DIR / "reddit_raw_posts.jsonl", post_records)
    write_jsonl(RAW_DIR / "reddit_raw_comments.jsonl", comment_records)
    write_jsonl(INTERIM_DIR / "reddit_combined_raw.jsonl", all_records)

    summary = {
        "collected_at": datetime.now(tz=timezone.utc).isoformat(),
        "config": config,
        "total_unique_records": len(all_records),
        "post_records": len(post_records),
        "comment_records": len(comment_records),
        "failed_tasks": len(errors),
        "errors": errors,
    }
    (INTERIM_DIR / "collection_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
