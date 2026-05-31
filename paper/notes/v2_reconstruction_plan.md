# V2 Reconstruction Plan

This note records the second-pass reconstruction strategy for Lab 1.

## Diagnosis

The first-pass report had useful material, but it leaned too heavily on the 150 high-score records. That design is good for finding vivid cases, but it is weak for estimating how common each phenomenon is in the broader candidate pool. The v2 project therefore separates:

1. a high-score sample for rich qualitative evidence;
2. a stratified random sample for bias checks and distributional comparison;
3. a manual review packet for human validation before the final paper is rewritten.

## Data Pipeline

The v2 pipeline starts from the existing cleaned candidate pool:

- `data/processed/valid_ai_companion_security_review_dataset.csv`
- `data/processed/final_review_dataset_150_llm_labeled.csv`

It produces:

- `data/v2/v2_candidate_pool.csv`
- `data/v2/v2_high_score_sample.csv`
- `data/v2/v2_stratified_random_sample.csv`
- `data/v2/v2_manual_review_packet.csv`
- `data/v2/v2_manual_review_sheet.csv`
- `outputs/v2/tables/v2_sampling_summary.json`
- `outputs/v2/figures/v2_sampling_bias_dashboard.png`

## Manual Review Gate

Before rewriting the paper, the user should inspect `data/v2/v2_manual_review_sheet.csv` and fill the human-coding columns. The next paper version should use human-checked labels for:

- relevance;
- primary and secondary theme;
- emotion;
- causal link strength;
- quote/context validity;
- notes on ambiguous cases.

## Expected Paper Improvement

The final paper should make narrower and better-supported claims:

- use the random sample to describe candidate-pool tendencies;
- use the high-score sample to discuss vivid failure narratives;
- present top-score bias as a finding, not as a hidden weakness;
- avoid causal language unless posts explicitly connect design changes to emotional or relational outcomes.
