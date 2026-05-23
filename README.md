# OSN Lab 1 - AI Companion Phenomenon

This project investigates how safety review and filtering mechanisms influence user interactions with AI companion products on Reddit.

## Research Focus

Main question:

- How does the security review mechanism influence interactions between users and AI companions?

Supplementary question:

- What negative emotions do AI companion updates trigger among users?

## Project Structure

```text
data/raw/        Raw Reddit records
data/interim/    Intermediate merged and deduplicated records
data/processed/  Final cleaned dataset for analysis
outputs/figures/ Generated charts
outputs/tables/  Summary tables
outputs/quotes/  Representative anonymized quotes
report/          Lab report draft and final PDF
scripts/         Collection, cleaning, analysis, and visualization scripts
```

## Reproducible Workflow

1. Collect Reddit data:

```powershell
python .\scripts\01_collect_reddit_data.py --config .\config.example.json
```

2. Clean and filter records:

```powershell
python .\scripts\02_clean_filter_data.py
```

3. Analyze the processed dataset:

```powershell
python .\scripts\03_analyze_data.py
```

4. Generate figures:

```powershell
python .\scripts\04_make_figures.py
```

5. Review labels with DeepSeek API:

```powershell
$env:DEEPSEEK_API_KEY="your_api_key_here"
python .\scripts\06_llm_review_labels.py
```

The API key is read from the environment and should not be written into source
files or config files.

6. Prepare LLM-reviewed report materials:

```powershell
python .\scripts\07_prepare_llm_report_materials.py
```

## Submission Items

The final ZIP should contain:

- Raw and processed datasets
- Source code
- The PDF lab report
