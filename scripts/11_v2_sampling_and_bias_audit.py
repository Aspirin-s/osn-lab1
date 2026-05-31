from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_V2 = ROOT / "data" / "v2"
OUTPUT_V2 = ROOT / "outputs" / "v2"
TABLE_DIR = OUTPUT_V2 / "tables"
FIGURE_DIR = OUTPUT_V2 / "figures"

CANDIDATE_PATH = DATA_PROCESSED / "valid_ai_companion_security_review_dataset.csv"
TOP150_LLM_PATH = DATA_PROCESSED / "final_review_dataset_150_llm_labeled.csv"

RANDOM_SEED = 3230101607
HIGH_SCORE_N = 150
RANDOM_N = 150
MANUAL_REVIEW_TARGET = 80

THEME_ORDER = [
    "filtering_and_censorship",
    "update_related_grief",
    "loss_of_intimacy_or_personality",
    "memory_and_continuity",
    "migration_or_platform_switching",
    "workaround_discussion",
]

SAFETY_COUNTER_PATTERN = re.compile(
    r"\b(safety|safe|safeguard|guardrail|minor|minors|protect|protection|"
    r"necessary|understand why|good that|reasonable|healthy boundary)\b",
    re.IGNORECASE,
)

QUOTE_RISK_PATTERN = re.compile(
    r"\b(claude|memory|remember|remembers|forget|forgot|continuity|context)\b",
    re.IGNORECASE,
)


def ensure_dirs() -> None:
    for path in (DATA_V2, TABLE_DIR, FIGURE_DIR):
        path.mkdir(parents=True, exist_ok=True)


def clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value)


def split_tags(value: object) -> list[str]:
    text = clean_text(value)
    if not text.strip():
        return []
    return [part.strip() for part in re.split(r"[;|,]", text) if part.strip()]


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    ts = pd.to_datetime(out["timestamp"], errors="coerce", utc=True)
    out["date"] = ts.dt.strftime("%Y-%m-%d").fillna("")
    out["year_month"] = ts.dt.strftime("%Y-%m").fillna("")
    year = ts.dt.year.astype("Int64").astype(str)
    quarter = ts.dt.quarter.astype("Int64").astype(str)
    out["year_quarter"] = (year + "Q" + quarter).where(ts.notna(), "")
    out["year"] = ts.dt.year.astype("Int64")
    return out


def add_text_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    title = out["title"].map(clean_text)
    body = out["body"].map(clean_text)
    out["combined_text"] = (title + "\n\n" + body).str.strip()
    out["excerpt_900"] = out["combined_text"].map(lambda value: value[:900].replace("\n", " "))
    out["contains_safety_counterpoint"] = out["combined_text"].map(
        lambda value: bool(SAFETY_COUNTER_PATTERN.search(value))
    )
    out["contains_quote_risk_terms"] = out["combined_text"].map(
        lambda value: bool(QUOTE_RISK_PATTERN.search(value))
    )
    return out


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    candidates = pd.read_csv(CANDIDATE_PATH)
    top150 = pd.read_csv(TOP150_LLM_PATH)

    candidates = candidates.drop_duplicates("record_id").copy()
    top150 = top150.drop_duplicates("record_id").copy()

    llm_cols = [
        col
        for col in top150.columns
        if col.startswith("llm_") or col in {"final_review_status"}
    ]
    candidates = candidates.merge(top150[["record_id", *llm_cols]], on="record_id", how="left")
    candidates["was_in_v1_top150"] = candidates["record_id"].isin(top150["record_id"])
    candidates = add_time_features(candidates)
    candidates = add_text_features(candidates)
    return candidates, top150


def high_score_sample(df: pd.DataFrame, n: int = HIGH_SCORE_N) -> pd.DataFrame:
    sort_cols = ["relevance_score", "theme_count", "word_count", "timestamp", "record_id"]
    ascending = [False, False, False, False, True]
    return df.sort_values(sort_cols, ascending=ascending).head(n).copy()


def proportional_stratified_sample(
    df: pd.DataFrame,
    strata_cols: list[str],
    target_n: int,
    seed: int,
) -> pd.DataFrame:
    counts = df.groupby(strata_cols, dropna=False).size().rename("count").reset_index()
    counts["raw_alloc"] = counts["count"] / counts["count"].sum() * target_n
    counts["alloc"] = counts["raw_alloc"].map(math.floor).astype(int)
    counts["alloc"] = counts[["alloc", "count"]].min(axis=1)

    remaining = target_n - int(counts["alloc"].sum())
    counts["residual"] = counts["raw_alloc"] - counts["alloc"]
    counts = counts.sort_values(["residual", "count"], ascending=[False, False]).reset_index(drop=True)

    cursor = 0
    while remaining > 0 and cursor < len(counts) * 4:
        idx = cursor % len(counts)
        if counts.at[idx, "alloc"] < counts.at[idx, "count"]:
            counts.at[idx, "alloc"] += 1
            remaining -= 1
        cursor += 1

    parts: list[pd.DataFrame] = []
    for idx, row in counts.iterrows():
        n = int(row["alloc"])
        if n <= 0:
            continue
        mask = pd.Series(True, index=df.index)
        for col in strata_cols:
            mask &= df[col].fillna("").eq(clean_text(row[col]))
        group = df.loc[mask]
        parts.append(group.sample(n=n, random_state=seed + idx, replace=False))

    sampled = pd.concat(parts, ignore_index=True) if parts else df.head(0).copy()
    if len(sampled) < target_n:
        remaining_pool = df.loc[~df["record_id"].isin(sampled["record_id"])]
        fill_n = min(target_n - len(sampled), len(remaining_pool))
        fill = remaining_pool.sample(n=fill_n, random_state=seed + 9001, replace=False)
        sampled = pd.concat([sampled, fill], ignore_index=True)
    return sampled.drop_duplicates("record_id").head(target_n).copy()


def distribution_by_column(
    pool: pd.DataFrame,
    high: pd.DataFrame,
    random_sample: pd.DataFrame,
    column: str,
) -> pd.DataFrame:
    labels = [
        ("candidate_pool", pool),
        ("high_score_sample", high),
        ("stratified_random_sample", random_sample),
    ]
    values = sorted(set(pool[column].dropna().astype(str)))
    rows = []
    for value in values:
        row = {column: value}
        for label, frame in labels:
            total = len(frame)
            count = int(frame[column].astype(str).eq(value).sum())
            row[f"{label}_count"] = count
            row[f"{label}_share"] = count / total if total else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def theme_distribution(
    pool: pd.DataFrame,
    high: pd.DataFrame,
    random_sample: pd.DataFrame,
) -> pd.DataFrame:
    frames = [
        ("candidate_pool", pool),
        ("high_score_sample", high),
        ("stratified_random_sample", random_sample),
    ]
    rows = []
    for theme in THEME_ORDER:
        row = {"theme": theme}
        for label, frame in frames:
            count = int(frame["themes"].map(lambda value: theme in split_tags(value)).sum())
            row[f"{label}_count"] = count
            row[f"{label}_share"] = count / len(frame) if len(frame) else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def add_bucket(
    selected: dict[str, tuple[pd.Series, set[str]]],
    frame: pd.DataFrame,
    reason: str,
    n: int,
    seed: int,
    sort_cols: list[str] | None = None,
    ascending: list[bool] | None = None,
) -> None:
    if len(selected) >= MANUAL_REVIEW_TARGET:
        return
    pool = frame.loc[~frame["record_id"].isin(selected.keys())].copy()
    if pool.empty:
        return
    if sort_cols:
        pool = pool.sort_values(sort_cols, ascending=ascending or [True] * len(sort_cols))
        chosen = pool.head(n)
    else:
        chosen = pool.sample(n=min(n, len(pool)), random_state=seed, replace=False)
    for _, row in chosen.iterrows():
        rid = clean_text(row["record_id"])
        selected[rid] = (row, {reason})
        if len(selected) >= MANUAL_REVIEW_TARGET:
            break


def build_manual_review_packet(
    candidates: pd.DataFrame,
    high: pd.DataFrame,
    random_sample: pd.DataFrame,
) -> pd.DataFrame:
    selected: dict[str, tuple[pd.Series, set[str]]] = {}

    confidence = pd.to_numeric(high.get("llm_confidence"), errors="coerce").fillna(1.0)
    relevance = pd.to_numeric(high.get("llm_relevance_score"), errors="coerce").fillna(3.0)
    borderline = high.assign(_confidence=confidence, _llm_score=relevance).sort_values(
        ["_confidence", "_llm_score", "relevance_score"],
        ascending=[True, True, False],
    )
    add_bucket(selected, borderline, "audit_v1_llm_borderline", 18, RANDOM_SEED + 1)

    high_positive = high.loc[
        high["llm_is_relevant"].astype(str).str.lower().isin({"true", "1", "yes"})
    ]
    add_bucket(
        selected,
        high_positive,
        "audit_v1_high_score_positive",
        12,
        RANDOM_SEED + 2,
        sort_cols=["relevance_score", "word_count"],
        ascending=[False, False],
    )

    random_not_top = random_sample.loc[~random_sample["record_id"].isin(high["record_id"])]
    add_bucket(selected, random_not_top, "stratified_random_control", 20, RANDOM_SEED + 3)

    counterpoint = candidates.loc[candidates["contains_safety_counterpoint"]]
    add_bucket(selected, counterpoint, "possible_safety_or_neutral_counterexample", 10, RANDOM_SEED + 4)

    quote_risk = candidates.loc[candidates["contains_quote_risk_terms"]]
    add_bucket(selected, quote_risk, "quote_context_or_memory_continuity_check", 10, RANDOM_SEED + 5)

    low_score_possible = candidates.loc[
        (candidates["relevance_score"] < candidates["relevance_score"].quantile(0.40))
        & (candidates["theme_count"] >= 2)
        & (candidates["word_count"] >= 80)
    ]
    add_bucket(selected, low_score_possible, "lower_score_false_negative_probe", 10, RANDOM_SEED + 6)

    rows = []
    for idx, (record_id, (row, reasons)) in enumerate(selected.items(), start=1):
        item = row.to_dict()
        item["review_index"] = idx
        item["review_reason"] = ";".join(sorted(reasons))
        rows.append(item)

    packet = pd.DataFrame(rows)
    front_cols = [
        "review_index",
        "review_reason",
        "record_id",
        "subreddit",
        "date",
        "year_quarter",
        "keyword",
        "relevance_score",
        "theme_count",
        "themes",
        "word_count",
        "was_in_v1_top150",
        "llm_is_relevant",
        "llm_relevance_score",
        "llm_primary_theme",
        "llm_emotion_labels",
        "llm_confidence",
        "title",
        "excerpt_900",
        "url",
    ]
    remaining_cols = [col for col in packet.columns if col not in front_cols and col != "combined_text"]
    packet = packet[[col for col in front_cols if col in packet.columns] + remaining_cols]
    return packet


def write_manual_sheet(packet: pd.DataFrame) -> pd.DataFrame:
    sheet = packet.copy()
    human_columns = {
        "human_relevance": "",
        "human_primary_theme": "",
        "human_secondary_themes": "",
        "human_emotion": "",
        "human_causal_link": "",
        "human_quote_ok": "",
        "human_notes": "",
        "needs_context_check": "",
    }
    insert_after = "url"
    insert_at = list(sheet.columns).index(insert_after) + 1 if insert_after in sheet.columns else len(sheet.columns)
    for offset, (col, default) in enumerate(human_columns.items()):
        sheet.insert(insert_at + offset, col, default)
    return sheet


def write_bias_dashboard(
    by_subreddit: pd.DataFrame,
    by_theme: pd.DataFrame,
    by_quarter: pd.DataFrame,
    candidates: pd.DataFrame,
    high: pd.DataFrame,
    random_sample: pd.DataFrame,
) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))

    def grouped_bar(ax, data: pd.DataFrame, value_col: str, label: str, max_rows: int | None = None) -> None:
        plot_data = data.copy()
        if max_rows:
            plot_data = plot_data.head(max_rows)
        x = range(len(plot_data))
        width = 0.25
        ax.bar([i - width for i in x], plot_data["candidate_pool_share"], width, label="Pool", color="#6272a4")
        ax.bar(x, plot_data["high_score_sample_share"], width, label="High-score", color="#d95f02")
        ax.bar([i + width for i in x], plot_data["stratified_random_sample_share"], width, label="Random", color="#1b9e77")
        ax.set_xticks(list(x))
        ax.set_xticklabels(plot_data[value_col], rotation=35, ha="right")
        ax.set_ylabel("Share of records")
        ax.set_title(label)

    grouped_bar(axes[0, 0], by_subreddit, "subreddit", "Community coverage")
    grouped_bar(axes[0, 1], by_theme, "theme", "Theme coverage")

    quarter = by_quarter.sort_values("year_quarter").tail(12)
    quarter_x = list(range(len(quarter)))
    axes[1, 0].plot(quarter_x, quarter["candidate_pool_share"], marker="o", label="Pool", color="#6272a4")
    axes[1, 0].plot(quarter_x, quarter["high_score_sample_share"], marker="o", label="High-score", color="#d95f02")
    axes[1, 0].plot(quarter_x, quarter["stratified_random_sample_share"], marker="o", label="Random", color="#1b9e77")
    axes[1, 0].set_xticks(quarter_x)
    axes[1, 0].set_xticklabels(quarter["year_quarter"], rotation=35, ha="right")
    axes[1, 0].set_ylabel("Share of records")
    axes[1, 0].set_title("Recent-quarter coverage")

    axes[1, 1].boxplot(
        [
            candidates["relevance_score"].dropna(),
            high["relevance_score"].dropna(),
            random_sample["relevance_score"].dropna(),
        ],
        tick_labels=["Pool", "High-score", "Random"],
        showfliers=False,
    )
    axes[1, 1].set_ylabel("Rule-based relevance score")
    axes[1, 1].set_title("Selection-score shift")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIGURE_DIR / "v2_sampling_bias_dashboard.png", dpi=220)
    plt.close(fig)


def main() -> None:
    ensure_dirs()
    candidates, _top150 = load_inputs()
    high = high_score_sample(candidates)
    random_sample = proportional_stratified_sample(
        candidates,
        strata_cols=["subreddit", "year_quarter"],
        target_n=RANDOM_N,
        seed=RANDOM_SEED,
    )

    candidates["in_v2_high_score_sample"] = candidates["record_id"].isin(high["record_id"])
    candidates["in_v2_stratified_random_sample"] = candidates["record_id"].isin(random_sample["record_id"])
    high["v2_sample_type"] = "high_score"
    random_sample["v2_sample_type"] = "stratified_random"

    by_subreddit = distribution_by_column(candidates, high, random_sample, "subreddit")
    by_quarter = distribution_by_column(candidates, high, random_sample, "year_quarter")
    by_theme = theme_distribution(candidates, high, random_sample)

    manual_packet = build_manual_review_packet(candidates, high, random_sample)
    manual_sheet = write_manual_sheet(manual_packet)

    candidates.to_csv(DATA_V2 / "v2_candidate_pool.csv", index=False)
    high.to_csv(DATA_V2 / "v2_high_score_sample.csv", index=False)
    random_sample.to_csv(DATA_V2 / "v2_stratified_random_sample.csv", index=False)
    manual_packet.to_csv(DATA_V2 / "v2_manual_review_packet.csv", index=False)
    manual_sheet.to_csv(DATA_V2 / "v2_manual_review_sheet.csv", index=False)

    by_subreddit.to_csv(TABLE_DIR / "v2_selection_bias_by_subreddit.csv", index=False)
    by_quarter.to_csv(TABLE_DIR / "v2_selection_bias_by_quarter.csv", index=False)
    by_theme.to_csv(TABLE_DIR / "v2_selection_bias_by_theme.csv", index=False)
    manual_packet["review_reason"].value_counts().rename_axis("review_reason").reset_index(
        name="count"
    ).to_csv(TABLE_DIR / "v2_manual_review_reason_counts.csv", index=False)

    write_bias_dashboard(by_subreddit, by_theme, by_quarter, candidates, high, random_sample)

    overlap = len(set(high["record_id"]) & set(random_sample["record_id"]))
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "inputs": {
            "candidate_pool": str(CANDIDATE_PATH.relative_to(ROOT)),
            "v1_llm_top150": str(TOP150_LLM_PATH.relative_to(ROOT)),
        },
        "counts": {
            "candidate_pool": len(candidates),
            "high_score_sample": len(high),
            "stratified_random_sample": len(random_sample),
            "manual_review_packet": len(manual_packet),
            "high_random_overlap": overlap,
        },
        "diagnosis": [
            "The v1 paper over-relied on a top-score sample, so v2 separates high-relevance evidence from a stratified random control.",
            "The stratified random sample preserves both subreddit and year-quarter coverage where possible.",
            "Manual review is required before v2 claims should be treated as final.",
        ],
        "artifacts": {
            "candidate_pool": "data/v2/v2_candidate_pool.csv",
            "high_score_sample": "data/v2/v2_high_score_sample.csv",
            "stratified_random_sample": "data/v2/v2_stratified_random_sample.csv",
            "manual_review_sheet": "data/v2/v2_manual_review_sheet.csv",
            "bias_dashboard": "outputs/v2/figures/v2_sampling_bias_dashboard.png",
        },
    }
    with (TABLE_DIR / "v2_sampling_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
