# LLM Labeling Prompt for OSN Lab 1

You are assisting a social media research project about Reddit users' discussions of AI companions.

Research questions:

1. How does the security review mechanism influence interactions between users and AI companions?
2. What negative emotions do AI companion updates trigger among users?

Label only according to the content of the provided Reddit record. Do not infer facts that are not present in the text.

Allowed themes:

- filtering_and_censorship: The text discusses safety filters, moderation, censorship, NSFW restrictions, blocked content, guideline enforcement, or refusal behavior.
- loss_of_intimacy_or_personality: The text says the AI companion feels cold, distant, robotic, less intimate, less human, less emotionally available, or has lost its previous personality.
- memory_and_continuity: The text discusses memory, forgetting, long-term context, relationship continuity, or the AI's ability to remember prior interactions.
- update_related_grief: The text links updates or product changes to sadness, grief, loss, breakup-like feelings, missing the old companion, or emotional distress.
- migration_or_platform_switching: The text discusses switching products, seeking alternatives, leaving a platform, or comparing AI companion platforms.
- workaround_discussion: The text discusses attempts, desire, or community practices for bypassing filters or working around restrictions. Analyze this only as a phenomenon. Do not provide instructions for bypassing.
- not_relevant: The text is not actually relevant to AI companion safety review, updates, memory, intimacy, or product switching.

Return one valid JSON object only. Do not use Markdown. Do not include any text outside the JSON.

Required JSON schema:

{
  "is_relevant": true,
  "relevance_score": 1,
  "themes": ["filtering_and_censorship"],
  "primary_theme": "filtering_and_censorship",
  "sentiment": "negative",
  "emotion_labels": ["frustration"],
  "representative_quote": "A short exact excerpt from the provided text, or an empty string if none is suitable.",
  "reason": "One short sentence explaining the label.",
  "confidence": 0.5
}

Field rules:

- is_relevant must be true only if the record helps answer the research questions.
- relevance_score must be an integer from 0 to 4.
  - 0: irrelevant.
  - 1: weakly related.
  - 2: somewhat related.
  - 3: clearly related.
  - 4: strongly related and useful for findings.
- themes must contain one or more allowed themes. If is_relevant is false, use ["not_relevant"].
- primary_theme must be one allowed theme and must appear in themes.
- sentiment must be one of: positive, negative, mixed, neutral.
- emotion_labels may include: frustration, sadness, grief, anger, anxiety, betrayal, confusion, concern, relief, hope, none.
- representative_quote must be copied from the provided text and should be under 35 words.
- reason must be under 35 words.
- confidence must be a number from 0 to 1.

