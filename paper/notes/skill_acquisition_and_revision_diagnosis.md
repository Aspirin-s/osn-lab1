# Skill Acquisition and Revision Diagnosis

Date: 2026-05-22

## Why Additional Skills Were Needed

The latest paper draft improved the format and added denser figures, but the remaining weakness is not only visual polish. The deeper issue is workflow: the analysis moved too quickly from available labels to final charts. A stronger research workflow should first ask what each figure is supposed to prove, what alternative explanation it rules out, and what paragraph-level claim it supports.

The local `academic-research-suite` already provides an academic-paper workflow and a visualization agent. However, it is broad and paper-oriented. For this lab, the missing piece is a stricter data-visualization loop that forces:

- data schema inspection before plotting;
- exploratory analysis before production figures;
- explicit figure intent before chart selection;
- post-figure interpretation before writing the final prose.

## Skills Installed

Installed from GitHub into `C:\Users\HP\.codex\skills`:

1. `data-visualization`
   - Source: `SNL-UCSB/data-visualization-skill`
   - Purpose: use the Ingest -> Explore -> Brainstorm -> Plan -> Execute -> Analyze workflow.
   - Most useful part for this lab: WALTER-style figure interpretation, which turns each chart into a clear paper claim.

2. `paper-writing`
   - Source: `SNL-UCSB/paper-writing-skill`
   - Purpose: improve paper argument structure, figure-to-claim linkage, section-level rhetoric, and style audit.
   - Most useful part for this lab: "interpret figures, do not merely cite them" and evaluation-style takeaway paragraphs.

## Skills Not Installed

`SNL-UCSB/literature-survey-skill` was reviewed but not installed. It is designed for 10-150 paper literature surveys and relies on NotebookLM-style source ingestion. This lab is primarily an empirical data collection and analysis assignment, not a literature survey. Installing it now would add workflow complexity without directly addressing the current weakness.

## Diagnosis of the Current Paper

The current paper has real data and valid labels, but its argument is still somewhat narrow:

- The analysis uses 102 LLM-relevant records, which is enough for descriptive thematic analysis but not enough for strong statistical claims.
- The current figures mostly summarize label counts, co-occurrence, subreddit differences, and emotion-theme relations. They are useful, but they still do not fully show the qualitative depth of the posts.
- The figures do not yet expose enough "surprise" or contradiction. A better paper should show where communities differ, where emotions contradict simple sentiment labels, and where safety/privacy mechanisms become relationship-level events.
- The representative quotes table is too small to carry the qualitative argument alone.
- The text should more explicitly connect each figure to one claim: what the figure shows, why it matters, and what a skeptical reader might otherwise think.

## Recommended Next Revision Workflow

The next revision should not simply add more paragraphs. It should rebuild the analysis around 3-4 stronger claims:

1. Filters are interpreted as social interruptions, not only moderation events.
2. Update-related grief is the bridge between product change and perceived relationship loss.
3. Memory continuity is a privacy-risk paradox: users want persistence even when persistence implies sensitive relational data.
4. Migration and backup discussions are user-side risk management behaviors.

For each claim, generate one figure or table with a defined job:

- claim-level evidence matrix: theme x example x interpretation;
- alluvial/Sankey-style flow: subreddit -> primary theme -> dominant emotion;
- quote-density table: top representative quotes grouped by claim;
- co-occurrence network: themes as nodes, co-occurrence strength as edges;
- timeline or month-level event curve if timestamps reveal bursts around product changes.

## Practical Next Step

Create a `paper/viz/` workspace containing:

- `data_summary.md`
- `exploration_log.md`
- `plot_context_*.md`
- revised figure scripts
- WALTER notes for each final figure

Only after those artifacts exist should `main.tex` be rewritten again. This will make the next paper revision more grounded and less like a cosmetic expansion.
