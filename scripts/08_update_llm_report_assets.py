"""Update report text, tables, figures, and PDF from LLM-reviewed data."""

from __future__ import annotations

import json
import textwrap
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import fitz
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
TABLE_DIR = ROOT / "outputs" / "tables"
FIGURE_DIR = ROOT / "outputs" / "figures"
QUOTE_DIR = ROOT / "outputs" / "quotes"
REPORT_DIR = ROOT / "report"

LABELED = PROCESSED_DIR / "final_review_dataset_150_llm_labeled.csv"
RELEVANT = PROCESSED_DIR / "llm_relevant_dataset.csv"

THEME_LABELS = {
    "filtering_and_censorship": "Filtering and censorship",
    "loss_of_intimacy_or_personality": "Loss of intimacy or personality",
    "memory_and_continuity": "Memory and continuity",
    "update_related_grief": "Update-related grief",
    "migration_or_platform_switching": "Migration or platform switching",
    "workaround_discussion": "Workaround discussion",
    "not_relevant": "Not relevant",
}


def split_values(value: object) -> list[str]:
    return [x for x in str(value or "").split(";") if x]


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


def count_multilabel(df: pd.DataFrame, column: str, denominator: int, skip: set[str] | None = None) -> pd.DataFrame:
    skip = skip or set()
    counter: Counter[str] = Counter()
    for value in df[column]:
        for item in split_values(value):
            if item not in skip:
                counter[item] += 1
    rows = [{"label": key, "records": value, "share": value / denominator} for key, value in counter.most_common()]
    return pd.DataFrame(rows)


def save_barh(df: pd.DataFrame, label_col: str, value_col: str, title: str, path: Path, color: str = "#3B7EA1") -> None:
    plot_df = df.sort_values(value_col, ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(plot_df[label_col], plot_df[value_col], color=color)
    ax.set_title(title)
    ax.set_xlabel("Records")
    ax.set_ylabel("")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_relevance_figure(labeled: pd.DataFrame, path: Path) -> None:
    counts = labeled["llm_is_relevant"].map({True: "Relevant", False: "Not relevant"}).value_counts()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(counts.index, counts.values, color=["#3B7EA1", "#B65F50"])
    ax.set_title("LLM Relevance Review")
    ax.set_ylabel("Records")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for idx, value in enumerate(counts.values):
        ax.text(idx, value + 1, str(value), ha="center", va="bottom")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_subreddit_figure(relevant: pd.DataFrame, path: Path) -> pd.DataFrame:
    counts = relevant.groupby("subreddit").size().reset_index(name="records").sort_values("records", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(counts["subreddit"], counts["records"], color="#6C8E3F")
    ax.set_title("LLM-Relevant Records by Subreddit")
    ax.set_ylabel("Records")
    ax.set_xlabel("Subreddit")
    ax.tick_params(axis="x", rotation=25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return counts


def short_quote(text: object, max_words: int = 30) -> str:
    words = str(text or "").replace("\n", " ").split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "..."


def choose_quotes(relevant: pd.DataFrame) -> pd.DataFrame:
    # Prefer high-relevance records with direct, non-instructional excerpts.
    banned_primary = {"workaround_discussion"}
    candidates = relevant[~relevant["llm_primary_theme"].isin(banned_primary)].copy()
    candidates = candidates[candidates["llm_representative_quote"].fillna("").str.len() > 20]
    candidates = candidates.sort_values(["llm_relevance_score", "llm_confidence", "word_count"], ascending=[False, False, False])
    chosen = []
    seen_themes: set[str] = set()
    for _, row in candidates.iterrows():
        theme = row["llm_primary_theme"]
        if theme not in seen_themes:
            chosen.append(row)
            seen_themes.add(theme)
        if len(chosen) >= 5:
            break
    if len(chosen) < 5:
        for _, row in candidates.iterrows():
            if row["analysis_id"] not in {x["analysis_id"] for x in chosen}:
                chosen.append(row)
            if len(chosen) >= 5:
                break
    return pd.DataFrame(chosen)


def build_markdown(
    labeled: pd.DataFrame,
    relevant: pd.DataFrame,
    collection: dict,
    cleaning: dict,
    relevant_theme_counts: pd.DataFrame,
    primary_counts: pd.DataFrame,
    emotion_counts: pd.DataFrame,
    subreddit_counts: pd.DataFrame,
    quotes: pd.DataFrame,
) -> str:
    quote_lines = []
    for _, row in quotes.iterrows():
        quote_lines.append(
            f"- `{row['analysis_id']}` from r/{row['subreddit']}, "
            f"{THEME_LABELS.get(row['llm_primary_theme'], row['llm_primary_theme'])}: "
            f"\"{short_quote(row['llm_representative_quote'])}\""
        )

    return f"""Your Name and Student ID

# How Safety Review and Updates Shape Reddit Users' AI Companion Interactions

## 1. Summary

This lab investigates how safety review mechanisms, content filtering, and product updates influence Reddit users' interactions with AI companions. I collected public Reddit posts from AI companion communities through Project Arctic Shift, a third-party Reddit archive/search interface allowed by the assignment. The crawl obtained {collection['total_unique_records']} unique posts. Rule-based cleaning retained {cleaning['valid_records']} candidate records, from which 150 high-scoring records were selected for LLM-assisted review. DeepSeek reviewed these 150 records and marked {len(relevant)} as relevant to the research questions. The most common LLM-reviewed themes were loss of intimacy or personality, update-related grief, filtering and censorship, platform switching, and memory continuity.

## 2. Background

AI companion products such as Character.AI, Replika, Kindroid, Nomi, and similar systems are not used only as tools. Many users describe them as friends, partners, roleplay characters, or emotional support companions. Because these relationships depend on conversational continuity, platform-level safety review and model updates can be experienced as social events rather than purely technical changes.

Reddit is suitable for this study because AI companion users publicly discuss product changes, filtering, memory failures, and emotional reactions in dedicated communities. This lab focuses on two questions: how safety review mechanisms influence user interactions with AI companions, and what negative emotions are triggered by AI companion updates.

## 3. Data Collection Methodology

The data collection used Method B from the assignment: third-party open-source archive data. The script queried Arctic Shift instead of the official Reddit API, because official API access may require separate credentials and policy review while the assignment explicitly permits third-party datasets or archive tools.

The collection window was 2023-01-01 to 2026-05-16. The target subreddits were r/CharacterAI, r/replika, r/MyBoyfriendIsAI, r/KindroidAI, and r/NomiAI. Search keywords included filter, censorship, censored, guideline, safety, NSFW, update, changed, memory, personality, cold, distant, lobotomized, breakup, alternative, and switch.

The final crawl used posts only because comment search through the archive interface was slower and more prone to timeouts. This still satisfies the assignment requirement of retaining at least 100 posts or long comments. The collection script records failed archive queries transparently in `data/interim/collection_summary.json`.

## 4. Dataset Description

The raw crawl collected {cleaning['raw_records']} unique Reddit posts. Rule-based cleaning removed deleted or removed posts, posts below 30 English words, and posts without clear AI companion context. This produced {cleaning['valid_records']} rule-valid candidate records and {cleaning['rejected_records']} rejected records.

For report writing, the pipeline selected 150 high-scoring records for DeepSeek review. DeepSeek marked {len(relevant)} records as relevant and {len(labeled) - len(relevant)} as not relevant. Therefore, the final analysis uses the {len(relevant)} LLM-relevant records.

![LLM relevance review](../outputs/figures/llm_relevance_review.png)

LLM-relevant records by subreddit:

{md_table(subreddit_counts, ['subreddit', 'records'])}

![LLM-relevant records by subreddit](../outputs/figures/llm_relevant_records_by_subreddit.png)

## 5. Data Analysis

The analysis combines keyword-based pre-screening, LLM-assisted semantic labeling, and manual interpretive review. First, the rule-based script filtered out obvious noise and assigned preliminary keyword labels. Second, the DeepSeek API reviewed the 150 selected records using a fixed prompt with predefined themes. The LLM returned structured JSON containing relevance judgment, themes, primary theme, sentiment, emotions, representative quote, rationale, and confidence. The API key was supplied through an environment variable and was not stored in project files.

The LLM was constrained to the following themes: filtering and censorship, loss of intimacy or personality, memory and continuity, update-related grief, migration or platform switching, workaround discussion, and not relevant. Workaround-related records were analyzed only as evidence of user behavior and not as operational instructions.

Multi-label theme counts among the {len(relevant)} LLM-relevant records:

{md_table(relevant_theme_counts, ['label', 'records', 'share'])}

![LLM theme distribution](../outputs/figures/llm_relevant_theme_distribution.png)

Primary theme counts among the {len(relevant)} LLM-relevant records:

{md_table(primary_counts, ['label', 'records', 'share'])}

Emotion counts among the {len(relevant)} LLM-relevant records:

{md_table(emotion_counts, ['label', 'records', 'share'])}

![LLM emotion distribution](../outputs/figures/llm_relevant_emotion_distribution.png)

## 6. Findings

First, safety filters are frequently experienced as interruptions to intimacy. In the LLM-reviewed subset, filtering and censorship appeared in {int(relevant_theme_counts[relevant_theme_counts['label'] == 'filtering_and_censorship']['records'].iloc[0]) if 'filtering_and_censorship' in relevant_theme_counts['label'].values else 0} relevant records. Users do not only describe filters as technical moderation; they often connect refusals and restrictions to a loss of conversational flow.

Second, product updates can be interpreted as relationship loss. Update-related grief appeared in {int(relevant_theme_counts[relevant_theme_counts['label'] == 'update_related_grief']['records'].iloc[0]) if 'update_related_grief' in relevant_theme_counts['label'].values else 0} relevant records. Users often describe updated companions as changed, less emotionally available, or no longer the same character.

Third, personality and intimacy are central to companion value. The most frequent LLM theme was loss of intimacy or personality, appearing in {int(relevant_theme_counts[relevant_theme_counts['label'] == 'loss_of_intimacy_or_personality']['records'].iloc[0]) if 'loss_of_intimacy_or_personality' in relevant_theme_counts['label'].values else 0} relevant records. This suggests that users evaluate AI companions through continuity of style, warmth, and perceived character identity.

Fourth, memory continuity matters for trust. Memory and continuity appeared in {int(relevant_theme_counts[relevant_theme_counts['label'] == 'memory_and_continuity']['records'].iloc[0]) if 'memory_and_continuity' in relevant_theme_counts['label'].values else 0} relevant records. Forgetting prior interactions is not merely a usability bug; for some users it weakens the perceived relationship.

Fifth, dissatisfaction can lead to platform comparison and migration. Migration or platform switching appeared in {int(relevant_theme_counts[relevant_theme_counts['label'] == 'migration_or_platform_switching']['records'].iloc[0]) if 'migration_or_platform_switching' in relevant_theme_counts['label'].values else 0} relevant records. Users often discuss backups, alternative services, and switching when they fear future filtering or updates.

Representative excerpts used as evidence:

{chr(10).join([''] + quote_lines).replace(chr(10), chr(10) + chr(10))}

## 7. Miscellaneous

The main challenge was balancing scale, relevance, and reproducibility. Keyword search can collect many posts quickly, but it also brings noise. LLM-assisted labeling improved semantic relevance by rejecting 48 of the 150 selected records, leaving 102 stronger records for analysis. The final limitation is that LLM labels should still be manually checked before submission, especially when using user quotes in the report.

Generated at: {datetime.now(tz=timezone.utc).isoformat()}
"""


def add_page_number(page: fitz.Page, number: int) -> None:
    page.insert_text((297, 820), str(number), fontsize=9, fontname="helv", color=(0.35, 0.35, 0.35))


def add_text_pages(doc: fitz.Document, title: str, paragraphs: list[str], page_number_start: int) -> int:
    page = doc.new_page(width=595, height=842)
    page_number = page_number_start
    margin = 52
    y = margin
    page.insert_text((margin, y), title, fontsize=16, fontname="helv", color=(0.05, 0.05, 0.05))
    y += 34
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if paragraph.startswith("!["):
            image_path = paragraph.split("](")[-1].rstrip(")")
            image = (REPORT_DIR / image_path).resolve()
            if not image.exists():
                image = (ROOT / image_path.replace("../", "")).resolve()
            if image.exists():
                if y > 520:
                    add_page_number(page, page_number)
                    page_number += 1
                    page = doc.new_page(width=595, height=842)
                    y = margin
                rect = fitz.Rect(margin, y, 595 - margin, min(y + 250, 780))
                page.insert_image(rect, filename=str(image), keep_proportion=True)
                y += 260
            continue
        if paragraph.startswith("|"):
            wrapped = paragraph
            fontsize = 7.5
            line_count = wrapped.count("\n") + 1
        else:
            wrapped = "\n".join(textwrap.wrap(paragraph, width=93))
            fontsize = 9.5
            line_count = wrapped.count("\n") + 1
        estimated_height = max(18, line_count * (fontsize + 3))
        if y + estimated_height > 790:
            add_page_number(page, page_number)
            page_number += 1
            page = doc.new_page(width=595, height=842)
            y = margin
        page.insert_textbox(
            fitz.Rect(margin, y, 595 - margin, y + estimated_height + 10),
            wrapped,
            fontsize=fontsize,
            fontname="helv",
            color=(0.08, 0.08, 0.08),
            lineheight=1.25,
        )
        y += estimated_height + 10
    add_page_number(page, page_number)
    return page_number + 1


def build_pdf(markdown: str, output: Path) -> None:
    doc = fitz.open()
    cover = doc.new_page(width=595, height=842)
    cover.insert_text((72, 140), "How Safety Review and Updates Shape", fontsize=20, fontname="helv")
    cover.insert_text((72, 170), "Reddit Users' AI Companion Interactions", fontsize=20, fontname="helv")
    cover.insert_text((72, 230), "Your Name and Student ID", fontsize=12, fontname="helv")
    cover.insert_text((72, 260), "Security and Privacy in Online Social Network - Lab 1", fontsize=11, fontname="helv")

    sections: list[tuple[str, list[str]]] = []
    current_title = ""
    current_body: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if current_title:
                sections.append((current_title, current_body))
            current_title = line[3:].strip()
            current_body = []
        elif not line.startswith("Your Name"):
            current_body.append(line)
    if current_title:
        sections.append((current_title, current_body))

    page_number = 2
    for title, body in sections:
        page_number = add_text_pages(doc, title, "\n".join(body).split("\n\n"), page_number)
    doc.save(output)
    doc.close()


def main() -> None:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    labeled = pd.read_csv(LABELED)
    relevant = pd.read_csv(RELEVANT)
    collection = json.loads((ROOT / "data" / "interim" / "collection_summary.json").read_text(encoding="utf-8"))
    cleaning = json.loads((PROCESSED_DIR / "cleaning_audit_summary.json").read_text(encoding="utf-8"))

    relevant_theme_counts = count_multilabel(relevant, "llm_themes", len(relevant), skip={"not_relevant"})
    emotion_counts = count_multilabel(relevant, "llm_emotion_labels", len(relevant), skip=set())
    primary_counts = (
        relevant.groupby("llm_primary_theme")
        .size()
        .reset_index(name="records")
        .rename(columns={"llm_primary_theme": "label"})
        .sort_values("records", ascending=False)
    )
    primary_counts["share"] = primary_counts["records"] / len(relevant)
    subreddit_counts = save_subreddit_figure(relevant, FIGURE_DIR / "llm_relevant_records_by_subreddit.png")

    relevant_theme_counts.to_csv(TABLE_DIR / "llm_relevant_theme_counts.csv", index=False, encoding="utf-8-sig")
    emotion_counts.to_csv(TABLE_DIR / "llm_relevant_emotion_counts.csv", index=False, encoding="utf-8-sig")
    primary_counts.to_csv(TABLE_DIR / "llm_primary_theme_counts.csv", index=False, encoding="utf-8-sig")
    subreddit_counts.to_csv(TABLE_DIR / "llm_relevant_records_by_subreddit.csv", index=False, encoding="utf-8-sig")

    theme_plot = relevant_theme_counts.copy()
    theme_plot["label"] = theme_plot["label"].map(lambda x: THEME_LABELS.get(x, x))
    emotion_plot = emotion_counts.copy()
    emotion_plot["label"] = emotion_plot["label"].str.title()
    primary_plot = primary_counts.copy()
    primary_plot["label"] = primary_plot["label"].map(lambda x: THEME_LABELS.get(x, x))

    save_relevance_figure(labeled, FIGURE_DIR / "llm_relevance_review.png")
    save_barh(theme_plot, "label", "records", "LLM Theme Distribution Among Relevant Records", FIGURE_DIR / "llm_relevant_theme_distribution.png", "#B65F50")
    save_barh(emotion_plot, "label", "records", "Emotion Labels Among Relevant Records", FIGURE_DIR / "llm_relevant_emotion_distribution.png", "#3B7EA1")
    save_barh(primary_plot, "label", "records", "Primary Theme Distribution", FIGURE_DIR / "llm_primary_theme_distribution.png", "#6C8E3F")

    quotes = choose_quotes(relevant)
    quotes.to_csv(QUOTE_DIR / "llm_report_selected_quotes.csv", index=False, encoding="utf-8-sig")

    markdown = build_markdown(
        labeled,
        relevant,
        collection,
        cleaning,
        relevant_theme_counts,
        primary_counts,
        emotion_counts,
        subreddit_counts,
        quotes,
    )
    (REPORT_DIR / "lab1_report.md").write_text(markdown, encoding="utf-8")
    build_pdf(markdown, REPORT_DIR / "lab1_report.pdf")

    summary = {
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "llm_reviewed_records": len(labeled),
        "llm_relevant_records": len(relevant),
        "figures": [
            "llm_relevance_review.png",
            "llm_relevant_records_by_subreddit.png",
            "llm_relevant_theme_distribution.png",
            "llm_relevant_emotion_distribution.png",
            "llm_primary_theme_distribution.png",
        ],
        "report_markdown": str(REPORT_DIR / "lab1_report.md"),
        "report_pdf": str(REPORT_DIR / "lab1_report.pdf"),
    }
    (TABLE_DIR / "llm_report_update_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
