import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
import re
import requests
from datetime import datetime, timedelta

# ==============================================================================
# 1. KONFIGURATION & NORDISK DESIGN (#f7f6f2, #166534, #0f172a)
# ==============================================================================
st.set_page_config(
    page_title="Spel-AI Pro | EV+ & Systembyggare",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #f7f6f2; color: #0f172a; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px; background-color: #efede6; padding: 6px; border-radius: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #ffffff; color: #0f172a; border-radius: 8px;
        padding: 8px 16px; font-weight: 600; border: 1px solid #e2e8f0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important; color: #ffffff !important; border-color: #166534 !important;
    }
    .card {
        background-color: #ffffff; padding: 16px; border-radius: 12px;
        border: 1px solid #e2e8f0; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        margin-bottom: 12px;
    }
    .warn-pill {
        background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca;
        padding: 2px 8px; border-radius: 6px; font-size: 0.78rem; font-weight: 700;
        display: inline-block;
    }
    .ok-pill {
        background-color: #dcfce7; color: #166534; border: 1px solid #86efac;
        padding: 2px 8px; border-radius: 6px; font-size: 0.78rem; font-weight: 700;
        display: inline-block;
    }
    .sign-on {
        background-color: #166534; color: #ffffff; font-weight: 700;
        padding: 6px 8px; border-radius: 7px; text-align: center; font-size: 0.85rem;
    }
    .sign-off {
        background-color: #f8fafc; color: #64748b; border: 1px solid #cbd5e1;
        padding: 6px 8px; border-radius: 7px; text-align: center; font-size: 0.85rem;
    }
    .utg-box {
        background-color: #ecfdf5; color: #065f46; border: 1px solid #6ee7b7;
        padding: 5px 8px; border-radius: 7px; font-weight: 700; text-align: center; font-size: 0.82rem;
    }
    .rank-box {
        font-family: monospace; font-size: 0.84rem; background: #f8fafc;
        padding: 6px 10px; border-radius: 6px; border: 1px solid #e2e8f0; margin-top: 4px;
    }
    div.stButton > button[kind="primary"] {
        background-color: #166534; color: white; border: none; font-weight: 700;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #14532d; color: white;
    }
</style>
""", unsafe_allow_html=True)

RESULTS_FILE = "mina_spel_resultat.json"

def load_saved_bets():
    if os.path.exists(RESULTS_FILE):
        try:
            with open(RESULTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bets_to_disk(bets):
    try:
        with open(RESULTS_FILE, "w", encoding="utf-8") as f:
            json.dump(bets, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "submitted_bets" not in st.session_state:
    st.session_state.submitted_bets = load_saved_bets()
if "trav_date" not in st.session_state:
    st.session_state.trav_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
if "trav_selected" not in st.session_state:
    st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = {}
if "sport_built" not in st.session_state:
    st.session_state.sport_built = None

# ==============================================================================
# 2. LIVE-HÄMTNING FRÅN ATG & SVENSKA SPEL (MED SÄKER RESERVDATA)
# ==============================================================================
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json"
}

@st.cache_data(ttl=300)
def fetch_atg_games(date_str):
    """Hämtar spelformer och startlistor från ATG för valt datum."""
    try:
        cal_url = f"https://atg.se{date_str}"
        r = requests.get(cal_url, headers=HEADERS, timeout=6)
        if r.status_code == 200:
            data = r.json()
            games = data.get("games", {})
            available = {}
            for gtype in ["V75", "V85", "V86", "V64", "GS75", "V5", "V4"]:
                for g in games.get(gtype, []):
                    gid = g.get("id")
                    if gid:
                        gr = requests.get(f"https://atg.se{gid}", headers=HEADERS, timeout=6)
                        if gr.status_code == 200:
                            gdata = gr.json()
                            races = []
                            for idx, race in enumerate(gdata.get("races", []), start=1):
                                starts = []
                                for s in race.get("starts", []):
                                    nr = s.get("number", 0)
                                    hname = s.get("horse", {}).get("name", f"Häst {nr}")
                                    driver = s.get("driver", {}).get("lastName", "")
                                    scratched = bool(s.get("scratched", False))
                                    pools = s.get("pools", {})
                                    g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
                                    dist = round((g_pool.get("betDistribution", 0) or 0) / 100.0, 1)
                                    v_odds = (pools.get("vinnare", {}).get("odds", 0) or 0) / 100.0
                                    odds_prob = round(min(85.0, max(1.0, (82.0 / v_odds) if v_odds > 1.0 else dist)), 1)
                                    starts.append({
                                        "nr": nr, "name": hname, "driver": driver,
                                        "streck": dist, "odds_prob": odds_prob,
                                        "odds": round(v_odds, 2) if v_odds > 0 else round(82 / max(1, dist), 2),
                                        "scratched": scratched
                                    })
                                if starts:
                                    races.append({"avd": idx, "name": race.get("name", f"Avd {idx}"), "starts": starts})
                            if races:
                                available[f"{gtype} · {gid}"] = {"type": gtype, "races": races, "live": True}
            if available:
                return available, True
    except Exception:
        pass

    # Reservdata om ATG blockerar moln-IP
    fallback_races = [
        {"avd": 1, "name": "Gulddivisionen", "starts": [
            {"nr": 1, "name": "Global Dubhe", "driver": "Untersteiner", "streck": 44.0, "odds_prob": 49.0, "odds": 1.75, "scratched": False},
            {"nr": 4, "name": "Castor The Star", "driver": "Wäjersten", "streck": 28.0, "odds_prob": 26.0, "odds": 3.30, "scratched": False},
            {"nr": 7, "name": "Mellby Jinx", "driver": "Adielsson", "streck": 16.0, "odds_prob": 15.0, "odds": 5.80, "scratched": False},
            {"nr": 2, "name": "Phoenix Photo", "driver": "Kihlström", "streck": 7.0, "odds_prob": 6.0, "odds": 14.0, "scratched": False},
            {"nr": 5, "name": "Chapuy", "driver": "Eriksson", "streck": 5.0, "odds_prob": 4.0, "odds": 21.0, "scratched": False},
        ]},
        {"avd": 2, "name": "Klass II", "starts": [
            {"nr": 3, "name": "Stens Rubin", "driver": "Untersteiner", "streck": 73.0, "odds_prob": 58.0, "odds": 1.48, "scratched": False},
            {"nr": 5, "name": "Eldorado B.", "driver": "Goop", "streck": 12.0, "odds_prob": 18.0, "odds": 4.80, "scratched": False},
            {"nr": 8, "name": "Underground Artist", "driver": "Jepson", "streck": 9.0, "odds_prob": 14.0, "odds": 6.20, "scratched": False},
            {"nr": 11, "name": "Dajanov", "driver": "Djuse", "streck": 6.0, "odds_prob": 10.0, "odds": 8.90, "scratched": False},
        ]},
        {"avd": 3, "name": "Stoeliten", "starts": [
            {"nr": 2, "name": "Hightrack", "driver": "Wäjersten", "streck": 36.0, "odds_prob": 42.0, "odds": 2.05, "scratched": False},
            {"nr": 6, "name": "Decision Maker", "driver": "Jepson", "streck": 34.0, "odds_prob": 31.0, "odds": 2.80, "scratched": False},
            {"nr": 10, "name": "Great Skills", "driver": "Kihlström", "streck": 20.0, "odds_prob": 18.0, "odds": 4.90, "scratched": False},
            {"nr": 4, "name": "Felicia Zet", "driver": "Redén", "streck": 10.0, "odds_prob": 9.0, "odds": 9.80, "scratched": False},
        ]},
        {"avd": 4, "name": "Kallblodsdivisionen", "starts": [
            {"nr": 4, "name": "Månlykke A.M.", "driver": "Melander", "streck": 52.0, "odds_prob": 57.0, "odds": 1.52, "scratched": False},
            {"nr": 2, "name": "Stjärnblomster", "driver": "Djuse", "streck": 24.0, "odds_prob": 22.0, "odds": 3.90, "scratched": False},
            {"nr": 9, "name": "Bäcklös Uriel", "driver": "Karlsson", "streck": 14.0, "odds_prob": 13.0, "odds": 6.70, "scratched": False},
            {"nr": 1, "name": "Tekno Jerven", "driver": "Persson", "streck": 10.0, "odds_prob": 8.0, "odds": 11.0, "scratched": False},
        ]},
        {"avd": 5, "name": "Bronsdivisionen", "starts": [
            {"nr": 1, "name": "Bedazzled Sox", "driver": "Kihlström", "streck": 47.0, "odds_prob": 52.0, "odds": 1.65, "scratched": False},
            {"nr": 5, "name": "Souvenir d'Inverne", "driver": "Goop", "streck": 25.0, "odds_prob": 24.0, "odds": 3.60, "scratched": False},
            {"nr": 8, "name": "Natorp Bo", "driver": "Untersteiner", "streck": 18.0, "odds_prob": 16.0, "odds": 5.40, "scratched": False},
