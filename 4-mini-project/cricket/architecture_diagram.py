"""
architecture_diagram.py
Premium, interactive "System Architecture" diagram for the Cricket Player Stats Analyst.

Usage (inside the Data tab of app.py, right after st.dataframe(...)):

    from architecture_diagram import render_architecture_diagram
    render_architecture_diagram(df)            # df = your uploaded DataFrame (optional)
"""
from html import escape

import streamlit as st
import streamlit.components.v1 as components

# --------------------------------------------------------------------------- #
# Layer definitions (title, colour, icon, components[(icon, name, short, detail)])
# --------------------------------------------------------------------------- #
def _layers(llm_label: str, source_name: str):
    return [
        {
            "key": "source", "step": "01", "title": "CSV Data Source",
            "sub": "Input layer", "icon": "🗂️", "color": "#3B82F6",
            "items": [
                ("📄", source_name, "Uploaded via st.file_uploader",
                 "The user uploads the player statistics file. Nothing is hardcoded: whatever file is uploaded drives the whole app."),
                ("🏏", "Cricket Player Statistics", "Player · team · format · runs · wickets",
                 "Columns: player, team, format, matches, runs, strike_rate, wickets, economy across T20, ODI and Test."),
            ],
        },
        {
            "key": "process", "step": "02", "title": "Data Processing",
            "sub": "pandas pipeline", "icon": "⚙️", "color": "#14B8A6",
            "items": [
                ("📥", "CSV Loading", "pd.read_csv into a DataFrame",
                 "The uploaded file is parsed into a pandas DataFrame, with a clear error for empty or unreadable files."),
                ("✅", "Data Validation", "Required columns & types checked",
                 "Checks that all required columns exist and that numeric columns hold numeric values."),
                ("🧹", "Missing-Value Handling", "Fill, coerce or drop bad rows",
                 "Missing or invalid numbers are coerced and handled so calculations never crash."),
                ("🔧", "Data Preprocessing", "Batting proxies & rankings",
                 "Computes batting average proxies and per-format rankings. All counts and averages are computed by pandas, never by the LLM."),
            ],
        },
        {
            "key": "app", "step": "03", "title": "Streamlit Application",
            "sub": "Presentation layer", "icon": "🖥️", "color": "#22C55E",
            "items": [
                ("📊", "Data Table", "Preview of uploaded stats",
                 "Interactive st.dataframe preview of the uploaded cricket statistics."),
                ("🏆", "Leaderboards", "Top performers per format",
                 "Rankings for T20, ODI and Test computed from the CSV with pandas."),
                ("💬", "Ask a Question", "Plain-English stat queries",
                 "The user types a question; the app shows the filter used and the resulting table."),
                ("⚖️", "Compare Players", "Side-by-side comparison",
                 "Pick any two players and see a stat table, a chart and a written comparison."),
                ("📝", "Match Preview", "Two-team preview note",
                 "Generates a short, grounded preview (max 150 words) for two selected teams."),
            ],
        },
        {
            "key": "ai", "step": "04", "title": f"{llm_label} Integration",
            "sub": "Generative AI layer", "icon": "🤖", "color": "#A855F7",
            "items": [
                ("🔎", "Natural Language → JSON Filter", "Question becomes a structured filter",
                 "The LLM converts a question like 'best T20 bowler with economy under 7' into filter JSON. pandas then applies the filter."),
                ("🧠", "Player Comparison Analysis", "Narrative from CSV rows only",
                 "Only the two selected players' rows are sent. The model must use only those numbers."),
                ("📰", "Match Preview Generation", "Grounded, max 150 words",
                 "Only the relevant team rows are sent; every statistic in the text must come from the CSV."),
            ],
        },
        {
            "key": "output", "step": "05", "title": "Output & Visualization",
            "sub": "Results layer", "icon": "📈", "color": "#F59E0B",
            "items": [
                ("🎯", "Filtered Cricket Statistics", "Filter JSON + result table",
                 "Shows the filter that was applied and the matching rows."),
                ("🥇", "Player Performance Rankings", "Leaderboards per format",
                 "Ranked tables and charts for each cricket format."),
                ("📉", "Player Comparison Results", "Chart + written analysis",
                 "Bar or radar chart together with the AI-written comparison."),
                ("📋", "Match Preview Report", "Labelled 'Data as per uploaded file'",
                 "The final preview note, labelled so readers know every number comes from the upload."),
            ],
        },
    ]


_CSS = """
:root{--bg:#0B1220;--panel:#111A2E;--panel2:#16213A;--text:#E6EDF7;--muted:#93A4BF;--line:#26344F}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent;font-family:Inter,'Segoe UI',system-ui,-apple-system,sans-serif;color:var(--text)}
.wrap{background:radial-gradient(1200px 500px at 10% -10%,#16294a55,transparent),
      linear-gradient(180deg,#0B1220,#0E1729);border:1px solid var(--line);border-radius:20px;
      padding:22px;box-shadow:0 20px 50px rgba(0,0,0,.35)}
.head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:center;margin-bottom:18px}
.head h2{font-size:1.25rem;font-weight:700;letter-spacing:.2px}
.head p{color:var(--muted);font-size:.82rem;margin-top:3px}
.stats{display:flex;gap:8px;flex-wrap:wrap}
.pill{background:#ffffff0d;border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:.74rem;color:var(--muted)}
.pill b{color:var(--text)}
.layer{position:relative;background:linear-gradient(180deg,var(--panel2),var(--panel));
       border:1px solid var(--line);border-left:5px solid var(--c);border-radius:16px;
       padding:16px;box-shadow:0 8px 22px rgba(0,0,0,.28)}
.lh{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.badge{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;font-size:1.3rem;
       background:color-mix(in srgb,var(--c) 18%,transparent);border:1px solid color-mix(in srgb,var(--c) 55%,transparent)}
.lt{font-weight:700;font-size:1rem}
.ls{font-size:.74rem;color:var(--muted)}
.step{margin-left:auto;font-weight:800;font-size:1.5rem;color:color-mix(in srgb,var(--c) 45%,transparent)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.card{cursor:pointer;text-align:left;font:inherit;color:inherit;background:#ffffff08;border:1px solid var(--line);
      border-radius:12px;padding:12px;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease,background .18s ease}
.card:hover,.card:focus-visible,.card.active{transform:translateY(-3px);outline:none;border-color:var(--c);
      background:color-mix(in srgb,var(--c) 12%,transparent);box-shadow:0 10px 22px color-mix(in srgb,var(--c) 28%,transparent)}
.ci{font-size:1.15rem}
.cn{font-weight:600;font-size:.88rem;margin-top:4px}
.cd{font-size:.76rem;color:var(--muted);margin-top:3px;line-height:1.35}
.conn{display:flex;flex-direction:column;align-items:center;height:46px;justify-content:center;position:relative}
.conn .line{width:2px;height:100%;background:repeating-linear-gradient(180deg,var(--c1) 0 6px,transparent 6px 12px);
            background-size:2px 12px;animation:flow 1s linear infinite}
.conn .tip{position:absolute;width:0;height:0;bottom:2px;border-left:7px solid transparent;border-right:7px solid transparent;
           border-top:10px solid var(--c1)}
.conn .lbl{position:absolute;left:calc(50% + 16px);font-size:.7rem;color:var(--muted);background:#0E1729;padding:2px 8px;
           border:1px solid var(--line);border-radius:999px;white-space:nowrap}
.conn.bi .tip.up{top:2px;bottom:auto;border-top:none;border-bottom:10px solid var(--c1)}
@keyframes flow{from{background-position:0 0}to{background-position:0 12px}}
.detail{margin-top:16px;background:#ffffff0a;border:1px dashed var(--line);border-radius:12px;padding:12px 14px;
        font-size:.84rem;color:var(--muted);min-height:58px}
.detail b{color:var(--text)}
.foot{margin-top:10px;font-size:.72rem;color:var(--muted);text-align:center}
@media (max-width:560px){.wrap{padding:14px}.step{display:none}.conn .lbl{font-size:.64rem}}
@media (prefers-reduced-motion:reduce){.conn .line{animation:none}.card{transition:none}}
"""

_JS = """
const cards=document.querySelectorAll('.card');
const box=document.getElementById('detail');
cards.forEach(c=>c.addEventListener('click',()=>{
  cards.forEach(x=>x.classList.remove('active'));c.classList.add('active');
  box.innerHTML='<b>'+c.dataset.name+'</b> &mdash; '+c.dataset.detail;
}));
"""


def render_architecture_diagram(df=None, llm_label: str = "Claude AI",
                                source_name: str = "player_stats.csv", height: int = 1480):
    """Render the System Architecture section. Safe to call with or without a DataFrame."""
    st.markdown("### 🏗️ System Architecture")

    # Live stats pulled from the uploaded data (nothing hardcoded)
    pills = ""
    try:
        if df is not None and len(df):
            n_rows = len(df)
            n_players = df["player"].nunique() if "player" in df.columns else "–"
            n_teams = df["team"].nunique() if "team" in df.columns else "–"
            n_fmt = df["format"].nunique() if "format" in df.columns else "–"
            pills = (f'<span class="pill"><b>{n_rows}</b> rows</span>'
                     f'<span class="pill"><b>{n_players}</b> players</span>'
                     f'<span class="pill"><b>{n_teams}</b> teams</span>'
                     f'<span class="pill"><b>{n_fmt}</b> formats</span>')
    except Exception:
        pills = ""

    layers = _layers(escape(llm_label), escape(source_name))
    conn_labels = ["Upload & parse", "Clean data", "Prompts with only needed rows", "Grounded results"]
    body = []
    for i, L in enumerate(layers):
        cards = "".join(
            f'<button class="card" type="button" data-name="{escape(n)}" data-detail="{escape(d)}">'
            f'<div class="ci">{ic}</div><div class="cn">{n}</div><div class="cd">{s}</div></button>'
            for ic, n, s, d in L["items"]
        )
        body.append(
            f'<section class="layer" style="--c:{L["color"]}">'
            f'<div class="lh"><div class="badge">{L["icon"]}</div>'
            f'<div><div class="lt">{L["title"]}</div><div class="ls">{L["sub"]}</div></div>'
            f'<div class="step">{L["step"]}</div></div><div class="grid">{cards}</div></section>'
        )
        if i < len(layers) - 1:
            # Streamlit <-> AI is a request/response loop, so show arrows both ways
            bi = " bi" if L["key"] == "app" else ""
            up = '<span class="tip up"></span>' if bi else ""
            body.append(
                f'<div class="conn{bi}" style="--c1:{L["color"]}"><span class="line"></span>{up}'
                f'<span class="tip"></span><span class="lbl">{conn_labels[i]}</span></div>'
            )

    html = f"""
    <style>{_CSS}</style>
    <div class="wrap">
      <div class="head">
        <div><h2>Cricket Player Stats Analyst</h2>
        <p>Data flow from CSV upload to {escape(llm_label)} analysis and final statistics. Click any component for details.</p></div>
        <div class="stats">{pills}</div>
      </div>
      {''.join(body)}
      <div class="detail" id="detail">Select a component above to see what it does.</div>
      <div class="foot">All counts, averages and filters are computed with pandas &middot; AI text uses only CSV values &middot; Data as per uploaded file</div>
    </div>
    <script>{_JS}</script>
    """
    components.html(html, height=height, scrolling=True)
