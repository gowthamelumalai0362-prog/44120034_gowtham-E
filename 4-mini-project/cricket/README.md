# 🏏 Cricket Player Stats Analyst (AI-29)

Ask cricket questions in plain English, compare players, and generate a match-preview note — all numbers come from the uploaded CSV.

**Live app:** _paste your Streamlit Community Cloud link here_

## Problem & dataset
Fans/analysts want stat-backed answers without writing filters. Dataset: `data/player_stats.csv` — **synthetic**, 104 rows, 40 fictional players, 8 fictional teams, formats T20/ODI/Test.
Columns: `player, team, format, matches, runs, strike_rate, wickets, economy`. (Economy 0 / wickets 0 = did not bowl.) Includes one player in only one format (Nikhil Gill, T20).

## AI workflow & prompts (all in `prompts/`)
| Feature | Flow | Prompt |
|---|---|---|
| Q&A | Question → LLM returns **filter JSON** → validated (whitelisted keys) → **pandas** applies it → table shown with the filter | `filter_prompt.txt` |
| Compare | Two players picked → pandas selects only their rows for a common format → LLM writes text from those rows | `compare_prompt.txt` |
| Match preview | pandas computes team totals/averages/top players → LLM writes ≤150 words from those facts | `preview_prompt.txt` |

Safeguards: the LLM never counts or filters; only needed rows/facts are sent (never the full CSV); a **grounding check** flags any number in AI text that is not in the data sent; output is cut at 150 words; every AI result carries the label **"Data as per uploaded file"**; API/JSON/empty-result errors show clear messages.

**Model:** `llama-3.3-70b-versatile` via Groq API (temperature 0).

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env      # put your GROQ_API_KEY in .env
streamlit run app.py
```
Deploy: push to GitHub → Streamlit Community Cloud → add `GROQ_API_KEY = "..."` under **App settings → Secrets** (never in code).

## Test results
See [`test-log.md`](test-log.md) — fill in pass/fail after running each input.

## Improvement & re-test
Documented in `test-log.md` (one prompt change, before/after result, honest conclusion).

## Responsible AI checks
- No personal remarks about players (prompt rule); players are fictional.
- Stats from model memory are flagged by the grounding check.
- No real personal/confidential data; no keys committed (`.env` is git-ignored).
- Altered-number test: edit values in the CSV (e.g., set one player's runs to 99999) and confirm the AI text reflects the altered figure.

- demo
- 

https://github.com/user-attachments/assets/ebf7e859-9a48-41c3-944e-c44d7918f16d


