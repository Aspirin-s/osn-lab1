"""Prepare report-ready files from DeepSeek LLM labeling output."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
LABELED = ROOT / "data" / "processed" / "final_review_dataset_150_llm_labeled.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
TABLE_DIR = ROOT / "outputs" / "tables"
QUOTE_DIR = ROOT / "outputs" / "quotes"
REPORT_DIR = ROOT / "report"


THEME_LABELS = {
    "filtering_and_censorship": "Filtering and censorship",
    "loss_of_intimacy_or_personality": "Loss of intimacy or personality",
    "memory_and_continuity": "Memory and continuity",
    "update_related_grief": "Update-related grief",
    "migration_or_platform_switching": "Migration or platform switching",
    "workaround_discussion": "Workaround discussion",
    "not_relevant": "Not relevant",
}


def markdown_table(df: pd.DataFrame, columns: list[str]) -> str:
    rows = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in df.iterrows():
        values = []
        for col in columns:
            value = row[col]
            if isinstance(value, float):
                value = f"{value:.3f}"
            values.append(str(value).replace("|", "/"))
        rows.append("| " + " | ".join(values) + " |")
    return "\n".join(rows)


def main() -> None:
    if not LABELED.exists():
        raise FileNotFoundError(f"Missing LLM labeled dataset: {LABELED}")

    df = pd.read_csv(LABELED)
    relevant = df[df["llm_is_relevant"] == True].copy()  # noqa: E712
    relevant = relevant.sort_values(["llm_relevance_score", "llm_confidence", "word_count"], ascending=[False, False, False])

    relevant_path = PROCESSED_DIR / "llm_relevant_dataset.csv"
    relevant_json_path = PROCESSED_DIR / "llm_relevant_dataset.json"
    relevant.to_csv(relevant_path, index=False, encoding="utf-8-sig")
    relevant.to_json(relevant_json_path, orient="records", force_ascii=False, indent=2)

    theme_counts = pd.read_csv(TABLE_DIR / "llm_theme_counts.csv")
    emotion_counts = pd.read_csv(TABLE_DIR / "llm_emotion_counts.csv")
    quote_df = pd.read_csv(QUOTE_DIR / "llm_representative_quotes.csv")

    selected_quotes = quote_df.head(8).copy()
    quote_lines = []
    for _, row in selected_quotes.iterrows():
        quote_lines.append(
            f"- {row['analysis_id']} / r/{row['subreddit']} / "
            f"{THEME_LABELS.get(row['llm_primary_theme'], row['llm_primary_theme'])}: "
            f"\"{row['llm_representative_quote']}\""
        )

    summary = {
        "llm_reviewed_records": int(len(df)),
        "llm_relevant_records": int(len(relevant)),
        "llm_not_relevant_records": int(len(df) - len(relevant)),
        "mean_llm_confidence": float(df["llm_confidence"].mean()),
        "mean_relevant_confidence": float(relevant["llm_confidence"].mean()) if len(relevant) else 0.0,
        "top_themes": theme_counts.to_dict("records"),
        "top_emotions": emotion_counts.to_dict("records"),
    }
    (TABLE_DIR / "llm_report_materials_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    appendix = f"""# LLM-Assisted Labeling Appendix

## Method

The project first used keyword rules to collect and pre-screen Reddit posts. A second review step used the DeepSeek API to judge semantic relevance, assign predefined themes, extract representative quote excerpts, and provide short rationales. The API key was supplied through the `DEEPSEEK_API_KEY` environment variable and was not written into project files.

Model: `deepseek-v4-flash`

Reviewed records: {len(df)}

LLM-relevant records: {len(relevant)}

LLM-not-relevant records: {len(df) - len(relevant)}

Mean confidence: {df['llm_confidence'].mean():.3f}

## Theme Counts

{markdown_table(theme_counts, ['theme', 'records', 'share'])}

## Emotion Counts

{markdown_table(emotion_counts, ['emotion', 'records', 'share'])}

## Representative Quote Candidates

{chr(10).join(quote_lines)}

## Recommended Report Wording

After rule-based pre-screening, I used LLM-assisted labeling to review the selected sample. The LLM was constrained to predefined themes and returned structured JSON labels. The final analysis uses the LLM-relevant subset and should still be manually checked before submission.
"""
    (REPORT_DIR / "llm_labeling_appendix.md").write_text(appendix, encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

