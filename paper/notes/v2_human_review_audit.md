# V2 Human Review Audit

Generated at UTC: `2026-05-30T05:11:16.826614+00:00`.

## Main Counts

- Reviewed rows: 80
- Relevance: {'yes': 29, 'no': 27, 'partial': 24}
- Primary themes: {'not_relevant': 27, 'loss_of_intimacy_or_personality': 16, 'update_related_grief': 14, 'filtering_and_censorship': 12, 'workaround_discussion': 3, 'migration_or_platform_switching': 3, 'memory_and_continuity': 3, 'neutral_or_supportive_safety': 2}
- Causal links: {'unclear': 35, 'co_occurrence_only': 18, 'explicit_causal': 15, 'temporal_association': 12}
- Quote usability: {'context_needed': 28, 'no': 27, 'yes': 25}

## Validation

- Hard validation errors: 0
- Context-needed quote records: 28
- Duplicate-title notes: 3

## Interpretation

The reviewed sample is usable for the next analysis step. It shows that the first-pass high-score and LLM-assisted pipeline generated many useful records, but also a large false-positive or weak-relevance set. Final paper claims should therefore distinguish explicitly causal cases from temporal association and co-occurrence-only cases.

The strongest quote anchors should come from rows with `human_relevance=yes`, `human_causal_link=explicit_causal`, and `human_quote_ok=yes`.
