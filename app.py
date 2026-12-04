import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
from datetime import datetime, timedelta

# ==============================================================================
# 1. KONFIGURATION & VARM NORDISK DESIGN (#f7f6f2, #166534, #0f172a)
# ==============================================================================
st.set_page_config(
    page_title="Spel-AI Pro | EV+ & Gambling Chain",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp {
        background-color: #f7f6f2;
        color: #0f172a;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #efede6;
        padding: 6px;
        border-radius: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #ffffff;
        color: #0f172a;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
        border: 1px solid #cbd5e1;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important;
        color: #ffffff !important;
        border-color: #166534 !important;
    }
    .card {
        background-color: #ffffff;
        padding: 16px;
        border-radius: 12px;
        border: 1px solid #cbd5e1;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        margin-bottom: 12px;
    }
    .sign-box-on {
        display: inline-block;
        background-color: #166534;
        color: #ffffff;
        font-weight: 700;
        padding: 6px 10px;
        border-radius: 7px;
        min-width: 72px;
        text-align: center;
        border: 1px solid #14532d;
        font-size: 0.9rem;
    }
    .sign-box-off {
        display: inline-block;
        background-color: #f8fafc;
        color: #64748b;
        font-weight: 600;
        padding: 6px 10px;
        border-radius: 7px;
        min-width: 72px;
        text-align: center;
        border: 1px solid #cbd5e1;
        font-size: 0.9rem;
    }
    .utg-box {
        display: inline-block;
        background-color: #dcfce7;
        color: #166534;
        font-weight: 800;
        padding: 6px 12px;
        border-radius: 7px;
        border: 1.5px solid #166534;
        min-width: 76px;
        text-align: center;
        font-size: 0.9rem;
    }
    .warn-pill {
        background-color: #fef2f2;
        color: #b91c1c;
        border: 1px solid #fca5a5;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    .ok-pill {
        background-color: #f0fdf4;
        color: #166534;
        border: 1px solid #86efac;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    div.stButton > button[kind="primary"] {
        background-color: #166534;
        color: #ffffff;
        border: none;
        font-weight: 700;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #14532d;
        color: #ffffff;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. PERSISTENT LAGRING FÖR MINA SPEL & RESULTAT
# ==============================================================================
HISTORY_FILE = "mina_spel_resultat.json"

def load_bets():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bets(bets_list):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(bets_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "submitted_bets" not in st.session_state:
    st.session_state.submitted_bets = load_bets()
if "trav_date" not in st.session_state:
    st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
if "built_sport_system" not in st.session_state:
    st.session_state.built_sport_system = None
if "trav_scratches" not in st.session_state:
    st.session_state.trav_scratches = {avd: set() for avd in range(1, 9)}
if "trav_manual_picks" not in st.session_state:
    st.session_state.trav_manual_picks = {}

# ==============================================================================
# 3. TRAVDATA & ENHETLIG EV+ / GAMBLING CHAIN (>70%-SPÄRR) MOTOR
# ==============================================================================
TRAV_RACES = {
    1: [
        {"nr": 1, "name": "Global Dubhe", "streck": 44, "odds_p": 49},
        {"nr": 2, "name": "Karat River", "streck": 8, "odds_p": 9},
        {"nr": 3, "name": "Demon", "streck": 4, "odds_p": 5},
        {"nr": 4, "name": "Castor The Star", "streck": 28, "odds_p": 26},
        {"nr": 5, "name": "Boli You S.M.", "streck": 3, "odds_p": 3},
        {"nr": 6, "name": "Phoenix Photo", "streck": 5, "odds_p": 4},
        {"nr": 7, "name": "Mellby Jinx", "streck": 16, "odds_p": 15},
        {"nr": 8, "name": "Beartime", "streck": 2, "odds_p": 2},
        {"nr": 9, "name": "Click Bait", "streck": 6, "odds_p": 7},
        {"nr": 10, "name": "Aetos Kronos", "streck": 11, "odds_p": 12},
        {"nr": 11, "name": "Rackham", "streck": 2, "odds_p": 2},
        {"nr": 12, "name": "Missle Hill", "streck": 3, "odds_p": 3},
    ],
    2: [
        {"nr": 1, "name": "Dajanov", "streck": 6, "odds_p": 10},
        {"nr": 2, "name": "Global Etalon", "streck": 7, "odds_p": 8},
        {"nr": 3, "name": "Stens Rubin", "streck": 73, "odds_p": 58},
        {"nr": 4, "name": "Marabou Brodda", "streck": 3, "odds_p": 4},
        {"nr": 5, "name": "Eldorado B.", "streck": 12, "odds_p": 18},
        {"nr": 6, "name": "Underground Artist", "streck": 9, "odds_p": 14},
        {"nr": 7, "name": "Natorp Bo", "streck": 4, "odds_p": 4},
        {"nr": 8, "name": "Kaxig In", "streck": 5, "odds_p": 6},
        {"nr": 9, "name": "L.A.Boko", "streck": 2, "odds_p": 2},
        {"nr": 10, "name": "H.C.´s Crazy Horse", "streck": 2, "odds_p": 2},
    ],
    3: [
        {"nr": 1, "name": "Great Skills", "streck": 20, "odds_p": 18},
        {"nr": 2, "name": "Hightrack", "streck": 36, "odds_p": 42},
        {"nr": 3, "name": "Felicia Zet", "streck": 6, "odds_p": 7},
        {"nr": 4, "name": "Honey Mearas", "streck": 4, "odds_p": 5},
        {"nr": 5, "name": "Joviality", "streck": 14, "odds_p": 15},
        {"nr": 6, "name": "Decision Maker", "streck": 34, "odds_p": 31},
        {"nr": 7, "name": "Clarissa", "streck": 5, "odds_p": 6},
        {"nr": 8, "name": "Queen Belina", "streck": 3, "odds_p": 3},
        {"nr": 9, "name": "Sayonara", "streck": 2, "odds_p": 2},
        {"nr": 10, "name": "Iceland Falls", "streck": 4, "odds_p": 4},
        {"nr": 11, "name": "Imhatra Am", "streck": 3, "odds_p": 3},
        {"nr": 12, "name": "Betting Pacer", "streck": 2, "odds_p": 2},
    ],
    4: [
        {"nr": 1, "name": "B.W.Rune", "streck": 8, "odds_p": 9},
        {"nr": 2, "name": "Stjärnblomster", "streck": 24, "odds_p": 22},
        {"nr": 3, "name": "Tangen Bork", "streck": 11, "odds_p": 12},
        {"nr": 4, "name": "Månlykke A.M.", "streck": 52, "odds_p": 57},
        {"nr": 5, "name": "Grisle Odin G.L.", "streck": 5, "odds_p": 6},
        {"nr": 6, "name": "B.W.Sture", "streck": 4, "odds_p": 4},
        {"nr": 7, "name": "Brenne Banker", "streck": 3, "odds_p": 3},
        {"nr": 8, "name": "Tekno Jerven", "streck": 3, "odds_p": 3},
    ],
    5: [
        {"nr": 1, "name": "Four Guys Dream", "streck": 31, "odds_p": 36},
        {"nr": 2, "name": "Chapuy", "streck": 29, "odds_p": 27},
        {"nr": 3, "name": "Souvenir d´Inverne", "streck": 22, "odds_p": 21},
        {"nr": 4, "name": "Usain Töll", "streck": 7, "odds_p": 8},
        {"nr": 5, "name": "Edibear", "streck": 6, "odds_p": 7},
        {"nr": 6, "name": "Heart of Steel", "streck": 5, "odds_p": 5},
        {"nr": 7, "name": "Milliondollarrhyme", "streck": 4, "odds_p": 4},
        {"nr": 8, "name": "Admiral As", "streck": 6, "odds_p": 7},
        {"nr": 9, "name": "Ecurie D.", "streck": 3, "odds_p": 3},
        {"nr": 10, "name": "Mister Hercules", "streck": 5, "odds_p": 5},
    ],
    6: [
        {"nr": 1, "name": "Bedazzled Sox", "streck": 46, "odds_p": 52},
        {"nr": 2, "name": "Baron Tilly", "streck": 18, "odds_p": 17},
        {"nr": 3, "name": "A Fair Day", "streck": 22, "odds_p": 20},
        {"nr": 4, "name": "Hustle Rain", "streck": 6, "odds_p": 7},
        {"nr": 5, "name": "Expo Wise As", "streck": 5, "odds_p": 6},
        {"nr": 6, "name": "Crown", "streck": 4, "odds_p": 4},
        {"nr": 7, "name": "Dana Ek", "streck": 3, "odds_p": 3},
        {"nr": 8, "name": "Bengan", "streck": 2, "odds_p": 2},
    ],
    7: [
        {"nr": 1, "name": "Borups Victory", "streck": 41, "odds_p": 46},
        {"nr": 2, "name": "Hail Mary", "streck": 19, "odds_p": 18},
        {"nr": 3, "name": "Francesco Zet", "streck": 72, "odds_p": 59},
        {"nr": 4, "name": "San Moteur", "streck": 14, "odds_p": 17},
        {"nr": 5, "name": "Önas Prince", "streck": 9, "odds_p": 11},
        {"nr": 6, "name": "Kentucky River", "streck": 4, "odds_p": 5},
        {"nr": 7, "name": "Power", "streck": 3, "odds_p": 3},
        {"nr": 8, "name": "Don Fanucci Zet", "streck": 6, "odds_p": 7},
        {"nr": 9, "name": "High On Pepper", "streck": 5, "odds_p": 6},
        {"nr": 10, "name": "Mellby Imperial", "streck": 2, "odds_p": 2},
    ],
    8: [
        {"nr": 1, "name": "Dancer Brodde", "streck": 33, "odds_p": 38},
        {"nr": 2, "name": "Thereisnolimit", "streck": 27, "odds_p": 25},
        {"nr": 3, "name": "Gamin Jaba", "streck": 18, "odds_p": 19},
        {"nr": 4, "name": "Imperatur Am", "streck": 11, "odds_p": 12},
        {"nr": 5, "name": "Combat Fighter", "streck": 6, "odds_p": 7},
        {"nr": 6, "name": "Nugget Zon", "streck": 5, "odds_p": 5},
    ]
}

def auto_build_trav_picks(num_avd, max_budget, radpris, scratches):
    """Bygger automatiskt kupong enligt EV+ & >70%-spärren inom budget."""
    picks = {}
    fall_warnings = {}

    for avd in range(1, num_avd + 1):
        horses = [h for h in TRAV_RACES[avd] if h["nr"] not in scratches.get(avd, set())]
        for h in horses:
            h["ev"] = h["odds_p"] - h["streck"]
            h["score"] = h["odds_p"] * 0.65 + h["ev"] * 1.45

        over70 = [h for h in horses if h["streck"] >= 70 and h["ev"] < 0]
        if over70:
            fav = over70[0]
            fall_warnings[avd] = f"⚠️ >70% FÄLL-LÄGE: {fav['nr']} {fav['name']} ({fav['streck']}% streck vs {fav['odds_p']}% oddschans)"
            candidates = [h for h in horses if h["nr"] != fav["nr"]]
            candidates.sort(key=lambda x: x["score"], reverse=True)
            picks[avd] = sorted([h["nr"] for h in candidates[:3]])
        else:
            horses_sorted = sorted(horses, key=lambda x: x["score"], reverse=True)
            top = horses_sorted[0]
            if top["odds_p"] >= 45 and top["ev"] >= 4:
                picks[avd] = [top["nr"]]
            else:
                picks[avd] = sorted([h["nr"] for h in horses_sorted[:2]])

    def calc_rows(p_dict):
        r = 1
        for k in range(1, num_avd + 1):
            r *= max(1, len(p_dict[k]))
        return r

    while calc_rows(picks) * radpris > max_budget:
        multi_avds = [a for a in range(1, num_avd + 1) if len(picks[a]) > 1]
        if not multi_avds:
            break
        target_avd = max(multi_avds, key=lambda a: (len(picks[a]), 0 if a in fall_warnings else 1))
        horses = [h for h in TRAV_RACES[target_avd] if h["nr"] in picks[target_avd]]
        horses.sort(key=lambda x: x["odds_p"] + (x["odds_p"] - x["streck"]), reverse=True)
        picks[target_avd] = sorted([h["nr"] for h in horses[:-1]])

    return picks, fall_warnings

# ==============================================================================
# 4. SPORTDATA & ENHETLIG EV+ / GAMBLING CHAIN MOTOR
# ==============================================================================
OPEN_ROUNDS = {
    "Stryktipset · Lör 5 dec (Omg 4982 · 17 Mkr Jackpot)": {
        "game_type": "Stryktipset",
        "rows": 13,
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
            {"nr": 11, "match": "Stoke – QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 38, "ox": 28, "o2": 34},
            {"nr": 12, "match": "Wolves – Southampton", "s1": 54, "sx": 26, "s2": 20, "o1": 53, "ox": 24, "o2": 23},
            {"nr": 13, "match": "Peterborough – Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38},
        ]
    },
    "Europatipset · Sön 6 dec (Omg 2419 · 4 Mkr Jackpot)": {
        "game_type": "Europatipset",
        "rows": 13,
        "matches": [
            {"nr": 1, "match": "Liverpool – Fulham", "s1": 76, "sx": 14, "s2": 10, "o1": 68, "ox": 18, "o2": 14},
            {"nr": 2, "match": "Arsenal – Everton", "s1": 72, "sx": 17, "s2": 11, "o1": 73, "ox": 16, "o2": 11},
            {"nr": 3, "match": "Tottenham – Chelsea", "s1": 38, "sx": 26, "s2": 36, "o1": 35, "ox": 27, "o2": 38},
            {"nr": 4, "match": "Inter – Parma", "s1": 78, "sx": 14, "s2": 8, "o1": 71, "ox": 18, "o2": 11},
            {"nr": 5, "match": "Atalanta – Milan", "s1": 44, "sx": 27, "s2": 29, "o1": 47, "ox": 26, "o2": 27},
            {"nr": 6, "match": "Real Madrid – Girona", "s1": 73, "sx": 16, "s2": 11, "o1": 66, "ox": 19, "o2": 15},
            {"nr": 7, "match": "Betis – Barcelona", "s1": 22, "sx": 24, "s2": 54, "o1": 26, "ox": 25, "o2": 49},
            {"nr": 8, "match": "Leverkusen – St. Pauli", "s1": 79, "sx": 13, "s2": 8, "o1": 75, "ox": 15, "o2": 10},
            {"nr": 9, "match": "Bayern – Heidenheim", "s1": 84, "sx": 10, "s2": 6, "o1": 85, "ox": 10, "o2": 5},
            {"nr": 10, "match": "Marseille – Lille", "s1": 46, "sx": 28, "s2": 26, "o1": 43, "ox": 28, "o2": 29},
            {"nr": 11, "match": "Lyon – Angers", "s1": 64, "sx": 21, "s2": 15, "o1": 67, "ox": 19, "o2": 14},
            {"nr": 12, "match": "Ajax – Utrecht", "s1": 61, "sx": 22, "s2": 17, "o1": 56, "ox": 24, "o2": 20},
            {"nr": 13, "match": "Feyenoord – Waalwijk", "s1": 77, "sx": 14, "s2": 9, "o1": 78, "ox": 14, "o2": 8},
        ]
    },
    "Topptipset · Fre 4 dec (Kväll · 250 000 kr Extra)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": 1, "match": "Inter – Parma", "s1": 78, "sx": 14, "s2": 8, "o1": 71, "ox": 18, "o2": 11},
            {"nr": 2, "match": "Atalanta – Milan", "s1": 44, "sx": 27, "s2": 29, "o1": 48, "ox": 26, "o2": 26},
            {"nr": 3, "match": "Celta Vigo – Mallorca", "s1": 49, "sx": 28, "s2": 23, "o1": 45, "ox": 29, "o2": 26},
            {"nr": 4, "match": "Stuttgart – Union Berlin", "s1": 58, "sx": 23, "s2": 19, "o1": 62, "ox": 21, "o2": 17},
            {"nr": 5, "match": "Lille – Brest", "s1": 61, "sx": 22, "s2": 17, "o1": 55, "ox": 24, "o2": 21},
            {"nr": 6, "match": "Auxerre – PSG", "s1": 11, "sx": 16, "s2": 73, "o1": 14, "ox": 18, "o2": 68},
            {"nr": 7, "match": "Burnley – Middlesbrough", "s1": 47, "sx": 28, "s2": 25, "o1": 44, "ox": 28, "o2": 28},
            {"nr": 8, "match": "Braga – Estoril", "s1": 71, "sx": 18, "s2": 11, "o1": 72, "ox": 17, "o2": 11},
        ]
    },
    "Topptipset · Lör 5 dec (Premier League & Championship)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": 1, "match": "Brentford – Man City", "s1": 32, "sx": 26, "s2": 42, "o1": 28, "ox": 24, "o2": 48},
            {"nr": 2, "match": "Man United – Coventry", "s1": 58, "sx": 23, "s2": 19, "o1": 63, "ox": 20, "o2": 17},
            {"nr": 3, "match": "Aston Villa – Crystal Palace", "s1": 67, "sx": 19, "s2": 14, "o1": 59, "ox": 22, "o2": 19},
            {"nr": 4, "match": "Leeds – Ipswich", "s1": 74, "sx": 15, "s2": 11, "o1": 66, "ox": 20, "o2": 14},
            {"nr": 5, "match": "Nottingham – Brighton", "s1": 34, "sx": 27, "s2": 39, "o1": 34, "ox": 27, "o2": 39},
            {"nr": 6, "match": "Bournemouth – Hull", "s1": 68, "sx": 18, "s2": 14, "o1": 69, "ox": 18, "o2": 13},
            {"nr": 7, "match": "Stoke – QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 38, "ox": 28, "o2": 34},
            {"nr": 8, "match": "Peterborough – Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38},
        ]
    }
}

def compute_exact_rf_percentages(chosen_signs, odds_map, ev_map):
    """Beräknar exakta entalsprocentsatser (t.ex. 41-42-17%) som alltid summerar till 100%."""
    if len(chosen_signs) == 1:
        s = chosen_signs[0]
        return {"1": 100 if s == "1" else 0, "X": 100 if s == "X" else 0, "2": 100 if s == "2" else 0}

    weights = {}
    for s in chosen_signs:
        w = max(8.0, float(odds_map[s]) + float(ev_map[s]) * 1.35)
        weights[s] = w

    tot_w = sum(weights.values())
    raw_pcts = {s: (weights[s] / tot_w) * 100.0 for s in chosen_signs}
    int_pcts = {s: int(np.floor(raw_pcts[s])) for s in chosen_signs}
    remainder = 100 - sum(int_pcts.values())

    by_frac = sorted(chosen_signs, key=lambda s: raw_pcts[s] - int_pcts[s], reverse=True)
    for i in range(remainder):
        int_pcts[by_frac[i % len(by_frac)]] += 1

    return {
        "1": int_pcts.get("1", 0),
        "X": int_pcts.get("X", 0),
        "2": int_pcts.get("2", 0),
    }

def generate_sport_system(matches, target_rows, min_utg, max_utg, game_type):
    """Enhetlig EV+ & Gambling Chain (>70%-spärr) sportbyggare."""
    plan = []
    all_sign_sets = []

    for m in matches:
        streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
        odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
        evs = {s: odds[s] - streck[s] for s in ["1", "X", "2"]}

        sorted_by_score = sorted(["1", "X", "2"], key=lambda s: (evs[s] * 1.45 + odds[s] * 0.65), reverse=True)
        best_ev_sign = max(["1", "X", "2"], key=lambda s: evs[s])

        over70_fav = [s for s in ["1", "X", "2"] if streck[s] >= 70 and evs[s] < 0]
        status_flag = "OK"

        if over70_fav:
            fav_s = over70_fav[0]
            status_flag = f"⚠️ >70% FÄLL-LÄGE ({fav_s} {streck[fav_s]}%)"
            other_two = [s for s in ["1", "X", "2"] if s != fav_s]
            best_other = max(other_two, key=lambda s: evs[s])
            chosen = [s for s in ["1", "X", "2"] if s in [fav_s, best_other]]
            utg = best_other
        elif odds[sorted_by_score[0]] >= 62 and evs[sorted_by_score[0]] >= 0:
            chosen = [sorted_by_score[0]]
            utg = sorted_by_score[0]
        elif evs[sorted_by_score[2]] <= -6:
            chosen = [s for s in ["1", "X", "2"] if s != sorted_by_score[2]]
            utg = best_ev_sign if best_ev_sign in chosen else sorted_by_score[0]
        else:
            chosen = ["1", "X", "2"]
            utg = best_ev_sign

        rf = compute_exact_rf_percentages(chosen, odds, evs)

        plan.append({
            "nr": m["nr"],
            "match": m["match"],
            "streck": streck,
            "odds": odds,
            "evs": evs,
            "best_ev": f"{best_ev_sign} ({evs[best_ev_sign]:+d}%)",
            "status": status_flag,
            "chosen": chosen,
            "utg": utg,
            "rf": rf
        })
        all_sign_sets.append(chosen)

    all_combos = list(itertools.product(*all_sign_sets))
    utg_list = [row["utg"] for row in plan]

    valid_rows = [
        combo for combo in all_combos
        if min_utg <= sum(1 for idx, sign in enumerate(combo) if sign == utg_list[idx]) <= max_utg
    ]
    if not valid_rows:
        valid_rows = all_combos

    if len(valid_rows) > target_rows:
        step = len(valid_rows) / target_rows
        selected_rows = [valid_rows[int(i * step)] for i in range(target_rows)]
    else:
        selected_rows = valid_rows

    txt_lines = [game_type] + ["E," + ",".join(r) for r in selected_rows]
    txt_content = "\n".join(txt_lines)

    return plan, txt_content, len(selected_rows)

# ==============================================================================
# 5. SIDHUVUD & FLIKAR
# ==============================================================================
st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
st.caption("Enhetlig analysmotor: 7-stegs EV+ kombinerat med >70 %-favoritspärr & kedjeeffekt")

tabs = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "🏒 Daily 5 & Big 9 · Singel EV+",
    "📊 Mina Spel & Resultat"
])

# ------------------------------------------------------------------------------
# FLIK 1: TÄVLINGSKALENDER
# ------------------------------------------------------------------------------
with tabs[0]:
    st.subheader("📅 Tävlingskalender")
    c1, c2 = st.columns(2)
    today_str = datetime.now().strftime("%Y-%m-%d")
    tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    with c1:
        st.markdown(f"<div class='card'><h4>🔥 I dag ({today_str})</h4><p>V64 Xpress · Topptipset Kväll · Daily 5 NHL</p></div>", unsafe_allow_html=True)
        if st.button("Välj I dag i Travbyggaren", key="btn_today"):
            st.session_state.trav_date = today_str
            st.success(f"Datum satt till {today_str} i Travbyggaren!")

    with c2:
        st.markdown(f"<div class='card'><h4>⭐ I morgon ({tomorrow_str})</h4><p>V75 Jackpot · Stryktipset 17 Mkr Jackpot · Big 9</p></div>", unsafe_allow_html=True)
        if st.button("Välj I morgon i Travbyggaren", key="btn_tomorrow"):
            st.session_state.trav_date = tomorrow_str
            st.success(f"Datum satt till {tomorrow_str} i Travbyggaren!")

# ------------------------------------------------------------------------------
# FLIK 2: TRAV & KUPONGBYGGARE (KOMPLETT STARTFÄLTSKUPONG 1–15 PER AVDELNING)
# ------------------------------------------------------------------------------
with tabs[1]:
    st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")

    ct1, ct2, ct3 = st.columns([2, 1, 1])
    with ct1:
        trav_pool = st.selectbox("Spelform", ["V75", "V86", "V64", "GS75", "V4", "V5"])
    with ct2:
        max_insats = st.number_input("Max insats kr", min_value=24, max_value=25000, value=384, step=24)
    with ct3:
        st.write("")
        st.write("")
        reset_trav = st.button("⚙️ Bygg / Återställ EV+-system", type="primary", key="build_trav_btn")

    num_avd = 8 if trav_pool == "V86" else (7 if trav_pool in ["V75", "GS75"] else (6 if trav_pool == "V64" else (5 if trav_pool == "V5" else 4)))
    radpris = 0.50 if trav_pool in ["V75", "GS75"] else (0.25 if trav_pool == "V86" else 1.00)

    with st.expander("🚫 Hantera strykningar (röda överstrukna brickor)"):
        sc_cols = st.columns(min(4, num_avd))
        for avd in range(1, num_avd + 1):
            with sc_cols[(avd - 1) % len(sc_cols)]:
                all_nrs = [h["nr"] for h in TRAV_RACES[avd]]
                sc = st.multiselect(
                    f"Avd {avd} strukna",
                    options=all_nrs,
                    default=list(st.session_state.trav_scratches.get(avd, set())),
                    key=f"sc_multi_{avd}"
                )
                st.session_state.trav_scratches[avd] = set(sc)

    auto_picks, fall_warnings = auto_build_trav_picks(num_avd, max_insats, radpris, st.session_state.trav_scratches)

    key_sig = f"{trav_pool}_{num_avd}_{max_insats}"
    if reset_trav or st.session_state.get("last_trav_sig") != key_sig:
        st.session_state.trav_manual_picks = {avd: set(auto_picks[avd]) for avd in range(1, num_avd + 1)}
        st.session_state.last_trav_sig = key_sig

    total_trav_rows = 1
    for avd in range(1, num_avd + 1):
        valid_picks = st.session_state.trav_manual_picks.get(avd, set()) - st.session_state.trav_scratches.get(avd, set())
        if not valid_picks:
            valid_picks = set(auto_picks[avd])
            st.session_state.trav_manual_picks[avd] = valid_picks
        total_trav_rows *= len(valid_picks)

    total_trav_cost = total_trav_rows * radpris

    m1, m2, m3 = st.columns(3)
    m1.metric("Antal rader", f"{total_trav_rows} rader")
    m2.metric("Kupongkostnad", f"{total_trav_cost:.2f} kr")
    m3.metric("Kvar till maxbudget", f"{max_insats - total_trav_cost:+.2f} kr")

    st.caption("Klicka på valfri hästbricka (1–15) för att lägga till eller ta bort häst på kupongen. Gröna brickor = med på kupongen · Röda = strukna.")

    for avd in range(1, num_avd + 1):
        horses = TRAV_RACES[avd]
        sc_set = st.session_state.trav_scratches.get(avd, set())
        picked_set = st.session_state.trav_manual_picks.get(avd, set())

        header_txt = f"**Avd {avd}** ({len(picked_set)} streck: {', '.join(str(x) for x in sorted(picked_set))})"
        if avd in fall_warnings:
            st.markdown(f"{header_txt} &nbsp; <span class='warn-pill'>{fall_warnings[avd]}</span>", unsafe_allow_html=True)
        else:
            st.markdown(header_txt)

        cols = st.columns(15)
        for idx in range(15):
            nr = idx + 1
            with cols[idx]:
                horse_obj = next((h for h in horses if h["nr"] == nr), None)
                if horse_obj is None:
                    st.button("—", key=f"empty_{avd}_{nr}", disabled=True, use_container_width=True)
                elif nr in sc_set:
                    st.button(f"🚫{nr}", key=f"scr_{avd}_{nr}", disabled=True, help=f"{nr} {horse_obj['name']} (Struken)", use_container_width=True)
                else:
                    is_picked = nr in picked_set
                    ev_val = horse_obj["odds_p"] - horse_obj["streck"]
                    btn_type = "primary" if is_picked else "secondary"
                    if st.button(
                        f"{nr}",
                        key=f"pick_{avd}_{nr}",
                        type=btn_type,
                        help=f"Nr {nr} {horse_obj['name']} | Streck: {horse_obj['streck']}% | Odds: {horse_obj['odds_p']}% | EV: {ev_val:+d}%",
                        use_container_width=True
                    ):
                        if is_picked and len(picked_set) > 1:
                            picked_set.remove(nr)
                        elif not is_picked:
                            picked_set.add(nr)
                        st.session_state.trav_manual_picks[avd] = picked_set
                        st.rerun()

        picked_names = [f"**{h['nr']} {h['name']}** ({h['streck']}% | EV {h['odds_p']-h['streck']:+d}%)" for h in horses if h["nr"] in picked_set]
        st.caption(" · ".join(picked_names))
        st.divider()

    if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_bet"):
        st.session_state.submitted_bets.append({
            "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Spelform": f"{trav_pool} ({st.session_state.trav_date})",
            "Typ": "Trav",
            "Rader": total_trav_rows,
            "Insats (kr)": round(total_trav_cost, 2),
            "Vinst (kr)": 0.0,
            "Status": "Inlämnad"
        })
        save_bets(st.session_state.submitted_bets)
        st.success("✅ Travkupongen har sparats under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ------------------------------------------------------------------------------
with tabs[2]:
    st.subheader("⚽ Stryktipset · Europatipset · Topptipset")

    cs1, cs2, cs3 = st.columns([2, 2, 1])
    with cs1:
        selected_round_name = st.selectbox("Välj omgång", list(OPEN_ROUNDS.keys()))

    round_data = OPEN_ROUNDS[selected_round_name]
    game_type = round_data["game_type"]
    total_matches = round_data["rows"]
    is_topptipset = (game_type == "Topptipset")

    if is_topptipset:
        available_systems = [
            "Matematiskt system",
            "R-4-0-9 (8)",
            "R-3-0-24 (8)",
            "U-4-0-16 (8)",
            "U-3-0-24 (8)"
        ]
    else:
        available_systems = [
            "Reducera Fritt (192 rader - Tillsammansmall)",
            "Reducera Fritt (Anpassat radantal)",
            "R-4-4-144 (12)",
            "R-3-3-96 (12)",
            "R-4-3-72 (12)",
            "R-3-2-48 (12)",
            "U-4-4-144 (12)",
            "U-3-3-96 (12)",
            "U-4-2-48 (12)",
            "Matematiskt system"
        ]

    with cs2:
        selected_system = st.selectbox("Spelsätt / Reducering", available_systems)
    with cs3:
        if "192 rader" in selected_system:
            target_rows = 192
            st.number_input("Rader", value=192, disabled=True)
        else:
            default_r = 64 if is_topptipset else 192
            target_rows = st.number_input("Rader", min_value=1, max_value=5000, value=default_r, step=8)

    if is_topptipset:
        st.info("ℹ️ **Topptipset:** Svenska Spel saknar *Reducera Fritt* på Topptipset. Kupongen visar därför **Oddschans %** i rutorna och **UTG** för U-system / Jokersystemet `.txt`-export.")

    cu1, cu2, cu3 = st.columns([1, 1, 2])
    with cu1:
        min_utg = st.number_input("Min antal UTG som måste sitta", min_value=0, max_value=total_matches, value=max(3, total_matches // 3))
    with cu2:
        max_utg = st.number_input("Max antal UTG som får sitta", min_value=0, max_value=total_matches, value=max(4, total_matches - 2))
    with cu3:
        st.write("")
        st.write("")
        build_sport_clicked = st.button("⚙️ Bygg system", type="primary", key="build_sport_btn")

    sport_sig = f"{selected_round_name}_{selected_system}_{target_rows}_{min_utg}_{max_utg}"
    if build_sport_clicked or st.session_state.get("last_sport_sig") != sport_sig:
        plan, txt_export, actual_rows = generate_sport_system(
            round_data["matches"],
            int(target_rows),
            int(min_utg),
            int(max_utg),
            game_type
        )
        st.session_state.built_sport_system = {
            "round_name": selected_round_name,
            "game_type": game_type,
            "system_type": selected_system,
            "is_topptipset": is_topptipset,
            "plan": plan,
            "txt": txt_export,
            "rows": actual_rows,
            "cost": float(actual_rows)
        }
        st.session_state.last_sport_sig = sport_sig

    sp = st.session_state.built_sport_system
    if sp is not None:
        st.markdown(f"### 📋 {sp['round_name']} · **{sp['rows']} rader ({sp['cost']:.0f} kr)**")

        h1, h2, h3, h4, h5 = st.columns([2.6, 1.5, 2.7, 1.1, 1.3])
        h1.markdown("**Match**")
        h2.markdown("**Streck vs Odds**")
        h3.markdown("**Kupong (1 · X · 2 med %)**" if not sp["is_topptipset"] else "**Kupong (1 · X · 2 med Oddschans)**")
        h4.markdown("**UTG**")
        h5.markdown("**Bästa EV+**")

        for row in sp["plan"]:
            c_m, c_so, c_1x2, c_utg, c_ev = st.columns([2.6, 1.5, 2.7, 1.1, 1.3])
            with c_m:
                warn_html = f" <span class='warn-pill'>{row['status']}</span>" if row["status"] != "OK" else ""
                st.markdown(f"**{row['nr']}. {row['match']}**{warn_html}", unsafe_allow_html=True)
            with c_so:
                st.caption(f"S: {row['streck']['1']}-{row['streck']['X']}-{row['streck']['2']}%  \nO: {row['odds']['1']}-{row['odds']['X']}-{row['odds']['2']}%")
            with c_1x2:
                boxes_html = ""
                for s in ["1", "X", "2"]:
                    pct_val = row["odds"][s] if sp["is_topptipset"] else row["rf"][s]
                    cls = "sign-box-on" if s in row["chosen"] else "sign-box-off"
                    boxes_html += f"<span class='{cls}'>{s} · {pct_val}%</span> "
                st.markdown(boxes_html, unsafe_allow_html=True)
            with c_utg:
                st.markdown(f"<span class='utg-box'>UTG: {row['utg']}</span>", unsafe_allow_html=True)
            with c_ev:
                st.markdown(f"<span class='ok-pill'>{row['best_ev']}</span>", unsafe_allow_html=True)

        st.divider()
        cex1, cex2 = st.columns(2)
        with cex1:
            st.download_button(
                label=f"📥 Ladda ner .txt-fil för Jokersystemet / Ombud ({sp['rows']} rader)",
                data=sp["txt"],
                file_name=f"{sp['game_type'].lower()}_{sp['rows']}rader.txt",
                mime="text/plain"
            )
        with cex2:
            if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_bet"):
                st.session_state.submitted_bets.append({
                    "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Spelform": f"{sp['round_name']} ({sp['system_type']})",
                    "Typ": "Sport",
                    "Rader": sp["rows"],
                    "Insats (kr)": sp["cost"],
                    "Vinst (kr)": 0.0,
                    "Status": "Inlämnad"
                })
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Kupongen har sparats under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 4: DAILY 5 & BIG 9 · SINGEL EV+
# ------------------------------------------------------------------------------
with tabs[3]:
    st.subheader("🏒 Daily 5 & Big 9 · Skärmdumpsanalys & EV+-kalkylator")
    st.info("**Skärpt Daily 5-regel:** I NHL med 5,5-lina undviker vi rena `U 5.5`-lås på favoriter (på grund av mål i tom kasse) och kombinerar alltid skrällar mot >65–70 %-favoriter med rätt mållina (`2U` / `1U` vid målvaktsduell, `2Ö` / `1Ö` vid kontringschock).")

    col_d1, col_d2 = st.columns([1.2, 1])
    with col_d1:
        uploaded_img = st.file_uploader("Ladda upp skärmdump på kupong (PNG / JPG)", type=["png", "jpg", "jpeg"])
        if uploaded_img is not None:
            st.image(uploaded_img, caption="Uppladdad kupong", use_container_width=True)

    with col_d2:
        st.markdown("#### 🎯 EV+ & Kelly-kalkylator (Singel / Dubbel / Daily 5)")
        bankroll = st.number_input("Spelkassa (kr)", min_value=500, max_value=500000, value=10000, step=500)
        offered_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.15, step=0.05)
        true_prob = st.slider("Din bedömda vinstchans (%)", min_value=5, max_value=95, value=52)

        implied_prob = 100.0 / offered_odds
        ev_pct = true_prob - implied_prob
        edge_decimal = (offered_odds * (true_prob / 100.0)) - 1.0
        kelly_quarter = max(0.0, (edge_decimal / (offered_odds - 1.0)) * 0.25)
        rec_stake = round(bankroll * kelly_quarter, 0)

        if offered_odds < 1.65 and ev_pct < 4.0:
            st.error(f"⛔ **Spärrad lågoddsare ({offered_odds:.2f}):** Under oddsgolvet 1.65 utan minst +4 % EV (nuvarande EV: {ev_pct:+.1f} %).")
        elif ev_pct > 0:
            st.success(f"✅ **Spelvärt EV+: {ev_pct:+.1f} %** (Marknadschans {implied_prob:.1f} % vs Din chans {true_prob} %)")
            st.metric("Rekommenderad insats (Kvarts-Kelly)", f"{rec_stake:.0f} kr")
        else:
            st.warning(f"⚠️ **Negativt spelvärde ({ev_pct:+.1f} %):** Avstå spel.")

# ------------------------------------------------------------------------------
# FLIK 5: MINA SPEL & RESULTAT
# ------------------------------------------------------------------------------
with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat")
    st.caption("Visar enbart kuponger där du tryckt på ✅ Markera som inlämnad.")

    if len(st.session_state.submitted_bets) == 0:
        st.info("Inga inlämnade kuponger registrerade ännu.")
    else:
        df_bets = pd.DataFrame(st.session_state.submitted_bets)
        edited_df = st.data_editor(
            df_bets,
            use_container_width=True,
            num_rows="dynamic",
            key="bets_editor"
        )
        if st.button("💾 Spara uppdaterade resultat / vinster"):
            st.session_state.submitted_bets = edited_df.to_dict("records")
            save_bets(st.session_state.submitted_bets)
            st.success("Resultat sparade!")

        tot_insats = edited_df["Insats (kr)"].sum()
        tot_vinst = edited_df["Vinst (kr)"].sum()
        netto = tot_vinst - tot_insats

        k1, k2, k3 = st.columns(3)
        k1.metric("Total Insats", f"{tot_insats:,.0f} kr")
        k2.metric("Total Vinst", f"{tot_vinst:,.0f} kr")
        k3.metric("Summa (Netto)", f"{netto:+,.0f} kr", delta=f"{netto:+,.0f} kr")
