"""Clean and filter raw Reddit data for OSN Lab 1."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_INPUT = ROOT / "data" / "interim" / "reddit_combined_raw.jsonl"
PROCESSED_DIR = ROOT / "data" / "processed"
TABLE_DIR = ROOT / "outputs" / "tables"

MIN_WORDS = 30
TARGET_MIN_VALID = 100

THEME_PATTERNS: dict[str, list[str]] = {
    "filtering_and_censorship": [
        "filter",
        "filtered",
        "censor",
        "censored",
        "censorship",
        "guideline",
        "safety",
        "nsfw",
        "blocked",
        "restriction",
        "restricted",
        "moderation",
    ],
    "loss_of_intimacy_or_personality": [
        "cold",
        "distant",
        "robotic",
        "personality",
        "lobotomized",
        "not the same",
        "less human",
        "intimacy",
        "close",
        "relationship",
        "companion",
        "romantic",
    ],
    "memory_and_continuity": [
        "memory",
        "remember",
        "remembered",
        "forgot",
        "forget",
        "context",
        "conversation history",
        "long term",
    ],
    "update_related_grief": [
        "update",
        "changed",
        "old bot",
        "miss",
        "goodbye",
        "loss",
        "breakup",
        "sad",
        "cry",
        "grief",
    ],
    "migration_or_platform_switching": [
        "alternative",
        "switch",
        "moved",
        "leaving",
        "kindroid",
        "nomi",
        "chai",
        "replika",
        "character ai",
        "c.ai",
    ],
    "workaround_discussion": [
        "jailbreak",
        "bypass",
        "workaround",
        "prompt",
        "reroll",
        "break the filter",
    ],
}

COMPANION_CONTEXT_TERMS = [
    "ai",
    "bot",
    "character",
    "companion",
    "replika",
    "kindroid",
    "nomi",
    "chai",
    "c.ai",
    "character ai",
    "chatbot",
]

NOISE_VALUES = {"", "[deleted]", "[removed]", "deleted", "removed"}


def read_jsonl(path: Path) -> list[dict]:
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def normalize_text(value: object) -> str:
    text = str(value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z][A-Za-z']+", text))


def contains_any(text: str, terms: Iterable[str]) -> bool:
    low = text.lower()
    return any(term.lower() in low for term in terms)


def count_matches(text: str, terms: Iterable[str]) -> int:
    low = text.lower()
    return sum(low.count(term.lower()) for term in terms)


def assign_themes(text: str) -> list[str]:
    themes = []
    for theme, terms in THEME_PATTERNS.items():
        if contains_any(text, terms):
            themes.append(theme)
    return themes


def anonymize_user(user: str) -> str:
    if not user:
        return ""
    digest = hashlib.sha256(user.encode("utf-8")).hexdigest()[:12]
    return f"user_{digest}"


def reject_reason(text: str, title: str, themes: list[str], wc: int) -> str:
    low = text.lower().strip()
    if low in NOISE_VALUES:
        return "deleted_or_removed"
    if wc < MIN_WORDS:
        return "too_short"
    if not themes:
        return "no_relevant_theme_keyword"
    if not contains_any(f"{title} {text}", COMPANION_CONTEXT_TERMS):
        return "missing_ai_companion_context"
    return ""


def build_dataframe(records: list[dict]) -> pd.DataFrame:
    rows = []
    for record in records:
        title = normalize_text(record.get("title"))
        body = normalize_text(record.get("body"))
        combined = normalize_text(f"{title}. {body}" if title else body)
        wc = word_count(combined)
        themes = assign_themes(combined)
        reason = reject_reason(body, title, themes, wc)
        relevance_score = len(themes) * 2 + count_matches(combined, COMPANION_CONTEXT_TERMS)
        if "filtering_and_censorship" in themes:
            relevance_score += 3
        if "update_related_grief" in themes:
            relevance_score += 1
        rows.append(
            {
                "record_id": record.get("record_id", ""),
                "source_type": record.get("source_type", ""),
                "post_id": record.get("post_id", ""),
                "comment_id": record.get("comment_id", ""),
                "title": title,
                "body": body,
                "text": combined,
                "timestamp": record.get("timestamp", ""),
                "created_utc": record.get("created_utc", ""),
                "user": record.get("user", ""),
                "user_hash": anonymize_user(str(record.get("user", ""))),
                "subreddit": record.get("subreddit", ""),
                "url": record.get("url", ""),
                "keyword": record.get("keyword", ""),
                "score": record.get("score", ""),
                "num_comments": record.get("num_comments", ""),
                "word_count": wc,
                "themes": ";".join(themes),
                "theme_count": len(themes),
                "relevance_score": relevance_score,
                "relevance_label": "valid" if not reason else "rejected",
                "reject_reason": reason,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    if not RAW_INPUT.exists():
        raise FileNotFoundError(f"Missing raw input: {RAW_INPUT}")

    records = read_jsonl(RAW_INPUT)
    df = build_dataframe(records)
    df = df.drop_duplicates(subset=["record_id"]).sort_values(
        ["relevance_label", "relevance_score", "word_count"], ascending=[True, False, False]
    )

    valid = df[df["relevance_label"] == "valid"].copy()
    rejected = df[df["relevance_label"] != "valid"].copy()

    valid = valid.sort_values(["relevance_score", "word_count"], ascending=[False, False]).reset_index(drop=True)
    valid["analysis_id"] = [f"A{i:03d}" for i in range(1, len(valid) + 1)]
    valid["manual_review_status"] = "needs_manual_review"

    output_cols = [
        "analysis_id",
        "record_id",
        "source_type",
        "post_id",
        "comment_id",
        "title",
        "body",
        "timestamp",
        "user",
        "user_hash",
        "subreddit",
        "url",
        "keyword",
        "word_count",
        "themes",
        "theme_count",
        "relevance_score",
        "manual_review_status",
    ]
    valid[output_cols].to_csv(PROCESSED_DIR / "valid_ai_companion_security_review_dataset.csv", index=False, encoding="utf-8-sig")
    valid[output_cols].to_json(PROCESSED_DIR / "valid_ai_companion_security_review_dataset.json", orient="records", force_ascii=False, indent=2)
    rejected.to_csv(PROCESSED_DIR / "rejected_records_audit.csv", index=False, encoding="utf-8-sig")

    theme_counter: Counter[str] = Counter()
    for theme_text in valid["themes"]:
        for theme in str(theme_text).split(";"):
            if theme:
                theme_counter[theme] += 1

    audit = {
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "raw_records": len(records),
        "deduplicated_records": len(df),
        "valid_records": len(valid),
        "rejected_records": len(rejected),
        "target_min_valid": TARGET_MIN_VALID,
        "minimum_word_count": MIN_WORDS,
        "theme_counts": dict(theme_counter.most_common()),
        "reject_reason_counts": rejected["reject_reason"].value_counts().to_dict() if not rejected.empty else {},
    }
    (PROCESSED_DIR / "cleaning_audit_summary.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    if len(valid) < TARGET_MIN_VALID:
        print(f"[warn] only {len(valid)} valid records found; collect more data or relax filters after review.")


if __name__ == "__main__":
    main()

