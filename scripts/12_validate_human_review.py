from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SHEET_PATH = ROOT / "data" / "v2" / "v2_manual_review_sheet.csv"
OUT_DIR = ROOT / "outputs" / "v2" / "tables"
NOTE_PATH = ROOT / "paper" / "notes" / "v2_human_review_audit.md"

ALLOWED = {
    "human_relevance": {"yes", "partial", "no"},
    "human_primary_theme": {
        "filtering_and_censorship",
        "update_related_grief",
        "loss_of_intimacy_or_personality",
        "memory_and_continuity",
        "migration_or_platform_switching",
        "workaround_discussion",
        "neutral_or_supportive_safety",
        "not_relevant",
    },
    "human_emotion": {
        "frustration",
        "sadness",
        "grief",
        "betrayal",
        "anger",
        "concern",
        "confusion",
        "hope",
        "neutral",
        "unclear",
    },
    "human_causal_link": {
        "explicit_causal",
        "temporal_association",
        "co_occurrence_only",
        "unclear",
    },
    "human_quote_ok": {"yes", "no", "context_needed"},
}


def count_dict(series: pd.Series) -> dict[str, int]:
    return {str(k): int(v) for k, v in series.value_counts(dropna=False).items()}


def crosstab(left: pd.Series, right: pd.Series) -> pd.DataFrame:
    return pd.crosstab(left, right, dropna=False)


def make_flags(df: pd.DataFrame) -> pd.DataFrame:
    flags = []

    for column, allowed_values in ALLOWED.items():
        invalid = df.loc[~df[column].isin(allowed_values), ["review_index", "record_id", column]]
        for _, row in invalid.iterrows():
            flags.append(
                {
                    "severity": "error",
                    "rule": f"invalid_{column}",
                    "review_index": row["review_index"],
                    "record_id": row["record_id"],
                    "detail": str(row[column]),
                }
            )

    checks = [
        (
            "no_record_should_be_not_relevant",
            df[(df["human_relevance"] == "no") & (df["human_primary_theme"] != "not_relevant")],
            "human_relevance=no but primary theme is not not_relevant",
        ),
        (
            "not_relevant_theme_should_be_no",
            df[(df["human_primary_theme"] == "not_relevant") & (df["human_relevance"] != "no")],
            "primary theme is not_relevant but relevance is not no",
        ),
        (
            "no_record_should_not_have_quote_yes",
            df[(df["human_relevance"] == "no") & (df["human_quote_ok"] == "yes")],
            "human_relevance=no but quote_ok=yes",
        ),
        (
            "explicit_causal_should_be_relevant",
            df[
                (df["human_causal_link"] == "explicit_causal")
                & ((df["human_relevance"] == "no") | (df["human_primary_theme"] == "not_relevant"))
            ],
            "explicit causal label attached to an irrelevant record",
        ),
    ]
    for rule, subset, detail in checks:
        for _, row in subset.iterrows():
            flags.append(
                {
                    "severity": "error",
                    "rule": rule,
                    "review_index": row["review_index"],
                    "record_id": row["record_id"],
                    "detail": detail,
                }
            )

    duplicated_titles = df.loc[
        df["title"].duplicated(keep=False),
        ["review_index", "record_id", "subreddit", "title", "human_relevance", "human_primary_theme"],
    ].sort_values("title")
    for _, row in duplicated_titles.iterrows():
        flags.append(
            {
                "severity": "note",
                "rule": "duplicate_title",
                "review_index": row["review_index"],
                "record_id": row["record_id"],
                "detail": f"{row['subreddit']}: {row['title']}",
            }
        )

    context_needed = df.loc[
        df["human_quote_ok"] == "context_needed",
        ["review_index", "record_id", "human_relevance", "human_primary_theme", "title"],
    ]
    for _, row in context_needed.iterrows():
        flags.append(
            {
                "severity": "note",
                "rule": "quote_context_needed",
                "review_index": row["review_index"],
                "record_id": row["record_id"],
                "detail": f"{row['human_relevance']} / {row['human_primary_theme']}: {row['title']}",
            }
        )

    return pd.DataFrame(flags)


def write_markdown(summary: dict, flags: pd.DataFrame) -> None:
    duplicate_notes = flags[flags["rule"] == "duplicate_title"]
    error_count = int((flags["severity"] == "error").sum())
    context_count = int((flags["rule"] == "quote_context_needed").sum())

    lines = [
        "# V2 Human Review Audit",
        "",
        f"Generated at UTC: `{summary['generated_at_utc']}`.",
        "",
        "## Main Counts",
        "",
        f"- Reviewed rows: {summary['rows']}",
        f"- Relevance: {summary['human_relevance']}",
        f"- Primary themes: {summary['human_primary_theme']}",
        f"- Causal links: {summary['human_causal_link']}",
        f"- Quote usability: {summary['human_quote_ok']}",
        "",
        "## Validation",
        "",
        f"- Hard validation errors: {error_count}",
        f"- Context-needed quote records: {context_count}",
        f"- Duplicate-title notes: {len(duplicate_notes)}",
        "",
        "## Interpretation",
        "",
        "The reviewed sample is usable for the next analysis step. It shows that the first-pass high-score and LLM-assisted pipeline generated many useful records, but also a large false-positive or weak-relevance set. Final paper claims should therefore distinguish explicitly causal cases from temporal association and co-occurrence-only cases.",
        "",
        "The strongest quote anchors should come from rows with `human_relevance=yes`, `human_causal_link=explicit_causal`, and `human_quote_ok=yes`.",
    ]
    NOTE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    NOTE_PATH.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(SHEET_PATH, dtype=str, keep_default_na=False)
    flags = make_flags(df)

    by_reason = crosstab(df["review_reason"], df["human_relevance"])
    causal_by_relevance = crosstab(df["human_relevance"], df["human_causal_link"])
    quote_by_relevance = crosstab(df["human_relevance"], df["human_quote_ok"])
    llm_vs_human = crosstab(df["llm_is_relevant"], df["human_relevance"])

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": str(SHEET_PATH.relative_to(ROOT)),
        "rows": int(len(df)),
        "human_relevance": count_dict(df["human_relevance"]),
        "human_primary_theme": count_dict(df["human_primary_theme"]),
        "human_emotion": count_dict(df["human_emotion"]),
        "human_causal_link": count_dict(df["human_causal_link"]),
        "human_quote_ok": count_dict(df["human_quote_ok"]),
        "hard_validation_errors": int((flags["severity"] == "error").sum()) if not flags.empty else 0,
        "note_flags": int((flags["severity"] == "note").sum()) if not flags.empty else 0,
        "usable_quote_anchors": int(
            (
                (df["human_relevance"] == "yes")
                & (df["human_causal_link"] == "explicit_causal")
                & (df["human_quote_ok"] == "yes")
            ).sum()
        ),
        "exact_duplicate_record_ids": int(df["record_id"].duplicated().sum()),
        "exact_duplicate_titles": int(df["title"].duplicated(keep=False).sum()),
    }

    with (OUT_DIR / "v2_human_review_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    by_reason.to_csv(OUT_DIR / "v2_human_review_by_reason.csv")
    causal_by_relevance.to_csv(OUT_DIR / "v2_human_review_causal_by_relevance.csv")
    quote_by_relevance.to_csv(OUT_DIR / "v2_human_review_quote_by_relevance.csv")
    llm_vs_human.to_csv(OUT_DIR / "v2_human_review_llm_vs_human.csv")
    flags.to_csv(OUT_DIR / "v2_human_review_flags.csv", index=False)

    usable = df[
        (df["human_relevance"] == "yes")
        & (df["human_causal_link"] == "explicit_causal")
        & (df["human_quote_ok"] == "yes")
    ].copy()
    usable.to_csv(ROOT / "data" / "v2" / "v2_quote_anchor_candidates.csv", index=False)

    write_markdown(summary, flags)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
