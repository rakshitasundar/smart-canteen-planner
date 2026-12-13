"""Shared look and feel: palette, fonts, cards, charts and cached data."""
import base64
import json

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from . import data, models, store

TAN, CARAMEL, COCOA, OLIVE, CREAM = "#C19B7C", "#A0683D", "#552C18", "#6F6A37", "#FAF6F0"
COLORS = [CARAMEL, OLIVE, COCOA, TAN]

pio.templates["canteen"] = go.layout.Template(layout=dict(
    colorway=COLORS, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Poppins, sans-serif", color=COCOA),
    xaxis=dict(gridcolor="#EADFD2"), yaxis=dict(gridcolor="#EADFD2"),
    margin=dict(l=60, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.2)))
pio.templates.default = "canteen"

CSS = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Poppins:wght@300;400;500;600&display=swap');
html, body, .stApp, p, label, input, button, li, td {{ font-family:'Poppins',sans-serif; }}
h1, h2, h3 {{ font-family:'Playfair Display',serif !important; color:{COCOA} !important; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,{COCOA},#3d1f11); }}
[data-testid="stSidebar"] :is(p, span, a, label, div) {{ color:{CREAM}; }}
[data-testid="stSidebarNav"] a {{ border-radius:10px; transition:all .2s; }}
[data-testid="stSidebarNav"] a:hover, [data-testid="stSidebarNav"] a[aria-current="page"]
  {{ background:{OLIVE} !important; transform:translateX(3px); }}
[data-testid="stSidebar"] .stButton button {{ background:transparent; border:1px solid {TAN}; }}
.block-container {{ animation:fadeUp .55s ease-out; }}
.hero {{ background:linear-gradient(120deg,{COCOA},{CARAMEL},{OLIVE},{COCOA}); background-size:300% 300%;
  animation:flow 14s ease infinite; border-radius:22px; padding:26px 30px; margin-bottom:18px; }}
.hero h1 {{ color:{CREAM} !important; margin:0; padding:0; font-size:2rem; }}
.hero p {{ color:{CREAM}; margin:6px 0 0; opacity:.92; }}
.tag {{ display:inline-block; background:#F1E6DA; color:{COCOA}; border:1px solid {TAN};
  border-radius:20px; padding:3px 12px; font-size:.75rem; margin-bottom:10px; }}
.card {{ background:#fff; border-radius:16px; padding:18px; border-top:4px solid {CARAMEL};
  box-shadow:0 6px 18px rgba(85,44,24,.10); transition:transform .25s, box-shadow .25s;
  animation:fadeUp .6s ease-out; margin-bottom:12px; min-height:128px; }}
.card:hover {{ transform:translateY(-5px); box-shadow:0 14px 28px rgba(85,44,24,.18); }}
.hero {{ display:flex; justify-content:space-between; align-items:center; gap:16px; }}
.hero-art {{ width:105px; flex:none; transition:transform .3s; animation:fadeUp 1s ease-out; }}
.hero-art:hover {{ transform:scale(1.12) rotate(-6deg); }}
.steps {{ display:flex; flex-wrap:wrap; gap:12px; margin:8px 0 16px; position:relative; z-index:1; }}
.step {{ flex:1 1 150px; background:#fff; border-radius:14px; padding:14px; border-bottom:4px solid {OLIVE};
  box-shadow:0 6px 16px rgba(85,44,24,.10); animation:fadeUp .7s ease-out both; }}
.step b {{ display:inline-block; width:28px; height:28px; line-height:28px; text-align:center; border-radius:50%;
  background:{CARAMEL}; color:{CREAM}; }}
.step h4 {{ margin:8px 0 2px; padding:0; font-size:1rem; color:{COCOA}; }}
.step p {{ margin:0; font-size:.8rem; }}
@media (max-width:600px) {{ .hero-art {{ width:64px; }} }}
.card .label {{ font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; color:{OLIVE}; }}
.card .value {{ font-family:'Playfair Display',serif; font-size:1.9rem; color:{COCOA}; }}
.card .note {{ font-size:.78rem; color:#7a6255; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button
  {{ border-radius:12px; transition:transform .15s, box-shadow .15s; }}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover
  {{ transform:translateY(-2px); box-shadow:0 6px 14px rgba(85,44,24,.22); }}
@keyframes fadeUp {{ from {{opacity:0; transform:translateY(14px);}} to {{opacity:1; transform:none;}} }}
@keyframes flow {{ 0%,100% {{background-position:0% 50%;}} 50% {{background-position:100% 50%;}} }}
@media (prefers-reduced-motion:reduce) {{ * {{ animation:none !important; transition:none !important; }} }}
</style>"""


# Which illustration each page header shows.
HERO_ART = {"Today's kitchen at a glance": "bowl", "Forecast and Plan": "dosa", "Cost Simulator": "samosa",
            "Data and Ledger": "ledger", "Insights": "chart", "Item Details": "samosa",
            "Model Evaluation": "chart", "History": "ledger", "Observed Spot Counts": "cup",
            "About": "cup", "How It Works": "bowl"}


@st.cache_data
def art(name):
    """An SVG from assets/ as a data address usable in <img>."""
    svg = (data.ROOT / "assets" / f"{name}.svg").read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode()


def hero(title, subtitle):
    name = HERO_ART.get(title, "bowl")
    st.markdown(f'<div class="hero"><div><h1>{title}</h1><p>{subtitle}</p></div>'
                f'<img class="hero-art" src="{art(name)}" alt=""></div>', unsafe_allow_html=True)


def login_backdrop():
    """Moving background and floating food for the sign-in page only."""
    spots = [("dosa", 6, 12, 130, 9), ("cup", 84, 10, 110, 11), ("samosa", 10, 68, 140, 10),
             ("bowl", 80, 62, 170, 12), ("chart", 22, 40, 80, 13), ("ledger", 72, 36, 75, 8)]
    floats = "".join(f'<img class="float" src="{art(n)}" alt="" style="left:{x}%;top:{y}%;width:{w}px;'
                     f'animation-duration:{t}s">' for n, x, y, w, t in spots)
    st.markdown(f"""<style>
.stApp {{ background:linear-gradient(125deg,{CREAM},#E9D3BC,#DCD9B8,{CREAM}); background-size:400% 400%;
  animation:flow 16s ease infinite; }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stForm"] {{ background:rgba(255,255,255,.92); border-radius:18px; }}
.float {{ position:fixed; z-index:0; pointer-events:none; animation:bob ease-in-out infinite;
  background:{OLIVE}; border-radius:50%; padding:12px; opacity:.85; }}
@keyframes bob {{ 0%,100% {{transform:translateY(0) rotate(-5deg);}} 50% {{transform:translateY(-28px) rotate(6deg);}} }}
@media (max-width:900px) {{ .float {{ display:none; }} }}
</style>{floats}""", unsafe_allow_html=True)


def steps(entries):
    """A row of numbered steps that appear one after another."""
    boxes = "".join(f'<div class="step" style="animation-delay:{i * .15}s"><b>{i + 1}</b><h4>{t}</h4><p>{d}</p></div>'
                    for i, (t, d) in enumerate(entries))
    st.markdown(f'<div class="steps">{boxes}</div>', unsafe_allow_html=True)


def cards(entries):
    """entries: list of (label, value, note). Only pass fixed or numeric text."""
    for col, (label, value, note) in zip(st.columns(len(entries)), entries):
        col.markdown(f'<div class="card"><div class="label">{label}</div><div class="value">{value}</div>'
                     f'<div class="note">{note}</div></div>', unsafe_allow_html=True)


def chart(fig, key=None):
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displaylogo": False})


@st.cache_data
def _read(path):
    return pd.read_csv(path)


def raw_log() -> pd.DataFrame:
    return st.session_state.get("uploaded_log", _read(data.LOG_PATH))


def items() -> pd.DataFrame:
    return data.check_items(st.session_state.get("item_sheet", _read(data.ITEMS_PATH)))


def is_manager() -> bool:
    return st.session_state.get("role") == "manager"


@st.cache_data
def _clean(raw):
    return data.clean_log(raw)


def clean_data():
    return _clean(raw_log())


@st.cache_resource(show_spinner="Training the demand models on past data...")
def _train(clean, closed):
    return models.train(clean, closed)


def bundle():
    """Trained model for the current data and closure days (retrains when they change)."""
    try:
        result = _train(clean_data()[0], tuple(store.closed_dates()))
        unknown = sorted(set(result["meta"]["items"]) - set(items()["item_id"]))
        if unknown:
            st.warning("No cost sheet for: " + ", ".join(unknown) + ". Add them under Data and Ledger, Items and costs.")
        if len(unknown) == len(result["meta"]["items"]):
            st.stop()
        return result
    except ValueError as err:
        st.error(f"Cannot train yet: {err}")
        st.stop()


def data_badge():
    st.markdown(f'<span class="tag">⚑ {data.data_label(clean_data()[0])}</span>', unsafe_allow_html=True)
