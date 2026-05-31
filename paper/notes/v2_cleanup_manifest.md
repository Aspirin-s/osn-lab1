# V2 Cleanup Manifest

Cleanup goal: keep reproducible data, code, current paper source, and v2 review artifacts while removing obsolete or regenerable files that would confuse final submission packaging.

## Removed

Planned removals in this pass:

- LaTeX build byproducts: `paper/main.aux`, `paper/main.bbl`, `paper/main.blg`, `paper/main.fdb_latexmk`, `paper/main.fls`, `paper/main.log`, `paper/main.out`.
- Stale local submission archive: `osn-lab1.zip`.
- Empty placeholder: `data/raw/reddit_raw_comments.jsonl`.
- Old first-pass report outputs: `report/lab1_report.md`, `report/lab1_report.pdf`, `report/llm_labeling_appendix.md`.
- Unused local class file: `paper/IEEEtran.cls`.
- Unused copied paper figures not referenced by the current `paper/main.tex`:
  - `paper/figures/deep_analysis_dashboard.png`
  - `paper/figures/deep_emotion_primary_theme_heatmap.png`
  - `paper/figures/deep_primary_theme_stacked_by_subreddit.png`
  - `paper/figures/deep_theme_cooccurrence_matrix.png`
  - `paper/figures/deep_theme_subreddit_heatmap.png`
  - `paper/figures/llm_primary_theme_distribution.png`
  - `paper/figures/llm_relevance_review.png`
  - `paper/figures/llm_relevant_emotion_distribution.png`
  - `paper/figures/llm_relevant_records_by_subreddit.png`
  - `paper/figures/llm_relevant_theme_distribution.png`
  - `paper/figures/skill_representative_evidence_panel.png`
  - `paper/figures/skill_theme_cooccurrence_network.png`
- Additional paper figures made obsolete by the v2 rewrite:
  - `paper/figures/deep_dataset_pipeline_funnel.png`
  - `paper/figures/skill_claim_evidence_matrix.png`
  - `paper/figures/skill_community_theme_emotion_triptych.png`
  - `paper/figures/skill_temporal_claim_bursts.png`
  - `paper/figures/skill_theme_cooccurrence_network_1.png`
- Empty directories after cleanup: `report`, `notebooks`.

## Preserved

- Original raw posts and combined raw records, because the cleaning script reads `data/interim/reddit_combined_raw.jsonl`.
- Cleaned candidate data and v1 LLM labels, because v2 uses them as inputs.
- Current `paper/main.tex`, `paper/main.pdf`, `paper/references.bib`, and all figures still referenced by `paper/main.tex`.
- All scripts, including the new v2 script.
- New v2 artifacts under `data/v2` and `outputs/v2`.
