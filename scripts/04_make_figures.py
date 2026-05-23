"""Generate figures for OSN Lab 1."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "outputs" / "tables"
FIGURE_DIR = ROOT / "outputs" / "figures"


def save_bar(df: pd.DataFrame, x: str, y: str, title: str, xlabel: str, ylabel: str, path: Path, rotate: int = 0) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df[x].astype(str), df[y], color="#3B7EA1")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", rotation=rotate)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def save_monthly_trend(df: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["month"].astype(str), df["records"], marker="o", color="#6C8E3F", linewidth=2)
    ax.set_title("Posting Trend by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Records")
    ax.tick_params(axis="x", rotation=60)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def save_theme_share(df: pd.DataFrame, path: Path) -> None:
    plot_df = df.sort_values("records", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(plot_df["theme"].astype(str), plot_df["records"], color="#B65F50")
    ax.set_title("Theme Distribution")
    ax.set_xlabel("Records")
    ax.set_ylabel("Theme")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main() -> None:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    by_subreddit = pd.read_csv(TABLE_DIR / "records_by_subreddit.csv")
    by_month = pd.read_csv(TABLE_DIR / "records_by_month.csv")
    theme_counts = pd.read_csv(TABLE_DIR / "theme_counts.csv")
    keyword_counts = pd.read_csv(TABLE_DIR / "keyword_counts.csv").head(15)

    save_bar(
        by_subreddit,
        "subreddit",
        "records",
        "Records by Subreddit",
        "Subreddit",
        "Records",
        FIGURE_DIR / "records_by_subreddit.png",
        rotate=30,
    )
    save_monthly_trend(by_month, FIGURE_DIR / "posting_trend_by_month.png")
    save_theme_share(theme_counts, FIGURE_DIR / "theme_distribution.png")
    save_bar(
        keyword_counts,
        "keyword",
        "count",
        "Top Keyword Frequencies",
        "Keyword",
        "Count",
        FIGURE_DIR / "keyword_frequencies.png",
        rotate=35,
    )
    print(f"Figures written to {FIGURE_DIR}")


if __name__ == "__main__":
    main()

