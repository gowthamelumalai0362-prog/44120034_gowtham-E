
import json
import os
from pathlib import Path
from architecture_diagram import render_architecture_diagram
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

import stats_logic as sl

load_dotenv()
MODEL = "llama-3.3-70b-versatile"
PROMPT_DIR = Path(__file__).parent / "prompts"
LABEL = "📄 Data as per uploaded file"

st.set_page_config(page_title="Cricket Player Stats Analyst", page_icon="🏏", layout="wide")


# ---------------- helpers ----------------
def get_api_key():
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


def load_prompt(name: str, **values) -> str:
    text = (PROMPT_DIR / name).read_text(encoding="utf-8")
    for k, v in values.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def call_llm(prompt: str, json_mode: bool = False, max_tokens: int = 400) -> str:
    """Single place where the Groq API is called."""
    key = get_api_key()
    if not key:
        raise RuntimeError("GROQ_API_KEY not found. Add it to .env or Streamlit secrets.")
    try:
        from groq import Groq
        client = Groq(api_key=key)
        kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
        resp = client.chat.completions.create(
            model=MODEL,
            temperature=0,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        content = resp.choices[0].message.content
        if not content or not content.strip():
            raise RuntimeError("The AI returned an empty response. Please try again.")
        return content
    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(
            f"Groq API error: {type(e).__name__}. Check your API key, quota or connection and retry."
        )


def radar(df_two: pd.DataFrame, fmt: str, full: pd.DataFrame):
    """Radar of 4 metrics scaled 0-100 against the best value in the chosen format."""
    base = full[full["format"] == fmt]
    metrics = {
        "Runs/match": ("runs_per_match", base["runs_per_match"].max(), False),
        "Strike rate": ("strike_rate", base["strike_rate"].max(), False),
        "Wickets/match": ("wickets_per_match", base["wickets_per_match"].max(), False),
        "Economy (lower=better)": (
            "economy",
            base.loc[base["economy"] > 0, "economy"].max(),
            True
        ),
    }

    fig = go.Figure()

    for _, r in df_two.iterrows():
        vals = []
        for _, (col, mx, inv) in metrics.items():
            v = r[col]
            if inv:
                v = (1 - v / mx) * 100 if v > 0 and mx else 0
            else:
                v = v / mx * 100 if mx else 0
            vals.append(round(v, 1))

        names = list(metrics.keys())
        fig.add_trace(
            go.Scatterpolar(
                r=vals + vals[:1],
                theta=names + names[:1],
                fill="toself",
                name=r["player"]
            )
        )

    fig.update_layout(
        polar=dict(radialaxis=dict(range=[0, 100])),
        height=420,
        title=f"{fmt}: scaled 0-100 vs best in dataset"
    )
    return fig


# ---------------- UI ----------------
st.title("🏏 Cricket Player Stats Analyst")
st.caption(
    "Ask in plain English. All numbers are computed with pandas from your CSV; "
    "the AI only phrases the text."
)

uploaded = st.sidebar.file_uploader("Upload player_stats.csv", type=["csv"])
st.sidebar.markdown("No file? Use `data/player_stats.csv` from the repo.")
use_sample = st.sidebar.checkbox("Use bundled sample CSV", value=False)

raw = None

try:
    if uploaded is not None:
        raw = pd.read_csv(uploaded)
    elif use_sample:
        raw = pd.read_csv(Path(__file__).parent / "data" / "player_stats.csv")

except pd.errors.EmptyDataError:
    st.error("The uploaded file is empty. Please upload a valid CSV.")
    st.stop()

except Exception as e:
    st.error(
        f"Could not read the file as CSV ({type(e).__name__}). "
        "Please upload a valid CSV."
    )
    st.stop()

if raw is None:
    st.info("Upload a CSV (or tick 'Use bundled sample CSV') to begin.")
    st.stop()

# Validate and clean uploaded data
if raw is None:
    st.info("Upload a CSV (or tick 'Use bundled sample CSV') to begin.")
    st.stop()

try:
    df = sl.validate_and_clean(raw)

except sl.DataError as e:
    st.error(f"Data validation error: {e}")
    st.stop()

except Exception as e:
    st.error(f"Unexpected data processing error: {e}")
    st.stop()

# Display success only after df is created
st.success(
    f"Loaded {len(df)} valid rows · "
    f"{df['player'].nunique()} players · "
    f"{df['team'].nunique()} teams"
)
st.success(
    f"Loaded {len(df)} valid rows · "
    f"{df['player'].nunique()} players · "
    f"{df['team'].nunique()} teams"
)

tab_data, tab_lb, tab_qa, tab_cmp, tab_prev = st.tabs(
    [
        "📋 Data",
        "🏆 Leaderboards",
        "💬 Ask a question",
        "⚖️ Compare players",
        "📝 Match preview"
    ]
)


# ---- Data
with tab_data:
    st.subheader("📊 Uploaded Cricket Data")

    st.dataframe(df, use_container_width=True)

    # NEW: Architecture Diagram
    st.divider()
    st.subheader("🏗️ System Architecture")

    render_architecture_diagram(
        df,
        llm_label="Groq AI"
    )


# ---- Leaderboards
with tab_lb:
    c1, c2, c3 = st.columns(3)

    fmt = c1.selectbox("Format", sl.VALID_FORMATS, key="lb_fmt")
    kind = c2.radio("Type", ["Batting", "Bowling"], horizontal=True)
    n = c3.slider("Top N", 3, 20, 10)

    lb = sl.leaderboard(df, fmt, kind, n)

    if lb.empty:
        st.warning("No players match this selection.")
    else:
        st.dataframe(lb, use_container_width=True, hide_index=True)

        ycol = "runs" if kind == "Batting" else "wickets"
        st.bar_chart(lb.set_index("player")[ycol])

    st.caption(
        LABEL + " · runs_per_match is a batting-average proxy "
        "(the CSV has no dismissals)."
    )


# ---- Q&A
with tab_qa:
    q = st.text_input(
        "Your question",
        placeholder="best T20 bowler with economy under 7"
    )

    if st.button("Ask", type="primary") and q.strip():

        prompt = load_prompt(
            "filter_prompt.txt",
            question=q.strip(),
            formats=", ".join(sl.VALID_FORMATS),
            teams=", ".join(sorted(df["team"].unique()))
        )

        try:
            with st.spinner("Translating question to a filter..."):
                filt = sl.parse_filter_json(
                    call_llm(prompt, json_mode=True, max_tokens=250)
                )

            result = sl.apply_filter(df, filt)

            st.markdown("**Filter used (JSON)**")
            st.json(filt)

            if result.empty:
                st.warning(
                    "No rows match this filter. The player/team may not be "
                    "in the data, or the criteria are too strict."
                )
            else:
                st.markdown(f"**Result** ({len(result)} row(s))")
                st.dataframe(
                    result,
                    use_container_width=True,
                    hide_index=True
                )

            st.caption(LABEL)

        except ValueError as e:
            st.error(str(e))

        except RuntimeError as e:
            st.error(str(e))


# ---- Compare
with tab_cmp:
    players = sorted(df["player"].unique())

    c1, c2 = st.columns(2)

    p1 = c1.selectbox("Player 1", players, index=0)
    p2 = c2.selectbox(
        "Player 2",
        players,
        index=min(1, len(players) - 1)
    )

    if p1 == p2:
        st.warning("Please select two different players.")

    else:
        common = sorted(
            set(df[df.player == p1]["format"])
            & set(df[df.player == p2]["format"]),
            key=sl.VALID_FORMATS.index
        )

        if not common:
            f1 = ", ".join(
                sorted(df[df.player == p1]["format"].unique())
            )
            f2 = ", ".join(
                sorted(df[df.player == p2]["format"].unique())
            )

            st.warning(
                f"No common format. {p1} appears in: {f1}. "
                f"{p2} appears in: {f2}."
            )

        else:
            cfmt = st.selectbox("Format", common)

            rows = (
                sl.player_rows(df, p1, cfmt)
                + sl.player_rows(df, p2, cfmt)
            )

            two = pd.DataFrame(rows)

            st.dataframe(
                two,
                use_container_width=True,
                hide_index=True
            )

            st.plotly_chart(
                radar(two, cfmt, df),
                use_container_width=True
            )

            if st.button("Write comparison"):
                try:
                    with st.spinner("Writing..."):
                        text = call_llm(
                            load_prompt(
                                "compare_prompt.txt",
                                format=cfmt,
                                data=json.dumps(rows, default=str)
                            ),
                            max_tokens=300
                        )

                    st.write(text)

                    bad = sl.ungrounded_numbers(text, rows)

                    if bad:
                        st.warning(
                            "⚠️ These numbers are not in the CSV data "
                            "and may come from model memory: "
                            + ", ".join(bad)
                        )
                    else:
                        st.caption(
                            "✅ Grounding check passed: "
                            "every number appears in the CSV rows."
                        )

                    st.caption(LABEL)

                except RuntimeError as e:
                    st.error(str(e))


# ---- Match preview
with tab_prev:
    teams = sorted(df["team"].unique())

    c1, c2, c3 = st.columns(3)

    ta = c1.selectbox("Team A", teams, index=0)
    tb = c2.selectbox(
        "Team B",
        teams,
        index=min(1, len(teams) - 1)
    )
    pfmt = c3.selectbox("Format", sl.VALID_FORMATS, key="pv_fmt")

    if ta == tb:
        st.warning("Please select two different teams.")

    else:
        fa = sl.team_facts(df, ta, pfmt)
        fb = sl.team_facts(df, tb, pfmt)

        if fa["players_in_data"] == 0 or fb["players_in_data"] == 0:
            st.warning(f"Not enough {pfmt} data for one of the teams.")

        else:
            with st.expander("Facts sent to the AI (computed by pandas)"):
                st.json({
                    "team_a": fa,
                    "team_b": fb
                })

            if st.button("Generate match preview"):
                facts = {
                    "team_a": fa,
                    "team_b": fb
                }

                try:
                    with st.spinner("Writing preview..."):
                        text = call_llm(
                            load_prompt(
                                "preview_prompt.txt",
                                team_a=ta,
                                team_b=tb,
                                format=pfmt,
                                facts=json.dumps(facts, default=str)
                            ),
                            max_tokens=350
                        )

                    text = sl.limit_words(text, 150)

                    st.write(text)
                    st.caption(f"{len(text.split())} words")

                    bad = sl.ungrounded_numbers(text, facts)

                    if bad:
                        st.warning(
                            "⚠️ These numbers are not in the CSV data "
                            "and may come from model memory: "
                            + ", ".join(bad)
                        )
                    else:
                        st.caption(
                            "✅ Grounding check passed: "
                            "every number appears in the CSV-derived facts."
                        )

                    st.caption(LABEL)

                except RuntimeError as e:
                    st.error(str(e))
