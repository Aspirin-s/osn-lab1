"""Analyze the cleaned Reddit dataset for OSN Lab 1."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "processed" / "valid_ai_companion_security_review_dataset.csv"
TABLE_DIR = ROOT / "outputs" / "tables"
QUOTE_DIR = ROOT / "outputs" / "quotes"
REPORT_DIR = ROOT / "report"

KEYWORD_TERMS = [
    "filter",
    "censor",
    "safety",
    "guideline",
    "nsfw",
    "update",
    "changed",
    "memory",
    "forgot",
    "cold",
    "distant",
    "personality",
    "relationship",
    "companion",
    "alternative",
    "switch",
    "jailbreak",
    "bypass",
]


def split_themes(value: object) -> list[str]:
    return [x for x in str(value or "").split(";") if x]


def short_quote(text: str, max_chars: int = 320) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut + "..."


def count_terms(texts: pd.Series) -> pd.DataFrame:
    counter: Counter[str] = Counter()
    joined = "\n".join(texts.fillna("").astype(str)).lower()
    for term in KEYWORD_TERMS:
        counter[term] = joined.count(term)
    rows = [{"keyword": key, "count": value} for key, value in counter.most_common() if value > 0]
    return pd.DataFrame(rows)


def write_table(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8-sig")


def make_theme_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in df.iterrows():
        for theme in split_themes(row["themes"]):
            rows.append({"theme": theme, "analysis_id": row["analysis_id"], "subreddit": row["subreddit"]})
    theme_df = pd.DataFrame(rows)
    if theme_df.empty:
        return pd.DataFrame(columns=["theme", "records", "share"])
    counts = theme_df.groupby("theme").size().reset_index(name="records").sort_values("records", ascending=False)
    counts["share"] = counts["records"] / len(df)
    return counts


def choose_representative_quotes(df: pd.DataFrame, max_per_theme: int = 2) -> pd.DataFrame:
    rows = []
    for theme in sorted({theme for value in df["themes"] for theme in split_themes(value)}):
        subset = df[df["themes"].fillna("").str.contains(theme, regex=False)].copy()
        subset = subset.sort_values(["relevance_score", "word_count"], ascending=[False, False]).head(max_per_theme)
        for _, row in subset.iterrows():
            rows.append(
                {
                    "theme": theme,
                    "analysis_id": row["analysis_id"],
                    "subreddit": row["subreddit"],
                    "source_type": row["source_type"],
                    "user_hash": row["user_hash"],
                    "timestamp": row["timestamp"],
                    "quote": short_quote(row["body"] or row["title"]),
                    "url": row["url"],
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    QUOTE_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATASET.exists():
        raise FileNotFoundError(f"Missing processed dataset: {DATASET}")

    df = pd.read_csv(DATASET)
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["month"] = df["timestamp_dt"].dt.to_period("M").astype(str)

    by_subreddit = df.groupby("subreddit").size().reset_index(name="records").sort_values("records", ascending=False)
    by_source = df.groupby("source_type").size().reset_index(name="records").sort_values("records", ascending=False)
    by_month = df.groupby("month").size().reset_index(name="records").sort_values("month")
    theme_counts = make_theme_table(df)
    keyword_counts = count_terms(df["title"].fillna("") + " " + df["body"].fillna(""))
    word_stats = df["word_count"].describe().reset_index()
    word_stats.columns = ["metric", "value"]

    write_table(by_subreddit, TABLE_DIR / "records_by_subreddit.csv")
    write_table(by_source, TABLE_DIR / "records_by_source_type.csv")
    write_table(by_month, TABLE_DIR / "records_by_month.csv")
    write_table(theme_counts, TABLE_DIR / "theme_counts.csv")
    write_table(keyword_counts, TABLE_DIR / "keyword_counts.csv")
    write_table(word_stats, TABLE_DIR / "word_count_stats.csv")

    quotes = choose_representative_quotes(df)
    write_table(quotes, QUOTE_DIR / "representative_quotes.csv")
    quote_md = ["# Representative Quotes", ""]
    for _, row in quotes.iterrows():
        quote_md.append(f"## {row['theme']} - {row['analysis_id']}")
        quote_md.append("")
        quote_md.append(f"- Subreddit: r/{row['subreddit']}")
        quote_md.append(f"- Source: {row['source_type']}")
        quote_md.append(f"- User: {row['user_hash']}")
        quote_md.append(f"- URL: {row['url']}")
        quote_md.append("")
        quote_md.append(f"> {row['quote']}")
        quote_md.append("")
    (QUOTE_DIR / "representative_quotes.md").write_text("\n".join(quote_md), encoding="utf-8")

    summary = {
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "valid_records": len(df),
        "subreddits": by_subreddit.to_dict("records"),
        "source_types": by_source.to_dict("records"),
        "themes": theme_counts.to_dict("records"),
        "top_keywords": keyword_counts.head(15).to_dict("records"),
        "word_count_mean": float(df["word_count"].mean()),
        "word_count_median": float(df["word_count"].median()),
    }
    (TABLE_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    report_seed = f"""# Lab 1 Report Draft

## Summary

This study investigates how security review, filtering, and product updates influence Reddit users' interactions with AI companions. The current dataset contains {len(df)} valid Reddit posts or comments collected from AI companion related communities.

## Background

AI companion platforms allow users to build continuing emotional and conversational relationships with virtual characters. Reddit communities such as r/CharacterAI and r/replika provide public discussions where users describe changes in perceived intimacy, memory, personality, and safety restrictions.

## Data Collection Methodology

The dataset was collected from public Reddit archive search endpoints by querying selected AI companion subreddits with filtering, safety review, update, memory, and relationship-related keywords.

## Dataset Description

- Valid records: {len(df)}
- Subreddits covered: {', '.join(by_subreddit['subreddit'].astype(str).tolist())}
- Median word count: {df['word_count'].median():.1f}

## Data Analysis

The analysis combines descriptive statistics with thematic analysis. Records were tagged with rule-assisted initial labels, then should be manually reviewed before final submission.

## Findings

Initial theme counts are saved in `outputs/tables/theme_counts.csv`. Representative quotes are saved in `outputs/quotes/representative_quotes.md`.

## Miscellaneous

The main methodological challenge is balancing reproducible keyword-based retrieval with manual relevance checking. Final submission should include a short explanation of inclusion and exclusion criteria.
"""
    (REPORT_DIR / "lab1_report.md").write_text(report_seed, encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

