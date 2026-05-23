# Plot Context

## Intent
- Question: Which paper claims have the broadest evidence?
- Claim: The final analysis should be organized around four claim clusters rather than loose tag counts.
- Prediction: The data should show cross-community support rather than a single isolated subreddit pattern.
- Surprise condition: A claim appears only in one small community or rests only on one emotion label.
- Figure role: evidence / deep-dive.

## Data
- Source: `D:\Codefield\osn\lab1\data\processed\llm_relevant_dataset.csv`
- Rows: 102 LLM-relevant Reddit posts.
- Filtering: only rows marked relevant by the DeepSeek-assisted review are used.
- Group variables: subreddit, LLM primary theme, multi-label themes, sentiment, emotion labels, quarter.

## Plot Design
- Plot type: Claim evidence matrix
- Library: matplotlib / pandas
- Sizing: double column where needed, single-column compatible when separated.
- Color palette: colorblind-aware blue, orange, teal, red, purple, cyan.
- Filename: `skill_claim_evidence_matrix.png`

## WALTER Narration
- W (Hypothesis): Which paper claims have the broadest evidence?
- A (Axes): Axes encode claim, theme, community, emotion, or quarter depending on the figure.
- L (Look here): Look at the record and community columns: every claim appears across multiple communities, but update grief and affective safety carry the strongest record-level support.
- T (Trend): The final evidence is structured by recurring claim clusters rather than isolated keywords.
- E (Exception): Small communities should not be overgeneralized; their value is comparative rather than representative.
- R (Result): The final analysis should be organized around four claim clusters rather than loose tag counts.

## Post-Visualization Notes
- This figure should be interpreted with the representative quote panel and the final review dataset.
