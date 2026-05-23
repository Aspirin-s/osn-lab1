# Plot Context

## Intent
- Question: Are themes independent or structurally coupled?
- Claim: AI companion complaints bundle filters, updates, memory, intimacy loss, and migration into the same lived event.
- Prediction: The data should show cross-community support rather than a single isolated subreddit pattern.
- Surprise condition: A claim appears only in one small community or rests only on one emotion label.
- Figure role: evidence / deep-dive.

## Data
- Source: `D:\Codefield\osn\lab1\data\processed\llm_relevant_dataset.csv`
- Rows: 102 LLM-relevant Reddit posts.
- Filtering: only rows marked relevant by the DeepSeek-assisted review are used.
- Group variables: subreddit, LLM primary theme, multi-label themes, sentiment, emotion labels, quarter.

## Plot Design
- Plot type: Theme co-occurrence network
- Library: matplotlib / pandas
- Sizing: double column where needed, single-column compatible when separated.
- Color palette: colorblind-aware blue, orange, teal, red, purple, cyan.
- Filename: `skill_theme_cooccurrence_network.png`

## WALTER Narration
- W (Hypothesis): Are themes independent or structurally coupled?
- A (Axes): Axes encode claim, theme, community, emotion, or quarter depending on the figure.
- L (Look here): Look at the thickest edges around update grief, loss of intimacy, filtering, and memory. The network shows why isolated frequencies understate the relationship-centered structure.
- T (Trend): The final evidence is structured by recurring claim clusters rather than isolated keywords.
- E (Exception): Small communities should not be overgeneralized; their value is comparative rather than representative.
- R (Result): AI companion complaints bundle filters, updates, memory, intimacy loss, and migration into the same lived event.

## Post-Visualization Notes
- This figure should be interpreted with the representative quote panel and the final review dataset.
