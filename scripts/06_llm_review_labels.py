"""Use DeepSeek API to review and label the final OSN Lab 1 dataset.

The script reads `DEEPSEEK_API_KEY` from the environment. Do not put API keys in
source files or committed config files.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "processed" / "final_review_dataset_150.csv"
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "final_review_dataset_150_llm_labeled.csv"
DEFAULT_JSON_OUTPUT = ROOT / "data" / "processed" / "final_review_dataset_150_llm_labeled.json"
DEFAULT_AUDIT = ROOT / "data" / "processed" / "llm_labeling_audit.json"
DEFAULT_CHECKPOINT = ROOT / "data" / "interim" / "llm_labeling_responses.jsonl"
DEFAULT_PROMPT = ROOT / "prompts" / "llm_labeling_prompt.md"
TABLE_DIR = ROOT / "outputs" / "tables"
QUOTE_DIR = ROOT / "outputs" / "quotes"

API_URL = "https://api.deepseek.com/chat/completions"
ALLOWED_THEMES = {
    "filtering_and_censorship",
    "loss_of_intimacy_or_personality",
    "memory_and_continuity",
    "update_related_grief",
    "migration_or_platform_switching",
    "workaround_discussion",
    "not_relevant",
}
ALLOWED_SENTIMENTS = {"positive", "negative", "mixed", "neutral"}
ALLOWED_EMOTIONS = {
    "frustration",
    "sadness",
    "grief",
    "anger",
    "anxiety",
    "betrayal",
    "confusion",
    "concern",
    "relief",
    "hope",
    "none",
}


def truncate_text(text: str, max_chars: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + " ..."


def make_record_payload(row: pd.Series, max_chars: int) -> str:
    title = truncate_text(row.get("title", ""), 800)
    body = truncate_text(row.get("body", ""), max_chars)
    return json.dumps(
        {
            "analysis_id": row.get("analysis_id", ""),
            "subreddit": row.get("subreddit", ""),
            "source_type": row.get("source_type", ""),
            "timestamp": row.get("timestamp", ""),
            "rule_based_themes": str(row.get("themes", "")),
            "title": title,
            "body": body,
        },
        ensure_ascii=False,
    )


def extract_json_object(content: str) -> dict[str, Any]:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, flags=re.S)
        if not match:
            raise
        parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        raise ValueError("model output is not a JSON object")
    return parsed


def normalize_label(raw: dict[str, Any]) -> dict[str, Any]:
    themes = raw.get("themes", [])
    if isinstance(themes, str):
        themes = [themes]
    themes = [str(theme).strip() for theme in themes if str(theme).strip() in ALLOWED_THEMES]
    is_relevant = bool(raw.get("is_relevant", False))
    if not themes:
        themes = ["not_relevant"]
        is_relevant = False
    if not is_relevant:
        themes = ["not_relevant"]

    primary_theme = str(raw.get("primary_theme", themes[0])).strip()
    if primary_theme not in themes:
        primary_theme = themes[0]

    try:
        relevance_score = int(raw.get("relevance_score", 0))
    except (TypeError, ValueError):
        relevance_score = 0
    relevance_score = max(0, min(4, relevance_score))
    if not is_relevant:
        relevance_score = 0

    sentiment = str(raw.get("sentiment", "neutral")).strip().lower()
    if sentiment not in ALLOWED_SENTIMENTS:
        sentiment = "neutral"

    emotions = raw.get("emotion_labels", [])
    if isinstance(emotions, str):
        emotions = [emotions]
    emotions = [str(label).strip().lower() for label in emotions if str(label).strip().lower() in ALLOWED_EMOTIONS]
    if not emotions:
        emotions = ["none"]

    try:
        confidence = float(raw.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    return {
        "llm_is_relevant": is_relevant,
        "llm_relevance_score": relevance_score,
        "llm_themes": ";".join(themes),
        "llm_primary_theme": primary_theme,
        "llm_sentiment": sentiment,
        "llm_emotion_labels": ";".join(emotions),
        "llm_representative_quote": truncate_text(str(raw.get("representative_quote", "")), 500),
        "llm_reason": truncate_text(str(raw.get("reason", "")), 500),
        "llm_confidence": confidence,
    }


def call_deepseek(
    api_key: str,
    model: str,
    system_prompt: str,
    record_payload: str,
    timeout: int,
    max_retries: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Label this Reddit record:\n" + record_payload},
        ],
        "stream": False,
        "temperature": 0,
        "max_tokens": 700,
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
    }

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(API_URL, headers=headers, json=body, timeout=timeout)
            if response.status_code in {429, 500, 502, 503, 504}:
                wait_for = min(45, 3 * attempt)
                print(f"[warn] API status {response.status_code}; retrying after {wait_for}s")
                time.sleep(wait_for)
                continue
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            parsed = extract_json_object(content)
            usage = payload.get("usage", {})
            return parsed, usage
        except Exception as exc:  # pragma: no cover - network behavior
            last_error = exc
            wait_for = min(30, 2 * attempt)
            print(f"[warn] API call failed on attempt {attempt}/{max_retries}: {exc}")
            time.sleep(wait_for)
    raise RuntimeError(f"DeepSeek labeling failed after {max_retries} retries: {last_error}")


def load_checkpoint(path: Path) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return results
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            item = json.loads(line)
            analysis_id = str(item.get("analysis_id", ""))
            if analysis_id:
                results[analysis_id] = item
    return results


def append_checkpoint(path: Path, item: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def write_summary_outputs(df: pd.DataFrame, audit: dict[str, Any]) -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    QUOTE_DIR.mkdir(parents=True, exist_ok=True)

    theme_counter: Counter[str] = Counter()
    for value in df.get("llm_themes", []):
        for theme in str(value).split(";"):
            if theme:
                theme_counter[theme] += 1
    theme_rows = [{"theme": theme, "records": count, "share": count / len(df)} for theme, count in theme_counter.most_common()]
    pd.DataFrame(theme_rows).to_csv(TABLE_DIR / "llm_theme_counts.csv", index=False, encoding="utf-8-sig")

    emotion_counter: Counter[str] = Counter()
    for value in df.get("llm_emotion_labels", []):
        for emotion in str(value).split(";"):
            if emotion:
                emotion_counter[emotion] += 1
    emotion_rows = [{"emotion": emotion, "records": count, "share": count / len(df)} for emotion, count in emotion_counter.most_common()]
    pd.DataFrame(emotion_rows).to_csv(TABLE_DIR / "llm_emotion_counts.csv", index=False, encoding="utf-8-sig")

    quote_cols = [
        "analysis_id",
        "subreddit",
        "llm_primary_theme",
        "llm_relevance_score",
        "llm_confidence",
        "llm_representative_quote",
        "llm_reason",
        "url",
    ]
    quote_df = df[df["llm_is_relevant"] == True].copy()  # noqa: E712
    quote_df = quote_df.sort_values(["llm_relevance_score", "llm_confidence", "word_count"], ascending=[False, False, False])
    quote_df[quote_cols].head(30).to_csv(QUOTE_DIR / "llm_representative_quotes.csv", index=False, encoding="utf-8-sig")

    (TABLE_DIR / "llm_labeling_summary.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--json-output", default=str(DEFAULT_JSON_OUTPUT))
    parser.add_argument("--audit", default=str(DEFAULT_AUDIT))
    parser.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT))
    parser.add_argument("--prompt", default=str(DEFAULT_PROMPT))
    parser.add_argument("--model", default="deepseek-v4-flash")
    parser.add_argument("--limit", type=int, default=0, help="Limit rows for smoke testing. 0 means all rows.")
    parser.add_argument("--sleep", type=float, default=0.4)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--max-retries", type=int, default=4)
    parser.add_argument("--max-body-chars", type=int, default=5000)
    args = parser.parse_args()

    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("Missing DEEPSEEK_API_KEY environment variable")

    input_path = Path(args.input)
    output_path = Path(args.output)
    json_output_path = Path(args.json_output)
    audit_path = Path(args.audit)
    checkpoint_path = Path(args.checkpoint)
    prompt_path = Path(args.prompt)

    system_prompt = prompt_path.read_text(encoding="utf-8")
    df = pd.read_csv(input_path)
    if args.limit and args.limit > 0:
        df = df.head(args.limit).copy()

    completed = load_checkpoint(checkpoint_path)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    usage_totals: Counter[str] = Counter()

    for index, row in df.iterrows():
        analysis_id = str(row["analysis_id"])
        base = row.to_dict()
        if analysis_id in completed:
            saved = completed[analysis_id]
            base.update(saved.get("label", {}))
            base["llm_status"] = saved.get("status", "completed")
            base["llm_error"] = saved.get("error", "")
            rows.append(base)
            print(f"[{index + 1}/{len(df)}] {analysis_id} loaded from checkpoint")
            continue

        print(f"[{index + 1}/{len(df)}] labeling {analysis_id}")
        try:
            record_payload = make_record_payload(row, args.max_body_chars)
            raw_label, usage = call_deepseek(
                api_key=api_key,
                model=args.model,
                system_prompt=system_prompt,
                record_payload=record_payload,
                timeout=args.timeout,
                max_retries=args.max_retries,
            )
            label = normalize_label(raw_label)
            base.update(label)
            base["llm_status"] = "completed"
            base["llm_error"] = ""
            checkpoint_item = {
                "analysis_id": analysis_id,
                "status": "completed",
                "label": label,
                "raw_model_output": raw_label,
                "usage": usage,
                "completed_at": datetime.now(tz=timezone.utc).isoformat(),
            }
            append_checkpoint(checkpoint_path, checkpoint_item)
            for key, value in usage.items():
                if isinstance(value, int):
                    usage_totals[key] += value
        except Exception as exc:
            error_text = str(exc)
            failures.append({"analysis_id": analysis_id, "error": error_text})
            base.update(
                {
                    "llm_is_relevant": False,
                    "llm_relevance_score": 0,
                    "llm_themes": "not_relevant",
                    "llm_primary_theme": "not_relevant",
                    "llm_sentiment": "neutral",
                    "llm_emotion_labels": "none",
                    "llm_representative_quote": "",
                    "llm_reason": "",
                    "llm_confidence": 0.0,
                    "llm_status": "failed",
                    "llm_error": error_text,
                }
            )
            append_checkpoint(
                checkpoint_path,
                {
                    "analysis_id": analysis_id,
                    "status": "failed",
                    "error": error_text,
                    "completed_at": datetime.now(tz=timezone.utc).isoformat(),
                },
            )
        rows.append(base)
        time.sleep(args.sleep)

    out_df = pd.DataFrame(rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_path, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_MINIMAL)
    out_df.to_json(json_output_path, orient="records", force_ascii=False, indent=2)

    audit = {
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "input": str(input_path),
        "output": str(output_path),
        "model": args.model,
        "api_url": API_URL,
        "records_requested": len(df),
        "records_completed": int((out_df["llm_status"] == "completed").sum()) if "llm_status" in out_df else 0,
        "records_failed": len(failures),
        "failures": failures,
        "usage_totals": dict(usage_totals),
        "prompt_file": str(prompt_path),
        "api_key_source": "DEEPSEEK_API_KEY environment variable",
    }
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    write_summary_outputs(out_df, audit)
    print(json.dumps(audit, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

