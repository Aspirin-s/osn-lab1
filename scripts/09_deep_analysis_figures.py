"""Generate denser analysis tables and publication-style figures."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "llm_relevant_dataset.csv"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_FIGURES = ROOT / "outputs" / "figures"
PAPER_FIGURES = ROOT / "paper" / "figures"

THEME_ORDER = [
    "loss_of_intimacy_or_personality",
    "update_related_grief",
    "filtering_and_censorship",
    "migration_or_platform_switching",
    "memory_and_continuity",
    "workaround_discussion",
]
THEME_LABELS = {
    "loss_of_intimacy_or_personality": "Loss of\nintimacy",
    "update_related_grief": "Update\n grief",
    "filtering_and_censorship": "Filtering /\ncensorship",
    "migration_or_platform_switching": "Migration /\nswitching",
    "memory_and_continuity": "Memory /\ncontinuity",
    "workaround_discussion": "Workaround\ndiscussion",
}
EMOTION_ORDER = [
    "frustration",
    "sadness",
    "concern",
    "grief",
    "confusion",
    "hope",
    "anger",
    "betrayal",
    "relief",
    "anxiety",
    "none",
]
PALETTE = {
    "blue": "#3B7EA1",
    "green": "#6C8E3F",
    "red": "#B65F50",
    "gold": "#C39B4A",
    "gray": "#5F6972",
}


def split_values(value: object) -> list[str]:
    return [x for x in str(value or "").split(";") if x]


def explode_labels(df: pd.DataFrame, column: str, label_name: str) -> pd.DataFrame:
    rows = []
    for _, row in df.iterrows():
        for label in split_values(row[column]):
            rows.append(
                {
                    "analysis_id": row["analysis_id"],
                    "subreddit": row["subreddit"],
                    "primary_theme": row["llm_primary_theme"],
                    label_name: label,
                }
            )
    return pd.DataFrame(rows)


def save_heatmap(matrix: pd.DataFrame, title: str, path: Path, cmap: str = "YlGnBu", fmt: str = "d") -> None:
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    values = matrix.to_numpy()
    im = ax.imshow(values, cmap=cmap, aspect="auto")
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xticks(np.arange(matrix.shape[1]))
    ax.set_yticks(np.arange(matrix.shape[0]))
    ax.set_xticklabels(matrix.columns, fontsize=8)
    ax.set_yticklabels(matrix.index, fontsize=8)
    ax.tick_params(axis="x", rotation=35)
    vmax = values.max() if values.size else 0
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            value = values[i, j]
            color = "white" if vmax and value > vmax * 0.55 else "#222222"
            label = f"{value:.1f}" if fmt == ".1f" else str(int(value))
            ax.text(j, i, label, ha="center", va="center", fontsize=7, color=color)
    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=240)
    plt.close(fig)


def theme_by_subreddit(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    theme_rows = explode_labels(df, "llm_themes", "theme")
    theme_rows = theme_rows[theme_rows["theme"].isin(THEME_ORDER)]
    counts = pd.crosstab(theme_rows["subreddit"], theme_rows["theme"]).reindex(columns=THEME_ORDER, fill_value=0)
    counts = counts.sort_index()
    sizes = df.groupby("subreddit").size().reindex(counts.index)
    shares = counts.div(sizes, axis=0).fillna(0) * 100
    counts.columns = [THEME_LABELS[x] for x in counts.columns]
    shares.columns = [THEME_LABELS[x] for x in shares.columns]
    return counts, shares


def theme_cooccurrence(df: pd.DataFrame) -> pd.DataFrame:
    counter: Counter[tuple[str, str]] = Counter()
    for themes in df["llm_themes"]:
        clean = sorted([t for t in split_values(themes) if t in THEME_ORDER], key=THEME_ORDER.index)
        for a in clean:
            counter[(a, a)] += 1
        for a, b in combinations(clean, 2):
            counter[(a, b)] += 1
            counter[(b, a)] += 1
    matrix = pd.DataFrame(0, index=THEME_ORDER, columns=THEME_ORDER, dtype=int)
    for (a, b), value in counter.items():
        matrix.loc[a, b] = value
    matrix.index = [THEME_LABELS[x] for x in matrix.index]
    matrix.columns = [THEME_LABELS[x] for x in matrix.columns]
    return matrix


def emotion_by_primary_theme(df: pd.DataFrame) -> pd.DataFrame:
    rows = explode_labels(df, "llm_emotion_labels", "emotion")
    rows = rows[rows["emotion"].isin(EMOTION_ORDER)]
    counts = pd.crosstab(rows["primary_theme"], rows["emotion"])
    counts = counts.reindex(index=THEME_ORDER, columns=EMOTION_ORDER, fill_value=0)
    counts = counts.loc[counts.sum(axis=1) > 0]
    counts.index = [THEME_LABELS[x] for x in counts.index]
    counts.columns = [x.title() for x in counts.columns]
    return counts


def primary_theme_by_subreddit(df: pd.DataFrame) -> pd.DataFrame:
    counts = pd.crosstab(df["subreddit"], df["llm_primary_theme"])
    counts = counts.reindex(columns=THEME_ORDER, fill_value=0)
    counts = counts.loc[counts.sum(axis=1).sort_values(ascending=False).index]
    counts.columns = [THEME_LABELS[x].replace("\n", " ") for x in counts.columns]
    return counts


def save_stacked_primary_theme(counts: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    colors = ["#7B9E5B", "#C7765C", "#4F8CAC", "#C9A34D", "#6F6F8F", "#9D7A9A"]
    bottom = np.zeros(len(counts))
    x = np.arange(len(counts))
    for idx, col in enumerate(counts.columns):
        values = counts[col].to_numpy()
        ax.bar(x, values, bottom=bottom, label=col, color=colors[idx], edgecolor="white", linewidth=0.4)
        bottom += values
    ax.set_title("Primary Theme Composition by Subreddit", fontsize=12, fontweight="bold")
    ax.set_ylabel("Records")
    ax.set_xticks(x)
    ax.set_xticklabels(counts.index, rotation=25, ha="right", fontsize=8)
    ax.legend(fontsize=7, ncol=2, frameon=False, loc="upper right")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=240)
    plt.close(fig)


def save_funnel(df: pd.DataFrame, path: Path) -> None:
    stages = ["Raw posts", "Rule-valid", "LLM reviewed", "LLM relevant"]
    values = [5067, 3742, 150, len(df)]
    fig, ax = plt.subplots(figsize=(7.8, 3.6))
    colors = ["#5F6972", "#3B7EA1", "#C39B4A", "#6C8E3F"]
    ax.barh(stages, values, color=colors)
    ax.invert_yaxis()
    ax.set_xlabel("Records")
    ax.set_title("Dataset Narrowing Pipeline", fontsize=12, fontweight="bold")
    for i, value in enumerate(values):
        ax.text(value + 60, i, f"{value:,}", va="center", fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=240)
    plt.close(fig)


def save_composite_dashboard(
    funnel_path: Path,
    theme_share: pd.DataFrame,
    cooc: pd.DataFrame,
    emotion: pd.DataFrame,
    path: Path,
) -> None:
    fig = plt.figure(figsize=(11, 8))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.35)

    ax0 = fig.add_subplot(gs[0, 0])
    stages = ["Raw", "Rule-valid", "LLM\nreviewed", "Relevant"]
    values = [5067, 3742, 150, 102]
    ax0.plot(stages, values, marker="o", color=PALETTE["blue"], linewidth=2)
    ax0.fill_between(range(len(values)), values, color=PALETTE["blue"], alpha=0.12)
    ax0.set_title("(a) Dataset narrowing", fontsize=11, fontweight="bold")
    ax0.set_ylabel("Records")
    for x, y in enumerate(values):
        ax0.text(x, y + 120, f"{y:,}", ha="center", fontsize=8)

    ax1 = fig.add_subplot(gs[0, 1])
    im1 = ax1.imshow(theme_share.to_numpy(), cmap="YlOrRd", aspect="auto")
    ax1.set_title("(b) Theme prevalence by subreddit (%)", fontsize=11, fontweight="bold")
    ax1.set_xticks(np.arange(theme_share.shape[1]))
    ax1.set_yticks(np.arange(theme_share.shape[0]))
    ax1.set_xticklabels(theme_share.columns, fontsize=7, rotation=35, ha="right")
    ax1.set_yticklabels(theme_share.index, fontsize=8)
    for i in range(theme_share.shape[0]):
        for j in range(theme_share.shape[1]):
            ax1.text(j, i, f"{theme_share.iloc[i, j]:.0f}", ha="center", va="center", fontsize=6)
    fig.colorbar(im1, ax=ax1, fraction=0.035, pad=0.02)

    ax2 = fig.add_subplot(gs[1, 0])
    im2 = ax2.imshow(cooc.to_numpy(), cmap="Blues", aspect="auto")
    ax2.set_title("(c) Theme co-occurrence", fontsize=11, fontweight="bold")
    ax2.set_xticks(np.arange(cooc.shape[1]))
    ax2.set_yticks(np.arange(cooc.shape[0]))
    ax2.set_xticklabels(cooc.columns, fontsize=7, rotation=35, ha="right")
    ax2.set_yticklabels(cooc.index, fontsize=8)
    for i in range(cooc.shape[0]):
        for j in range(cooc.shape[1]):
            ax2.text(j, i, str(int(cooc.iloc[i, j])), ha="center", va="center", fontsize=6)
    fig.colorbar(im2, ax=ax2, fraction=0.035, pad=0.02)

    ax3 = fig.add_subplot(gs[1, 1])
    emo_small = emotion.loc[:, [c for c in ["Frustration", "Sadness", "Concern", "Grief", "Anger", "Betrayal", "Hope"] if c in emotion.columns]]
    im3 = ax3.imshow(emo_small.to_numpy(), cmap="Purples", aspect="auto")
    ax3.set_title("(d) Emotion labels by primary theme", fontsize=11, fontweight="bold")
    ax3.set_xticks(np.arange(emo_small.shape[1]))
    ax3.set_yticks(np.arange(emo_small.shape[0]))
    ax3.set_xticklabels(emo_small.columns, fontsize=7, rotation=35, ha="right")
    ax3.set_yticklabels(emo_small.index, fontsize=8)
    for i in range(emo_small.shape[0]):
        for j in range(emo_small.shape[1]):
            ax3.text(j, i, str(int(emo_small.iloc[i, j])), ha="center", va="center", fontsize=6)
    fig.colorbar(im3, ax=ax3, fraction=0.035, pad=0.02)

    fig.suptitle("Deep Analysis of AI Companion Reddit Discussions", fontsize=13, fontweight="bold", y=0.98)
    fig.savefig(path, dpi=260, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)
    PAPER_FIGURES.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA)
    theme_counts, theme_shares = theme_by_subreddit(df)
    cooc = theme_cooccurrence(df)
    emotion = emotion_by_primary_theme(df)
    primary = primary_theme_by_subreddit(df)

    theme_counts.to_csv(OUT_TABLES / "deep_theme_by_subreddit_counts.csv", encoding="utf-8-sig")
    theme_shares.to_csv(OUT_TABLES / "deep_theme_by_subreddit_percent.csv", encoding="utf-8-sig")
    cooc.to_csv(OUT_TABLES / "deep_theme_cooccurrence_counts.csv", encoding="utf-8-sig")
    emotion.to_csv(OUT_TABLES / "deep_emotion_by_primary_theme_counts.csv", encoding="utf-8-sig")
    primary.to_csv(OUT_TABLES / "deep_primary_theme_by_subreddit_counts.csv", encoding="utf-8-sig")

    figures = {
        "deep_theme_subreddit_heatmap.png": lambda p: save_heatmap(theme_shares.round(0), "Theme Prevalence by Subreddit (%)", p, "YlOrRd", ".1f"),
        "deep_theme_cooccurrence_matrix.png": lambda p: save_heatmap(cooc, "Theme Co-occurrence Matrix", p, "Blues", "d"),
        "deep_emotion_primary_theme_heatmap.png": lambda p: save_heatmap(emotion, "Emotion Labels by Primary Theme", p, "Purples", "d"),
        "deep_primary_theme_stacked_by_subreddit.png": lambda p: save_stacked_primary_theme(primary, p),
        "deep_dataset_pipeline_funnel.png": lambda p: save_funnel(df, p),
    }
    for name, fn in figures.items():
        out = OUT_FIGURES / name
        fn(out)
        (PAPER_FIGURES / name).write_bytes(out.read_bytes())

    composite = OUT_FIGURES / "deep_analysis_dashboard.png"
    save_composite_dashboard(OUT_FIGURES / "deep_dataset_pipeline_funnel.png", theme_shares.round(0), cooc, emotion, composite)
    (PAPER_FIGURES / "deep_analysis_dashboard.png").write_bytes(composite.read_bytes())

    print("Generated deep analysis figures and tables")
    print(f"Relevant records: {len(df)}")
    print(f"Top subreddit counts: {df['subreddit'].value_counts().to_dict()}")
    print(f"Primary theme counts: {df['llm_primary_theme'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()

