"""All counting, filtering and ranking is done here with pandas (never by the LLM)."""
import json
import re
import pandas as pd

REQUIRED_COLUMNS = ["player", "team", "format", "matches", "runs", "strike_rate", "wickets", "economy"]
NUMERIC_COLUMNS = ["matches", "runs", "strike_rate", "wickets", "economy"]
VALID_FORMATS = ["T20", "ODI", "Test"]
SORTABLE = ["runs", "strike_rate", "wickets", "economy", "matches", "runs_per_match", "wickets_per_match"]


class DataError(Exception):
    """Raised with a user-friendly message when the CSV is unusable."""


def validate_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        raise DataError("The uploaded file is empty. Please upload a CSV with player rows.")
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataError(f"Wrong file: missing required column(s): {', '.join(missing)}. "
                        f"Expected columns: {', '.join(REQUIRED_COLUMNS)}.")
    df = df[REQUIRED_COLUMNS]
    for c in ["player", "team", "format"]:
        df[c] = df[c].astype(str).str.strip()
    df["format"] = df["format"].replace({"t20": "T20", "T20I": "T20", "odi": "ODI", "test": "Test", "TEST": "Test"})
    for c in NUMERIC_COLUMNS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["player", "team", "format"] + NUMERIC_COLUMNS)
    df = df[df["player"].ne("") & df["player"].str.lower().ne("nan")]
    bad_fmt = set(df["format"]) - set(VALID_FORMATS)
    if bad_fmt:
        raise DataError(f"Unknown format value(s): {', '.join(sorted(bad_fmt))}. Allowed: T20, ODI, Test.")
    if df.empty:
        raise DataError("No valid rows remain after cleaning. Check that numeric columns contain numbers.")
    df = df.reset_index(drop=True)
    # batting-average proxy (true average needs dismissals, which the CSV does not have)
    df["runs_per_match"] = (df["runs"] / df["matches"].where(df["matches"] > 0)).round(2)
    df["wickets_per_match"] = (df["wickets"] / df["matches"].where(df["matches"] > 0)).round(2)
    return df


def leaderboard(df: pd.DataFrame, fmt: str, kind: str, n: int = 10) -> pd.DataFrame:
    d = df[df["format"] == fmt]
    if kind == "Batting":
        d = d[d["runs"] > 0].sort_values(["runs", "strike_rate"], ascending=False)
        cols = ["player", "team", "matches", "runs", "runs_per_match", "strike_rate"]
    else:
        d = d[(d["wickets"] > 0) & (d["economy"] > 0)].sort_values(["wickets", "economy"], ascending=[False, True])
        cols = ["player", "team", "matches", "wickets", "wickets_per_match", "economy"]
    d = d.head(n)[cols].reset_index(drop=True)
    d.insert(0, "rank", range(1, len(d) + 1))
    return d


# ---------- Question -> filter JSON ----------
FILTER_KEYS = {"format", "team", "player", "role", "min_runs", "max_runs", "min_wickets", "max_economy",
               "min_economy", "min_strike_rate", "max_strike_rate", "min_matches", "sort_by", "ascending", "limit"}


def parse_filter_json(raw: str) -> dict:
    """Parse and validate the LLM output. Raises ValueError with a readable message."""
    try:
        text = raw.strip()
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
        obj = json.loads(text)
    except Exception:
        raise ValueError("The AI did not return valid JSON. Please rephrase your question.")
    if not isinstance(obj, dict):
        raise ValueError("The AI returned an unexpected structure. Please rephrase your question.")
    clean = {}
    for k, v in obj.items():
        if k not in FILTER_KEYS or v is None or v == "":
            continue
        clean[k] = v
    if "format" in clean:
        f = str(clean["format"]).strip().upper().replace("TEST", "Test")
        if f not in VALID_FORMATS:
            raise ValueError(f"Unknown format '{clean['format']}'. Use T20, ODI or Test.")
        clean["format"] = f
    for k in ["min_runs", "max_runs", "min_wickets", "max_economy", "min_economy",
              "min_strike_rate", "max_strike_rate", "min_matches", "limit"]:
        if k in clean:
            try:
                clean[k] = float(clean[k])
            except (TypeError, ValueError):
                raise ValueError(f"Filter '{k}' must be a number.")
    if "sort_by" in clean and clean["sort_by"] not in SORTABLE:
        clean["sort_by"] = None
        clean.pop("sort_by")
    if "role" in clean and clean["role"] not in ("batter", "bowler"):
        clean.pop("role")
    clean["ascending"] = bool(clean.get("ascending", False))
    clean["limit"] = int(min(max(clean.get("limit", 10), 1), 50))
    return clean


def apply_filter(df: pd.DataFrame, f: dict) -> pd.DataFrame:
    d = df
    if "format" in f:
        d = d[d["format"] == f["format"]]
    if "team" in f:
        d = d[d["team"].str.contains(str(f["team"]), case=False, regex=False)]
    if "player" in f:
        d = d[d["player"].str.contains(str(f["player"]), case=False, regex=False)]
    if f.get("role") == "bowler":
        d = d[(d["wickets"] > 0) & (d["economy"] > 0)]
    if f.get("role") == "batter":
        d = d[d["runs"] > 0]
    rules = [("min_runs", "runs", ">="), ("max_runs", "runs", "<="), ("min_wickets", "wickets", ">="),
             ("max_economy", "economy", "<="), ("min_economy", "economy", ">="),
             ("min_strike_rate", "strike_rate", ">="), ("max_strike_rate", "strike_rate", "<="),
             ("min_matches", "matches", ">=")]
    for key, col, op in rules:
        if key in f:
            d = d[d[col] >= f[key]] if op == ">=" else d[d[col] <= f[key]]
            if key == "max_economy":          # economy 0 means "did not bowl"
                d = d[d["economy"] > 0]
    sort_by = f.get("sort_by")
    if sort_by:
        d = d.sort_values(sort_by, ascending=f.get("ascending", False))
    return d.head(f["limit"]).reset_index(drop=True)


# ---------- Rows / facts to send to the LLM (only what a prompt needs) ----------
def player_rows(df: pd.DataFrame, player: str, fmt: str) -> list:
    d = df[(df["player"] == player) & (df["format"] == fmt)]
    return d[["player", "team", "format", "matches", "runs", "runs_per_match", "strike_rate",
              "wickets", "wickets_per_match", "economy"]].to_dict("records")


def team_facts(df: pd.DataFrame, team: str, fmt: str) -> dict:
    d = df[(df["team"] == team) & (df["format"] == fmt)]
    bats = d[d["runs"] > 0].nlargest(3, "runs")[["player", "runs", "strike_rate"]]
    bowl = d[(d["wickets"] > 0) & (d["economy"] > 0)].nlargest(3, "wickets")[["player", "wickets", "economy"]]
    bowlers = d[(d["wickets"] > 0) & (d["economy"] > 0)]
    return {
        "team": team, "format": fmt, "players_in_data": int(d["player"].nunique()),
        "total_runs": int(d["runs"].sum()), "total_wickets": int(d["wickets"].sum()),
        "avg_strike_rate": round(float(d.loc[d["runs"] > 0, "strike_rate"].mean()), 1) if (d["runs"] > 0).any() else None,
        "avg_economy": round(float(bowlers["economy"].mean()), 2) if len(bowlers) else None,
        "top_run_scorers": bats.to_dict("records"), "top_wicket_takers": bowl.to_dict("records"),
    }


# ---------- Grounding check: flag numbers in AI text not present in the CSV-derived facts ----------
def ungrounded_numbers(text: str, facts) -> list:
    allowed = set()
    for n in re.findall(r"\d+(?:\.\d+)?", json.dumps(facts, default=str)):
        allowed.add(float(n))
    found = []
    for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", text):
        v = float(n)
        if v not in allowed and v not in (1.0, 2.0, 3.0):   # "top 3", "two" style counts are fine
            found.append(n)
    return sorted(set(found))


def limit_words(text: str, max_words: int = 150) -> str:
    words = text.split()
    return text if len(words) <= max_words else " ".join(words[:max_words]).rstrip(",;:") + "…"
