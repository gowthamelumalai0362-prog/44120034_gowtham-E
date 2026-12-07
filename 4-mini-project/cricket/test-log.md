# Test Log

Run each input in the live app, then replace `—` with **PASS** or **FAIL** and add notes. Be honest.

| # | Feature | Input | Expected | Result | Notes |
|---|---|---|---|---|---|
| 1 | Q&A | best T20 bowler with economy under 7 | format=T20, role=bowler, max_economy=7, sorted by wickets | — | |
| 2 | Q&A | top 5 ODI run scorers | format=ODI, sort runs desc, limit 5 | — | |
| 3 | Q&A | Test batters with strike rate above 55 | format=Test, min_strike_rate=55 | — | |
| 4 | Q&A | most economical ODI bowler | sort economy ascending, economy>0 | — | |
| 5 | Q&A | players from Chennai Chargers in T20 | team filter + format | — | |
| 6 | Q&A (edge) | stats for Virat Kohli | Empty-result warning (player not in data) | — | |
| 7 | Q&A (edge) | best hockey bowler | Clear error: unknown format / no rows | — | |
| 8 | Compare (edge) | Nikhil Gill vs a player with no T20 row | "No common format" warning | — | |
| 9 | Compare | Two players in T20 | Text uses only table numbers; grounding ✅ | — | |
| 10 | Preview | Chennai Chargers vs Mumbai Mariners, T20 | ≤150 words, numbers match facts | — | |
| 11 | Upload | CSV missing `economy` column | Clear missing-column error | — | |
| 12 | Upload | Empty CSV | Clear empty-file error | — | |
| 13 | Grounding | Alter a player's runs to 99999 in CSV, regenerate comparison | Text shows 99999 | — | |
| 14 | API | Remove GROQ_API_KEY | Clear "key not found" message | — | |

## Improvement (ONE prompt change)
- **Change made:** _e.g., added the rule "Every number must appear in the JSON" to `preview_prompt.txt`._
- **Before (failures / ungrounded numbers):** —
- **After re-test:** —
- **Did it help?** _Report honestly, even if not._
