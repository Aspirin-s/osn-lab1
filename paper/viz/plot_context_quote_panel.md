# Plot Context

## Intent
- Question: Which concrete excerpts anchor each claim?
- Claim: Quantitative label patterns need representative text excerpts because the lab is qualitative and interpretive.
- Prediction: The data should show cross-community support rather than a single isolated subreddit pattern.
- Surprise condition: A claim appears only in one small community or rests only on one emotion label.
- Figure role: evidence / deep-dive.

## Data
- Source: `D:\Codefield\osn\lab1\data\processed\llm_relevant_dataset.csv`
- Rows: 102 LLM-relevant Reddit posts.
- Filtering: only rows marked relevant by the DeepSeek-assisted review are used.
- Group variables: subreddit, LLM primary theme, multi-label themes, sentiment, emotion labels, quarter.

## Plot Design
- Plot type: Representative evidence panel
- Library: matplotlib / pandas
- Sizing: double column where needed, single-column compatible when separated.
- Color palette: colorblind-aware blue, orange, teal, red, purple, cyan.
- Filename: `skill_representative_evidence_panel.png`

## WALTER Narration
- W (Hypothesis): Which concrete excerpts anchor each claim?
- A (Axes): Axes encode claim, theme, community, emotion, or quarter depending on the figure.
- L (Look here): Look at the paired metadata and quote: each claim is tied to a concrete post rather than an abstract label.
- T (Trend): The final evidence is structured by recurring claim clusters rather than isolated keywords.
- E (Exception): Small communities should not be overgeneralized; their value is comparative rather than representative.
- R (Result): Quantitative label patterns need representative text excerpts because the lab is qualitative and interpretive.

## Post-Visualization Notes
- This figure should be interpreted with the representative quote panel and the final review dataset.
