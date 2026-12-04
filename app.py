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
{"nr": 12, "name": "Laradja Vrijthout", "driver": "Wäjersten", "streck": 10.0, "odds_prob": 8.0, "odds": 11.2, "scratched": False},
]},
{"avd": 6, "name": "Klass I", "starts": [
{"nr": 3, "name": "D'Apper", "driver": "Wäjersten", "streck": 72.0, "odds_prob": 57.0, "odds": 1.50, "scratched": False},
{"nr": 7, "name": "Global Etalon", "driver": "Djuse", "streck": 14.0, "odds_prob": 21.0, "odds": 4.10, "scratched": False},
{"nr": 9, "name": "Dana Ek", "driver": "Gocciadoro", "streck": 9.0, "odds_prob": 14.0, "odds": 6.30, "scratched": False},
{"nr": 11, "name": "King Of Everything", "driver": "Kihlström", "streck": 5.0, "odds_prob": 8.0, "odds": 10.5, "scratched": False},
]},
{"avd": 7, "name": "Silverdivisionen", "starts": [
{"nr": 6, "name": "Borups Victory", "driver": "Wäjersten", "streck": 41.0, "odds_prob": 46.0, "odds": 1.88, "scratched": False},
{"nr": 2, "name": "Kentucky River", "driver": "Kihlström", "streck": 29.0, "odds_prob": 27.0, "odds": 3.20, "scratched": False},
{"nr": 10, "name": "Demon", "driver": "Gocciadoro", "streck": 19.0, "odds_prob": 18.0, "odds": 4.80, "scratched": False},
{"nr": 4, "name": "Click Bait", "driver": "Adielsson", "streck": 11.0, "odds_prob": 9.0, "odds": 9.50, "scratched": False},
]},
]
return {f"V75 · {date_str} (Omgångsmall)": {"type": "V75", "races": fallback_races, "live": False}}, False
@st.cache_data(ttl=300)
def fetch_svs_draws():
"""Hämtar samtliga öppna omgångar från Svenska Spel (Stryktipset, Europatipset, Topptipset)."""
rounds = {}
live_ok = False
for prod, label in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset")]:
try:
url = f"svenskaspel.se{prod}/draws"
r = requests.get(url, headers=HEADERS, timeout=6)
if r.status_code == 200:
data = r.json()
for d in data.get("draws", []):
dnum = d.get("drawNumber")
comment = d.get("drawComment", "")
close_time = d.get("regCloseTime", "")[:16].replace("T", " ")
events = d.get("drawEvents", [])
matches = []
for ev in events:
nr = ev.get("eventNumber")
desc = ev.get("eventDescription", f"Match {nr}")
sf = ev.get("svenskaFolket", {})
s1 = int(sf.get("one", 34) or 34)
sx = int(sf.get("x", 33) or 33)
s2 = max(1, 100 - s1 - sx)
odds = ev.get("odds", {})
try:
o_1 = float(str(odds.get("one", "2.80")).replace(",", "."))
o_x = float(str(odds.get("x", "3.30")).replace(",", "."))
o_2 = float(str(odds.get("two", "2.60")).replace(",", "."))
inv = (1 / o_1) + (1 / o_x) + (1 / o_2)
p1 = round((1 / o_1) / inv * 100)
px = round((1 / o_x) / inv * 100)
p2 = 100 - p1 - px
except Exception:
p1, px, p2 = s1, sx, s2
matches.append({
"nr": nr, "match": desc,
"s1": s1, "sx": sx, "s2": s2,
"o1": p1, "ox": px, "o2": p2
})
if matches:
title = f"{label} · Omg {dnum} ({close_time}) {comment}".strip()
rounds[title] = {"game_type": label, "rows": len(matches), "matches": matches, "live": True}
live_ok = True
except Exception:
pass
if not rounds:
rounds["Stryktipset · Lördag (17 Mkr Jackpot · 13 matcher)"] = {
"game_type": "Stryktipset", "rows": 13, "live": False,
"matches": [
{"nr": 1, "match": "Brentford – Man City", "s1": 32, "sx": 26, "s2": 42, "o1": 28, "ox": 24, "o2": 48},
{"nr": 2, "match": "Man United – Coventry", "s1": 58, "sx": 23, "s2": 19, "o1": 63, "ox": 20, "o2": 17},
{"nr": 3, "match": "Aston Villa – Crystal Palace", "s1": 67, "sx": 19, "s2": 14, "o1": 59, "ox": 22, "o2": 19},
{"nr": 4, "match": "Leeds – Ipswich", "s1": 74, "sx": 15, "s2": 11, "o1": 66, "ox": 20, "o2": 14},
{"nr": 5, "match": "Nottingham – Brighton", "s1": 34, "sx": 27, "s2": 39, "o1": 34, "ox": 27, "o2": 39},
{"nr": 6, "match": "Bournemouth – Hull", "s1": 68, "sx": 18, "s2": 14, "o1": 69, "ox": 18, "o2": 13},
{"nr": 7, "match": "Cardiff – Lincoln", "s1": 57, "sx": 25, "s2": 18, "o1": 55, "ox": 24, "o2": 21},
{"nr": 8, "match": "Charlton – Birmingham", "s1": 25, "sx": 27, "s2": 48, "o1": 24, "ox": 27, "o2": 49},
{"nr": 9, "match": "Norwich – Wrexham", "s1": 52, "sx": 27, "s2": 21, "o1": 51, "ox": 26, "o2": 23},
{"nr": 10, "match": "Portsmouth – West Brom", "s1": 28, "sx": 28, "s2": 44, "o1": 31, "ox": 29, "o2": 40},
{"nr": 11, "match": "Stoke – QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 39, "ox": 27, "o2": 34},
{"nr": 12, "match": "Wolves – Southampton", "s1": 54, "sx": 26, "s2": 20, "o1": 53, "ox": 24, "o2": 23},
{"nr": 13, "match": "Peterborough – Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38},
]
}
rounds["Europatipset · Söndag (4 Mkr Jackpot · 13 matcher)"] = {
"game_type": "Europatipset", "rows": 13, "live": False,
"matches": [{"nr": i, "match": f"Europamatch {i}", "s1": 45, "sx": 28, "s2": 27, "o1": 44, "ox": 29, "o2": 27} for i in range(1, 14)]
}
rounds["Topptipset · Kväll (250 000 kr Extra · 8 matcher)"] = {
"game_type": "Topptipset", "rows": 8, "live": False,
"matches": [{"nr": i, "match": f"Toppmatch Kväll {i}", "s1": 42, "sx": 28, "s2": 30, "o1": 46, "ox": 27, "o2": 27} for i in range(1, 9)]
}
rounds["Topptipset · Extra (Premier League & Championship · 8 matcher)"] = {
"game_type": "Topptipset", "rows": 8, "live": False,
"matches": [{"nr": i, "match": f"Toppmatch Extra {i}", "s1": 51, "sx": 25, "s2": 24, "o1": 49, "ox": 26, "o2": 25} for i in range(1, 9)]
}
return rounds, live_ok

==============================================================================


3. ANALYSMOTOR: 7-STEGS EV+ & GAMBLING CHAIN (>70 %-SPÄRR) + UTDELNINGSSTAPEL


==============================================================================

def build_payout_chart_df(row_probs_streck, row_probs_odds, pool_turnover=12000000):
bins = ["0 - 5k", "5k - 15k", "15k - 50k", "50k - 100k", "100k - 250k", "250k - 500k", "500k - 1m", "1m+"]
edges = [0, 5000, 15000, 50000, 100000, 250000, 500000, 1000000, 1e12]
counts_streck = [0] * len(bins)
counts_odds = [0] * len(bins)
for ps, po in zip(row_probs_streck, row_probs_odds):
pay_s = (pool_turnover * 0.65) / max(1.0, ps * (pool_turnover * 0.65))
pay_o = (pool_turnover * 0.65) / max(1.0, po * (pool_turnover * 0.65))
for i in range(len(bins)):
if edges[i] <= pay_s < edges[i + 1]:
counts_streck[i] += 1
if edges[i] <= pay_o < edges[i + 1]:
counts_odds[i] += 1
tot = max(1, len(row_probs_streck))
return pd.DataFrame({
"Intervall": bins,
"Odds (%)": [round(c / tot * 100, 1) for c in counts_odds],
"Utdelning (%)": [round(c / tot * 100, 1) for c in counts_streck]
}).set_index("Intervall")
def render_value_summary(items):
st.markdown("#### 🔍 Analys & Info · Värdeöversikt")
c1, c2, c3 = st.columns(3)
by_odds = sorted(items, key=lambda x: x["odds"])[:3]
by_best_ev = sorted(items, key=lambda x: x["ev"], reverse=True)[:3]
by_worst_ev = sorted(items, key=lambda x: x["ev"])[:3]
with c1:
st.markdown("Största oddsfavoriterna

" +
"
".join([f"{x['label']} {x['odds']:.2f}" for x in by_odds]) +
"", unsafe_allow_html=True)
with c2:
st.markdown("Bäst streckvärde (EV+)

" +
"
".join([f"{x['label']} {x['ev']:+.0f}%" for x in by_best_ev]) +
"", unsafe_allow_html=True)
with c3:
st.markdown("Sämst streckvärde (>70% / EV-)

" +
"
".join([f"{x['label']} {x['ev']:+.0f}%" for x in by_worst_ev]) +
"", unsafe_allow_html=True)

==============================================================================


4. HUVUDRUBRIK & FLIKAR


==============================================================================

st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
st.caption("Enhetlig 7-stegs EV+- & Gambling Chain-motor med automatisk >70 %-spärr")
tabs = st.tabs([
"📅 Tävlingskalender",
"🐎 Trav & Kupongbyggare",
"⚽ Stryktipset · Europatipset · Topptipset",
"🏒 Daily 5 · Big 9 · Singel EV+",
"📊 Mina Spel & Resultat"
])

------------------------------------------------------------------------------


FLIK 1: TÄVLINGSKALENDER


------------------------------------------------------------------------------

with tabs[0]:
st.subheader("📅 Tävlingskalender")
c1, c2 = st.columns(2)
today_str = datetime.now().strftime("%Y-%m-%d")
tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
with c1:
st.markdown(f"🔥 I dag ({today_str})V64 Xpress · Topptipset Kväll · Daily 5 Hockey", unsafe_allow_html=True)
if st.button("Välj I dag i Travbyggaren", key="cal_today"):
st.session_state.trav_date = today_str
st.success(f"Datum satt till {today_str} i Travbyggaren!")
with c2:
st.markdown(f"⭐ I morgon ({tomorrow_str})V75 Jackpot · Stryktipset 17 Mkr Jackpot · Big 9", unsafe_allow_html=True)
if st.button("Välj I morgon i Travbyggaren", key="cal_tomorrow"):
st.session_state.trav_date = tomorrow_str
st.success(f"Datum satt till {tomorrow_str} i Travbyggaren!")

------------------------------------------------------------------------------


FLIK 2: TRAV & KUPONGBYGGARE (A-B-C + POÄNGRAD 1-3 P + BRICKOR 1-15)


------------------------------------------------------------------------------

with tabs[1]:
st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")
games_dict, is_atg_live = fetch_atg_games(st.session_state.trav_date)
if is_atg_live:
st.markdown("🟢 Live-data hämtad från ATG", unsafe_allow_html=True)
else:
st.markdown("🟡 Reservläge (ATG-API ej nåbart från servern – malldata laddad)", unsafe_allow_html=True)
c_t1, c_t2, c_t3, c_t4 = st.columns([2, 1, 1, 1])
with c_t1:
selected_game_key = st.selectbox("Omgång / Spelform", list(games_dict.keys()))
with c_t2:
max_insats_trav = st.number_input("Max insats kr", min_value=24, max_value=25000, value=384, step=24)
with c_t3:
min_pts = st.number_input("Min totalpoäng", min_value=7, max_value=21, value=9)
with c_t4:
max_pts = st.number_input("Max totalpoäng", min_value=7, max_value=21, value=14)
game_obj = games_dict[selected_game_key]
gtype = game_obj["type"]
radpris = 0.50 if gtype in ["V75", "V85", "GS75"] else (0.25 if gtype == "V86" else 1.00)
col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
rebuild_trav = st.button("⚙️ Bygg system", type="primary", key="btn_build_trav")
if rebuild_trav or selected_game_key not in st.session_state.trav_selected:
sel_map = {}
scr_map = {}
budget_rows = max(1, int(max_insats_trav // radpris))
target_per_leg = max(1, round(budget_rows ** (1 / len(game_obj["races"]))))
for r in game_obj["races"]:
avd = r["avd"]
scr_map[avd] = {s["nr"] for s in r["starts"] if s["scratched"]}
active = [s for s in r["starts"] if not s["scratched"]]
scored = []
for s in active:
ev = s["odds_prob"] - s["streck"]
if s["streck"] > 70.0 and ev < 0:
score = -50.0 + ev
else:
score = s["odds_prob"] + ev * 1.8
scored.append((score, s["nr"]))
scored.sort(reverse=True)
take = min(len(scored), max(1, target_per_leg))
sel_map[avd] = {nr for _, nr in scored[:take]}
st.session_state.trav_selected[selected_game_key] = sel_map
st.session_state.trav_scratched[selected_game_key] = scr_map
sel_map = st.session_state.trav_selected[selected_game_key]
scr_map = st.session_state.trav_scratched[selected_game_key]
with st.expander("🚫 Hantera strykningar per avdelning"):
sc_cols = st.columns(len(game_obj["races"]))
for idx, r in enumerate(game_obj["races"]):
avd = r["avd"]
with sc_cols[idx]:
all_nrs = [s["nr"] for s in r["starts"]]
new_scr = st.multiselect(f"Avd {avd}", all_nrs, default=list(scr_map[avd]), key=f"scr_{selected_game_key}_{avd}")
scr_map[avd] = set(new_scr)
sel_map[avd] = sel_map[avd] - scr_map[avd]
all_horse_items = []
leg_probs_streck = []
leg_probs_odds = []
leg_points_lists = []
for r in game_obj["races"]:
avd = r["avd"]
starts_by_nr = {s["nr"]: s for s in r["starts"]}
active_starts = [s for s in r["starts"] if s["nr"] not in scr_map[avd]]
ranked = sorted(active_starts, key=lambda x: x["odds_prob"], reverse=True)
a_list, b_list, c_list = [], [], []
pts_map = {}
for rank_idx, h in enumerate(ranked):
ev = h["odds_prob"] - h["streck"]
if rank_idx == 0:
a_list.append(h["nr"])
pts_map[h["nr"]] = 1  # Första hästen alltid 1 p
elif h["odds_prob"] >= 18 or ev >= 3:
a_list.append(h["nr"]) if len(a_list) < 2 else b_list.append(h["nr"])
pts_map[h["nr"]] = 1 if ev >= 4 else 2
elif h["odds_prob"] >= 9 or ev >= 0:
b_list.append(h["nr"])
pts_map[h["nr"]] = 2
else:
c_list.append(h["nr"])
pts_map[h["nr"]] = 3
all_horse_items.append({
"label": f"Avd {avd} #{h['nr']} {h['name']}",
"odds": h["odds"],
"ev": ev
})
fäll_txt = ""
for h in active_starts:
if h["streck"] > 70.0 and (h["odds_prob"] - h["streck"]) < 0:
fäll_txt = f" ⚠️ >70% FÄLL-LÄGE: #{h['nr']} {h['name']} ({h['streck']:.0f}% streck vs {h['odds_prob']:.0f}% odds)"
chosen_sorted = sorted(list(sel_map[avd]))
st.markdown(f"Avd {avd} · {r['name']} ({len(chosen_sorted)} streck: {', '.join(map(str, chosen_sorted))}){fäll_txt}", unsafe_allow_html=True)
brick_cols = st.columns(15)
for nr in range(1, 16):
with brick_cols[nr - 1]:
if nr not in starts_by_nr:
st.button("–", key=f"empty_{selected_game_key}{avd}{nr}", disabled=True)
elif nr in scr_map[avd]:
st.button(f"✕{nr}", key=f"x_{selected_game_key}{avd}{nr}", disabled=True)
else:
is_on = nr in sel_map[avd]
btn_type = "primary" if is_on else "secondary"
if st.button(f"{nr}", key=f"h_{selected_game_key}{avd}{nr}", type=btn_type):
if is_on and len(sel_map[avd]) > 1:
sel_map[avd].remove(nr)
else:
sel_map[avd].add(nr)
st.rerun()
p1 = [nr for nr, p in pts_map.items() if p == 1]
p2 = [nr for nr, p in pts_map.items() if p == 2]
p3 = [nr for nr, p in pts_map.items() if p == 3]
st.markdown(
f""
f"Rank: A: {', '.join(map(str, a_list)) or '-'}  |  B: {', '.join(map(str, b_list)) or '-'}  |  C: {', '.join(map(str, c_list)) or '-'}
"
f"Poäng (1–3 p): 1p: {', '.join(map(str, p1)) or '-'}  |  2p: {', '.join(map(str, p2)) or '-'}  |  3p: {', '.join(map(str, p3)) or '-'}"
f"",
unsafe_allow_html=True
)
leg_probs_streck.append([max(0.01, starts_by_nr[nr]["streck"] / 100.0) for nr in chosen_sorted])
leg_probs_odds.append([max(0.01, starts_by_nr[nr]["odds_prob"] / 100.0) for nr in chosen_sorted])
leg_points_lists.append([pts_map.get(nr, 2) for nr in chosen_sorted])
raw_rows = 1
for p_list in leg_probs_streck:
raw_rows *= max(1, len(p_list))
valid_ps, valid_po = [], []
if raw_rows <= 15000:
for combo_idx in itertools.product(*[range(len(x)) for x in leg_probs_streck]):
tot_p = sum(leg_points_lists[leg][i] for leg, i in enumerate(combo_idx))
if min_pts <= tot_p <= max_pts:
ps = np.prod([leg_probs_streck[leg][i] for leg, i in enumerate(combo_idx)])
po = np.prod([leg_probs_odds[leg][i] for leg, i in enumerate(combo_idx)])
valid_ps.append(ps)
valid_po.append(po)
else:
valid_ps = [0.00001] * min(raw_rows, 2000)
valid_po = [0.000012] * min(raw_rows, 2000)
final_rows = max(1, len(valid_ps)) if raw_rows <= 15000 else raw_rows
total_cost = round(final_rows * radpris, 2)
st.markdown("---")
m1, m2, m3 = st.columns(3)
m1.metric("Systemrader (efter poängvillkor)", f"{final_rows} rader")
m2.metric("Kupongkostnad", f"{total_cost:.2f} kr")
m3.metric("Kvar till maxbudget", f"{max_insats_trav - total_cost:+.2f} kr")
if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_final"):
st.session_state.submitted_bets.append({
"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
"Spelform": f"{selected_game_key} ({st.session_state.trav_date})",
"Typ": "Trav",
"Rader": final_rows,
"Insats (kr)": total_cost,
"Vinst (kr)": 0.0,
"Status": "Inlämnad"
})
save_bets_to_disk(st.session_state.submitted_bets)
st.success("✅ Travkupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")
st.markdown("#### 📊 Utdelningsprognos · Odds vs Utdelning")
if valid_ps:
st.bar_chart(build_payout_chart_df(valid_ps, valid_po, pool_turnover=18000000))
render_value_summary(all_horse_items)

------------------------------------------------------------------------------


FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET (UTGÅNG 1, 2, 3)


------------------------------------------------------------------------------

with tabs[2]:
st.subheader("⚽ Stryktipset · Europatipset · Topptipset")
rounds_dict, is_svs_live = fetch_svs_draws()
if is_svs_live:
st.markdown("🟢 Live-data hämtad från Svenska Spel", unsafe_allow_html=True)
else:
st.markdown("🟡 Reservläge (Svenska Spel API ej nåbart – mallkupong laddad)", unsafe_allow_html=True)
c_s1, c_s2, c_s3 = st.columns([2, 2, 1])
with c_s1:
sel_round_title = st.selectbox("Välj omgång (samtliga öppna)", list(rounds_dict.keys()))
round_info = rounds_dict[sel_round_title]
is_topptipset = round_info["game_type"] == "Topptipset"
if is_topptipset:
sys_options = ["Matematiskt system", "R-4-0-9 (8)", "R-3-0-4 (8)", "U-3-0-4 (8)"]
else:
sys_options = [
"Reducera Fritt (192 rader - Tillsammansmall)",
"Reducera Fritt (Anpassad budget)",
"R-4-4-144 (12)",
"R-3-3-96 (12)",
"R-4-3-72 (12)",
"R-3-2-48 (12)",
"U-4-4-144 (12)",
"U-3-3-96 (12)",
"U-4-2-48 (12)",
"Matematiskt system"
]
with c_s2:
sel_sys_mode = st.selectbox("Spelsätt / Reducering", sys_options)
with c_s3:
default_budget = 192 if "192 rader" in sel_sys_mode else 128
sport_budget = st.number_input("Spelbudget (kr)", min_value=1, max_value=10000, value=default_budget, step=16)
matches = round_info["matches"]
hel_count = 4 if ("R-4" in sel_sys_mode or "U-4" in sel_sys_mode or "Reducera Fritt" in sel_sys_mode) else 3
halv_count = 4 if ("-4-" in sel_sys_mode or "Reducera Fritt" in sel_sys_mode) else 3
if is_topptipset:
hel_count = 2
halv_count = 3
grundrader = (3 ** hel_count) * (2 ** halv_count)
target_rows = 192 if "192 rader" in sel_sys_mode else (grundrader if sel_sys_mode == "Matematiskt system" else int(sport_budget))
st.info(f"📐 Grundrad (matematisk ram): {hel_count} helgarderingar + {halv_count} halvgarderingar = {grundrader} grundrader → Reducerat mål: {target_rows} rader ({target_rows} kr)")
uses_utg = ("Reducera Fritt" in sel_sys_mode) or sel_sys_mode.startswith("U-")
if uses_utg:
st.markdown("🎯 Utgångsgrupper (varje utgång har 1 helgardering + 2 halvgarderingar)")
u_c1, u_c2, u_c3 = st.columns(3)
with u_c1:
u1_range = st.slider("Utgång 1 (1 hel + 2 halv) · Min–Max träffar", 0, 3, (1, 3))
with u_c2:
u2_range = st.slider("Utgång 2 (1 hel + 2 halv) · Min–Max träffar", 0, 3, (1, 3))
with u_c3:
u3_range = st.slider("Utgång 3 (1 hel + 2 halv) · Min–Max träffar", 0, 3, (1, 3))
else:
u1_range = u2_range = u3_range = (0, 3)
f_c1, f_c2, f_c3 = st.columns([1, 1, 2])
with f_c1:
min_payout_filter = st.number_input("Min utdelning (kr)", min_value=0, max_value=5000000, value=15000, step=5000)
with f_c2:
max_payout_filter = st.number_input("Max utdelning (kr)", min_value=10000, max_value=20000000, value=10000000, step=100000)
with f_c3:
st.write("")
st.write("")
build_sport_btn = st.button("⚙️ Bygg system", type="primary", key="btn_build_sport")
if build_sport_btn or st.session_state.sport_built is None or st.session_state.sport_built["round"] != sel_round_title or st.session_state.sport_built["mode"] != sel_sys_mode:
scored_matches = []
for m in matches:
evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
over70_trap = any(streck[s] > 70 and evs[s] < 0 for s in ["1", "X", "2"])
openness = 100 - max(odds.values()) + (25 if over70_trap else 0) + max(evs.values()) * 1.5
scored_matches.append((openness, m["nr"]))
scored_matches.sort(reverse=True)
hel_nrs = {nr for _, nr in scored_matches[:hel_count]}
halv_nrs = {nr for _, nr in scored_matches[hel_count:hel_count + halv_count]}
hel_list = sorted(list(hel_nrs))
halv_list = sorted(list(halv_nrs))
utg_group_map = {}
for g_idx in range(1, 4):
if g_idx - 1 < len(hel_list):
utg_group_map[hel_list[g_idx - 1]] = f"Utgång {g_idx}"
for h_sub in halv_list[(g_idx - 1) * 2: g_idx * 2]:
utg_group_map[h_sub] = f"Utgång {g_idx}"
built_rows = []
sign_sets = []
utg_sign_by_nr = {}
value_items = []
for m in matches:
nr = m["nr"]
evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
best_ev_s = max(["1", "X", "2"], key=lambda s: evs[s])
for s in ["1", "X", "2"]:
value_items.append({
"label": f"#{nr} {m['match']} ({s})",
"odds": round(100 / max(1, odds[s]), 2),
"ev": evs[s]
})
if nr in hel_nrs:
chosen = ["1", "X", "2"]
w1 = max(14, odds["1"] + evs["1"])
wx = max(14, odds["X"] + evs["X"])
w2 = max(14, odds["2"] + evs["2"])
tot = w1 + wx + w2
p1 = int(round(w1 / tot * 100))
px = int(round(wx / tot * 100))
p2 = 100 - p1 - px
rf = {"1": p1, "X": px, "2": p2}
utg_s = best_ev_s
elif nr in halv_nrs:
ordered = sorted(["1", "X", "2"], key=lambda s: (evs[s] * 1.5 + odds[s] * 0.5), reverse=True)
chosen = [s for s in ["1", "X", "2"] if s in ordered[:2]]
w0 = max(32, min(68, odds[chosen[0]] + evs[chosen[0]] * 2))
rf = {"1": 0, "X": 0, "2": 0}
rf[chosen[0]] = int(w0)
rf[chosen[1]] = 100 - int(w0)
utg_s = best_ev_s if best_ev_s in chosen else chosen[0]
else:
spik_s = max(["1", "X", "2"], key=lambda s: (odds[s] + evs[s] * 1.6))
chosen = [spik_s]
rf = {"1": 0, "X": 0, "2": 0}
rf[spik_s] = 100
utg_s = spik_s
utg_sign_by_nr[nr] = utg_s
sign_sets.append(chosen)
trap_badge = ""
for s in ["1", "X", "2"]:
if streck[s] > 70 and evs[s] < 0:
trap_badge = f"⚠️ >70% FÄLL-LÄGE ({s} {streck[s]}%)"
built_rows.append({
"nr": nr, "match": m["match"],
"s_str": f"S: {m['s1']}-{m['sx']}-{m['s2']}%",
"o_str": f"O: {m['o1']}-{m['ox']}-{m['o2']}%",
"chosen": chosen, "rf": rf,
"utg_group": utg_group_map.get(nr, "–"),
"utg_sign": utg_s,
"best_ev": f"{best_ev_s} ({evs[best_ev_s]:+d}%)",
"trap_badge": trap_badge,
"streck": streck, "odds": odds
})
all_combos = list(itertools.product(*sign_sets))
valid_combos = []
valid_ps, valid_po = [], []
for combo in all_combos:
if uses_utg:
h1 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 1" and combo[i] == r["utg_sign"])
h2 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 2" and combo[i] == r["utg_sign"])
h3 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 3" and combo[i] == r["utg_sign"])
if not (u1_range[0] <= h1 <= u1_range[1] and u2_range[0] <= h2 <= u2_range[1] and u3_range[0] <= h3 <= u3_range[1]):
continue
ps = np.prod([max(0.02, built_rows[i]["streck"][combo[i]] / 100.0) for i in range(len(combo))])
po = np.prod([max(0.02, built_rows[i]["odds"][combo[i]] / 100.0) for i in range(len(combo))])
est_pay = (15000000 * 0.65) / max(1.0, ps * (15000000 * 0.65))
if min_payout_filter <= est_pay <= max_payout_filter or len(all_combos) <= 64:
valid_combos.append(combo)
valid_ps.append(ps)
valid_po.append(po)
if not valid_combos:
valid_combos = all_combos
valid_ps = [0.00001] * len(all_combos)
valid_po = [0.000012] * len(all_combos)
if len(valid_combos) > target_rows:
step = len(valid_combos) / target_rows
idxs = [int(i * step) for i in range(target_rows)]
selected_combos = [valid_combos[i] for i in idxs]
valid_ps = [valid_ps[i] for i in idxs]
valid_po = [valid_po[i] for i in idxs]
else:
selected_combos = valid_combos
txt_out = "\n".join([round_info["game_type"]] + ["E," + ",".join(c) for c in selected_combos])
st.session_state.sport_built = {
"round": sel_round_title, "mode": sel_sys_mode, "game_type": round_info["game_type"],
"rows": built_rows, "count": len(selected_combos), "txt": txt_out,
"ps": valid_ps, "po": valid_po, "value_items": value_items
}
sb = st.session_state.sport_built
st.markdown(f"### 📋 Systemöversikt: {sb['round']} · {sb['count']} rader ({sb['count']} kr)")
for r in sb["rows"]:
col_m, col_so, col_1, col_x, col_2, col_u, col_ev = st.columns([2.4, 1.3, 0.9, 0.9, 0.9, 1.4, 0.9])
with col_m:
st.markdown(f"{r['nr']}. {r['match']} {r['trap_badge']}", unsafe_allow_html=True)
with col_so:
st.caption(f"{r['s_str']} | {r['o_str']}")
with col_1:
cls = "sign-on" if "1" in r["chosen"] else "sign-off"
lbl = f"1 · {r['rf']['1']}%" if not is_topptipset else f"1 ({r['streck']['1']}%)"
st.markdown(f"{lbl}", unsafe_allow_html=True)
with col_x:
cls = "sign-on" if "X" in r["chosen"] else "sign-off"
lbl = f"X · {r['rf']['X']}%" if not is_topptipset else f"X ({r['streck']['X']}%)"
st.markdown(f"{lbl}", unsafe_allow_html=True)
with col_2:
cls = "sign-on" if "2" in r["chosen"] else "sign-off"
lbl = f"2 · {r['rf']['2']}%" if not is_topptipset else f"2 ({r['streck']['2']}%)"
st.markdown(f"{lbl}", unsafe_allow_html=True)
with col_u:
u_txt = f"{r['utg_group']}: {r['utg_sign']}" if r["utg_group"] != "–" else f"Spik: {r['utg_sign']}"
st.markdown(f"{u_txt}", unsafe_allow_html=True)
with col_ev:
st.caption(f"EV: {r['best_ev']}")
st.markdown("---")
ex_c1, ex_c2 = st.columns(2)
with ex_c1:
st.download_button(
label=f"📥 Ladda ner .txt-fil för Jokersystemet / Ombud ({sb['count']} rader)",
data=sb["txt"],
file_name=f"{sb['game_type'].lower()}_{sb['count']}rader.txt",
mime="text/plain"
)
with ex_c2:
if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_final"):
st.session_state.submitted_bets.append({
"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
"Spelform": f"{sb['round']} ({sb['mode']})",
"Typ": "Sport",
"Rader": sb["count"],
"Insats (kr)": float(sb["count"]),
"Vinst (kr)": 0.0,
"Status": "Inlämnad"
})
save_bets_to_disk(st.session_state.submitted_bets)
st.success("✅ Kupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")
st.markdown("#### 📊 Utdelningsprognos · Odds vs Utdelning")
st.bar_chart(build_payout_chart_df(sb["ps"], sb["po"], pool_turnover=15000000))
render_value_summary(sb["value_items"])

------------------------------------------------------------------------------


FLIK 4: DAILY 5 · BIG 9 · SINGEL EV+ (INKLISTRINGSANALYSATOR + KELLY)


------------------------------------------------------------------------------

with tabs[3]:
st.subheader("🏒 Daily 5 · Big 9 · Enskilda Spel (EV+ & Empty Net-skydd)")
st.caption("Klistra in kupongtexten från ATG (Ctrl+A / Ctrl+C på kupongsidan) för automatisk 6-kombinationsanalys med >70 %-spärr och Empty Net-skydd.")
d_c1, d_c2 = st.columns([1.4, 1])
with d_c1:
pool_choice = st.radio("Välj spelform", ["Daily 5 Hockey (1Ö/1U/XÖ/XU/2Ö/2U)", "Big 9 Fotboll (1Ö/1U/XÖ/XU/2Ö/2U)"], horizontal=True)
raw_paste = st.text_area(
"📋 Klistra in matcher & streckprocent från ATG här (t.ex. 'NY Rangers - San Jose 62 18 20')",
height=
170,
placeholder="Exempel:\nNY Rangers - San Jose 62 18 20\nCarolina - Columbus 73 15 12\nToronto - Florida 44 26 30\nDetroit - Colorado 31 24 45\nSeattle - Dallas 29 23 48"
)
if st.button("⚙️ Analysera Daily 5 / Big 9", type="primary", key="btn_analyze_d5"):
lines = [ln.strip() for ln in raw_paste.splitlines() if ln.strip()]
parsed = []
for idx, ln in enumerate(lines, start=1):
nums = re.findall(r"\b\d{1,2}\b", ln)
name = re.sub(r"\b\d{1,2}%?\b", "", ln).strip(" -|:")
if len(nums) >= 3:
p1, px, p2 = int(nums[-3]), int(nums[-2]), int(nums[-1])
else:
p1, px, p2 = 45, 25, 30
if p1 >= 70:
rec = "⚠️ >70% FÄLL-LÄGE → Gardera med 2U + 2Ö (eller 1Ö + 2U)"
ev_note = "Hårt överstreckad etta – skydda mot skräll i 60 min"
elif p2 >= 70:
rec = "⚠️ >70% FÄLL-LÄGE → Gardera med 1U + 1Ö (eller 2Ö + 1U)"
ev_note = "Hårt överstreckad tvåa – skydda mot hemmaskräll"
elif abs(p1 - p2) <= 14:
rec = "Helgarderat vinnartecken: 1Ö, 1U, 2Ö, 2U"
ev_note = "Jämn toppmatch – täck både målfest och målsnålt"
elif p1 > p2:
rec = "Favorit med Empty Net-skydd: 1Ö, 1U + skrällskydd XU"
ev_note = "Tar höjd för mål i tom kasse vid 3-2 -> 4-2"
else:
rec = "Bortavärde med Empty Net-skydd: 2Ö, 2U + skrällskydd XU"
ev_note = "Tar höjd för mål i tom kasse i slutminuterna"
parsed.append({"Match": idx, "Möte": name or f"Match {idx}", "Streck (1-X-2)": f"{p1}-{px}-{p2}%", "EV+-drag (6-komb)": rec, "Motivering": ev_note})
if parsed:
st.dataframe(pd.DataFrame(parsed), use_container_width=True, hide_index=True)
else:
st.warning("Klistra in minst en matchrad ovan (t.ex. 'Lag A - Lag B 55 23 22') och klicka på Analysera.")
with d_c2:
st.markdown("🎯 Singel / Dubbel · EV+ & Kelly-kalkylator", unsafe_allow_html=True)
bankroll = st.number_input("Spelkassa (kr)", min_value=100, max_value=500000, value=5000, step=500)
book_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.15, step=0.05)
true_prob = st.slider("Din bedömda verkliga chans (%)", 5, 95, 52)
imp_prob = 100.0 / book_odds
ev_pct = ((book_odds * (true_prob / 100.0)) - 1.0) * 100.0
kelly_full = max(0.0, ((book_odds * (true_prob / 100.0)) - 1.0) / (book_odds - 1.0))
kelly_quarter = kelly_full * 0.25
rec_stake = round(bankroll * kelly_quarter, 0)
if book_odds < 1.65 and ev_pct < 4.0:
st.error(f"⛔ STOPP (Oddsgolv < 1.65): Oddset {book_odds:.2f} ger endast {ev_pct:+.1f}% EV. Spela ej!")
elif ev_pct > 0:
st.success(f"✅ SPELVÄRT (EV {ev_pct:+.1f}%): Rekommenderad insats (1/4 Kelly): {rec_stake:.0f} kr")
else:
st.warning(f"⚠️ NEGATIVT VÄRDE (EV {ev_pct:+.1f}%): Marknadsodds motsvarar {imp_prob:.1f}% chans.")
st.markdown("", unsafe_allow_html=True)

------------------------------------------------------------------------------


FLIK 5: MINA SPEL & RESULTAT (ENDAST FAKTISKT INLÄMNADE SPEL)


------------------------------------------------------------------------------

with tabs[4]:
st.subheader("📊 Mina Spel & Resultat")
st.caption("Här visas endast spel där du klickat på ✅ Markera som inlämnad (sparas permanent i mina_spel_resultat.json).")
if len(st.session_state.submitted_bets) == 0:
st.info("Inga inlämnade spel registrerade ännu. Bygg ditt system under Trav eller Sport och klicka på ✅ Markera som inlämnad.")
else:
df_bets = pd.DataFrame(st.session_state.submitted_bets)
edited_df = st.data_editor(
df_bets,
use_container_width=True,
num_rows="dynamic",
key="bets_editor_main"
)
new_records = edited_df.to_dict("records")
if new_records != st.session_state.submitted_bets:
st.session_state.submitted_bets = new_records
save_bets_to_disk(new_records)
tot_insats = float(edited_df["Insats (kr)"].sum()) if "Insats (kr)" in edited_df else 0.0
tot_vinst = float(edited_df["Vinst (kr)"].sum()) if "Vinst (kr)" in edited_df else 0.0
netto = tot_vinst - tot_insats
m1, m2, m3 = st.columns(3)
m1.metric("Total Insats", f"{tot_insats:,.2f} kr")
m2.metric("Total Vinst", f"{tot_vinst:,.2f} kr")
m3.metric("Summa (Netto)", f"{netto:+,.2f} kr", delta=f"{netto:+,.2f} kr")
