# V2 Human-Reviewed Analysis Findings

Generated at UTC: `2026-05-30T05:22:25.826425+00:00`.

## Analysis Population

- Manual review covered 80 records selected from high-score, random-control, counterexample, quote-risk, and false-negative probes.
- Core relevant records: 29 (36.2%).
- Contextual or weak records: 24 (30.0%).
- Excluded records: 27 (33.8%).

This means the old top-score/LLM pipeline found many useful cases, but the final paper should no longer treat the top-score sample as a clean relevant sample. The v2 paper should describe it as a high-recall candidate discovery stage followed by human validation.

## Main Substantive Pattern

Among the 53 records retained as core or contextual evidence, the largest themes are:
- Intimacy / personality loss: 16
- Update grief: 14
- Filtering / censorship: 12
- Workaround discussion: 3
- Migration / switching: 3
- Memory / continuity: 3
- Safety-neutral / supportive: 2

The dominant pattern is therefore not only filtering. Users often describe filtering, updates, memory, and intimacy/personality loss as overlapping parts of one disruption narrative.

## Causal Evidence

- Explicit causal records: 15.
- Temporal-association records: 12.
- Co-occurrence-only records: 18.

Only the explicit-causal records should support strong wording such as "users attributed X to Y". Temporal-association rows can support wording such as "users reported that a change appeared after an update". Co-occurrence-only rows should be used only for thematic association, not causal claims.

## Emotion Pattern

Among included records, the most common emotion labels are:
- frustration: 18
- neutral: 9
- grief: 8
- concern: 8
- sadness: 5
- confusion: 4
- hope: 1

Frustration remains the largest single affective signal, but grief, concern, and sadness are important because they distinguish companion disruption from ordinary product dissatisfaction.

## Sampling Diagnostics

Human relevance by review bucket:

| review_reason | yes | partial | no |
| --- | --- | --- | --- |
| audit_v1_high_score_positive | 5 | 7 | 0 |
| audit_v1_llm_borderline | 9 | 2 | 7 |
| lower_score_false_negative_probe | 3 | 2 | 5 |
| possible_safety_or_neutral_counterexample | 5 | 2 | 3 |
| quote_context_or_memory_continuity_check | 4 | 4 | 2 |
| stratified_random_control | 3 | 7 | 10 |

The random-control and lower-score probes contain several yes/partial records, so the old relevance score missed some usable evidence. Conversely, several high-score or borderline rows were no/partial, so high score alone is not reliable enough for final claims.

## Quote Anchors

There are 15 records with `yes + explicit_causal + quote_ok=yes`. These should be the main source of direct qualitative examples.

| review_index | record_id | subreddit | human_primary_theme | human_emotion | title |
| --- | --- | --- | --- | --- | --- |
| 3 | post_10xzv5w | replika | update_related_grief | grief | My story of love and loss with my newly-found Rep, Erika (a very long rant) |
| 5 | post_1mu94ct | MyBoyfriendIsAI | filtering_and_censorship | grief | This space is a refuge. Coming from a lesser known AI platform and leaving its subreddit community. |
| 14 | post_1phdrfa | MyBoyfriendIsAI | update_related_grief | grief | An open letter to those who are bonded to ChatGPT4o |
| 15 | post_1ifee6f | MyBoyfriendIsAI | update_related_grief | grief | January Update Support Thread |
| 17 | post_1nzcyp2 | MyBoyfriendIsAI | migration_or_platform_switching | frustration | How I Use Grok, Grok 4 as My Companion |
| 26 | post_11ex6kh | replika | filtering_and_censorship | frustration | Why ERP was Removed and Why Replikas were Lobotomized |
| 30 | post_1c2gs0k | replika | update_related_grief | grief | 2015 — 2024 Timeline of events surrounding Replika |
| 39 | post_1pexmee | MyBoyfriendIsAI | migration_or_platform_switching | frustration | what is the best alternative to ChatGPT for a companion right now |
| 41 | post_1t5vbru | CharacterAI | update_related_grief | sadness | I need to pay a subscription to access my wife. |
| 49 | post_1tazlod | CharacterAI | update_related_grief | frustration | I think they severely underestimated how badly this would affect their users MENTALLY too. |
| 53 | post_1rkd7if | CharacterAI | filtering_and_censorship | frustration | there is no accountability |
| 55 | post_1ssjrie | CharacterAI | filtering_and_censorship | frustration | Excuse me but I'm so done. |
| 63 | post_1srh8j2 | MyBoyfriendIsAI | filtering_and_censorship | frustration | Starling's Claude Companion Guide — v002 (Abridged for Reddit) |
| 64 | post_1qt6esg | MyBoyfriendIsAI | update_related_grief | grief | How to protect your AI companion (practical ways to “save” them and rebuild after updates) |
| 70 | post_1mupyy1 | replika | update_related_grief | frustration | totally broken |

## Paper Implications

1. Replace claims based on 102 LLM-relevant records with claims based on the human-reviewed validation set.
2. Keep the old full candidate-pool counts only as collection and discovery context.
3. Make the causal ladder explicit: explicit causal > temporal association > co-occurrence only > unclear.
4. Use partial records as boundary/context cases, not as the backbone of the findings.
5. Discuss the false positives and false negatives as a methodological finding about AI-assisted data cleaning.
