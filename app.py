import os
import json
import urllib.request
from datetime import date, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 7.0 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- DESIGN & CONTRAST CSS ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #f8fafc;
    }
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 2rem;
        max-width: 1520px;
    }
    h1, h2, h3, h4, p, span, label, div[data-testid="stMarkdownContainer"] p {
        color: #f8fafc;
    }
    /* Svart text i alla vita inmatningsrutor, datumväljare och rullmenyer */
    input, textarea, select,
    div[data-baseweb="input"] input,
    div[data-baseweb="select"] div,
    div[data-baseweb="base-input"] input {
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
        background-color: #ffffff !important;
        font-weight: 600 !important;
    }
    ul[role="listbox"] li, div[role="option"] {
        color: #0f172a !important;
        background-color: #ffffff !important;
    }
    .pro-topbar {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-left: 5px solid #10b981;
        padding: 14px 22px;
        border-radius: 10px;
        margin-bottom: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .pro-title {
        font-size: 1.35rem;
        font-weight: 800;
        color: #ffffff !important;
    }
    .pro-badge {
        background-color: #10b981;
        color: #052e16 !important;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 6px;
        font-size: 0.82rem;
    }
    .panel-title {
        background-color: #1e293b;
        border-left: 4px solid #10b981;
        padding: 9px 14px;
        font-weight: 700;
        font-size: 0.95rem;
        border-radius: 6px;
        margin-bottom: 10px;
        color: #ffffff !important;
    }
    .kvitto-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff !important;
        padding: 11px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.6px;
    }
    .kvitto-box {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 14px;
        margin-bottom: 14px;
    }
    .metric-card {
        background-color: #0f172a;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 10px 14px;
    }
    .metric-label {
        font-size: 0.72rem;
        color: #94a3b8 !important;
        text-transform: uppercase;
        font-weight: 700;
    }
    .metric-val {
        font-size: 1.3rem;
        color: #38bdf8 !important;
        font-weight: 800;
    }
    .ai-horse-card {
        background-color: #162032;
        border: 1px solid #334155;
        border-left: 4px solid #38bdf8;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- LÖSENORDSSKYDD ---
APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")
if "auth" not in st.session_state:
    st.session_state.auth = False
if "historik" not in st.session_state:
    st.session_state.historik = []

if not st.session_state.auth:
    st.markdown(
        '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 7.0</span><span class="pro-badge">PRIVAT ÅTKOMST</span></div>',
        unsafe_allow_html=True,
    )
    pwd = st.text_input("Ange ditt personliga lösenord:", type="password")
    if st.button("Logga in", type="primary"):
        if pwd == APP_PASSWORD:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Fel lösenord.")
    st.stop()


# --- API-FUNKTIONER ---
def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=180)
def get_atg_day(datum_str: str):
    return fetch_json(
        f"https://atg.se{datum_str}"
    )


@st.cache_data(ttl=120)
def get_atg_game(game_id: str):
    return fetch_json(
        f"https://atg.se{game_id}"
    )


@st.cache_data(ttl=120)
def get_atg_race(race_id: str):
    return fetch_json(
        f"https://atg.se{race_id}"
    )


@st.cache_data(ttl=300)
def get_upcoming_trav_cards():
    cards = []
    for delta in range(0, 4):
        d_str = (date.today() + timedelta(days=delta)).isoformat()
        try:
            data = get_atg_day(d_str)
            games = data.get("games", {})
            for gtype in ["V85", "V75", "GS75", "V86", "V64", "V65"]:
                for g in games.get(gtype, []):
                    gid = g.get("id")
                    start_t = g.get("startTime", "")[11:16]
                    tracks = [t.get("name", "") for t in g.get("tracks", [])]
                    bana = " / ".join(tracks) if tracks else "ATG"
                    if gid:
                        cards.append(
                            {
                                "etikett": f"{gtype} · {bana} ({d_str[5:]} {start_t})",
                                "gtype": gtype,
                                "gid": gid,
                                "datum": d_str,
                            }
                        )
        except Exception:
            continue
    return cards


def parse_race_df(race: dict, pool_prefix: str = ""):
    starts = [s for s in race.get("starts", []) if not s.get("scratched")]
    rows = []
    for s in starts:
        num = s.get("number")
        horse = s.get("horse", {}).get("name", "Okänd")
        first = s.get("driver", {}).get("firstName", "")
        last = s.get("driver", {}).get("lastName", "")
        driver = f"{first} {last}".strip()
        post = s.get("postPosition", num)
        shoes = s.get("horse", {}).get("shoes", {})
        front = "Barfota" if shoes.get("front", {}).get("hasShoe") is False else "Skor"
        back = "Barfota" if shoes.get("back", {}).get("hasShoe") is False else "Skor"
        balans = f"{front}/{back}"
        sulky = s.get("horse", {}).get("sulky", {}).get("type", {}).get("text", "Vanlig")

        pools = s.get("pools", {})
        v_odds_raw = pools.get("vinnare", {}).get("odds", 0)
        v_odds = round(v_odds_raw / 100.0, 2) if v_odds_raw else 99.0

        streck = 0.0
        for p_key, p_val in pools.items():
            if pool_prefix and p_key.startswith(pool_prefix):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break
            elif not pool_prefix and p_key.startswith(
                ("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "DD", "LD")
            ):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break

        verklig = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
        ev = round(verklig - streck, 1)
        if verklig >= 46 and ev >= 0:
            motivering = f"Stark spelvärd spikkandidat: {verklig}% vinstchans mot {streck}% spelprocent."
        elif streck >= 60 and ev < 0:
            motivering = f"Överstreckad favorit ({streck}% spelad men endast {verklig}% chans) – bör garderas."
        elif ev >= 2.5:
            motivering = f"Intressant värdedrag (+{ev}% spelvärde) med {balans} och {sulky}."
        else:
            motivering = f"Garderingshäst från spår {post} ({balans}, {sulky})."

        rows.append(
            {
                "Nr": num,
                "Häst / Kusk": f"{horse} ({driver})",
                "Spår": post,
                "Balans / Vagn": f"{balans} | {sulky}",
                "Spel %": streck,
                "V-odds": v_odds,
                "AI Chans %": verklig,
                "EV+": ev,
                "Motivering": motivering,
            }
        )
    return pd.DataFrame(rows).sort_values(by=["AI Chans %", "Spel %"], ascending=False)


# --- TOPPBAR ---
st.markdown(
    '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 7.0 | Analys, kupong och historik</span><span class="pro-badge">BYGG SYSTEM · EV+ MOTOR AKTIV</span></div>',
    unsafe_allow_html=True,
)

# --- FEM SEPARATA FLIKAR ---
tab_trav, tab_d5, tab_stryk, tab_sido, tab_hist = st.tabs(
    [
        "🐎 Trav",
        "⚡ Daily 5 & Big 9",
        "⚽ Stryktipset · Europatipset · Topptipset",
        "🎯 Sidospel",
        "📁 Historik & Databas",
    ]
)

# ==============================================================================
# FLIK 1: TRAV (OMGÅNGSKORT + AVD 1-8 + KUPONG + SPELKVITTO + AI-MOTIVERINGSKORT)
# ==============================================================================
with tab_trav:
    st.markdown('<div class="panel-title">Kommande storomgångar & snabbval</div>', unsafe_allow_html=True)
    upcoming = get_upcoming_trav_cards()
    if upcoming:
        cols_up = st.columns(min(4, len(upcoming)))
        for idx_c, card in enumerate(upcoming[:4]):
            with cols_up[idx_c]:
                if st.button(card["etikett"], key=f"up_{card['gid']}", use_container_width=True):
                    st.session_state["trav_form"] = card["gtype"]
                    st.session_state["trav_date"] = date.fromisoformat(card["datum"])

    c1, c2, c3 = st.columns([2.4, 1.1, 1.0])
    with c1:
        default_form = st.session_state.get("trav_form", "V75")
        form_opts = ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"]
        spelform_trav = st.radio(
            "Spelform:",
