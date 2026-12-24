# Ride-Hailing Trip Analyzer: Project Summary

AI-50 Generative AI mini-project
Tech stack: Streamlit | Groq API | Pandas

## Overview
An operations analyst uploads a trips CSV and gets an AI-written operations
brief that is backed by pandas statistics. The AI writes. Pandas counts.

## Problem
Operations teams need to know:
- Demand peaks: which zones and hours are busiest, so drivers can be placed where riders are
- Fare patterns: fare per km by zone, so unusual pricing stands out
- Service issues: cancellation rate and low-rating share, by zone and hour

## How it works
1. Upload CSV (st.file_uploader with a 100-row preview)
2. Validate required columns, with a clear error for a wrong or empty file
3. Exclude outliers: distance 0, or fare per km above 3x the median
4. Compute pandas tables: by hour, by zone, heatmap, rates
5. Send the computed tables to the Groq LLM (three prompting techniques)
6. Outputs: operations brief, driver allocation, follow-up Q&A

The LLM never sees the CSV. It receives only about 1,500 characters of
computed tables.

## Dataset
Synthetic sample dataset, 436 rows.

| Column | Description |
| --- | --- |
| trip_id | Unique ID |
| pickup_zone | Zone name |
| drop_zone | Zone name |
| start_time | Date and time |
| distance_km | Distance |
| fare | Fare (INR) |
| rating | Rider rating 1-5 |
| cancelled | Yes / No |

Outlier rule: 436 uploaded, 12 excluded (6 with distance 0, 6 above
55.97 INR/km, which is 3 x median 18.66), 424 analysed.
The app shows how many were excluded and why.

## Prompting techniques
- Rule-based: hard rules the model must obey (prompts/01_rules_system.md)
- Structured: six fixed headings for the brief, strict JSON for the allocation (prompts/02 and 03)
- Contextual: computed zone, hour and hotspot tables placed in the prompt, plus the last 6 chat turns for follow-ups (prompts/00 and 04)

Every call = rules (system message) + context (system message) + structured task (user message).

## Code files
- app.py: Streamlit UI and AI buttons
- analysis.py: outlier rule and pandas statistics
- llm.py: Groq API call, error handling, AI output validation
- data/: sample dataset
- prompts/: prompt files (00 to 04)
- test-log.md: live AI tests, one prompt change and an honest re-test

## Results on the sample data
- 424 trips analysed, 12 outliers excluded
- Cancellation rate: 14.2%
- Fare per km: Rs. 18.93
- Low-rating share: 5.8%
- Busiest start hour: 19:00

## Testing
14 of 14 automated tests pass.

| What is checked | Tests | Result |
| --- | --- | --- |
| Sample file loads (more than 300 rows) | 1 | PASS |
| Wrong, empty or unreadable file gives a clear error | 4 | PASS |
| Outliers excluded and counted | 2 | PASS |
| Edge cases: cancelled trip with fare, midnight crossing | 2 | PASS |
| Aggregates match hand calculation | 3 | PASS |
| AI JSON guards reject bad output | 2 | PASS |

## Responsible AI
- No rider or driver profiling: rule R4, and only zone and hour aggregates
- Three brief figures verified by hand in the app
- Synthetic data only, with a warning in the app
- API key only in Secrets or .env, never in code

## Lessons learned
- Groq retired the first model, so the app returned a 404. We moved to openai/gpt-oss-120b
- Numbers stay in pandas. The LLM only writes
- Validate structured AI output before showing it
- Reasoning models need a larger token budget

## Deployment
- GitHub repo: app.py, data/, prompts/, README, test-log
- Streamlit Community Cloud, main file: 4-mini-project/app.py
- GROQ_API_KEY set in app settings (Secrets), not in code
- Model: openai/gpt-oss-120b

## Live app
https://app-template-kit---44110782-cdsdlrqdu8ndkkeoygyf7p.streamlit.app/