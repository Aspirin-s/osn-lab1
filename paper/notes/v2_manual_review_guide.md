# V2 Manual Review Guide

Open `data/v2/v2_manual_review_sheet.csv`. Each row is one candidate post selected for validation.

## Columns To Fill

- `human_relevance`: use `yes`, `partial`, or `no`.
- `human_primary_theme`: choose the main theme, such as `filtering_and_censorship`, `update_related_grief`, `loss_of_intimacy_or_personality`, `memory_and_continuity`, `migration_or_platform_switching`, `workaround_discussion`, `neutral_or_supportive_safety`, or `not_relevant`.
- `human_secondary_themes`: optional semicolon-separated supporting themes.
- `human_emotion`: use concise labels such as `frustration`, `sadness`, `grief`, `betrayal`, `anger`, `concern`, `confusion`, `hope`, `neutral`, or `unclear`.
- `human_causal_link`: use `explicit_causal`, `temporal_association`, `co_occurrence_only`, or `unclear`.
- `human_quote_ok`: use `yes`, `no`, or `context_needed`.
- `human_notes`: any short reason for your decision.
- `needs_context_check`: use `yes` if the excerpt is not enough and the original URL or full body should be checked.

## Review Priorities

1. Check whether the record is really about AI companion systems, not a generic AI or moderation discussion.
2. Check whether the user's emotional reaction is directly tied to filtering, updates, memory loss, migration, or intimacy/personality change.
3. Mark safety-supportive or neutral cases carefully. These are important counterexamples and should not be forced into a loss-only narrative.
4. Treat quotes cautiously. If a quote needs more context, mark `human_quote_ok` as `context_needed`.

## Stopping Rule

After the sheet is filled, rerun the analysis using the human labels. Do not rewrite the final paper claims until this review gate is completed.
