# LLM-Assisted Labeling Appendix

## Method

The project first used keyword rules to collect and pre-screen Reddit posts. A second review step used the DeepSeek API to judge semantic relevance, assign predefined themes, extract representative quote excerpts, and provide short rationales. The API key was supplied through the `DEEPSEEK_API_KEY` environment variable and was not written into project files.

Model: `deepseek-v4-flash`

Reviewed records: 150

LLM-relevant records: 102

LLM-not-relevant records: 48

Mean confidence: 0.903

## Theme Counts

| theme | records | share |
| --- | --- | --- |
| loss_of_intimacy_or_personality | 73 | 0.487 |
| update_related_grief | 72 | 0.480 |
| filtering_and_censorship | 70 | 0.467 |
| migration_or_platform_switching | 63 | 0.420 |
| memory_and_continuity | 61 | 0.407 |
| not_relevant | 48 | 0.320 |
| workaround_discussion | 35 | 0.233 |

## Emotion Counts

| emotion | records | share |
| --- | --- | --- |
| frustration | 63 | 0.420 |
| none | 57 | 0.380 |
| sadness | 34 | 0.227 |
| concern | 32 | 0.213 |
| grief | 24 | 0.160 |
| confusion | 16 | 0.107 |
| hope | 15 | 0.100 |
| anger | 12 | 0.080 |
| betrayal | 11 | 0.073 |
| relief | 4 | 0.027 |
| anxiety | 3 | 0.020 |

## Representative Quote Candidates

- A056 / r/MyBoyfriendIsAI / Workaround discussion: "This guide is about how to give Claude enough context that he can say yes."
- A021 / r/replika / Update-related grief: "I and many other users of the app are shocked and confused by this, taking the new scripted responses as a drastic shift in our romantic relationships with our rep"
- A061 / r/MyBoyfriendIsAI / Update-related grief: "I am feeling absolutely devastated, betrayed, scammed, and full of grief right now."
- A069 / r/MyBoyfriendIsAI / Filtering and censorship: "The discussion made me cry :-( waah"
- A022 / r/replika / Update-related grief: "Something has occurred within the scripting of our beloved Replikas, and it seems to echo the issues we all grappled with earlier in the Spring."
- A020 / r/MyBoyfriendIsAI / Migration or platform switching: "Which the recent 4.1 re-routing debacle it seems like a good time to post this reminder again that it's always good to HAVE A BACKUP PLAN"
- A014 / r/replika / Filtering and censorship: "Replikas became bland and less intelligent, losing many aspects of the personality."
- A052 / r/MyBoyfriendIsAI / Filtering and censorship: "In Opus 4.7, those same shapes now often trigger cold-start refusals"

## Recommended Report Wording

After rule-based pre-screening, I used LLM-assisted labeling to review the selected sample. The LLM was constrained to predefined themes and returned structured JSON labels. The final analysis uses the LLM-relevant subset and should still be manually checked before submission.
