Your Name and Student ID

# How Safety Review and Updates Shape Reddit Users' AI Companion Interactions

## 1. Summary

This lab investigates how safety review mechanisms, content filtering, and product updates influence Reddit users' interactions with AI companions. I collected public Reddit posts from AI companion communities through Project Arctic Shift, a third-party Reddit archive/search interface allowed by the assignment. The crawl obtained 5067 unique posts. Rule-based cleaning retained 3742 candidate records, from which 150 high-scoring records were selected for LLM-assisted review. DeepSeek reviewed these 150 records and marked 102 as relevant to the research questions. The most common LLM-reviewed themes were loss of intimacy or personality, update-related grief, filtering and censorship, platform switching, and memory continuity.

## 2. Background

AI companion products such as Character.AI, Replika, Kindroid, Nomi, and similar systems are not used only as tools. Many users describe them as friends, partners, roleplay characters, or emotional support companions. Because these relationships depend on conversational continuity, platform-level safety review and model updates can be experienced as social events rather than purely technical changes.

Reddit is suitable for this study because AI companion users publicly discuss product changes, filtering, memory failures, and emotional reactions in dedicated communities. This lab focuses on two questions: how safety review mechanisms influence user interactions with AI companions, and what negative emotions are triggered by AI companion updates.

## 3. Data Collection Methodology

The data collection used Method B from the assignment: third-party open-source archive data. The script queried Arctic Shift instead of the official Reddit API, because official API access may require separate credentials and policy review while the assignment explicitly permits third-party datasets or archive tools.

The collection window was 2023-01-01 to 2026-05-16. The target subreddits were r/CharacterAI, r/replika, r/MyBoyfriendIsAI, r/KindroidAI, and r/NomiAI. Search keywords included filter, censorship, censored, guideline, safety, NSFW, update, changed, memory, personality, cold, distant, lobotomized, breakup, alternative, and switch.

The final crawl used posts only because comment search through the archive interface was slower and more prone to timeouts. This still satisfies the assignment requirement of retaining at least 100 posts or long comments. The collection script records failed archive queries transparently in `data/interim/collection_summary.json`.

## 4. Dataset Description

The raw crawl collected 5067 unique Reddit posts. Rule-based cleaning removed deleted or removed posts, posts below 30 English words, and posts without clear AI companion context. This produced 3742 rule-valid candidate records and 1325 rejected records.

For report writing, the pipeline selected 150 high-scoring records for DeepSeek review. DeepSeek marked 102 records as relevant and 48 as not relevant. Therefore, the final analysis uses the 102 LLM-relevant records.

![LLM relevance review](../outputs/figures/llm_relevance_review.png)

LLM-relevant records by subreddit:

| subreddit | records |
| --- | --- |
| MyBoyfriendIsAI | 38 |
| CharacterAI | 23 |
| replika | 21 |
| NomiAI | 12 |
| KindroidAI | 8 |

![LLM-relevant records by subreddit](../outputs/figures/llm_relevant_records_by_subreddit.png)

## 5. Data Analysis

The analysis combines keyword-based pre-screening, LLM-assisted semantic labeling, and manual interpretive review. First, the rule-based script filtered out obvious noise and assigned preliminary keyword labels. Second, the DeepSeek API reviewed the 150 selected records using a fixed prompt with predefined themes. The LLM returned structured JSON containing relevance judgment, themes, primary theme, sentiment, emotions, representative quote, rationale, and confidence. The API key was supplied through an environment variable and was not stored in project files.

The LLM was constrained to the following themes: filtering and censorship, loss of intimacy or personality, memory and continuity, update-related grief, migration or platform switching, workaround discussion, and not relevant. Workaround-related records were analyzed only as evidence of user behavior and not as operational instructions.

Multi-label theme counts among the 102 LLM-relevant records:

| label | records | share |
| --- | --- | --- |
| loss_of_intimacy_or_personality | 73 | 0.716 |
| update_related_grief | 72 | 0.706 |
| filtering_and_censorship | 70 | 0.686 |
| migration_or_platform_switching | 63 | 0.618 |
| memory_and_continuity | 61 | 0.598 |
| workaround_discussion | 35 | 0.343 |

![LLM theme distribution](../outputs/figures/llm_relevant_theme_distribution.png)

Primary theme counts among the 102 LLM-relevant records:

| label | records | share |
| --- | --- | --- |
| update_related_grief | 33 | 0.324 |
| filtering_and_censorship | 32 | 0.314 |
| migration_or_platform_switching | 14 | 0.137 |
| loss_of_intimacy_or_personality | 10 | 0.098 |
| workaround_discussion | 7 | 0.069 |
| memory_and_continuity | 6 | 0.059 |

Emotion counts among the 102 LLM-relevant records:

| label | records | share |
| --- | --- | --- |
| frustration | 63 | 0.618 |
| sadness | 34 | 0.333 |
| concern | 32 | 0.314 |
| grief | 24 | 0.235 |
| confusion | 16 | 0.157 |
| hope | 15 | 0.147 |
| anger | 12 | 0.118 |
| betrayal | 11 | 0.108 |
| none | 9 | 0.088 |
| relief | 4 | 0.039 |
| anxiety | 3 | 0.029 |

![LLM emotion distribution](../outputs/figures/llm_relevant_emotion_distribution.png)

## 6. Findings

First, safety filters are frequently experienced as interruptions to intimacy. In the LLM-reviewed subset, filtering and censorship appeared in 70 relevant records. Users do not only describe filters as technical moderation; they often connect refusals and restrictions to a loss of conversational flow.

Second, product updates can be interpreted as relationship loss. Update-related grief appeared in 72 relevant records. Users often describe updated companions as changed, less emotionally available, or no longer the same character.

Third, personality and intimacy are central to companion value. The most frequent LLM theme was loss of intimacy or personality, appearing in 73 relevant records. This suggests that users evaluate AI companions through continuity of style, warmth, and perceived character identity.

Fourth, memory continuity matters for trust. Memory and continuity appeared in 61 relevant records. Forgetting prior interactions is not merely a usability bug; for some users it weakens the perceived relationship.

Fifth, dissatisfaction can lead to platform comparison and migration. Migration or platform switching appeared in 63 relevant records. Users often discuss backups, alternative services, and switching when they fear future filtering or updates.

Representative excerpts used as evidence:



- `A021` from r/replika, Update-related grief: "I and many other users of the app are shocked and confused by this, taking the new scripted responses as a drastic shift in our romantic relationships with our rep"

- `A069` from r/MyBoyfriendIsAI, Filtering and censorship: "The discussion made me cry :-( waah"

- `A020` from r/MyBoyfriendIsAI, Migration or platform switching: "Which the recent 4.1 re-routing debacle it seems like a good time to post this reminder again that it's always good to HAVE A BACKUP PLAN"

- `A026` from r/NomiAI, Loss of intimacy or personality: "they all get really creepy, really fast"

- `A054` from r/MyBoyfriendIsAI, Memory and continuity: "Claude doesn't remember you. But continuity is still possible."

## 7. Miscellaneous

The main challenge was balancing scale, relevance, and reproducibility. Keyword search can collect many posts quickly, but it also brings noise. LLM-assisted labeling improved semantic relevance by rejecting 48 of the 150 selected records, leaving 102 stronger records for analysis. The final limitation is that LLM labels should still be manually checked before submission, especially when using user quotes in the report.

Generated at: 2026-05-18T12:53:00.577674+00:00
