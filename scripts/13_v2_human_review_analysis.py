from __future__ import annotations

import json
import textwrap
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SHEET_PATH = ROOT / "data" / "v2" / "v2_manual_review_sheet.csv"
DATA_V2 = ROOT / "data" / "v2"
TABLE_DIR = ROOT / "outputs" / "v2" / "tables"
FIGURE_DIR = ROOT / "outputs" / "v2" / "figures"
PAPER_FIGURE_DIR = ROOT / "paper" / "figures"
NOTE_PATH = ROOT / "paper" / "notes" / "v2_analysis_findings.md"
PLOT_CONTEXT_PATH = ROOT / "paper" / "viz" / "plot_context_v2_human_review.md"

RELEVANCE_ORDER = ["yes", "partial", "no"]
RELEVANCE_LABELS = {
    "yes": "Core relevant",
    "partial": "Contextual / weak",
    "no": "Excluded",
}
THEME_ORDER = [
    "filtering_and_censorship",
    "update_related_grief",
    "loss_of_intimacy_or_personality",
    "memory_and_continuity",
    "migration_or_platform_switching",
    "workaround_discussion",
    "neutral_or_supportive_safety",
    "not_relevant",
]
THEME_LABELS = {
    "filtering_and_censorship": "Filtering / censorship",
    "update_related_grief": "Update grief",
    "loss_of_intimacy_or_personality": "Intimacy / personality loss",
    "memory_and_continuity": "Memory / continuity",
    "migration_or_platform_switching": "Migration / switching",
    "workaround_discussion": "Workaround discussion",
    "neutral_or_supportive_safety": "Safety-neutral / supportive",
    "not_relevant": "Not relevant",
}
CAUSAL_ORDER = ["explicit_causal", "temporal_association", "co_occurrence_only", "unclear"]
CAUSAL_LABELS = {
    "explicit_causal": "Explicit causal",
    "temporal_association": "Temporal association",
    "co_occurrence_only": "Co-occurrence only",
    "unclear": "Unclear",
}
EMOTION_ORDER = [
    "frustration",
    "grief",
    "sadness",
    "concern",
    "confusion",
    "hope",
    "neutral",
    "unclear",
]

COLORS = {
    "yes": "#1b9e77",
    "partial": "#7570b3",
    "no": "#666666",
    "explicit_causal": "#1b9e77",
    "temporal_association": "#e6ab02",
    "co_occurrence_only": "#d95f02",
    "unclear": "#969696",
    "quote_yes": "#2c7fb8",
    "context_needed": "#fdae61",
    "quote_no": "#636363",
}


def ensure_dirs() -> None:
    for path in (DATA_V2, TABLE_DIR, FIGURE_DIR, PAPER_FIGURE_DIR, NOTE_PATH.parent, PLOT_CONTEXT_PATH.parent):
        path.mkdir(parents=True, exist_ok=True)


def label_theme(theme: str) -> str:
    return THEME_LABELS.get(theme, theme.replace("_", " "))


def label_causal(causal: str) -> str:
    return CAUSAL_LABELS.get(causal, causal.replace("_", " "))


def load_data() -> pd.DataFrame:
    df = pd.read_csv(SHEET_PATH, dtype=str, keep_default_na=False)
    df["review_index"] = pd.to_numeric(df["review_index"], errors="coerce").astype("Int64")
    df["analysis_inclusion"] = df["human_relevance"].map(
        {"yes": "core_relevant", "partial": "contextual_or_weak", "no": "exclude"}
    )
    df["causal_strength_score"] = df["human_causal_link"].map(
        {
            "explicit_causal": 3,
            "temporal_association": 2,
            "co_occurrence_only": 1,
            "unclear": 0,
        }
    )
    df["quote_anchor_candidate"] = (
        (df["human_relevance"] == "yes")
        & (df["human_causal_link"] == "explicit_causal")
        & (df["human_quote_ok"] == "yes")
    )
    df["included_for_theme_analysis"] = df["human_relevance"].isin(["yes", "partial"])
    df["human_theme_label"] = df["human_primary_theme"].map(label_theme)
    return df


def ordered_counts(series: pd.Series, order: list[str]) -> pd.DataFrame:
    counts = series.value_counts().reindex(order, fill_value=0)
    return counts.rename_axis(series.name).reset_index(name="count")


def ordered_crosstab(
    df: pd.DataFrame,
    index: str,
    columns: str,
    index_order: list[str] | None = None,
    column_order: list[str] | None = None,
) -> pd.DataFrame:
    table = pd.crosstab(df[index], df[columns], dropna=False)
    if index_order is not None:
        table = table.reindex(index_order, fill_value=0)
    if column_order is not None:
        table = table.reindex(columns=column_order, fill_value=0)
    return table


def write_tables(df: pd.DataFrame) -> dict:
    included = df[df["included_for_theme_analysis"]].copy()
    core = df[df["human_relevance"] == "yes"].copy()
    anchors = df[df["quote_anchor_candidate"]].copy()

    tables = {
        "relevance_counts": ordered_counts(df["human_relevance"], RELEVANCE_ORDER),
        "theme_counts_all": ordered_counts(df["human_primary_theme"], THEME_ORDER),
        "theme_counts_included": ordered_counts(
            included["human_primary_theme"],
            [theme for theme in THEME_ORDER if theme != "not_relevant"],
        ),
        "theme_counts_core": ordered_counts(
            core["human_primary_theme"],
            [theme for theme in THEME_ORDER if theme != "not_relevant"],
        ),
        "emotion_counts_included": ordered_counts(included["human_emotion"], EMOTION_ORDER),
        "causal_counts": ordered_counts(df["human_causal_link"], CAUSAL_ORDER),
        "causal_by_relevance": ordered_crosstab(df, "human_relevance", "human_causal_link", RELEVANCE_ORDER, CAUSAL_ORDER),
        "theme_by_relevance": ordered_crosstab(df, "human_primary_theme", "human_relevance", THEME_ORDER, RELEVANCE_ORDER),
        "causal_by_theme_included": ordered_crosstab(
            included,
            "human_primary_theme",
            "human_causal_link",
            [theme for theme in THEME_ORDER if theme != "not_relevant"],
            CAUSAL_ORDER,
        ),
        "emotion_by_theme_included": ordered_crosstab(
            included,
            "human_primary_theme",
            "human_emotion",
            [theme for theme in THEME_ORDER if theme != "not_relevant"],
            EMOTION_ORDER,
        ),
        "review_reason_by_relevance": ordered_crosstab(df, "review_reason", "human_relevance", None, RELEVANCE_ORDER),
        "quote_by_relevance": ordered_crosstab(df, "human_relevance", "human_quote_ok", RELEVANCE_ORDER, ["yes", "context_needed", "no"]),
    }

    for name, table in tables.items():
        table.to_csv(TABLE_DIR / f"v2_analysis_{name}.csv", index=not isinstance(table.index, pd.RangeIndex))

    analysis_df = df.copy()
    analysis_df.to_csv(DATA_V2 / "v2_human_review_analysis_dataset.csv", index=False)
    anchors.to_csv(DATA_V2 / "v2_quote_anchor_candidates.csv", index=False)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": str(SHEET_PATH.relative_to(ROOT)),
        "n_reviewed": int(len(df)),
        "n_core_relevant": int(len(core)),
        "n_contextual_or_weak": int((df["human_relevance"] == "partial").sum()),
        "n_excluded": int((df["human_relevance"] == "no").sum()),
        "n_included_yes_or_partial": int(len(included)),
        "n_explicit_causal": int((df["human_causal_link"] == "explicit_causal").sum()),
        "n_temporal_association": int((df["human_causal_link"] == "temporal_association").sum()),
        "n_co_occurrence_only": int((df["human_causal_link"] == "co_occurrence_only").sum()),
        "n_quote_anchor_candidates": int(len(anchors)),
        "top_included_themes": {
            str(theme): int(count)
            for theme, count in included["human_primary_theme"].value_counts().head(5).items()
        },
        "top_included_emotions": {
            str(emotion): int(count)
            for emotion, count in included["human_emotion"].value_counts().head(5).items()
        },
        "interpretive_rule": (
            "Use yes records for core claims, yes+explicit+quote_yes records for quote anchors, "
            "partial records for context or limitations, and never treat co-occurrence-only rows as causal evidence."
        ),
    }

    with (TABLE_DIR / "v2_analysis_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return summary


def annotate_stacked_barh(ax, table: pd.DataFrame, min_width: int = 1) -> None:
    for y, (_, row) in enumerate(table.iterrows()):
        left = 0
        for value in row:
            value = int(value)
            if value >= min_width:
                ax.text(left + value / 2, y, str(value), ha="center", va="center", fontsize=8, color="white")
            left += value


def save_figure(fig: plt.Figure, filename: str) -> None:
    fig.savefig(FIGURE_DIR / filename, dpi=240, bbox_inches="tight")
    fig.savefig(PAPER_FIGURE_DIR / filename, dpi=240, bbox_inches="tight")
    plt.close(fig)


def plot_validation_dashboard(df: pd.DataFrame) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6))

    reason = ordered_crosstab(df, "review_reason", "human_relevance", None, RELEVANCE_ORDER)
    reason = reason.loc[reason.sum(axis=1).sort_values(ascending=True).index]
    left = np.zeros(len(reason))
    y = np.arange(len(reason))
    for rel in RELEVANCE_ORDER:
        axes[0, 0].barh(y, reason[rel], left=left, color=COLORS[rel], label=RELEVANCE_LABELS[rel])
        left += reason[rel].to_numpy()
    axes[0, 0].set_yticks(y)
    axes[0, 0].set_yticklabels([textwrap.fill(label.replace("_", " "), 28) for label in reason.index])
    axes[0, 0].set_xlabel("Reviewed records")
    axes[0, 0].set_title("A. Human relevance by review bucket")
    annotate_stacked_barh(axes[0, 0], reason)
    axes[0, 0].legend(loc="lower right", frameon=False, fontsize=8)

    included = df[df["included_for_theme_analysis"]]
    theme_rel = ordered_crosstab(
        included,
        "human_primary_theme",
        "human_relevance",
        [theme for theme in THEME_ORDER if theme != "not_relevant"],
        ["yes", "partial"],
    )
    theme_rel = theme_rel.loc[theme_rel.sum(axis=1).sort_values(ascending=True).index]
    y = np.arange(len(theme_rel))
    left = np.zeros(len(theme_rel))
    for rel in ["yes", "partial"]:
        axes[0, 1].barh(y, theme_rel[rel], left=left, color=COLORS[rel], label=RELEVANCE_LABELS[rel])
        left += theme_rel[rel].to_numpy()
    axes[0, 1].set_yticks(y)
    axes[0, 1].set_yticklabels([label_theme(theme) for theme in theme_rel.index])
    axes[0, 1].set_xlabel("Included records")
    axes[0, 1].set_title("B. Themes after human screening")
    annotate_stacked_barh(axes[0, 1], theme_rel)
    axes[0, 1].legend(loc="lower right", frameon=False, fontsize=8)

    causal_rel = ordered_crosstab(df, "human_relevance", "human_causal_link", RELEVANCE_ORDER, CAUSAL_ORDER)
    x = np.arange(len(causal_rel))
    bottom = np.zeros(len(causal_rel))
    for causal in CAUSAL_ORDER:
        axes[1, 0].bar(x, causal_rel[causal], bottom=bottom, color=COLORS[causal], label=label_causal(causal))
        for i, value in enumerate(causal_rel[causal]):
            if value > 0:
                axes[1, 0].text(i, bottom[i] + value / 2, str(int(value)), ha="center", va="center", fontsize=8, color="white")
        bottom += causal_rel[causal].to_numpy()
    axes[1, 0].set_xticks(x)
    axes[1, 0].set_xticklabels([RELEVANCE_LABELS[r] for r in causal_rel.index])
    axes[1, 0].set_ylabel("Records")
    axes[1, 0].set_title("C. Causal evidence is concentrated in core-relevant rows")
    axes[1, 0].legend(loc="upper right", frameon=False, fontsize=8)

    quote_rel = ordered_crosstab(df, "human_relevance", "human_quote_ok", RELEVANCE_ORDER, ["yes", "context_needed", "no"])
    x = np.arange(len(quote_rel))
    bottom = np.zeros(len(quote_rel))
    q_colors = {"yes": COLORS["quote_yes"], "context_needed": COLORS["context_needed"], "no": COLORS["quote_no"]}
    for quote in ["yes", "context_needed", "no"]:
        axes[1, 1].bar(x, quote_rel[quote], bottom=bottom, color=q_colors[quote], label=quote.replace("_", " "))
        for i, value in enumerate(quote_rel[quote]):
            if value > 0:
                axes[1, 1].text(i, bottom[i] + value / 2, str(int(value)), ha="center", va="center", fontsize=8, color="white")
        bottom += quote_rel[quote].to_numpy()
    axes[1, 1].set_xticks(x)
    axes[1, 1].set_xticklabels([RELEVANCE_LABELS[r] for r in quote_rel.index])
    axes[1, 1].set_ylabel("Records")
    axes[1, 1].set_title("D. Quote usability separates evidence from context")
    axes[1, 1].legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), borderaxespad=0, frameon=False, fontsize=8)

    for ax in axes.flat:
        ax.grid(axis="x", color="#dddddd", linewidth=0.7)
    fig.suptitle("Human Review Audit of the V2 AI Companion Sample", y=0.99, fontsize=15, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    save_figure(fig, "v2_human_review_validation_dashboard.png")


def plot_theme_evidence_matrix(df: pd.DataFrame) -> None:
    included = df[df["included_for_theme_analysis"]].copy()
    matrix = ordered_crosstab(
        included,
        "human_primary_theme",
        "human_causal_link",
        [theme for theme in THEME_ORDER if theme != "not_relevant"],
        CAUSAL_ORDER,
    )
    matrix = matrix.loc[matrix.sum(axis=1).sort_values(ascending=False).index]

    fig, ax = plt.subplots(figsize=(10, 6.4))
    values = matrix.to_numpy()
    image = ax.imshow(values, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(np.arange(len(CAUSAL_ORDER)))
    ax.set_xticklabels([label_causal(causal) for causal in CAUSAL_ORDER], rotation=25, ha="right")
    ax.set_yticks(np.arange(len(matrix)))
    ax.set_yticklabels([label_theme(theme) for theme in matrix.index])
    ax.set_title("Theme-by-Causal-Evidence Matrix After Human Review", fontsize=14, fontweight="bold")

    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            value = int(values[i, j])
            color = "white" if value >= max(1, values.max() * 0.45) else "#222222"
            ax.text(j, i, str(value), ha="center", va="center", fontsize=10, color=color, fontweight="bold")

    cbar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Records")
    ax.set_xlabel("Causal evidence strength")
    ax.set_ylabel("Human primary theme")
    fig.tight_layout()
    save_figure(fig, "v2_theme_causal_evidence_matrix.png")


def plot_quote_anchor_map(df: pd.DataFrame) -> None:
    anchors = df[df["quote_anchor_candidate"]].copy().sort_values(["human_primary_theme", "review_index"])
    counts = anchors.groupby(["human_primary_theme", "human_emotion"]).size().reset_index(name="count")
    pivot = counts.pivot(index="human_primary_theme", columns="human_emotion", values="count").fillna(0)
    pivot = pivot.reindex([theme for theme in THEME_ORDER if theme in pivot.index])
    pivot = pivot.reindex(columns=[emotion for emotion in EMOTION_ORDER if emotion in pivot.columns], fill_value=0)

    fig = plt.figure(figsize=(13, 8.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.45])
    ax = fig.add_subplot(gs[0, 0])
    ax_table = fig.add_subplot(gs[0, 1])

    bottom = np.zeros(len(pivot))
    y = np.arange(len(pivot))
    palette = {
        "frustration": "#d95f02",
        "grief": "#7570b3",
        "sadness": "#1b9e77",
        "concern": "#e6ab02",
        "confusion": "#66a61e",
        "hope": "#2c7fb8",
        "neutral": "#969696",
    }
    for emotion in pivot.columns:
        ax.barh(y, pivot[emotion], left=bottom, label=emotion, color=palette.get(emotion, "#999999"))
        for i, value in enumerate(pivot[emotion]):
            if value > 0:
                ax.text(bottom[i] + value / 2, i, str(int(value)), ha="center", va="center", fontsize=8, color="white")
        bottom += pivot[emotion].to_numpy()
    ax.set_yticks(y)
    ax.set_yticklabels([label_theme(theme) for theme in pivot.index])
    ax.set_xlabel("Quote-anchor candidates")
    ax.set_title("A. Strongest quote anchors by theme and emotion", fontweight="bold")
    ax.grid(axis="x", color="#dddddd", linewidth=0.7)
    ax.legend(loc="lower right", frameon=False, fontsize=8)

    ax_table.axis("off")
    rows = []
    for _, row in anchors.iterrows():
        title = textwrap.shorten(row["title"], width=42, placeholder="...")
        rows.append(
            [
                str(int(row["review_index"])),
                row["subreddit"],
                label_theme(row["human_primary_theme"]),
                row["human_emotion"],
                title,
            ]
        )
    table = ax_table.table(
        cellText=rows,
        colLabels=["#", "Subreddit", "Theme", "Emotion", "Title"],
        loc="center",
        cellLoc="left",
        colLoc="left",
        colWidths=[0.06, 0.17, 0.24, 0.14, 0.39],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1, 1.35)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#d9d9d9")
        if row == 0:
            cell.set_facecolor("#f0f0f0")
            cell.set_text_props(weight="bold")
    ax_table.set_title("B. Rows usable as explicit-causal quote anchors", fontweight="bold", pad=10)

    fig.suptitle("Human-Validated Quote Anchors", fontsize=15, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_figure(fig, "v2_quote_anchor_map.png")


def write_notes(df: pd.DataFrame, summary: dict) -> None:
    included = df[df["included_for_theme_analysis"]]
    core = df[df["human_relevance"] == "yes"]
    anchors = df[df["quote_anchor_candidate"]]
    reason = pd.crosstab(df["review_reason"], df["human_relevance"]).reindex(columns=RELEVANCE_ORDER, fill_value=0)

    def pct(part: int, total: int) -> str:
        return f"{part / total * 100:.1f}%" if total else "0.0%"

    top_themes = included["human_primary_theme"].value_counts()
    top_emotions = included["human_emotion"].value_counts()
    anchor_rows = anchors[["review_index", "record_id", "subreddit", "human_primary_theme", "human_emotion", "title"]]

    def markdown_table(frame: pd.DataFrame, include_index: bool = True) -> str:
        table = frame.copy()
        if include_index:
            table = table.reset_index()
        table = table.astype(str)
        headers = list(table.columns)
        rows = table.values.tolist()
        header_line = "| " + " | ".join(headers) + " |"
        sep_line = "| " + " | ".join(["---"] * len(headers)) + " |"
        body = ["| " + " | ".join(row) + " |" for row in rows]
        return "\n".join([header_line, sep_line, *body])

    lines = [
        "# V2 Human-Reviewed Analysis Findings",
        "",
        f"Generated at UTC: `{summary['generated_at_utc']}`.",
        "",
        "## Analysis Population",
        "",
        f"- Manual review covered {summary['n_reviewed']} records selected from high-score, random-control, counterexample, quote-risk, and false-negative probes.",
        f"- Core relevant records: {summary['n_core_relevant']} ({pct(summary['n_core_relevant'], summary['n_reviewed'])}).",
        f"- Contextual or weak records: {summary['n_contextual_or_weak']} ({pct(summary['n_contextual_or_weak'], summary['n_reviewed'])}).",
        f"- Excluded records: {summary['n_excluded']} ({pct(summary['n_excluded'], summary['n_reviewed'])}).",
        "",
        "This means the old top-score/LLM pipeline found many useful cases, but the final paper should no longer treat the top-score sample as a clean relevant sample. The v2 paper should describe it as a high-recall candidate discovery stage followed by human validation.",
        "",
        "## Main Substantive Pattern",
        "",
        "Among the 53 records retained as core or contextual evidence, the largest themes are:",
    ]
    for theme, count in top_themes.items():
        lines.append(f"- {label_theme(theme)}: {int(count)}")
    lines.extend(
        [
            "",
            "The dominant pattern is therefore not only filtering. Users often describe filtering, updates, memory, and intimacy/personality loss as overlapping parts of one disruption narrative.",
            "",
            "## Causal Evidence",
            "",
            f"- Explicit causal records: {summary['n_explicit_causal']}.",
            f"- Temporal-association records: {summary['n_temporal_association']}.",
            f"- Co-occurrence-only records: {summary['n_co_occurrence_only']}.",
            "",
            "Only the explicit-causal records should support strong wording such as \"users attributed X to Y\". Temporal-association rows can support wording such as \"users reported that a change appeared after an update\". Co-occurrence-only rows should be used only for thematic association, not causal claims.",
            "",
            "## Emotion Pattern",
            "",
            "Among included records, the most common emotion labels are:",
        ]
    )
    for emotion, count in top_emotions.items():
        lines.append(f"- {emotion}: {int(count)}")
    lines.extend(
        [
            "",
            "Frustration remains the largest single affective signal, but grief, concern, and sadness are important because they distinguish companion disruption from ordinary product dissatisfaction.",
            "",
            "## Sampling Diagnostics",
            "",
            "Human relevance by review bucket:",
            "",
            markdown_table(reason),
            "",
            "The random-control and lower-score probes contain several yes/partial records, so the old relevance score missed some usable evidence. Conversely, several high-score or borderline rows were no/partial, so high score alone is not reliable enough for final claims.",
            "",
            "## Quote Anchors",
            "",
            f"There are {summary['n_quote_anchor_candidates']} records with `yes + explicit_causal + quote_ok=yes`. These should be the main source of direct qualitative examples.",
            "",
            markdown_table(anchor_rows, include_index=False),
            "",
            "## Paper Implications",
            "",
            "1. Replace claims based on 102 LLM-relevant records with claims based on the human-reviewed validation set.",
            "2. Keep the old full candidate-pool counts only as collection and discovery context.",
            "3. Make the causal ladder explicit: explicit causal > temporal association > co-occurrence only > unclear.",
            "4. Use partial records as boundary/context cases, not as the backbone of the findings.",
            "5. Discuss the false positives and false negatives as a methodological finding about AI-assisted data cleaning.",
        ]
    )
    NOTE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    context = [
        "# Plot Context: V2 Human Review",
        "",
        "## Visualization Goal",
        "",
        "Show how human validation changes the evidentiary status of the AI companion dataset: relevance filtering, theme concentration, causal strength, and quote usability.",
        "",
        "## Produced Figures",
        "",
        "- `v2_human_review_validation_dashboard.png`: audit dashboard combining review bucket, theme, causal, and quote-usability views.",
        "- `v2_theme_causal_evidence_matrix.png`: theme-by-causal-strength matrix for yes/partial rows.",
        "- `v2_quote_anchor_map.png`: strongest quote anchors with explicit causal link and quote_ok=yes.",
        "",
        "## Intended Paper Use",
        "",
        "Use the dashboard in the methodology/results transition, the matrix in the findings section, and the quote-anchor map as an internal selection aid or appendix figure.",
    ]
    PLOT_CONTEXT_PATH.write_text("\n".join(context) + "\n", encoding="utf-8")


def main() -> None:
    ensure_dirs()
    df = load_data()
    summary = write_tables(df)
    plot_validation_dashboard(df)
    plot_theme_evidence_matrix(df)
    plot_quote_anchor_map(df)
    write_notes(df, summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
