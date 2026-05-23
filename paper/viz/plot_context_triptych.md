# Plot Context

## Intent
- Question: How do community context, primary theme, and emotion fit together?
- Claim: Different subreddits emphasize different risks, while frustration cuts across most themes.
- Prediction: The data should show cross-community support rather than a single isolated subreddit pattern.
- Surprise condition: A claim appears only in one small community or rests only on one emotion label.
- Figure role: evidence / deep-dive.

## Data
- Source: `D:\Codefield\osn\lab1\data\processed\llm_relevant_dataset.csv`
- Rows: 102 LLM-relevant Reddit posts.
- Filtering: only rows marked relevant by the DeepSeek-assisted review are used.
- Group variables: subreddit, LLM primary theme, multi-label themes, sentiment, emotion labels, quarter.

## Plot Design
- Plot type: Community-theme-emotion triptych
- Library: matplotlib / pandas
- Sizing: double column where needed, single-column compatible when separated.
- Color palette: colorblind-aware blue, orange, teal, red, purple, cyan.
- Filename: `skill_community_theme_emotion_triptych.png`

## WALTER Narration
- W (Hypothesis): How do community context, primary theme, and emotion fit together?
- A (Axes): Axes encode claim, theme, community, emotion, or quarter depending on the figure.
- L (Look here): Look at CharacterAI's filter-centered profile and the heavier relationship-continuity profile in r/replika and r/MyBoyfriendIsAI.
- T (Trend): The final evidence is structured by recurring claim clusters rather than isolated keywords.
- E (Exception): Small communities should not be overgeneralized; their value is comparative rather than representative.
- R (Result): Different subreddits emphasize different risks, while frustration cuts across most themes.

## Post-Visualization Notes
- This figure should be interpreted with the representative quote panel and the final review dataset.
