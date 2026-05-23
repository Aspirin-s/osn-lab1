# Data Summary

## Source
- Path: `D:\Codefield\osn\lab1\data\processed\llm_relevant_dataset.csv`
- Format: CSV
- Unit of observation: one Reddit post selected as LLM-relevant.
- Rows: 102
- Columns: 31

## Schema
| Column | Type | Coverage |
|---|---:|---:|
| `analysis_id` | object | non-empty: 102 |
| `record_id` | object | non-empty: 102 |
| `source_type` | object | non-empty: 102 |
| `post_id` | object | non-empty: 102 |
| `title` | object | non-empty: 102 |
| `body` | object | non-empty: 102 |
| `timestamp` | object | non-empty: 102 |
| `user_hash` | object | non-empty: 102 |
| `subreddit` | object | non-empty: 102 |
| `url` | object | non-empty: 102 |
| `keyword` | object | non-empty: 102 |
| `word_count` | int64 | non-empty: 102 |
| `themes` | object | non-empty: 102 |
| `relevance_score` | int64 | non-empty: 102 |
| `final_review_status` | object | non-empty: 102 |
| `llm_is_relevant` | bool | non-empty: 102 |
| `llm_relevance_score` | int64 | non-empty: 102 |
| `llm_themes` | object | non-empty: 102 |
| `llm_primary_theme` | object | non-empty: 102 |
| `llm_sentiment` | object | non-empty: 102 |
| `llm_emotion_labels` | object | non-empty: 102 |
| `llm_representative_quote` | object | non-empty: 102 |
| `llm_reason` | object | non-empty: 102 |
| `llm_confidence` | float64 | non-empty: 102 |
| `llm_status` | object | non-empty: 102 |
| `llm_error` | float64 | non-empty: 0 |
| `theme_list` | object | non-empty: 102 |
| `emotion_list` | object | non-empty: 102 |
| `timestamp_dt` | datetime64[ns, UTC] | non-empty: 102 |
| `quarter` | object | non-empty: 102 |
| `text_len` | int64 | non-empty: 102 |

## Group Counts
- Subreddits: {'MyBoyfriendIsAI': 38, 'CharacterAI': 23, 'replika': 21, 'NomiAI': 12, 'KindroidAI': 8}
- LLM primary themes: {'update_related_grief': 33, 'filtering_and_censorship': 32, 'migration_or_platform_switching': 14, 'loss_of_intimacy_or_personality': 10, 'workaround_discussion': 7, 'memory_and_continuity': 6}
- Claim memberships: {'Affective safety': 89, 'Update grief': 90, 'Memory paradox': 80, 'User risk management': 94}

## Quality Notes
- The final analytic sample contains 102 LLM-relevant posts selected from a 150-post review set.
- The sample supports descriptive thematic analysis, not population-level statistical inference.
- Small groups such as r/KindroidAI should be interpreted cautiously.
- Multi-label fields are semicolon-separated and intentionally allow one post to support several claims.
- Timestamps are available for all rows, enabling quarter-level trend inspection.
