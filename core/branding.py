"""Page identity, CSS and KPI card helpers shared by every page."""
from __future__ import annotations

import base64
import mimetypes
from pathlib import Path

ROOT   = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOGO_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".svg")

# App identity (no institutional branding)
APP_TITLE   = "FPI Temperature Sensor Lab"
APP_TAGLINE = "Fabry\u2013P\u00e9rot Interferometer \u00b7 Temperature Sensing Synthesis"


def find_logo() -> Path:
    for ext in LOGO_EXTS:
        p = ASSETS / f"logo{ext}"
        if p.exists():
            return p
    return ASSETS / "logo_placeholder.png"


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    if path.suffix.lower() == ".svg":
        mime = "image/svg+xml"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def header_html(title: str, subtitle: str = "") -> str:
    sub = f'<div class="lab-sub">{subtitle}</div>' if subtitle else ""
    return f"""
<div class="lab-header">
  <div class="lab-text">
    <div class="lab-name">{APP_TITLE}<span class="lab-tag"> \u00b7 {APP_TAGLINE}</span></div>
    <div class="lab-title">{title}</div>
    {sub}
  </div>
</div>
"""


# ---------------------------------------------------------------------------
# Colour palette — warm-red on light background, dark Calibri text
# ---------------------------------------------------------------------------
DARKRED  = "#8b1a1a"
DARKRED2 = "#5e0f0f"
TINT     = "#f8f0f0"

FONT_STACK = "'Calibri', 'Calibri Light', 'Trebuchet MS', 'Segoe UI', Arial, sans-serif"

_LIGHT = dict(
    red="#8b1a1a", red2="#5e0f0f", tint="#f8f0f0",
    ink="#1a1a1a", ink2="#444444", ink3="#5a5a5a",
    line="#ddd0d0", panel="#f5efef", panel2="#f9f4f4",
    card="#ffffff", stripe="#faf4f4", thead="#5e0f0f",
    edge="#8b1a1a", prim="#8b1a1a", prim2="#5e0f0f",
)

_CSS = """
<style>
/*VARS*/
html { font-size: 16px; }
/* Calibri font everywhere */
.stApp, .stApp div, .stApp p, .stApp label, .stApp li, .stApp a, .stApp button,
.stApp input, .stApp textarea, .stApp select, .stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5, .stApp td, .stApp th, .stApp code,
.stApp span:not([data-testid="stIconMaterial"]):not([class*="material"]):not(.katex *) {
  font-family: 'Calibri', 'Calibri Light', 'Trebuchet MS', 'Segoe UI', Arial, sans-serif !important;
}
.stApp { color: var(--ink); background: #fff; }
.block-container { padding-top: 2.8rem; max-width: 1440px; }
h1, h2, h3, h4 { color: var(--red2) !important; font-weight: 700 !important; letter-spacing: 0 !important; }
h2, h3 { border-bottom: 1px solid var(--line); padding-bottom: 4px; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { font-size: 1.0rem; line-height: 1.55; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
.small-note { color: var(--ink2) !important; opacity:1 !important; font-size: 0.90rem; }

/* header band */
.lab-header { display:flex; align-items:center; gap:18px; padding:14px 22px;
  border-radius:7px; margin-bottom:16px;
  background:linear-gradient(100deg, #5e0f0f 0%, #8b1a1a 100%);
  border-bottom:4px solid var(--edge); }
.lab-text { min-width:0; }
.lab-name { font-size:0.95rem; letter-spacing:.03em; color:#f0d9d9; font-weight:700; }
.lab-tag  { font-weight:400; text-transform:none; letter-spacing:0; color:#e6c6c6; }
.lab-title{ font-size:1.9rem; font-weight:700; color:#fff; line-height:1.15; margin-top:2px; }
.lab-sub  { color:#f3e3e3; font-size:0.98rem; margin-top:4px; }

/* section card */
.sect-card { background:var(--panel); border:1px solid var(--line); border-top:3px solid var(--red);
  border-radius:7px; padding:14px 16px 12px 16px; margin-bottom:4px; }
.sect-title { color:var(--red2); font-weight:700; font-size:1.08rem; margin-bottom:8px; }

/* KPI cards */
.kpi-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin:6px 0 14px 0; }
.kpi-grid.c4 { grid-template-columns:repeat(4,minmax(0,1fr)); }
.kpi-grid.c5 { grid-template-columns:repeat(5,minmax(0,1fr)); }
.kpi-grid.c5 .k-value { font-size:1.85rem; }
@media (max-width:900px) {
  .kpi-grid, .kpi-grid.c4, .kpi-grid.c5 { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
.kpi { border:1px solid var(--line); border-top:5px solid var(--red); border-radius:6px;
  padding:10px 14px; background:var(--card); display:flex; flex-direction:column;
  justify-content:flex-start; min-width:0; box-shadow:0 1px 3px rgba(139,26,26,.08); }
.kpi .k-label { font-size:0.85rem; color:var(--ink2); text-transform:uppercase; letter-spacing:.05em;
  font-weight:700; min-height:2.3em; line-height:1.2; }
.kpi .k-value { font-size:2.1rem; font-weight:700; color:var(--red); line-height:1.1;
  white-space:nowrap; margin-top:2px; }
.kpi .k-unit  { font-size:0.98rem; color:var(--ink); font-weight:600; margin-left:5px; }
.kpi .k-desc  { font-size:0.80rem; color:var(--ink3); margin-top:7px; padding-top:5px;
  border-top:1px dashed var(--line); line-height:1.3; font-style:italic; }
.kpi .k-note  { font-size:0.85rem; color:var(--ink2); margin-top:5px; line-height:1.2; }
.kpi .k-delta-up { color:var(--ink);  font-weight:700; }
.kpi .k-delta-dn { color:var(--red);  font-weight:700; }

/* problem statement */
.problem-box { border-left:5px solid var(--red); background:var(--panel);
  padding:10px 14px; border-radius:4px; color:var(--ink); font-size:0.98rem; }

/* sidebar */
[data-testid="stSidebar"] { background:var(--panel); border-right:1px solid var(--line); }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { border-bottom:none; }

/* tabs */
.stTabs [data-baseweb="tab-list"]  { gap:4px; border-bottom:2px solid var(--line); }
.stTabs [data-baseweb="tab"]       { font-size:1.05rem; font-weight:700; padding:7px 14px;
  color:var(--ink2); }
.stTabs [aria-selected="true"]     { color:var(--red) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color:var(--red) !important; height:3px; }

/* buttons */
.stButton > button, .stDownloadButton > button {
  border-radius:4px; border:1.5px solid var(--ink); color:var(--ink);
  background:var(--card); font-weight:700; font-size:0.98rem; }
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color:var(--red); color:var(--red); background:var(--tint); }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
  background:var(--prim); border-color:var(--prim); color:#fff; font-size:1.05rem; }
.stButton > button[kind="primary"]:hover { background:var(--prim2); color:#fff; }

/* synthesize button */
.synth-btn .stButton > button { font-size:1.15rem !important; padding:10px 32px !important;
  letter-spacing:.03em; }

/* alerts */
[data-testid="stAlert"] { background:var(--panel2) !important; border:1px solid var(--line);
  border-left:5px solid var(--red); border-radius:4px; color:var(--ink); }
[data-testid="stAlert"] * { color:var(--ink) !important; }
[data-testid="stExpander"] { border:1px solid var(--line); border-radius:6px; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:4px; }
hr { border-color: var(--line); }
.stApp code { color:var(--red2) !important; background:var(--panel) !important; border-radius:3px; }

/* plain HTML tables */
table.lab-table { width:100%; border-collapse:collapse; font-size:0.93rem; margin:5px 0 10px 0; }
table.lab-table th { background:var(--thead); color:#fff; text-align:left;
  padding:7px 10px; font-weight:700; }
table.lab-table td { padding:6px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
table.lab-table tr:nth-child(even) td { background:var(--stripe); }
table.lab-table td:first-child { font-weight:700; color:var(--red2); white-space:nowrap; }
table.lab-table.vals td:nth-child(2) { font-weight:700; color:var(--red);
  font-size:1.0rem; white-space:nowrap; text-align:right; }
table.lab-table.vals td:nth-child(n+4) { color:var(--ink2); font-size:0.88rem; }
/* how-to-read blurbs */
.howto { border-left:4px solid var(--ink3); background:var(--stripe); padding:7px 12px;
  border-radius:3px; font-size:0.93rem; color:var(--ink); margin:3px 0 10px 0; }
/* KaTeX math */
.katex-display { font-size:1.35em; margin:0.5em 0; }
.katex-display > .katex { color:var(--red2); }
/* product cards */
.prod-card { border:1px solid var(--line); border-left:5px solid var(--red);
  border-radius:6px; padding:10px 14px; margin:6px 0; background:var(--card); }
.prod-name { font-weight:700; color:var(--red2); font-size:1.05rem; }
</style>
"""


def css(mode: str = "light") -> str:
    t = _LIGHT
    vars_ = ":root { " + " ".join(f"--{k}:{v};" for k, v in t.items()) + " }"
    return _CSS.replace("/*VARS*/", vars_)


CSS = css("light")


def kpi(label: str, value: str, unit: str = "", note: str = "",
        delta: str = "", delta_up: bool | None = None,
        desc: str | None = None) -> str:
    from html import escape
    from . import glossary
    d = ""
    if delta:
        cls  = "k-delta-up" if delta_up else "k-delta-dn"
        arrow= "\u25b2" if delta_up else "\u25bc"
        word = "better" if delta_up else "worse"
        d = f'<div class="k-note"><span class="{cls}">{arrow} {delta} ({word})</span> vs baseline</div>'
    n    = f'<div class="k-note">{note}</div>' if note else ""
    u    = f'<span class="k-unit">{unit}</span>' if unit else ""
    text = glossary.short(label) if desc is None else desc
    tip  = f' title="{escape(text, quote=True)}"' if text else ""
    dd   = f'<div class="k-desc">{escape(text)}</div>' if text else ""
    return (f'<div class="kpi"{tip}>'
            f'<div class="k-label">{label}</div>'
            f'<div class="k-value">{value}{u}</div>{d}{n}{dd}</div>')


def kpi_grid(cards: list) -> str:
    cls = {4: "kpi-grid c4", 5: "kpi-grid c5"}.get(len(cards), "kpi-grid")
    return f'<div class="{cls}">' + "".join(cards) + "</div>"


def html_table(rows: list) -> str:
    if not rows:
        return ""
    cols = list(rows[0])
    head = "".join(f"<th>{c}</th>" for c in cols)
    body = "".join("<tr>" + "".join(f"<td>{r[c]}</td>" for c in cols) + "</tr>" for r in rows)
    return f'<table class="lab-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'
