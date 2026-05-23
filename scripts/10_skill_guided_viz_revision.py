from __future__ import annotations

import itertools
import math
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "llm_relevant_dataset.csv"
PAPER_DIR = ROOT / "paper"
VIZ_DIR = PAPER_DIR / "viz"
FIG_DIRS = [ROOT / "outputs" / "figures", PAPER_DIR / "figures"]
TABLE_DIR = ROOT / "outputs" / "tables"

THEME_LABELS = {
    "filtering_and_censorship": "Filtering /\ncensorship",
    "loss_of_intimacy_or_personality": "Loss of\nintimacy",
    "memory_and_continuity": "Memory /\ncontinuity",
    "update_related_grief": "Update\ngrief",
    "migration_or_platform_switching": "Migration /\nswitching",
    "workaround_discussion": "Workarounds",
}

CLAIMS = {
    "Affective safety": {
        "themes": ["filtering_and_censorship", "loss_of_intimacy_or_personality"],
        "claim": "Filters are experienced as social interruptions, not only moderation events.",
        "surprise": "A purely safety-oriented filter would not be expected to co-occur so often with intimacy loss.",
    },
    "Update grief": {
        "themes": ["update_related_grief", "loss_of_intimacy_or_personality", "memory_and_continuity"],
        "claim": "Updates become relationship events when they alter personality, memory, or permitted intimacy.",
        "surprise": "A product-update discussion would not usually contain grief, betrayal, and sadness labels.",
    },
    "Memory paradox": {
        "themes": ["memory_and_continuity", "update_related_grief"],
        "claim": "Users want persistent memory even though persistence implies sensitive relational data retention.",
        "surprise": "Privacy-sensitive users still ask for continuity when memory sustains the companion relationship.",
    },
    "User risk management": {
        "themes": ["migration_or_platform_switching", "workaround_discussion", "filtering_and_censorship"],
        "claim": "Migration, backups, and workarounds are user-side risk management responses to platform control.",
        "surprise": "Workaround discussion is not just misuse; it often appears as planning for platform instability.",
    },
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
    "anxiety",
    "relief",
]

PALETTE = {
    "blue": "#0077BB",
    "cyan": "#33BBEE",
    "teal": "#009988",
    "orange": "#EE7733",
    "red": "#CC3311",
    "magenta": "#EE3377",
    "grey": "#BBBBBB",
    "black": "#000000",
    "yellow": "#E6AB02",
    "purple": "#7570B3",
}


def split_tags(value: object) -> list[str]:
    if pd.isna(value):
        return []
    return [part.strip() for part in str(value).split(";") if part.strip()]


def save_all(fig: plt.Figure, name: str) -> None:
    for fig_dir in FIG_DIRS:
        fig_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(fig_dir / name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.titlesize": 9,
            "axes.labelsize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
        }
    )


def add_lists(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["theme_list"] = df["llm_themes"].map(split_tags)
    df["emotion_list"] = df["llm_emotion_labels"].map(split_tags)
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["quarter"] = df["timestamp_dt"].dt.to_period("Q").astype(str)
    df["text_len"] = df["body"].fillna("").str.len()
    return df


def build_claim_membership(df: pd.DataFrame) -> dict[str, pd.Series]:
    membership: dict[str, pd.Series] = {}
    for claim_name, cfg in CLAIMS.items():
        target = set(cfg["themes"])
        membership[claim_name] = df["theme_list"].map(lambda xs: bool(target.intersection(xs)))
    return membership


def write_data_summary(df: pd.DataFrame, claim_membership: dict[str, pd.Series]) -> None:
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    schema_rows = []
    for col in df.columns:
        schema_rows.append(
            f"| `{col}` | {df[col].dtype} | non-empty: {int(df[col].notna().sum())} |"
        )
    group_counts = df["subreddit"].value_counts().to_dict()
    primary_counts = df["llm_primary_theme"].value_counts().to_dict()
    claim_counts = {name: int(mask.sum()) for name, mask in claim_membership.items()}
    content = f"""# Data Summary

## Source
- Path: `{DATA_PATH}`
- Format: CSV
- Unit of observation: one Reddit post selected as LLM-relevant.
- Rows: {len(df)}
- Columns: {len(df.columns)}

## Schema
| Column | Type | Coverage |
|---|---:|---:|
{chr(10).join(schema_rows)}

## Group Counts
- Subreddits: {group_counts}
- LLM primary themes: {primary_counts}
- Claim memberships: {claim_counts}

## Quality Notes
- The final analytic sample contains 102 LLM-relevant posts selected from a 150-post review set.
- The sample supports descriptive thematic analysis, not population-level statistical inference.
- Small groups such as r/KindroidAI should be interpreted cautiously.
- Multi-label fields are semicolon-separated and intentionally allow one post to support several claims.
- Timestamps are available for all rows, enabling quarter-level trend inspection.
"""
    (VIZ_DIR / "data_summary.md").write_text(content, encoding="utf-8")


def write_exploration_log(df: pd.DataFrame, claim_membership: dict[str, pd.Series]) -> None:
    theme_counter = Counter(itertools.chain.from_iterable(df["theme_list"]))
    emotion_counter = Counter(itertools.chain.from_iterable(df["emotion_list"]))
    quarters = df["quarter"].value_counts().sort_index().to_dict()
    claim_by_subreddit = {}
    for claim_name, mask in claim_membership.items():
        claim_by_subreddit[claim_name] = df.loc[mask, "subreddit"].value_counts().to_dict()

    content = f"""# Exploration Log

## Raw Numbers Before Production Figures
- Theme totals: {dict(theme_counter)}
- Emotion totals: {dict(emotion_counter)}
- Quarter counts: {quarters}
- Claim counts by subreddit: {claim_by_subreddit}

## Main Patterns
1. Loss of intimacy/personality, update grief, filtering/censorship, migration, and memory continuity are not isolated categories. They heavily overlap.
2. r/MyBoyfriendIsAI and r/replika carry the strongest relationship-continuity signal, while r/CharacterAI is more filter/moderation focused.
3. Frustration is common across claims, but grief and betrayal concentrate around update grief.
4. Migration and workaround posts should be read as risk management behavior, not only evasion or platform shopping.

## Surprises
1. Memory continuity is emotionally valued even though persistent memory creates privacy and data-retention concerns.
2. Workaround discussion often appears in posts that also discuss filters and migration, suggesting users treat platform control as an operational risk.
3. The final sample is small, so the strongest evidence should combine counts with representative excerpts.

## Figure Jobs
- Claim evidence matrix: establish the four paper claims and their evidence strength.
- Theme network: show why isolated tag frequencies understate the relational structure.
- Community-theme-emotion triptych: connect subreddit context, primary theme, and emotional register.
- Temporal claim bursts: test whether the themes are stable or clustered in periods.
- Quote evidence panel: keep qualitative evidence visible rather than burying it in prose.
"""
    (VIZ_DIR / "exploration_log.md").write_text(content, encoding="utf-8")


def claim_evidence_tables(df: pd.DataFrame, claim_membership: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for claim_name, mask in claim_membership.items():
        sub = df.loc[mask]
        theme_counts = Counter(itertools.chain.from_iterable(sub["theme_list"]))
        emotion_counts = Counter(itertools.chain.from_iterable(sub["emotion_list"]))
        top_quote = ""
        if not sub.empty:
            ranked = sub.assign(score=sub["llm_confidence"].fillna(0) + sub["llm_relevance_score"].fillna(0))
            top_quote = ranked.sort_values("score", ascending=False)["llm_representative_quote"].iloc[0]
        rows.append(
            {
                "claim": claim_name,
                "records": len(sub),
                "communities": sub["subreddit"].nunique(),
                "top_primary_theme": sub["llm_primary_theme"].value_counts().index[0] if len(sub) else "",
                "top_emotion": emotion_counts.most_common(1)[0][0] if emotion_counts else "",
                "target_theme_hits": sum(theme_counts[t] for t in CLAIMS[claim_name]["themes"]),
                "representative_quote": top_quote,
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(TABLE_DIR / "skill_claim_evidence_matrix.csv", index=False)
    return out


def quote_bank(df: pd.DataFrame, claim_membership: dict[str, pd.Series]) -> pd.DataFrame:
    preferred = {
        "Affective safety": {
            "themes": {"filtering_and_censorship"},
            "keywords": ["refusal", "filter", "censor", "trigger", "scripted", "cold-start"],
        },
        "Update grief": {
            "themes": {"update_related_grief"},
            "keywords": ["shocked", "confused", "devastated", "betrayed", "grief", "changed"],
        },
        "Memory paradox": {
            "themes": {"memory_and_continuity"},
            "keywords": ["remember", "memory", "continuity", "context"],
        },
        "User risk management": {
            "themes": {"migration_or_platform_switching", "workaround_discussion"},
            "keywords": ["backup", "switch", "migration", "alternative", "plan", "workaround"],
        },
    }
    rows = []
    for claim_name, mask in claim_membership.items():
        sub = df.loc[mask].copy()
        cfg = preferred[claim_name]
        sub["quote_lower"] = sub["llm_representative_quote"].fillna("").str.lower()
        sub["theme_bonus"] = sub["theme_list"].map(lambda xs: len(set(xs).intersection(cfg["themes"])))
        sub["keyword_bonus"] = sub["quote_lower"].map(
            lambda q: sum(1 for kw in cfg["keywords"] if kw in q)
        )
        sub["sentiment_bonus"] = sub["llm_sentiment"].map({"negative": 0.3, "mixed": 0.15, "positive": -0.2}).fillna(0)
        sub["score"] = (
            sub["llm_confidence"].fillna(0)
            + sub["llm_relevance_score"].fillna(0)
            + sub["theme_bonus"] * 2.0
            + sub["keyword_bonus"] * 1.5
            + sub["sentiment_bonus"]
        )
        for _, row in sub.sort_values("score", ascending=False).head(3).iterrows():
            rows.append(
                {
                    "claim": claim_name,
                    "analysis_id": row["analysis_id"],
                    "subreddit": row["subreddit"],
                    "primary_theme": row["llm_primary_theme"],
                    "emotions": row["llm_emotion_labels"],
                    "quote": row["llm_representative_quote"],
                    "reason": row["llm_reason"],
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(TABLE_DIR / "skill_claim_quote_bank.csv", index=False)
    return out


def plot_claim_matrix(evidence: pd.DataFrame) -> None:
    metrics = evidence.set_index("claim")[["records", "communities", "target_theme_hits"]].copy()
    norm = metrics.copy()
    for col in norm.columns:
        max_val = max(norm[col].max(), 1)
        norm[col] = norm[col] / max_val

    fig, ax = plt.subplots(figsize=(6.9, 2.75))
    im = ax.imshow(norm.values, cmap="YlGnBu", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(norm.columns)))
    ax.set_xticklabels(["Records", "Communities", "Target-theme hits"])
    ax.set_yticks(range(len(norm.index)))
    ax.set_yticklabels(norm.index)
    ax.set_title("Claim Evidence Matrix", fontsize=10, weight="bold")
    for i, claim in enumerate(metrics.index):
        for j, col in enumerate(metrics.columns):
            ax.text(j, i, str(int(metrics.loc[claim, col])), ha="center", va="center", fontsize=8)
    for i, row in evidence.iterrows():
        ax.text(
            3.05,
            i,
            f"Primary: {row['top_primary_theme'].replace('_', ' ')}\nEmotion: {row['top_emotion']}",
            va="center",
            fontsize=7,
        )
    ax.set_xlim(-0.5, 4.65)
    ax.spines[:].set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.015, label="Normalized strength")
    save_all(fig, "skill_claim_evidence_matrix.png")


def plot_theme_network(df: pd.DataFrame) -> pd.DataFrame:
    themes = list(THEME_LABELS)
    counts = Counter(itertools.chain.from_iterable(df["theme_list"]))
    edges = defaultdict(int)
    for xs in df["theme_list"]:
        for a, b in itertools.combinations(sorted(set(xs)), 2):
            edges[(a, b)] += 1

    edge_df = pd.DataFrame(
        [{"theme_a": a, "theme_b": b, "cooccurrence": c} for (a, b), c in edges.items()]
    ).sort_values("cooccurrence", ascending=False)
    edge_df.to_csv(TABLE_DIR / "skill_theme_network_edges.csv", index=False)

    pos = {
        "loss_of_intimacy_or_personality": (0.0, 1.10),
        "filtering_and_censorship": (1.08, 0.42),
        "workaround_discussion": (1.00, -0.68),
        "migration_or_platform_switching": (0.0, -1.08),
        "update_related_grief": (-1.08, -0.42),
        "memory_and_continuity": (-1.08, 0.42),
    }
    fig, ax = plt.subplots(figsize=(6.9, 3.35))
    max_edge = max(edges.values()) if edges else 1
    top_edges = set(edge_df.head(8).apply(lambda r: tuple(sorted((r["theme_a"], r["theme_b"]))), axis=1))
    for (a, b), c in edges.items():
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        is_top = tuple(sorted((a, b))) in top_edges
        ax.plot(
            [x1, x2],
            [y1, y2],
            color="#585858" if is_top else "#B8B8B8",
            lw=0.35 + 4.2 * c / max_edge,
            alpha=0.42 if is_top else 0.18,
            zorder=1,
        )
    max_count = max(counts.values()) if counts else 1
    colors = [PALETTE["blue"], PALETTE["orange"], PALETTE["teal"], PALETTE["red"], PALETTE["purple"], PALETTE["cyan"]]
    label_pos = {
        "loss_of_intimacy_or_personality": (-0.44, 1.21, "right"),
        "filtering_and_censorship": (1.02, 0.80, "center"),
        "workaround_discussion": (1.02, -1.00, "center"),
        "migration_or_platform_switching": (0.0, -1.49, "center"),
        "update_related_grief": (-1.34, -0.77, "right"),
        "memory_and_continuity": (-1.34, 0.75, "right"),
    }
    for idx, theme in enumerate(themes):
        x, y = pos[theme]
        size = 430 + 1500 * counts[theme] / max_count
        ax.scatter([x], [y], s=size, color=colors[idx], edgecolor="white", linewidth=1.2, zorder=3)
        ax.text(x, y, str(counts[theme]), ha="center", va="center", color="white", fontsize=9, weight="bold", zorder=4)
        label_x, label_y, ha = label_pos[theme]
        wrapped = "\n".join(textwrap.wrap(THEME_LABELS[theme].replace("\n", " "), width=13))
        ax.text(label_x, label_y, wrapped, ha=ha, va="center", fontsize=7.2, zorder=5)

    ax.text(1.86, 1.25, "Strongest co-occurrences", fontsize=8.2, weight="bold", ha="left", va="top")
    for row_idx, (_, row) in enumerate(edge_df.head(7).iterrows()):
        y = 1.04 - row_idx * 0.255
        a = THEME_LABELS[row["theme_a"]].replace("\n", " ")
        b = THEME_LABELS[row["theme_b"]].replace("\n", " ")
        line = textwrap.fill(f"{a} + {b}", width=28)
        ax.text(1.86, y, line, fontsize=6.5, ha="left", va="top")
        ax.text(3.34, y, str(int(row["cooccurrence"])), fontsize=7.0, ha="right", va="top", weight="bold")
    ax.plot([1.70, 1.70], [-1.22, 1.28], color="#DDDDDD", lw=0.8)
    ax.set_title("Theme Co-occurrence Network", fontsize=10, weight="bold")
    ax.set_axis_off()
    ax.set_xlim(-1.66, 3.42)
    ax.set_ylim(-1.62, 1.42)
    save_all(fig, "skill_theme_cooccurrence_network.png")
    return edge_df


def plot_triptych(df: pd.DataFrame) -> None:
    themes = list(THEME_LABELS)
    theme_colors = {
        themes[0]: PALETTE["blue"],
        themes[1]: PALETTE["orange"],
        themes[2]: PALETTE["teal"],
        themes[3]: PALETTE["red"],
        themes[4]: PALETTE["purple"],
        themes[5]: PALETTE["cyan"],
    }
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 3.35), gridspec_kw={"width_ratios": [1.35, 1.1, 1.0]})

    # Panel A: primary theme composition by subreddit.
    primary = pd.crosstab(df["subreddit"], df["llm_primary_theme"]).reindex(columns=themes, fill_value=0)
    primary = primary.loc[primary.sum(axis=1).sort_values(ascending=False).index]
    left = np.zeros(len(primary))
    y = np.arange(len(primary))
    for theme in themes:
        vals = primary[theme].values
        axes[0].barh(y, vals, left=left, color=theme_colors[theme], label=THEME_LABELS[theme].replace("\n", " "))
        left += vals
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(primary.index)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Records")
    axes[0].set_title("(a) Primary theme by community")

    # Panel B: primary theme vs sentiment.
    sentiment = pd.crosstab(df["llm_primary_theme"], df["llm_sentiment"]).reindex(index=themes, fill_value=0)
    sentiment = sentiment.reindex(columns=["negative", "mixed", "positive"], fill_value=0)
    im = axes[1].imshow(sentiment.values, cmap="PuBu", aspect="auto")
    axes[1].set_xticks(range(len(sentiment.columns)))
    axes[1].set_xticklabels(sentiment.columns, rotation=35, ha="right")
    axes[1].set_yticks(range(len(sentiment.index)))
    axes[1].set_yticklabels([THEME_LABELS[t].replace("\n", " ") for t in sentiment.index], fontsize=6.5)
    axes[1].set_title("(b) Sentiment by primary theme")
    for i in range(sentiment.shape[0]):
        for j in range(sentiment.shape[1]):
            axes[1].text(j, i, str(int(sentiment.iloc[i, j])), ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=axes[1], fraction=0.045, pad=0.02)

    # Panel C: emotion totals.
    emotion_counts = Counter(itertools.chain.from_iterable(df["emotion_list"]))
    emotion_vals = pd.Series({e: emotion_counts[e] for e in EMOTION_ORDER if emotion_counts[e] > 0}).sort_values()
    axes[2].barh(emotion_vals.index, emotion_vals.values, color=PALETTE["grey"], edgecolor=PALETTE["black"], linewidth=0.4)
    axes[2].set_xlabel("Labels")
    axes[2].set_title("(c) Emotion vocabulary")
    for i, v in enumerate(emotion_vals.values):
        axes[2].text(v + 0.6, i, str(int(v)), va="center", fontsize=8)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.00))
    fig.suptitle("Community, Theme, and Emotion Structure", y=0.98, fontsize=10, weight="bold")
    fig.tight_layout(rect=[0, 0.12, 1, 0.92])
    save_all(fig, "skill_community_theme_emotion_triptych.png")


def plot_temporal_claims(df: pd.DataFrame, claim_membership: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for claim_name, mask in claim_membership.items():
        for quarter, count in df.loc[mask, "quarter"].value_counts().items():
            rows.append({"quarter": quarter, "claim": claim_name, "records": int(count)})
    qdf = pd.DataFrame(rows)
    pivot = qdf.pivot_table(index="quarter", columns="claim", values="records", aggfunc="sum", fill_value=0)
    pivot = pivot.sort_index()
    pivot.to_csv(TABLE_DIR / "skill_temporal_claim_bursts.csv")

    fig, ax = plt.subplots(figsize=(6.9, 2.85))
    colors = [PALETTE["blue"], PALETTE["red"], PALETTE["teal"], PALETTE["purple"]]
    x = np.arange(len(pivot.index))
    bottom = np.zeros(len(pivot))
    for color, claim in zip(colors, CLAIMS):
        vals = pivot.get(claim, pd.Series(0, index=pivot.index)).values
        ax.bar(x, vals, bottom=bottom, label=claim, color=color, width=0.75)
        bottom += vals
    ax.set_xticks(x)
    ax.set_xticklabels(pivot.index, rotation=45, ha="right")
    ax.set_ylabel("Claim-linked records")
    ax.set_title("Temporal Concentration of Claim Evidence", fontsize=10, weight="bold")
    ax.legend(loc="upper left", ncol=2, frameon=False)
    if len(bottom):
        top_idx = int(np.argmax(bottom))
        ax.annotate(
            f"Peak: {pivot.index[top_idx]}",
            xy=(top_idx, bottom[top_idx]),
            xytext=(top_idx, bottom[top_idx] + max(bottom) * 0.18),
            ha="center",
            arrowprops={"arrowstyle": "->", "lw": 0.8, "color": PALETTE["black"]},
        )
    save_all(fig, "skill_temporal_claim_bursts.png")
    return pivot


def plot_quote_panel(quotes: pd.DataFrame) -> None:
    rows = quotes.groupby("claim").head(1).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.9, 3.35))
    ax.set_axis_off()
    ax.text(0.5, 0.96, "Representative Evidence Panel", fontsize=10, weight="bold", ha="center", va="top")
    y_positions = np.linspace(0.80, 0.17, len(rows))
    claim_colors = [PALETTE["blue"], PALETTE["red"], PALETTE["teal"], PALETTE["purple"]]
    for y, (_, row), color in zip(y_positions, rows.iterrows(), claim_colors):
        ax.text(0.01, y, "\n".join(textwrap.wrap(row["claim"], width=18)), fontsize=8, weight="bold", color=color, va="top")
        meta = f"{row['subreddit']} | {row['primary_theme'].replace('_', ' ')} | {row['emotions']}"
        ax.text(0.24, y, textwrap.shorten(meta, width=82, placeholder="..."), fontsize=6.7, color="#555555", va="top")
        quote = textwrap.fill(str(row["quote"]).replace("\n", " "), width=92)
        quote = "\n".join(quote.splitlines()[:2])
        ax.text(0.24, y - 0.045, f'"{quote}"', fontsize=7.4, va="top")
        ax.plot([0.01, 0.99], [y - 0.125, y - 0.125], color="#DDDDDD", lw=0.6)
    save_all(fig, "skill_representative_evidence_panel.png")


def write_plot_contexts() -> None:
    contexts = {
        "plot_context_claim_matrix.md": (
            "Which paper claims have the broadest evidence?",
            "The final analysis should be organized around four claim clusters rather than loose tag counts.",
            "skill_claim_evidence_matrix.png",
            "Claim evidence matrix",
            "Look at the record and community columns: every claim appears across multiple communities, but update grief and affective safety carry the strongest record-level support.",
        ),
        "plot_context_theme_network.md": (
            "Are themes independent or structurally coupled?",
            "AI companion complaints bundle filters, updates, memory, intimacy loss, and migration into the same lived event.",
            "skill_theme_cooccurrence_network.png",
            "Theme co-occurrence network",
            "Look at the thickest edges around update grief, loss of intimacy, filtering, and memory. The network shows why isolated frequencies understate the relationship-centered structure.",
        ),
        "plot_context_triptych.md": (
            "How do community context, primary theme, and emotion fit together?",
            "Different subreddits emphasize different risks, while frustration cuts across most themes.",
            "skill_community_theme_emotion_triptych.png",
            "Community-theme-emotion triptych",
            "Look at CharacterAI's filter-centered profile and the heavier relationship-continuity profile in r/replika and r/MyBoyfriendIsAI.",
        ),
        "plot_context_temporal.md": (
            "Are the claims stable across time or concentrated in bursts?",
            "The discussion appears in waves, which is consistent with product changes and community reactions rather than random background noise.",
            "skill_temporal_claim_bursts.png",
            "Temporal claim bursts",
            "Look at the peak quarter and the stacked composition: multiple claims rise together, suggesting compound platform events.",
        ),
        "plot_context_quote_panel.md": (
            "Which concrete excerpts anchor each claim?",
            "Quantitative label patterns need representative text excerpts because the lab is qualitative and interpretive.",
            "skill_representative_evidence_panel.png",
            "Representative evidence panel",
            "Look at the paired metadata and quote: each claim is tied to a concrete post rather than an abstract label.",
        ),
    }
    for file_name, (question, claim, filename, plot_type, look_here) in contexts.items():
        content = f"""# Plot Context

## Intent
- Question: {question}
- Claim: {claim}
- Prediction: The data should show cross-community support rather than a single isolated subreddit pattern.
- Surprise condition: A claim appears only in one small community or rests only on one emotion label.
- Figure role: evidence / deep-dive.

## Data
- Source: `{DATA_PATH}`
- Rows: 102 LLM-relevant Reddit posts.
- Filtering: only rows marked relevant by the DeepSeek-assisted review are used.
- Group variables: subreddit, LLM primary theme, multi-label themes, sentiment, emotion labels, quarter.

## Plot Design
- Plot type: {plot_type}
- Library: matplotlib / pandas
- Sizing: double column where needed, single-column compatible when separated.
- Color palette: colorblind-aware blue, orange, teal, red, purple, cyan.
- Filename: `{filename}`

## WALTER Narration
- W (Hypothesis): {question}
- A (Axes): Axes encode claim, theme, community, emotion, or quarter depending on the figure.
- L (Look here): {look_here}
- T (Trend): The final evidence is structured by recurring claim clusters rather than isolated keywords.
- E (Exception): Small communities should not be overgeneralized; their value is comparative rather than representative.
- R (Result): {claim}

## Post-Visualization Notes
- This figure should be interpreted with the representative quote panel and the final review dataset.
"""
        (VIZ_DIR / file_name).write_text(content, encoding="utf-8")


def write_walter_notes() -> None:
    notes = """# WALTER Notes for Final Figures

## Claim Evidence Matrix
- W: Do the paper's four main claims have enough evidence to organize the report?
- A: Rows are claim clusters; columns are records, communities, and target-theme hits.
- L: Focus on whether each claim appears across multiple communities.
- T: All four claims have multi-community support, with update grief and affective safety strongest.
- E: Workaround/risk management is smaller and should be framed as an observed behavior, not a population-wide tendency.
- R: The paper should use claim clusters as the primary structure.

## Theme Co-occurrence Network
- W: Are themes independent labels?
- A: Nodes are themes; node size is theme frequency; edge width is co-occurrence.
- L: Focus on edges among update grief, intimacy loss, filtering, and memory.
- T: The strongest evidence forms a dense relational cluster.
- E: Workaround discussion is more peripheral but still connects to migration and filters.
- R: Safety and update mechanisms are experienced as bundled relational disruptions.

## Community-Theme-Emotion Triptych
- W: Do communities discuss the same risk profile?
- A: The panels show primary theme by community, sentiment by primary theme, and emotion totals.
- L: Compare CharacterAI with r/replika and r/MyBoyfriendIsAI.
- T: CharacterAI is more filter-centered; relationship-centered communities show heavier intimacy and update themes.
- E: Frustration appears almost everywhere, so it should not be treated as a precise diagnostic label.
- R: Community context changes the meaning of the same technical intervention.

## Temporal Claim Bursts
- W: Are claims evenly distributed over time?
- A: The x-axis is quarter; stacked bars are claim-linked records.
- L: Focus on quarters where several claim categories rise together.
- T: Several claims cluster in the same periods.
- E: Sparse quarters should be read as low sample density, not absence of the phenomenon.
- R: Platform change discussions appear as waves, which fits the update and safety-review framing.

## Representative Evidence Panel
- W: What concrete text anchors each claim?
- A: Rows are claims; each row shows subreddit, primary theme, emotions, and one quote.
- L: Read metadata and quote together.
- T: The labels correspond to recognizable user narratives.
- E: Quotes are illustrative, not standalone proof.
- R: The qualitative excerpts make the label-based analysis auditable.
"""
    (VIZ_DIR / "walter_notes.md").write_text(notes, encoding="utf-8")


def main() -> None:
    setup_style()
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    df = add_lists(pd.read_csv(DATA_PATH))
    claim_membership = build_claim_membership(df)

    write_data_summary(df, claim_membership)
    write_exploration_log(df, claim_membership)
    write_plot_contexts()
    write_walter_notes()

    evidence = claim_evidence_tables(df, claim_membership)
    quotes = quote_bank(df, claim_membership)
    plot_claim_matrix(evidence)
    plot_theme_network(df)
    plot_triptych(df)
    plot_temporal_claims(df, claim_membership)
    plot_quote_panel(quotes)

    print("Wrote skill-guided visualization artifacts")
    print(f"Data rows: {len(df)}")
    print(f"Viz directory: {VIZ_DIR}")


if __name__ == "__main__":
    main()
