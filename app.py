import html
import os
import re
import string
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import altair as alt
import joblib
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from google_play_scraper import Sort, app, reviews
from wordcloud import WordCloud

# ==========================================
# 0. AUTO-LAUNCHER
# ==========================================
# Dengan blok ini, aplikasi tetap bisa dijalankan memakai:
#     python app.py
# Jika file dibuka lewat Streamlit Cloud atau `streamlit run app.py`, blok ini tidak mengganggu.
def _run_streamlit_when_called_directly():
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        ctx = get_script_run_ctx()
    except Exception:
        ctx = None

    already_launched = os.environ.get("SMARTREVIEW_STREAMLIT_LAUNCHED") == "1"
    if __name__ == "__main__" and ctx is None and not already_launched:
        env = os.environ.copy()
        env["SMARTREVIEW_STREAMLIT_LAUNCHED"] = "1"
        script_path = str(Path(__file__).resolve())
        subprocess.run([sys.executable, "-m", "streamlit", "run", script_path], env=env, check=False)
        sys.exit(0)


_run_streamlit_when_called_directly()

BASE_DIR = Path(__file__).resolve().parent

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="SmartReview Analytics",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# 2. THEME & STYLE
# ==========================================
def get_theme_tokens(mode: str):
    dark = mode == "Dark"
    if dark:
        return {
            "mode": "dark",
            "bg": "#070B13",
            "bg_soft": "#0B1220",
            "surface": "rgba(12, 18, 32, 0.82)",
            "surface_solid": "#101827",
            "surface_alt": "rgba(255, 255, 255, 0.06)",
            "border": "rgba(245, 197, 92, 0.24)",
            "border_soft": "rgba(255, 255, 255, 0.10)",
            "text": "#F8FAFC",
            "muted": "#A8B3C7",
            "muted2": "#718096",
            "gold": "#F5C55C",
            "gold2": "#D6A642",
            "emerald": "#2ED3A2",
            "rose": "#FF647C",
            "blue": "#7DA7FF",
            "shadow": "rgba(0, 0, 0, 0.35)",
            "grid": "rgba(255, 255, 255, 0.08)",
            "hero_gradient": "linear-gradient(135deg, rgba(245,197,92,.18), rgba(125,167,255,.10) 46%, rgba(46,211,162,.10))",
        }

    return {
        "mode": "light",
        "bg": "#F7F3EA",
        "bg_soft": "#FFFDF8",
        "surface": "rgba(255, 255, 255, 0.86)",
        "surface_solid": "#FFFFFF",
        "surface_alt": "rgba(12, 18, 32, 0.04)",
        "border": "rgba(143, 100, 34, 0.20)",
        "border_soft": "rgba(10, 20, 35, 0.10)",
        "text": "#121826",
        "muted": "#516074",
        "muted2": "#7A8799",
        "gold": "#B8872E",
        "gold2": "#E2B650",
        "emerald": "#079669",
        "rose": "#D83A5A",
        "blue": "#315FB7",
        "shadow": "rgba(31, 41, 55, 0.12)",
        "grid": "rgba(17, 24, 39, 0.10)",
        "hero_gradient": "linear-gradient(135deg, rgba(226,182,80,.25), rgba(49,95,183,.10) 48%, rgba(7,150,105,.12))",
    }


def inject_css(theme):
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            :root {{
                --app-bg: {theme['bg']};
                --app-bg-soft: {theme['bg_soft']};
                --surface: {theme['surface']};
                --surface-solid: {theme['surface_solid']};
                --surface-alt: {theme['surface_alt']};
                --border: {theme['border']};
                --border-soft: {theme['border_soft']};
                --text: {theme['text']};
                --muted: {theme['muted']};
                --muted-2: {theme['muted2']};
                --gold: {theme['gold']};
                --gold-2: {theme['gold2']};
                --emerald: {theme['emerald']};
                --rose: {theme['rose']};
                --blue: {theme['blue']};
                --shadow: {theme['shadow']};
                --grid: {theme['grid']};
            }}

            html, body, [class*="css"] {{
                font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            }}

            .stApp {{
                color: var(--text);
                background:
                    radial-gradient(circle at top left, rgba(245,197,92,.22), transparent 34rem),
                    radial-gradient(circle at top right, rgba(125,167,255,.18), transparent 30rem),
                    radial-gradient(circle at 80% 80%, rgba(46,211,162,.14), transparent 30rem),
                    var(--app-bg);
            }}

            [data-testid="stHeader"], [data-testid="stToolbar"], footer {{
                background: transparent !important;
            }}

            .block-container {{
                padding-top: 2rem;
                padding-bottom: 3rem;
                max-width: 1280px;
            }}

            [data-testid="stSidebar"] {{
                background: linear-gradient(180deg, var(--surface-solid), var(--app-bg-soft));
                border-right: 1px solid var(--border-soft);
            }}

            [data-testid="stSidebar"] * {{
                color: var(--text);
            }}

            h1, h2, h3, h4, h5, h6, p, span, label {{
                color: var(--text);
            }}

            .main-hero {{
                position: relative;
                overflow: hidden;
                padding: 2rem;
                border: 1px solid var(--border);
                border-radius: 30px;
                background: {theme['hero_gradient']}, var(--surface);
                box-shadow: 0 24px 80px var(--shadow);
                backdrop-filter: blur(18px);
                margin-bottom: 1.35rem;
            }}

            .main-hero::after {{
                content: "";
                position: absolute;
                width: 260px;
                height: 260px;
                right: -90px;
                top: -110px;
                border-radius: 999px;
                background: radial-gradient(circle, rgba(245,197,92,.34), transparent 68%);
                pointer-events: none;
            }}

            .eyebrow {{
                display: inline-flex;
                gap: .45rem;
                align-items: center;
                padding: .42rem .78rem;
                border-radius: 999px;
                background: var(--surface-alt);
                border: 1px solid var(--border-soft);
                color: var(--gold);
                font-size: .82rem;
                font-weight: 700;
                letter-spacing: .08em;
                text-transform: uppercase;
            }}

            .hero-title {{
                margin: .9rem 0 .65rem;
                font-size: clamp(2.25rem, 5vw, 4.9rem);
                line-height: .96;
                letter-spacing: -0.08em;
                font-weight: 850;
                color: var(--text);
            }}

            .hero-gradient-text {{
                background: linear-gradient(92deg, var(--gold), var(--gold-2), var(--blue));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
            }}

            .hero-subtitle {{
                max-width: 780px;
                color: var(--muted);
                font-size: 1.04rem;
                line-height: 1.7;
                margin-bottom: 1.2rem;
            }}

            .hero-pills {{
                display: flex;
                flex-wrap: wrap;
                gap: .7rem;
            }}

            .pill {{
                display: inline-flex;
                align-items: center;
                gap: .45rem;
                padding: .7rem .9rem;
                border-radius: 999px;
                background: var(--surface-alt);
                border: 1px solid var(--border-soft);
                color: var(--muted);
                font-weight: 650;
                font-size: .9rem;
            }}

            .glass-card, .chart-card {{
                border: 1px solid var(--border-soft);
                border-radius: 24px;
                background: var(--surface);
                box-shadow: 0 18px 60px var(--shadow);
                backdrop-filter: blur(16px);
            }}

            .section-title {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 1rem;
                margin: 1.35rem 0 .8rem;
            }}

            .section-title h3 {{
                margin: 0;
                font-size: 1.18rem;
                font-weight: 800;
                letter-spacing: -0.03em;
            }}

            .section-title p {{
                margin: .22rem 0 0;
                color: var(--muted);
                font-size: .92rem;
            }}

            .metric-card {{
                min-height: 144px;
                padding: 1.15rem;
                border-radius: 24px;
                border: 1px solid var(--border-soft);
                background: linear-gradient(160deg, var(--surface), var(--surface-alt));
                box-shadow: 0 16px 45px var(--shadow);
                position: relative;
                overflow: hidden;
            }}

            .metric-card::after {{
                content: "";
                position: absolute;
                inset: auto -55px -65px auto;
                width: 145px;
                height: 145px;
                border-radius: 50%;
                background: var(--accent-glow, rgba(245,197,92,.22));
                filter: blur(2px);
            }}

            .metric-label {{
                color: var(--muted);
                font-size: .84rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: .08em;
            }}

            .metric-value {{
                margin-top: .48rem;
                font-size: 2.05rem;
                line-height: 1;
                font-weight: 850;
                color: var(--text);
                letter-spacing: -0.055em;
            }}

            .metric-note {{
                margin-top: .65rem;
                color: var(--muted);
                font-size: .9rem;
                font-weight: 600;
            }}

            .app-card {{
                display: flex;
                gap: 1.1rem;
                align-items: center;
                padding: 1.2rem;
                border-radius: 26px;
                border: 1px solid var(--border-soft);
                background: var(--surface);
                box-shadow: 0 18px 60px var(--shadow);
                margin: 1.2rem 0 .4rem;
            }}

            .app-card img {{
                width: 76px;
                height: 76px;
                border-radius: 22px;
                box-shadow: 0 14px 35px var(--shadow);
            }}

            .app-title {{
                font-size: 1.38rem;
                font-weight: 820;
                letter-spacing: -0.045em;
                margin: 0;
                color: var(--text);
            }}

            .app-meta {{
                color: var(--muted);
                margin-top: .25rem;
                font-weight: 600;
            }}

            .badge {{
                display: inline-flex;
                align-items: center;
                margin-top: .58rem;
                padding: .42rem .68rem;
                border-radius: 999px;
                border: 1px solid var(--border-soft);
                color: var(--gold);
                background: var(--surface-alt);
                font-weight: 750;
                font-size: .82rem;
            }}

            .chart-card {{
                padding: 1rem;
                margin-top: .35rem;
            }}

            .stButton > button {{
                min-height: 3rem;
                border-radius: 16px !important;
                border: 1px solid rgba(245, 197, 92, .45) !important;
                background: linear-gradient(135deg, var(--gold), var(--gold-2)) !important;
                color: #111827 !important;
                font-weight: 850 !important;
                letter-spacing: -0.02em;
                box-shadow: 0 14px 30px rgba(214, 166, 66, .26) !important;
            }}

            .stButton > button:hover {{
                transform: translateY(-1px);
                filter: brightness(1.03);
                border-color: var(--gold) !important;
            }}

            div[data-baseweb="input"] > div,
            div[data-baseweb="select"] > div,
            div[data-baseweb="textarea"] > div,
            div[data-testid="stNumberInput"] input {{
                border-radius: 16px !important;
                border-color: var(--border-soft) !important;
                background-color: var(--surface-solid) !important;
                color: var(--text) !important;
            }}

            div[data-baseweb="tab-list"] {{
                gap: .5rem;
                border-radius: 18px;
                padding: .35rem;
                background: var(--surface-alt);
                border: 1px solid var(--border-soft);
            }}

            button[data-baseweb="tab"] {{
                border-radius: 14px !important;
                padding: .6rem .9rem !important;
                color: var(--muted) !important;
                font-weight: 750 !important;
            }}

            button[data-baseweb="tab"][aria-selected="true"] {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                box-shadow: 0 10px 26px var(--shadow);
            }}

            [data-testid="stMetric"] {{
                padding: 1rem;
                border-radius: 20px;
                border: 1px solid var(--border-soft);
                background: var(--surface);
            }}

            [data-testid="stDataFrame"] {{
                border-radius: 20px;
                overflow: hidden;
                border: 1px solid var(--border-soft);
            }}

            .stAlert {{
                border-radius: 18px;
                background: var(--surface-alt) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-soft) !important;
            }}

            .stAlert * {{
                color: var(--text) !important;
            }}

            hr {{
                border-color: var(--border-soft) !important;
            }}

            .small-muted {{
                color: var(--muted);
                font-size: .9rem;
            }}

            /* Konsistensi komponen Streamlit di mode Light/Dark */
            .stTextInput input,
            .stNumberInput input,
            .stTextArea textarea,
            div[data-baseweb="input"] input {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                caret-color: var(--gold) !important;
                border-color: var(--border-soft) !important;
                box-shadow: none !important;
            }}

            .stTextInput input::placeholder,
            .stTextArea textarea::placeholder {{
                color: var(--muted-2) !important;
                opacity: .72 !important;
            }}

            div[data-baseweb="input"],
            div[data-baseweb="base-input"],
            div[data-testid="stNumberInput"] > div,
            div[data-testid="stNumberInput"] div[data-baseweb="input"] {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                border-color: var(--border-soft) !important;
            }}

            div[data-testid="stNumberInput"] button {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                border-color: var(--border-soft) !important;
            }}

            div[data-testid="stNumberInput"] button:hover {{
                background: var(--surface-alt) !important;
                color: var(--gold) !important;
            }}

            .stMultiSelect div[data-baseweb="select"] > div,
            .stSelectbox div[data-baseweb="select"] > div {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                border-color: var(--border-soft) !important;
                border-radius: 16px !important;
            }}

            .stMultiSelect div[data-baseweb="tag"] {{
                background: linear-gradient(135deg, var(--gold), var(--gold-2)) !important;
                color: #111827 !important;
                border-radius: 10px !important;
                font-weight: 750 !important;
            }}

            .stMultiSelect div[data-baseweb="tag"] span,
            .stMultiSelect div[data-baseweb="tag"] svg {{
                color: #111827 !important;
                fill: #111827 !important;
            }}

            div[data-baseweb="popover"],
            div[role="listbox"] {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-soft) !important;
            }}

            div[role="option"] {{
                background: var(--surface-solid) !important;
                color: var(--text) !important;
            }}

            div[role="option"]:hover {{
                background: var(--surface-alt) !important;
            }}

            .stDownloadButton > button,
            div[data-testid="stDownloadButton"] button {{
                min-height: 3rem;
                border-radius: 16px !important;
                border: 1px solid rgba(245, 197, 92, .45) !important;
                background: linear-gradient(135deg, var(--gold), var(--gold-2)) !important;
                color: #111827 !important;
                font-weight: 850 !important;
                letter-spacing: -0.02em;
                box-shadow: 0 14px 30px rgba(214, 166, 66, .26) !important;
            }}

            .stDownloadButton > button:hover,
            div[data-testid="stDownloadButton"] button:hover {{
                transform: translateY(-1px);
                filter: brightness(1.03);
                border-color: var(--gold) !important;
            }}

            /* Tabel custom agar tidak lagi mengikuti tema bawaan Streamlit yang sering tersisa gelap di Light mode */
            .review-table-wrap {{
                width: 100%;
                max-height: 520px;
                overflow: auto;
                border-radius: 22px;
                border: 1px solid var(--border-soft);
                background: var(--surface-solid);
                box-shadow: 0 18px 60px var(--shadow);
            }}

            table.review-table {{
                width: 100%;
                min-width: 1180px;
                border-collapse: separate;
                border-spacing: 0;
                background: var(--surface-solid);
                color: var(--text);
                font-size: .88rem;
            }}

            .review-table thead th {{
                position: sticky;
                top: 0;
                z-index: 2;
                text-align: left;
                padding: .85rem .9rem;
                background: var(--app-bg-soft);
                color: var(--muted);
                border-bottom: 1px solid var(--border-soft);
                font-size: .78rem;
                text-transform: uppercase;
                letter-spacing: .06em;
                white-space: nowrap;
            }}

            .review-table tbody td {{
                padding: .9rem;
                border-bottom: 1px solid var(--border-soft);
                color: var(--text);
                vertical-align: top;
                line-height: 1.5;
            }}

            .review-table tbody tr:nth-child(even) td {{
                background: var(--surface-alt);
            }}

            .review-table tbody tr:hover td {{
                background: color-mix(in srgb, var(--gold) 10%, var(--surface-solid));
            }}

            .sentiment-pill {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                padding: .34rem .62rem;
                border-radius: 999px;
                font-weight: 800;
                font-size: .78rem;
                white-space: nowrap;
            }}

            .sentiment-positive {{
                background: rgba(46, 211, 162, .16);
                color: var(--emerald);
                border: 1px solid rgba(46, 211, 162, .28);
            }}

            .sentiment-negative {{
                background: rgba(255, 100, 124, .16);
                color: var(--rose);
                border: 1px solid rgba(255, 100, 124, .28);
            }}

            .table-note {{
                margin: .65rem 0 1rem;
                color: var(--muted);
                font-size: .86rem;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# 3. LOAD AI & FUNGSI UTILITAS
# ==========================================
@st.cache_resource(show_spinner=False)
def load_ai():
    try:
        model = joblib.load(BASE_DIR / "model_svm_cerdas.pkl")
        vectorizer = joblib.load(BASE_DIR / "vectorizer_kamus.pkl")
        return model, vectorizer
    except Exception:
        return None, None


model, vectorizer = load_ai()


def bersihkan_teks(teks):
    teks = str(teks).lower()
    teks = re.sub(r"\d+", "", teks)
    teks = teks.translate(str.maketrans("", "", string.punctuation))
    teks = re.sub(r"\s+", " ", teks).strip()
    return teks


def ambil_app_id(url):
    match = re.search(r"id=([a-zA-Z0-9\._]+)", str(url))
    return match.group(1) if match else None


def buat_wordcloud(text_data, theme_mode="Dark"):
    bg_color = None
    wc = WordCloud(
        width=1100,
        height=520,
        background_color=bg_color,
        mode="RGBA",
        colormap="cividis",
        max_words=140,
        collocations=False,
    ).generate(text_data)

    fig, ax = plt.subplots(figsize=(11, 5.2))
    fig.patch.set_alpha(0)
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    return fig


def normalize_sentiment(value):
    label = str(value).strip().lower()
    if "pos" in label:
        return "Positif"
    if "neg" in label:
        return "Negatif"
    return str(value).strip().title() or "Tidak Diketahui"


def percent(part, total):
    if total == 0:
        return 0
    return part / total * 100


def metric_card(label, value, note, accent="gold"):
    glow = {
        "gold": "rgba(245,197,92,.24)",
        "emerald": "rgba(46,211,162,.22)",
        "rose": "rgba(255,100,124,.22)",
        "blue": "rgba(125,167,255,.22)",
    }.get(accent, "rgba(245,197,92,.24)")

    st.markdown(
        f"""
        <div class="metric-card" style="--accent-glow:{glow};">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sentiment_badge(label):
    safe_label = html.escape(str(label))
    if str(label).lower().startswith("pos"):
        return f'<span class="sentiment-pill sentiment-positive">{safe_label}</span>'
    if str(label).lower().startswith("neg"):
        return f'<span class="sentiment-pill sentiment-negative">{safe_label}</span>'
    return f'<span class="sentiment-pill">{safe_label}</span>'


def truncate_text(value, limit=180):
    text = str(value) if pd.notna(value) else "-"
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return html.escape(text)


def render_review_table(df):
    view = df.copy()

    if "Tanggal" in view.columns:
        view["Tanggal"] = pd.to_datetime(view["Tanggal"], errors="coerce").dt.strftime("%d %b %Y %H:%M")
        view["Tanggal"] = view["Tanggal"].fillna("-")

    preferred_columns = ["User", "Review", "Review Bersih", "Sentimen", "Tanggal", "Rating"]
    columns = [col for col in preferred_columns if col in view.columns]
    view = view[columns].head(300)

    header_html = "".join(f"<th>{html.escape(col)}</th>" for col in columns)

    rows = []
    for _, row in view.iterrows():
        cells = []
        for col in columns:
            if col == "Sentimen":
                cells.append(f"<td>{sentiment_badge(row[col])}</td>")
            elif col in {"Review", "Review Bersih"}:
                cells.append(f"<td>{truncate_text(row[col], 230)}</td>")
            else:
                cells.append(f"<td>{truncate_text(row[col], 90)}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    table_html = (
        '<div class="table-note">'
        'Menampilkan maksimal 300 baris pertama agar halaman tetap ringan. '
        'File CSV tetap berisi seluruh data yang sudah difilter.'
        '</div>'
        '<div class="review-table-wrap">'
        '<table class="review-table">'
        f'<thead><tr>{header_html}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody>'
        '</table>'
        '</div>'
    )

    st.markdown(table_html, unsafe_allow_html=True)


def make_sentiment_donut(df, theme):
    summary = df.groupby("Sentimen", as_index=False).size().rename(columns={"size": "Jumlah"})

    chart = (
        alt.Chart(summary)
        .mark_arc(innerRadius=78, cornerRadius=8, padAngle=0.035)
        .encode(
            theta=alt.Theta("Jumlah:Q"),
            color=alt.Color(
                "Sentimen:N",
                scale=alt.Scale(
                    domain=["Positif", "Negatif"],
                    range=[theme["emerald"], theme["rose"]],
                ),
                legend=alt.Legend(title=None, orient="bottom"),
            ),
            tooltip=["Sentimen:N", "Jumlah:Q"],
        )
        .properties(height=330, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=theme["muted"],
            titleColor=theme["text"],
            gridColor=theme["grid"],
        )
        .configure_legend(
            labelColor=theme["muted"],
            titleColor=theme["text"],
        )
    )

    return chart


def make_trend_chart(df, theme):
    daily = (
        df.groupby([pd.Grouper(key="Tanggal", freq="D"), "Sentimen"])
        .size()
        .reset_index(name="Jumlah")
    )

    chart = (
        alt.Chart(daily)
        .mark_line(point=alt.OverlayMarkDef(size=72, filled=True), strokeWidth=3)
        .encode(
            x=alt.X("Tanggal:T", title="Tanggal"),
            y=alt.Y("Jumlah:Q", title="Jumlah Review", scale=alt.Scale(domainMin=0)),
            color=alt.Color(
                "Sentimen:N",
                scale=alt.Scale(
                    domain=["Positif", "Negatif"],
                    range=[theme["emerald"], theme["rose"]],
                ),
                legend=alt.Legend(title=None, orient="bottom"),
            ),
            tooltip=["Tanggal:T", "Sentimen:N", "Jumlah:Q"],
        )
        .properties(height=330, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=theme["muted"],
            titleColor=theme["text"],
            gridColor=theme["grid"],
        )
        .configure_legend(
            labelColor=theme["muted"],
            titleColor=theme["text"],
        )
    )

    return chart


# ==========================================
# 4. SIDEBAR & STATE
# ==========================================
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

with st.sidebar:
    st.markdown("### ✨ SmartReview")
    st.caption("AI sentiment dashboard untuk ulasan Google Play Store.")

    mode = st.radio(
        "Mode Tampilan",
        ["Dark", "Light"],
        horizontal=True,
        index=0,
    )

    st.divider()

    st.markdown("#### Status Sistem")

    if model and vectorizer:
        st.success("Model AI siap digunakan")
    else:
        st.error("Model AI belum terbaca")

    st.markdown(
        """
        <div class="small-muted">
        Masukkan link aplikasi Google Play, tentukan jumlah review, lalu jalankan analisis.
        Hasil analisis akan tetap tampil meskipun mode tampilan diganti.
        </div>
        """,
        unsafe_allow_html=True,
    )

THEME = get_theme_tokens(mode)
inject_css(THEME)

# ==========================================
# 5. HEADER / HERO
# ==========================================
st.markdown(
    """
    <section class="main-hero">
        <div class="eyebrow">Sentiment Intelligence Platform</div>
        <h1 class="hero-title">SmartReview <span class="hero-gradient-text">Analytics</span></h1>
        <p class="hero-subtitle">
            Dashboard analisis sentimen ulasan aplikasi Google Play Store dengan tampilan profesional,
            visualisasi interaktif, ringkasan metrik, dan mode light/dark untuk kebutuhan presentasi maupun deployment.
        </p>
        <div class="hero-pills">
            <span class="pill">⚡ Real-time scraping</span>
            <span class="pill">🤖 SVM sentiment model</span>
            <span class="pill">📊 Executive dashboard</span>
            <span class="pill">🌗 Light / Dark mode</span>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 6. INPUT SECTION
# ==========================================
st.markdown(
    """
    <div class="section-title">
        <div>
            <h3>Mulai Analisis</h3>
            <p>Tempel link aplikasi Google Play Store dan pilih jumlah review yang ingin dianalisis.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Catatan:
# Jangan membungkus st.columns, st.text_input, st.number_input, dan st.button
# dengan <div> HTML manual, karena bisa menyebabkan munculnya kotak kosong.
col1, col2, col3 = st.columns([3.2, 1.2, 1.35])

with col1:
    input_url = st.text_input(
        "Link Google Play Store",
        placeholder="https://play.google.com/store/apps/details?id=com.gojek.app",
        label_visibility="visible",
    )

with col2:
    jumlah_review = st.number_input(
        "Jumlah Data",
        min_value=20,
        max_value=2000,
        value=100,
        step=10,
    )

with col3:
    st.write("")
    st.write("")
    tombol = st.button(
        "Analisa Sekarang",
        type="primary",
        use_container_width=True,
    )

# ==========================================
# 7. LOGIKA ANALISIS
# ==========================================
if tombol:
    if not model or not vectorizer:
        st.error("⚠️ File `model_svm_cerdas.pkl` atau `vectorizer_kamus.pkl` tidak ditemukan.")
    elif not input_url:
        st.warning("⚠️ Masukkan link aplikasi terlebih dahulu.")
    else:
        app_id = ambil_app_id(input_url)

        if not app_id:
            st.error("❌ Link tidak valid. Pastikan link memiliki parameter `id=` dari Google Play Store.")
        else:
            try:
                with st.spinner("Mengambil review terbaru dan menjalankan analisis sentimen..."):
                    info_app = app(app_id, lang="id", country="id")
                    hasil_scrape, _ = reviews(
                        app_id,
                        lang="id",
                        country="id",
                        sort=Sort.NEWEST,
                        count=jumlah_review,
                    )

                if len(hasil_scrape) == 0:
                    st.warning("Belum ada review yang berhasil diambil dari aplikasi tersebut.")
                else:
                    data_hasil = []

                    for item in hasil_scrape:
                        clean = bersihkan_teks(item.get("content", ""))
                        predicted = model.predict(vectorizer.transform([clean]))[0]
                        sentimen = normalize_sentiment(predicted)

                        data_hasil.append(
                            {
                                "User": item.get("userName", "-"),
                                "Review": item.get("content", ""),
                                "Review Bersih": clean,
                                "Sentimen": sentimen,
                                "Tanggal": pd.to_datetime(item.get("at", datetime.now())),
                                "Rating": item.get("score", None),
                            }
                        )

                    df = pd.DataFrame(data_hasil)

                    st.session_state.analysis_result = {
                        "df": df,
                        "info_app": info_app,
                        "app_id": app_id,
                        "jumlah_review": jumlah_review,
                        "timestamp": datetime.now().strftime("%d %B %Y, %H:%M"),
                    }

                    st.success("Analisis berhasil dibuat.")

            except Exception as e:
                st.error(f"Terjadi kesalahan saat analisis: {e}")

# ==========================================
# 8. RENDER HASIL
# ==========================================
result = st.session_state.analysis_result

if result:
    df = result["df"].copy()
    info_app = result["info_app"]

    total = len(df)
    pos = len(df[df["Sentimen"] == "Positif"])
    neg = len(df[df["Sentimen"] == "Negatif"])

    pos_pct = percent(pos, total)
    neg_pct = percent(neg, total)

    dominant = "Positif" if pos >= neg else "Negatif"
    dominant_pct = max(pos_pct, neg_pct)

    icon_url = html.escape(str(info_app.get("icon", "")), quote=True)
    title = html.escape(str(info_app.get("title", result.get("app_id", "Aplikasi"))))
    developer = html.escape(str(info_app.get("developer", "Developer tidak tersedia")))
    score = html.escape(str(info_app.get("score", "-")))
    installs = html.escape(str(info_app.get("installs", "-")))

    st.markdown(
        f"""
        <div class="app-card">
            <img src="{icon_url}" alt="App Icon">
            <div>
                <p class="app-title">{title}</p>
                <div class="app-meta">{developer} &nbsp;•&nbsp; ⭐ {score} &nbsp;•&nbsp; {installs} instal</div>
                <span class="badge">Terakhir dianalisis: {result['timestamp']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-title">
            <div>
                <h3>Ringkasan Eksekutif</h3>
                <p>Gambaran cepat performa sentimen berdasarkan review terbaru yang berhasil dikumpulkan.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Total Review",
            f"{total:,}".replace(",", "."),
            "Data ulasan dianalisis",
            "gold",
        )

    with c2:
        metric_card(
            "Positif",
            f"{pos:,}".replace(",", "."),
            f"{pos_pct:.1f}% dari total review",
            "emerald",
        )

    with c3:
        metric_card(
            "Negatif",
            f"{neg:,}".replace(",", "."),
            f"{neg_pct:.1f}% dari total review",
            "rose",
        )

    with c4:
        metric_card(
            "Dominan",
            dominant,
            f"Kekuatan sentimen {dominant_pct:.1f}%",
            "blue",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "☁️ WordCloud", "📝 Data Review"])

    with tab1:
        left, right = st.columns([1, 1])

        with left:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.markdown("#### Komposisi Sentimen")
            st.altair_chart(make_sentiment_donut(df, THEME), use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        with right:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.markdown("#### Tren Review Harian")
            st.altair_chart(make_trend_chart(df, THEME), use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        if "Rating" in df.columns and df["Rating"].notna().any():
            st.markdown("#### Distribusi Rating")

            rating_df = (
                df.dropna(subset=["Rating"])
                .groupby("Rating", as_index=False)
                .size()
                .rename(columns={"size": "Jumlah"})
            )

            rating_chart = (
                alt.Chart(rating_df)
                .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8)
                .encode(
                    x=alt.X("Rating:O", title="Rating"),
                    y=alt.Y("Jumlah:Q", title="Jumlah Review"),
                    color=alt.value(THEME["gold"]),
                    tooltip=["Rating:O", "Jumlah:Q"],
                )
                .properties(height=300, background="transparent")
                .configure_view(strokeWidth=0)
                .configure_axis(
                    labelColor=THEME["muted"],
                    titleColor=THEME["text"],
                    gridColor=THEME["grid"],
                )
            )

            st.altair_chart(rating_chart, use_container_width=True)

    with tab2:
        wc_pos = " ".join(df[df["Sentimen"] == "Positif"]["Review Bersih"].dropna())
        wc_neg = " ".join(df[df["Sentimen"] == "Negatif"]["Review Bersih"].dropna())

        col_w1, col_w2 = st.columns(2)

        with col_w1:
            st.markdown("#### Review Positif")
            if wc_pos.strip():
                st.pyplot(buat_wordcloud(wc_pos, THEME["mode"]), use_container_width=True)
            else:
                st.info("Belum ada kata yang cukup untuk wordcloud positif.")

        with col_w2:
            st.markdown("#### Review Negatif")
            if wc_neg.strip():
                st.pyplot(buat_wordcloud(wc_neg, THEME["mode"]), use_container_width=True)
            else:
                st.info("Belum ada kata yang cukup untuk wordcloud negatif.")

    with tab3:
        filter_sentimen = st.multiselect(
            "Filter Sentimen",
            options=sorted(df["Sentimen"].unique()),
            default=sorted(df["Sentimen"].unique()),
        )

        filtered_df = df[df["Sentimen"].isin(filter_sentimen)] if filter_sentimen else df

        render_review_table(filtered_df.sort_values("Tanggal", ascending=False))

        csv = filtered_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Hasil CSV",
            csv,
            "hasil_analisis_sentimen.csv",
            "text/csv",
            use_container_width=True,
        )

else:
    st.markdown(
        """
        <div class="glass-card" style="padding:1.25rem; margin-top:1rem;">
            <strong>Belum ada hasil analisis.</strong><br>
            <span class="small-muted">
                Masukkan link aplikasi, pilih jumlah data, lalu tekan tombol analisis untuk menampilkan dashboard.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
