import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
from datetime import datetime, timedelta

# ==============================================================================
# 1. KONFIGURATION & NORDISK DESIGN (#f7f6f2, #166534, #0f172a)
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
        padding: 16px 20px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        margin-bottom: 12px;
    }
    .sign-active {
        display: inline-block;
        background-color: #166534;
        color: #ffffff;
        font-weight: 700;
        padding: 6px 10px;
        border-radius: 6px;
        margin-right: 4px;
        min-width: 68px;
        text-align: center;
        font-size: 0.88rem;
    }
    .sign-inactive {
        display: inline-block;
        background-color: #f1f5f9;
        color: #64748b;
        font-weight: 500;
        padding: 6px 10px;
        border-radius: 6px;
        margin-right: 4px;
        min-width: 68px;
        text-align: center;
        border: 1px solid #e2e8f0;
        font-size: 0.88rem;
    }
    .utg-box {
        display: inline-block;
        background-color: #dcfce7;
        color: #14532d;
        border: 1.5px solid #16a34a;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 6px;
        text-align: center;
        min-width: 74px;
        font-size: 0.9rem;
    }
    .warn-70 {
        background-color: #fef2f2;
        color: #b91c1c;
        border: 1px solid #fecaca;
        padding: 2px 8px;
        border-radius: 5px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-left: 6px;
    }
    .rank-pill-a {
        background-color: #166534;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.8rem;
        margin-right: 3px;
    }
    .rank-pill-b {
        background-color: #0284c7;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.8rem;
        margin-right: 3px;
    }
    .rank-pill-c {
        background-color: #64748b;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.8rem;
        margin-right: 3px;
    }
    .pt-pill-1 {
        background-color: #dcfce7;
        color: #166534;
        border: 1px solid #86efac;
        padding: 2px 6px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 3px;
    }
    .pt-pill-2 {
        background-color: #fef9c3;
        color: #854d0e;
        border: 1px solid #fde047;
        padding: 2px 6px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 3px;
    }
    .pt-pill-3 {
        background-color: #fee2e2;
        color: #991b1b;
        border: 1px solid #fca5a5;
        padding: 2px 6px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 3px;
    }
    div.stButton > button[kind="primary"] {
        background-color: #166534 !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 700 !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #14532d !important;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. PERSISTENT LAGRING & SESSION STATE
# ==============================================================================
SAVE_FILE = "mina_spel_resultat.json"

def load_bets():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bets(bets_list):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(bets_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "submitted_bets" not in st.session_state:
    st.session_state.submitted_bets = load_bets()
if "trav_date" not in st.session_state:
    st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
if "trav_selected" not in st.session_state:
    st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = {}

# ==============================================================================
# 3. DATA & ANALYSMOTOR (7-STEGS EV+ & GAMBLING CHAIN MED >70%-SPÄRR)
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
            {"nr": i, "match": f"Europamatch {i}", "s1": 45 + (i % 15), "sx": 27, "s2": 28 - (i % 15), "o1": 43 + (i % 12), "ox": 28, "o2": 29 - (i % 12)}
            for i in range(1, 14)
        ]
    },
    "Topptipset · Fre 4 dec (Kväll · 250 000 kr Extra)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": i, "match": f"Toppmatch Fredag {i}", "s1": 42 + (i % 14), "sx": 28, "s2": 30 - (i % 14), "o1": 46 + (i % 10), "ox": 27, "o2": 27 - (i % 10)}
            for i in range(1, 9)
        ]
    },
    "Topptipset · Lör 5 dec (Premier League & Championship)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": i, "match": f"Toppmatch Lördag {i}", "s1": 52 + (i % 18), "sx": 24, "s2": 24 - (i % 18), "o1": 48 + (i % 14), "ox": 26, "o2": 26 - (i % 14)}
            for i in range(1, 9)
        ]
    }
}

SPORT_SYSTEM_SPECS = {
    "Reducera Fritt (192 rader · Tillsammansmall)": {"target": 192, "hel": 5, "halv": 5, "is_rf": True, "has_utg": True},
    "Reducera Fritt (Anpassat radantal)": {"target": None, "hel": 5, "halv": 5, "is_rf": True, "has_utg": True},
    "R-4-4-144 (12)": {"target": 144, "hel": 4, "halv": 4, "is_rf": False, "has_utg": False},
    "R-3-3-96 (12)": {"target": 96, "hel": 3, "halv": 3, "is_rf": False, "has_utg": False},
    "R-4-3-72 (12)": {"target": 72, "hel": 4, "halv": 3, "is_rf": False, "has_utg": False},
    "R-3-2-48 (12)": {"target": 48, "hel": 3, "halv": 2, "is_rf": False, "has_utg": False},
    "R-4-2-48 (12)": {"target": 48, "hel": 4, "halv": 2, "is_rf": False, "has_utg": False},
    "R-3-0-24 (12)": {"target": 24, "hel": 3, "halv": 0, "is_rf": False, "has_utg": False},
    "U-4-4-144 (12)": {"target": 144, "hel": 4, "halv": 4, "is_rf": False, "has_utg": True},
    "U-3-3-96 (12)": {"target": 96, "hel": 3, "halv": 3, "is_rf": False, "has_utg": True},
    "U-4-2-48 (12)": {"target": 48, "hel": 4, "halv": 2, "is_rf": False, "has_utg": True},
    "U-3-0-24 (12)": {"target": 24, "hel": 3, "halv": 0, "is_rf": False, "has_utg": True},
    "Matematiskt system": {"target": None, "hel": 3, "halv": 4, "is_rf": False, "has_utg": False},
}

def exact_percentages(weights_dict, active_signs):
    """Beräknar exakta entalsprocentsatser (t.ex. 41-42-17) som alltid summerar till 100%."""
    raw = {s: (max(8.0, float(weights_dict[s])) if s in active_signs else 0.0) for s in ["1", "X", "2"]}
    total = sum(raw.values())
    if total == 0:
        return {"1": 100, "X": 0, "2": 0}
    exact = {s: (raw[s] / total) * 100.0 for s in ["1", "X", "2"]}
    floored = {s: int(np.floor(exact[s])) for s in ["1", "X", "2"]}
    remainder = 100 - sum(floored.values())
    order = sorted([s for s in active_signs], key=lambda s: exact[s] - floored[s], reverse=True)
    for i in range(remainder):
        floored[order[i % len(order)]] += 1
    return floored

def build_payout_distribution(rows_list, matches):
    """Bygger utdelningsprognos och oddsfördelning över 8 intervall (likt Reduceraspel)."""
    buckets = ["0 - 5k", "5k - 15k", "15k - 50k", "50k - 100k", "100k - 250k", "250k - 500k", "500k - 1m", "1m+"]
    edges = [0, 5000, 15000, 50000, 100000, 250000, 500000, 1000000, float("inf")]
    payout_counts = {b: 0 for b in buckets}
    odds_counts = {b: 0 for b in buckets}

    for r in rows_list:
        p_streck = 1.0
        p_odds = 1.0
        for idx, sign in enumerate(r):
            m = matches[idx]
            sp = max(0.03, m[f"s{sign.lower()}"] / 100.0)
            op = max(0.03, m[f"o{sign.lower()}"] / 100.0)
            p_streck *= sp
            p_odds *= op
        est_payout = min(15000000.0, (0.65 / p_streck) * 0.42)
        est_odds_val = min(15000000.0, (0.65 / p_odds) * 0.42)
        for i in range(len(buckets)):
            if edges[i] <= est_payout < edges[i + 1]:
                payout_counts[buckets[i]] += 1
            if edges[i] <= est_odds_val < edges[i + 1]:
                odds_counts[buckets[i]] += 1

    n = max(1, len(rows_list))
    df_dist = pd.DataFrame({
        "Intervall": buckets,
        "Odds (%)": [round(odds_counts[b] / n * 100, 1) for b in buckets],
        "Utdelning (%)": [round(payout_counts[b] / n * 100, 1) for b in buckets],
    }).set_index("Intervall")
    return df_dist

def generate_sport_system(matches, system_name, target_rows, min_utg, max_utg, game_type, payout_min, payout_max):
    """Bygger komplett system med enhetlig 7-stegs EV+ & Gambling Chain (>70%-spärr)."""
    spec = SPORT_SYSTEM_SPECS[system_name]
    n_matches = len(matches)
    n_hel = min(spec["hel"], n_matches)
    n_halv = min(spec["halv"], n_matches - n_hel)

    match_analyses = []
    for m in matches:
        ev = {s: m[f"o{s.lower()}"] - m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        odds_p = {s: m[f"o{s.lower()}"] for s in ["1", "X", "2"]}
        streck_p = {s: m[f"s{s.lower()}"] for s in ["1", "X", "2"]}

        top_streck_sign = max(["1", "X", "2"], key=lambda s: streck_p[s])
        is_70_trap = (streck_p[top_streck_sign] >= 70 and ev[top_streck_sign] < 0)

        best_sign = max(["1", "X", "2"], key=lambda s: odds_p[s] + ev[s] * 1.5)
        if is_70_trap:
            spike_score = -999
        else:
            spike_score = odds_p[best_sign] + ev[best_sign] * 2.0

        best_ev_sign = max(["1", "X", "2"], key=lambda s: ev[s])
        val_ratio = round(odds_p[best_ev_sign] / max(1, streck_p[best_ev_sign]), 2)

        match_analyses.append({
            "m": m,
            "ev": ev,
            "odds_p": odds_p,
            "streck_p": streck_p,
            "top_streck_sign": top_streck_sign,
            "is_70_trap": is_70_trap,
            "spike_score": spike_score,
            "best_ev_sign": best_ev_sign,
            "val_ratio": val_ratio,
        })

    ranked_for_spike = sorted(range(n_matches), key=lambda idx: match_analyses[idx]["spike_score"], reverse=True)
    n_spik = max(0, n_matches - n_hel - n_halv)
    spik_indices = set(ranked_for_spike[:n_spik])
    remaining = [idx for idx in ranked_for_spike if idx not in spik_indices]
    halv_indices = set(remaining[:n_halv])

    plan = []
    all_sign_sets = []
    for idx, item in enumerate(match_analyses):
        m = item["m"]
        ev = item["ev"]
        odds_p = item["odds_p"]
        streck_p = item["streck_p"]
        best_ev_sign = item["best_ev_sign"]

        if idx in spik_indices:
            spik_s = max(["1", "X", "2"], key=lambda s: odds_p[s] + ev[s] * 1.5)
            chosen = [spik_s]
        elif idx in halv_indices:
            if item["is_70_trap"]:
                trap_s = item["top_streck_sign"]
                other_best = max([s for s in ["1", "X", "2"] if s != trap_s], key=lambda s: ev[s] + odds_p[s] * 0.4)
                chosen = [s for s in ["1", "X", "2"] if s in [trap_s, other_best]]
            else:
                top2 = sorted(["1", "X", "2"], key=lambda s: odds_p[s] + ev[s] * 1.6, reverse=True)[:2]
                chosen = [s for s in ["1", "X", "2"] if s in top2]
        else:
            chosen = ["1", "X", "2"]

        # Utgångar (UTG) ska alltid vara 1 eller 2 tecken (aldrig 1X2)
        if len(chosen) == 1:
            utg_list = chosen
        elif len(chosen) == 2:
            if item["is_70_trap"]:
                non_trap = [s for s in chosen if s != item["top_streck_sign"]]
                utg_list = non_trap if non_trap else [chosen[0]]
            else:
                utg_list = [best_ev_sign] if best_ev_sign in chosen else [chosen[0]]
        else:
            sorted_ev = sorted(["1", "X", "2"], key=lambda s: ev[s], reverse=True)
            if ev[sorted_ev[1]] >= 3:
                utg_list = [s for s in ["1", "X", "2"] if s in sorted_ev[:2]]
            else:
                utg_list = [sorted_ev[0]]

        utg_str = "".join(utg_list)
        rf_weights = {s: max(10, odds_p[s] + ev[s] * 1.8) for s in ["1", "X", "2"]}
        rf_pct = exact_percentages(rf_weights, chosen)

        plan.append({
            "nr": m["nr"],
            "match": m["match"],
            "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%",
            "chosen": chosen,
            "utg": utg_str,
            "utg_list": utg_list,
            "rf": rf_pct,
            "best_ev": f"{best_ev_sign} ({ev[best_ev_sign]:+d}%)",
            "best_ev_val": ev[best_ev_sign],
            "worst_ev_sign": min(["1", "X", "2"], key=lambda s: ev[s]),
            "worst_ev_val": min(ev.values()),
            "min_odds": round(100.0 / max(1, max(odds_p.values())), 2),
            "val_ratio": item["val_ratio"],
            "is_70_trap": item["is_70_trap"],
            "trap_label": f">{streck_p[item['top_streck_sign']]}% FÄLL-LÄGE ({item['top_streck_sign']} {streck_p[item['top_streck_sign']]}%)" if item["is_70_trap"] else ""
        })
        all_sign_sets.append(chosen)

    base_combos = list(itertools.product(*all_sign_sets))
    base_row_count = len(base_combos)

    if spec["has_utg"]:
        utg_filtered = []
        for combo in base_combos:
            hits = sum(1 for i, s in enumerate(combo) if s in plan[i]["utg_list"])
            if min_utg <= hits <= max_utg:
                utg_filtered.append(combo)
        if not utg_filtered:
            utg_filtered = base_combos
    else:
        utg_filtered = base_combos

    payout_filtered = []
    for combo in utg_filtered:
        p_streck = 1.0
        for i, s in enumerate(combo):
            p_streck *= max(0.03, matches[i][f"s{s.lower()}"] / 100.0)
        est_pay = (0.65 / p_streck) * 0.42
        if payout_min <= est_pay <= payout_max:
            payout_filtered.append(combo)
    if not payout_filtered:
        payout_filtered = utg_filtered

    desired = spec["target"] if spec["target"] is not None else target_rows
    if len(payout_filtered) > desired:
        step = len(payout_filtered) / desired
        final_rows = [payout_filtered[int(i * step)] for i in range(desired)]
    else:
        final_rows = payout_filtered

    txt_lines = [game_type] + ["E," + ",".join(r) for r in final_rows]
    txt_content = "\n".join(txt_lines)
    df_dist = build_payout_distribution(final_rows, matches)

    return plan, txt_content, base_row_count, len(final_rows), df_dist

# ==============================================================================
# 4. DATA & MOTOR FÖR TRAV (A-B-C-RANK + POÄNG 1-3 P + KUPONG 1-15)
# ==============================================================================
TRAV_RACES = {
    "V75": [
        {"avd": 1, "dist": "2140m Auto · Gulddivisionen", "horses": [
            (1, "Global Dubhe", 44, 49, "A", 1), (4, "Castor The Star", 28, 26, "A", 2),
            (7, "Mellby Jinx", 16, 15, "B", 2), (2, "Click Bait", 6, 5, "B", 3),
            (5, "Beartime", 4, 3, "C", 3), (3, "Phoenix Photo", 2, 2, "C", 3)
        ]},
        {"avd": 2, "dist": "2140m Volt · Klass I", "horses": [
            (3, "Stens Rubin", 73, 58, "A", 1), (5, "Eldorado B.", 12, 18, "A", 1),
            (8, "Underground Artist", 9, 14, "B", 2), (1, "Dajanov", 6, 10, "B", 2),
            (4, "Kaxig In", 3, 2, "C", 3), (9, "Global Etalon", 2, 2, "C", 3)
        ]},
        {"avd": 3, "dist": "1640m Auto · Silverdivisionen", "horses": [
            (2, "Hightrack", 36, 42, "A", 1), (6, "Decision Maker", 34, 31, "A", 2),
            (10, "Great Skills", 20, 18, "B", 2), (1, "Lozano di Quattro", 5, 5, "B", 3),
            (4, "Four Guys Dream", 3, 2, "C", 3), (7, "Aetos Kronos", 2, 2, "C", 3)
        ]},
        {"avd": 4, "dist": "2140m Volt · Kallblodsdivisionen", "horses": [
            (4, "Månlykke A.M.", 52, 57, "A", 1), (2, "Stjärnblomster", 24, 22, "A", 2),
            (9, "Bäcklös Uriel", 14, 13, "B", 2), (6, "Grisle Odin G.L.", 6, 5, "B", 3),
            (1, "Tekno Jerven", 4, 3, "C", 3)
        ]},
        {"avd": 5, "dist": "2640m Auto · Bronsdivisionen", "horses": [
            (1, "Savastano", 31, 36, "A", 1), (5, "Chapuy", 29, 28, "A", 2),
            (8, "Souvenir d'Inverne", 22, 21, "B", 2), (3, "Eolo Wise As", 10, 9, "B", 3),
            (11, "King Of Everything", 8, 6, "C", 3)
        ]},
        {"avd": 6, "dist": "2140m Auto · Diamantstoet", "horses": [
            (6, "Joviality", 71, 59, "A", 1), (2, "Felicia Zet", 14, 19, "A", 1),
            (9, "Clarissa", 9, 14, "B", 2), (4, "Queen Belina", 4, 5, "B", 3),
            (7, "Aurelia Express", 2, 3, "C", 3)
        ]},
        {"avd": 7, "dist": "2140m Auto · Klass II", "horses": [
            (3, "Competivo", 48, 54, "A", 1), (7, "Global Fighter", 23, 21, "A", 2),
            (1, "Natorp Bo", 16, 15, "B", 2), (5, "Ready Tonight", 8, 6, "B", 3),
            (10, "Swish The Cash", 5, 4, "C", 3)
        ]},
    ]
}

def get_trav_races(pool_name):
    if pool_name == "V75":
        return TRAV_RACES["V75"]
    n_avd = 8 if pool_name == "V86" else (6 if pool_name == "V64" else (4 if pool_name == "V4" else 5))
    return [TRAV_RACES["V75"][i % 7] for i in range(n_avd)]

# ==============================================================================
# 5. HUVUDRUBRIK & FLIKAR
# ==============================================================================
st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
st.caption("Enhetlig analysmotor: 7-stegs EV+ + Gambling Chain (>70 %-spärr) · Marknadsodds mot streckprocent")

tabs = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "🏒 Daily 5 · Big 9 · Singel EV+",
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
        if st.button("Välj I dag i Travbyggaren", key="cal_today"):
            st.session_state.trav_date = today_str
            st.success(f"Datum satt till {today_str} i Travbyggaren!")

    with c2:
        st.markdown(f"<div class='card'><h4>⭐ I morgon ({tomorrow_str})</h4><p>V75 Jackpot · Stryktipset 17 Mkr Jackpot · Big 9</p></div>", unsafe_allow_html=True)
        if st.button("Välj I morgon i Travbyggaren", key="cal_tomorrow"):
            st.session_state.trav_date = tomorrow_str
            st.success(f"Datum satt till {tomorrow_str} i Travbyggaren!")

# ------------------------------------------------------------------------------
# FLIK 2: TRAV & KUPONGBYGGARE (A-B-C-RANK + POÄNG 1-3 P + KUPONG + PROGNOS)
# ------------------------------------------------------------------------------
with tabs[1]:
    st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")

    ct1, ct2, ct3, ct4 = st.columns([1.4, 1.3, 1.3, 1.2])
    with ct1:
        trav_pool = st.selectbox("Spelform", ["V75", "V86", "V64", "GS75", "V5", "V4"], key="trav_pool_sel")
    with ct2:
        radpris = 0.50 if trav_pool in ["V75", "GS75"] else (0.25 if trav_pool == "V86" else 1.00)
        max_insats = st.number_input("Max insats (kr)", min_value=24, max_value=25000, value=384, step=24, key="trav_budget")
    with ct3:
        min_pts = st.number_input("Min poängsumma (1–3p)", min_value=4, max_value=24, value=8)
        max_pts = st.number_input("Max poängsumma (1–3p)", min_value=4, max_value=24, value=12)
    with ct4:
        st.write("")
        build_trav = st.button("⚙️ Bygg system", type="primary", key="build_trav_btn")

    races = get_trav_races(trav_pool)
    pool_key = f"{trav_pool}_{st.session_state.trav_date}"

    if pool_key not in st.session_state.trav_selected or build_trav:
        sel_map = {}
        scr_map = {}
        budget_rows = int(max_insats // radpris)
        for idx, r in enumerate(races):
            horses = r["horses"]
            top_h = horses[0]
            is_trap = (top_h[2] >= 70 and (top_h[3] - top_h[2]) < 0)
            if is_trap:
                picks = [h[0] for h in horses[1:4]]
            elif (top_h[3] - top_h[2]) >= 4 and top_h[2] >= 40:
                picks = [top_h[0]]
            else:
                picks = [h[0] for h in horses[:2]]
            sel_map[idx + 1] = sorted(picks)
            scr_map[idx + 1] = []

        while np.prod([max(1, len(v)) for v in sel_map.values()]) > budget_rows:
            longest_avd = max(sel_map.keys(), key=lambda k: len(sel_map[k]))
            if len(sel_map[longest_avd]) <= 1:
                break
            sel_map[longest_avd] = sel_map[longest_avd][:-1]

        st.session_state.trav_selected[pool_key] = sel_map
        st.session_state.trav_scratched[pool_key] = scr_map

    sel_map = st.session_state.trav_selected[pool_key]
    scr_map = st.session_state.trav_scratched[pool_key]

    avd_lists = [sel_map[i + 1] if sel_map[i + 1] else [races[i]["horses"][0][0]] for i in range(len(races))]
    pts_lookup = [{h[0]: (1 if h_i == 0 else h[5]) for h_i, h in enumerate(r["horses"])} for r in races]
    all_trav_combos = list(itertools.product(*avd_lists))
    base_trav_rows = len(all_trav_combos)

    valid_trav_combos = [
        c for c in all_trav_combos
        if min_pts <= sum(pts_lookup[i].get(h_nr, 2) for i, h_nr in enumerate(c)) <= max_pts
    ]
    if not valid_trav_combos:
        valid_trav_combos = all_trav_combos

    final_trav_rows = len(valid_trav_combos)
    total_trav_cost = round(final_trav_rows * radpris, 2)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Grundrader", f"{base_trav_rows} rader")
    m2.metric("Efter poängvillkor (1–3p)", f"{final_trav_rows} rader")
    m3.metric("Kupongkostnad", f"{total_trav_cost:.2f} kr")
    m4.metric("Kvar till maxbudget", f"{max_insats - total_trav_cost:+.2f} kr")

    st.caption("Klicka på valfri hästbricka (1–15) för att lägga till eller ta bort häst. Gröna brickor = med på kupongen · Röda = strukna.")

    for idx, r in enumerate(races):
        avd_nr = idx + 1
        horses = r["horses"]
        top_h = horses[0]
        is_trap = (top_h[2] >= 70 and (top_h[3] - top_h[2]) < 0)
        trap_html = f"<span class='warn-70'>⚠️ >70% FÄLL-LÄGE: {top_h[0]} {top_h[1]} ({top_h[2]}% streck vs {top_h[3]}% odds)</span>" if is_trap else ""

        rank_a = [f"{h[0]}" for h in horses if h[4] == "A"]
        rank_b = [f"{h[0]}" for h in horses if h[4] == "B"]
        rank_c = [f"{h[0]}" for h in horses if h[4] == "C"]

        pts_html_parts = []
        for h_idx, h in enumerate(horses):
            pt_val = 1 if h_idx == 0 else h[5]
            pts_html_parts.append(f"<span class='pt-pill-{pt_val}'>#{h[0]} ({pt_val}p)</span>")

        st.markdown(f"""
        <div class='card'>
            <div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;'>
                <div><strong>Avd {avd_nr}</strong> · <span style='color:#475569;'>{r['dist']}</span> · <strong>Uttagna: {sel_map[avd_nr]}</strong> {trap_html}</div>
                <div>
                    <span class='rank-pill-a'>A: {', '.join(rank_a)}</span>
                    <span class='rank-pill-b'>B: {', '.join(rank_b)}</span>
                    <span class='rank-pill-c'>C: {', '.join(rank_c)}</span>
                </div>
            </div>
            <div style='margin-top:6px; font-size:0.84rem;'>
                <strong>Poängrad (1–3p · 1:a häst alltid 1p):</strong> {''.join(pts_html_parts)}
            </div>
        </div>
        """, unsafe_allow_html=True)

        btn_cols = st.columns(15)
        for h_num in range(1, 16):
            with btn_cols[h_num - 1]:
                is_sel = h_num in sel_map[avd_nr]
                is_scr = h_num in scr_map[avd_nr]
                label = f"̶{h_num}̶" if is_scr else f"{h_num}"
                btn_type = "primary" if is_sel else "secondary"
                if st.button(label, key=f"tr_{pool_key}_{avd_nr}_{h_num}", type=btn_type, use_container_width=True):
                    if not is_scr:
                        if is_sel:
                            sel_map[avd_nr].remove(h_num)
                        else:
                            sel_map[avd_nr] = sorted(sel_map[avd_nr] + [h_num])
                        st.rerun()

        info_txt = " · ".join([
            f"#{h[0]} {h[1]} (Streck {h[2]}% | Odds {h[3]}% | EV {h[3]-h[2]:+d}% | {1 if i==0 else h[5]}p)"
            for i, h in enumerate(horses)
        ])
        st.caption(info_txt)

    if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_btn"):
        st.session_state.submitted_bets.append({
            "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Spelform": f"{trav_pool} ({st.session_state.trav_date})",
            "Typ": "Trav",
            "Rader": final_trav_rows,
            "Insats (kr)": total_trav_cost,
            "Vinst (kr)": 0.0,
            "Status": "Inlämnad"
        })
        save_bets(st.session_state.submitted_bets)
        st.success("✅ Travspelet är markerat som inlämnat och sparat i Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ------------------------------------------------------------------------------
with tabs[2]:
    st.subheader("⚽ Stryktipset · Europatipset · Topptipset")

    cs1, cs2, cs3, cs4 = st.columns([2.2, 1.8, 1.1, 1.1])
    with cs1:
        selected_round_name = st.selectbox("Välj omgång", list(OPEN_ROUNDS.keys()), key="sport_round_sel")
    round_data = OPEN_ROUNDS[selected_round_name]
    game_type = round_data["game_type"]
    n_matches = round_data["rows"]

    available_systems = [
        s for s in SPORT_SYSTEM_SPECS.keys()
        if not (game_type == "Topptipset" and "Reducera Fritt" in s)
    ]

    with cs2:
        selected_system = st.selectbox("Spelsätt / Reducering", available_systems, key="sport_sys_sel")

    spec = SPORT_SYSTEM_SPECS[selected_system]
    n_hel_preview = min(spec["hel"], n_matches)
    n_halv_preview = min(spec["halv"], n_matches - n_hel_preview)
    preview_base_rows = (3 ** n_hel_preview) * (2 ** n_halv_preview)

    with cs3:
        budget_kr = st.number_input("Spelbudget (kr)", min_value=1, max_value=10000, value=192 if game_type != "Topptipset" else 48, step=16, key="sport_budget_kr")
    with cs4:
        calc_target_rows = spec["target"] if spec["target"] is not None else int(budget_kr)
        st.metric("Grundrader → Mål", f"{preview_base_rows} → {calc_target_rows}")

    col_u1, col_u2, col_u3, col_u4, col_u5 = st.columns([1.1, 1.1, 1.2, 1.2, 1.2])
    if spec["has_utg"]:
        with col_u1:
            min_utg = st.number_input("Min antal UTG", min_value=0, max_value=n_matches, value=max(2, n_matches // 3), key="sport_min_utg")
        with col_u2:
            max_utg = st.number_input("Max antal UTG", min_value=0, max_value=n_matches, value=n_matches - 2, key="sport_max_utg")
    else:
        min_utg, max_utg = 0, n_matches
        with col_u1:
            st.caption("UTG används ej i R-/Matematiskt system")

    with col_u3:
        payout_min = st.number_input("Min utdelning (kr)", min_value=0, max_value=5000000, value=15000, step=5000, key="sport_pay_min")
    with col_u4:
        payout_max = st.number_input("Max utdelning (kr)", min_value=1000, max_value=20000000, value=10000000, step=100000, key="sport_pay_max")
    with col_u5:
        st.write("")
        st.button("⚙️ Bygg system", type="primary", key="build_sport_btn")

    plan, txt_export, base_rows, actual_rows, df_dist = generate_sport_system(
        round_data["matches"],
        selected_system,
        calc_target_rows,
        int(min_utg),
        int(max_utg),
        game_type,
        float(payout_min),
        float(payout_max)
    )

    st.markdown(f"### 📋 {selected_round_name} · **{selected_system}**")
    st.caption(f"Grundrader (matematisk ram): **{base_rows} rader** · Efter reducering & villkor: **{actual_rows} rader ({actual_rows} kr)**")

    with st.expander("📊 Utdelningsprognos & Oddsfördelning (staplar)", expanded=True):
        st.bar_chart(df_dist, color=["#10b981", "#f97316"], height=230)

    with st.expander("🔍 Analys & Info · Oddsfavoriter · Bäst & Sämst streckvärde", expanded=True):
        show_val_dots = st.toggle("Visa värdeindikator på kupongen (1.10+ grön · 0.95–1.09 gul · <0.85 röd)", value=True)
        ai1, ai2, ai3 = st.columns(3)
        by_odds = sorted(plan, key=lambda x: x["min_odds"])[:3]
        by_best_ev = sorted(plan, key=lambda x: x["best_ev_val"], reverse=True)[:3]
        by_worst_ev = sorted(plan, key=lambda x: x["worst_ev_val"])[:3]

        with ai1:
            st.markdown("**Största oddsfavoriterna**")
            for item in by_odds:
                st.write(f"#{item['nr']} {item['match']} — **{item['min_odds']:.2f}**")
        with ai2:
            st.markdown("**Bäst streckvärde (EV+)**")
            for item in by_best_ev:
                st.write(f"#{item['nr']} {item['match']} — **+{item['best_ev_val']}%**")
        with ai3:
            st.markdown("**Sämst streckvärde (Fäll-läge)**")
            for item in by_worst_ev:
                st.write(f"#{item['nr']} {item['match']} — **{item['worst_ev_val']}%**")

    h1, h2, h3, h4, h5 = st.columns([2.6, 1.4, 2.5, 1.0, 1.1])
    h1.markdown("**Match**")
    h2.markdown("**Streck vs Odds**")
    h3.markdown("**Kupong (1 · X · 2 med exakta %)**" if spec["is_rf"] else "**Kupong (1 · X · 2)**")
    h4.markdown("**UTG (1–2 tkn)**" if spec["has_utg"] else "**Värde**")
    h5.markdown("**Bästa EV+**")

    for row in plan:
        c1, c2, c3, c4, c5 = st.columns([2.6, 1.4, 2.5, 1.0, 1.1])
        val_dot = ""
        if show_val_dots:
            if row["val_ratio"] >= 1.10:
                val_dot = "🟢 "
            elif row["val_ratio"] >= 0.95:
                val_dot = "🟡 "
            elif row["val_ratio"] >= 0.85:
                val_dot = "🟠 "
            else:
                val_dot = "🔴 "

        trap_badge = f"<span class='warn-70'>⚠️ {row['trap_label']}</span>" if row["is_70_trap"] else ""
        c1.markdown(f"{val_dot}**{row['nr']}. {row['match']}** {trap_badge}", unsafe_allow_html=True)
        c2.caption(f"S: {row['streck_str']}  \nO: {row['odds_str']}")

        pills_html = ""
        for s in ["1", "X", "2"]:
            cls = "sign-active" if s in row["chosen"] else "sign-inactive"
            lbl = f"{s} · {row['rf'][s]}%" if spec["is_rf"] else f"{s}"
            pills_html += f"<span class='{cls}'>{lbl}</span>"
        c3.markdown(pills_html, unsafe_allow_html=True)

        if spec["has_utg"]:
            c4.markdown(f"<span class='utg-box'>UTG: {row['utg']}</span>", unsafe_allow_html=True)
        else:
            c4.caption(f"Kvot: {row['val_ratio']:.2f}")

        c5.markdown(f"**{row['best_ev']}**")

    st.divider()
    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(
            label=f"📥 Ladda ner .txt-fil för Jokersystemet / Ombud ({actual_rows} rader)",
            data=txt_export,
            file_name=f"{game_type.lower()}_{actual_rows}rader.txt",
            mime="text/plain"
        )
    with ex2:
        if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_btn"):
            st.session_state.submitted_bets.append({
                "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Spelform": f"{selected_round_name} ({selected_system})",
                "Typ": "Sport",
                "Rader": actual_rows,
                "Insats (kr)": float(actual_rows),
                "Vinst (kr)": 0.0,
                "Status": "Inlämnad"
            })
            save_bets(st.session_state.submitted_bets)
            st.success("✅ Kupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 4: DAILY 5 · BIG 9 · SINGEL EV+
# ------------------------------------------------------------------------------
with tabs[3]:
    st.subheader("🏒 Daily 5 · Big 9 · Singel & Dubbel EV+")
    st.info("**Skärpt NHL- & Gambling Chain-regel:** Lås aldrig NHL enbart på U 5.5 (p.g.a. Empty Net-mål), och fäll/gardera överstreckade >65–70 %-favoriter med motdrag (t.ex. 2U / 1U).")

    cd1, cd2 = st.columns([1.2, 1.3])
    with cd1:
        st.markdown("#### 📸 Analysera skärmdump (Daily 5 / Big 9)")
        up_img = st.file_uploader("Ladda upp kupongbild (PNG / JPG)", type=["png", "jpg", "jpeg"])
        if up_img is not None:
            st.image(up_img, caption="Uppladdad kupong", use_container_width=True)

    with cd2:
        st.markdown("#### 🎯 EV+- & Kelly-insatskalkylator (Enskilda spel)")
        match_lbl = st.text_input("Match / Spelobjekt", value="Columbus Blue Jackets ML (borta mot Carolina)")
        bookie_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.85, step=0.05)
        true_prob_pct = st.slider("Din bedömda vinstchans (%)", min_value=5, max_value=95, value=40)
        bankroll = st.number_input("Spelkassa (kr)", min_value=100, max_value=500000, value=5000, step=100)

        implied_pct = round(100.0 / bookie_odds, 1)
        ev_pct = round(true_prob_pct - implied_pct, 1)
        b = bookie_odds - 1.0
        p = true_prob_pct / 100.0
        q = 1.0 - p
        kelly_full = max(0.0, (b * p - q) / b)
        kelly_quarter = round(kelly_full * 0.25 * bankroll, 0)

        if bookie_odds < 1.65 and ev_pct < 4.0:
            st.error(f"⛔ Oddsgolvspärr: Oddset ({bookie_odds:.2f}) är under 1.65 utan minst +4 % EV (EV: {ev_pct:+.1f} %).")
        elif ev_pct <= 0:
            st.warning(f"⚠️ Inget spelvärde: Marknaden kräver {implied_pct} %, du har {true_prob_pct} % (EV: {ev_pct:+.1f} %).")
        else:
            st.success(f"✅ Spelvärde hittat! EV: **{ev_pct:+.1f} %** · Rekommenderad insats (1/4 Kelly): **{kelly_quarter:.0f} kr**")
            if st.button("✅ Markera enskilt spel som inlämnat", type="primary", key="submit_single_btn"):
                st.session_state.submitted_bets.append({
                    "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Spelform": f"Singel EV+: {match_lbl} @ {bookie_odds:.2f}",
                    "Typ": "Enskilt spel",
                    "Rader": 1,
                    "Insats (kr)": float(kelly_quarter),
                    "Vinst (kr)": 0.0,
                    "Status": "Inlämnad"
                })
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Spelet loggat i Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 5: MINA SPEL & RESULTAT
# ------------------------------------------------------------------------------
with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat")
    st.caption("Visar endast kuponger och spel där du klickat på ✅ Markera som inlämnad.")

    if not st.session_state.submitted_bets:
        st.info("Inga inlämnade spel registrerade ännu.")
    else:
        df_bets = pd.DataFrame(st.session_state.submitted_bets)
        edited_df = st.data_editor(
            df_bets,
            use_container_width=True,
            num_rows="dynamic",
            key="bets_editor_main"
        )
        st.session_state.submitted_bets = edited_df.to_dict("records")
        save_bets(st.session_state.submitted_bets)

        tot_insats = edited_df["Insats (kr)"].sum()
        tot_vinst = edited_df["Vinst (kr)"].sum()
        netto = tot_vinst - tot_insats

        c_m1, c_m2, c_m3 = st.columns(3)
        c_m1.metric("Total Insats", f"{tot_insats:,.0f} kr")
        c_m2.metric("Total Vinst", f"{tot_vinst:,.0f} kr")
        c_m3.metric("Summa (Netto)", f"{netto:+,.0f} kr", delta=f"{netto:+,.0f} kr")
