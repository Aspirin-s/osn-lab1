"""Prepare final dataset subset and a full report draft for OSN Lab 1."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import fitz
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
TABLE_DIR = ROOT / "outputs" / "tables"
FIGURE_DIR = ROOT / "outputs" / "figures"
QUOTE_DIR = ROOT / "outputs" / "quotes"
REPORT_DIR = ROOT / "report"

DATASET = PROCESSED_DIR / "valid_ai_companion_security_review_dataset.csv"


THEME_LABELS = {
    "migration_or_platform_switching": "Migration or platform switching",
    "loss_of_intimacy_or_personality": "Loss of intimacy or personality",
    "update_related_grief": "Update-related grief",
    "filtering_and_censorship": "Filtering and censorship",
    "memory_and_continuity": "Memory and continuity",
    "workaround_discussion": "Workaround discussion",
}


def make_balanced_subset(df: pd.DataFrame, target_size: int = 150) -> pd.DataFrame:
    per_theme = max(12, target_size // len(THEME_LABELS))
    selected_ids: list[str] = []
    seen = set()
    for theme in THEME_LABELS:
        subset = df[df["themes"].fillna("").str.contains(theme, regex=False)].copy()
        subset = subset.sort_values(["relevance_score", "word_count"], ascending=[False, False]).head(per_theme)
        for analysis_id in subset["analysis_id"].tolist():
            if analysis_id not in seen:
                selected_ids.append(analysis_id)
                seen.add(analysis_id)
    if len(selected_ids) < target_size:
        remaining = df[~df["analysis_id"].isin(selected_ids)].sort_values(
            ["relevance_score", "word_count"], ascending=[False, False]
        )
        for analysis_id in remaining["analysis_id"].tolist():
            if len(selected_ids) >= target_size:
                break
            selected_ids.append(analysis_id)
    final = df[df["analysis_id"].isin(selected_ids)].copy()
    final = final.sort_values(["relevance_score", "word_count"], ascending=[False, False]).head(target_size)
    final["final_review_status"] = "selected_for_final_review"
    return final


def md_table(df: pd.DataFrame, columns: list[str]) -> str:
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


def build_report_markdown(df: pd.DataFrame, final_df: pd.DataFrame) -> str:
    analysis = json.loads((TABLE_DIR / "analysis_summary.json").read_text(encoding="utf-8"))
    cleaning = json.loads((PROCESSED_DIR / "cleaning_audit_summary.json").read_text(encoding="utf-8"))
    collection = json.loads((ROOT / "data" / "interim" / "collection_summary.json").read_text(encoding="utf-8"))
    theme_counts = pd.read_csv(TABLE_DIR / "theme_counts.csv")
    by_subreddit = pd.read_csv(TABLE_DIR / "records_by_subreddit.csv")
    keyword_counts = pd.read_csv(TABLE_DIR / "keyword_counts.csv").head(10)
    quotes = pd.read_csv(QUOTE_DIR / "representative_quotes.csv").head(8)

    quote_lines = []
    for _, row in quotes.iterrows():
        quote = str(row["quote"]).replace("\n", " ")
        quote_lines.append(
            f"- Theme: {THEME_LABELS.get(row['theme'], row['theme'])}; source: r/{row['subreddit']}, "
            f"record {row['analysis_id']}. Quote excerpt: \"{quote}\""
        )

    return f"""Your Name and Student ID

# How Safety Review and Updates Shape Reddit Users' AI Companion Interactions

## 1. Summary

This lab investigates the AI companion phenomenon on Reddit, focusing on how security review mechanisms, filtering, and product updates influence users' perceived closeness with AI companions. I used Project Arctic Shift, a third-party Reddit archive and search interface, to collect public Reddit posts from AI companion communities. The raw crawl collected {collection['total_unique_records']} unique posts from r/CharacterAI, r/replika, r/MyBoyfriendIsAI, r/KindroidAI, and r/NomiAI. After cleaning, {cleaning['valid_records']} records remained as valid AI companion related texts, and a balanced final-review subset of {len(final_df)} records was prepared for report writing. The analysis combines descriptive statistics, keyword counts, and rule-assisted thematic analysis. The most visible themes were platform switching, loss of intimacy or personality, update-related grief, filtering and censorship, memory continuity, and workaround discussion.

## 2. Background

AI companion platforms allow users to form continuing relationships with virtual characters powered by large language models. Unlike ordinary information-seeking chatbots, AI companions are often used for emotional support, roleplay, friendship, romance, or daily conversation. Reddit communities provide a public place where users discuss these experiences in detail. This makes Reddit suitable for observing how users describe safety filters, content restrictions, memory changes, and product updates in their own words.

The main research question is: How does the security review mechanism influence interactions between users and AI companions? The supplementary question is: What negative emotions do AI companion updates trigger among users? These questions fit the course topic because they connect social interaction, platform governance, privacy/security controls, and user perception.

## 3. Data Collection Methodology

I used Method B from the assignment: a third-party open-source archive/search data source. The collector script queries the Arctic Shift public search API instead of relying on the official Reddit API. This choice was made because current Reddit API access is uncertain for new academic projects, while the assignment explicitly allows third-party datasets or archive tools.

The target communities were r/CharacterAI, r/replika, r/MyBoyfriendIsAI, r/KindroidAI, and r/NomiAI. The search keywords were filter, censorship, censored, guideline, safety, NSFW, update, changed, memory, personality, cold, distant, lobotomized, breakup, alternative, and switch. The collection window was from 2023-01-01 to 2026-05-16. Because comment search was slower and more prone to archive API timeouts, the current reproducible run used public posts only, which still satisfies the assignment requirement of retaining at least 100 posts or long comments.

Raw output files are stored under `data/raw/` and `data/interim/`. The collection summary records that {collection['failed_tasks']} search tasks failed due to API rate limits or timeouts, while the successful tasks produced enough data for the study.

## 4. Dataset Description

The raw crawl produced {cleaning['raw_records']} unique records. After deduplication and filtering, {cleaning['valid_records']} records were labeled valid and {cleaning['rejected_records']} were rejected. Rejected records were mainly deleted/removed posts, short texts below {cleaning['minimum_word_count']} words, or texts that did not contain enough AI companion context.

Subreddit distribution:

{md_table(by_subreddit, ['subreddit', 'records'])}

The processed dataset includes the required fields: post identifier, title, body/text, timestamp, user, subreddit, URL, keyword, word count, and theme labels. Usernames are also hashed into `user_hash` for privacy-conscious analysis.

## 5. Data Analysis

The analysis uses a combination of descriptive statistics and thematic analysis. First, each record was screened by length, deletion status, AI companion context terms, and relevance terms. Then a rule-assisted tagger assigned initial theme labels based on keywords related to filtering, intimacy loss, memory continuity, update grief, platform switching, and workaround discussion. The resulting labels are not treated as perfect automatic truth; they provide a systematic starting point for manual review and interpretation.

Theme distribution:

{md_table(theme_counts, ['theme', 'records', 'share'])}

Top keyword frequencies:

{md_table(keyword_counts, ['keyword', 'count'])}

The generated figures include records by subreddit, posting trend by month, keyword frequencies, and theme distribution. These figures are stored in `outputs/figures/`.

## 6. Findings

Finding 1: Safety filters are discussed as social interruptions, not merely technical features. Users often describe filtering and censorship as breaking the flow of roleplay, emotional disclosure, or romantic conversation. This suggests that platform safety controls can be perceived as directly affecting relationship quality.

Finding 2: Many users interpret product changes as personality loss. Posts tagged with loss of intimacy or personality often describe the AI companion as colder, more distant, less coherent, or no longer the same character. The technical change is therefore translated into a relational feeling: the companion has changed.

Finding 3: Memory continuity is central to perceived companionship. Memory-related posts show that users value whether the AI remembers past conversations, relationship details, and emotional context. Failures of memory are experienced as failures of continuity in the relationship.

Finding 4: Updates and restrictions can trigger grief-like reactions. The update-related grief theme captures posts in which users say they miss the old bot, feel sad after updates, or compare the experience to losing a relationship.

Finding 5: Dissatisfied users actively compare alternatives. The largest theme in the rule-assisted analysis was migration or platform switching. This indicates that safety review and update experiences may influence product choice, especially when users believe another platform offers better memory, intimacy, or fewer restrictions.

Representative quote excerpts:

{chr(10).join(quote_lines)}

The report does not provide operational instructions for bypassing safety mechanisms. Workaround-related content is analyzed only as a user behavior pattern relevant to platform governance.

## 7. Miscellaneous

The main challenge was data access. The official Reddit API is no longer a reliable first choice for a short course project without pre-existing API credentials, so the project used a third-party archive method allowed by the assignment. Another challenge was relevance filtering: keyword retrieval returns noisy records, so the pipeline combines automatic filtering with a final-review subset. I learned that AI companion safety mechanisms are not evaluated by users only as security tools; they are also interpreted through emotional attachment, continuity, and platform trust.
"""


def add_wrapped_text_page(doc: fitz.Document, title: str, body: str) -> None:
    page = doc.new_page(width=595, height=842)
    margin = 48
    y = margin
    page.insert_text((margin, y), title, fontsize=15, fontname="helv", color=(0.05, 0.05, 0.05))
    y += 28
    for paragraph in body.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        wrapped = "\n".join(textwrap.wrap(paragraph, width=92))
        rect = fitz.Rect(margin, y, 595 - margin, 842 - margin)
        used = page.insert_textbox(rect, wrapped, fontsize=9.5, fontname="helv", color=(0.08, 0.08, 0.08), lineheight=1.25)
        height = max(28, abs(used) if used < 0 else 14 * (wrapped.count("\n") + 1))
        y += height + 12
        if y > 760:
            page = doc.new_page(width=595, height=842)
            y = margin


def build_simple_pdf(markdown: str, output: Path) -> None:
    doc = fitz.open()
    sections = []
    current_title = "Lab 1 Report"
    current_body: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("## "):
            if current_body:
                sections.append((current_title, "\n".join(current_body).strip()))
            current_title = line[3:].strip()
            current_body = []
        elif line.startswith("# "):
            if current_body:
                sections.append((current_title, "\n".join(current_body).strip()))
            current_title = line[2:].strip()
            current_body = []
        else:
            current_body.append(line)
    if current_body:
        sections.append((current_title, "\n".join(current_body).strip()))

    for title, body in sections:
        add_wrapped_text_page(doc, title, body)

    doc.save(output)
    doc.close()


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATASET)
    final_df = make_balanced_subset(df, target_size=150)
    final_cols = [
        "analysis_id",
        "record_id",
        "source_type",
        "post_id",
        "title",
        "body",
        "timestamp",
        "user_hash",
        "subreddit",
        "url",
        "keyword",
        "word_count",
        "themes",
        "relevance_score",
        "final_review_status",
    ]
    final_df[final_cols].to_csv(PROCESSED_DIR / "final_review_dataset_150.csv", index=False, encoding="utf-8-sig")
    final_df[final_cols].to_json(PROCESSED_DIR / "final_review_dataset_150.json", orient="records", force_ascii=False, indent=2)

    markdown = build_report_markdown(df, final_df)
    (REPORT_DIR / "lab1_report.md").write_text(markdown, encoding="utf-8")
    build_simple_pdf(markdown, REPORT_DIR / "lab1_report.pdf")
    print(f"Prepared final review subset: {len(final_df)} records")
    print(f"Wrote report markdown and PDF to {REPORT_DIR}")


if __name__ == "__main__":
    main()

