import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
import re
import requests
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Spel-AI Pro | EV+ & Gambling Chain",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #f7f6f2; color: #0f172a; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; background-color: #efede6; padding: 6px; border-radius: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: #ffffff; color: #0f172a; border-radius: 8px; padding: 8px 16px; font-weight: 600; border: 1px solid #cbd5e1; }
    .stTabs [aria-selected="true"] { background-color: #166534 !important; color: #ffffff !important; border-color: #166534 !important; }
    .card { background-color: #ffffff; padding: 16px 20px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04); margin-bottom: 12px; }
    .sign-active { display: inline-block; background-color: #166534; color: #ffffff; font-weight: 700; padding: 6px 10px; border-radius: 6px; margin-right: 4px; min-width: 68px; text-align: center; font-size: 0.88rem; }
    .sign-inactive { display: inline-block; background-color: #f1f5f9; color: #64748b; font-weight: 500; padding: 6px 10px; border-radius: 6px; margin-right: 4px; min-width: 68px; text-align: center; border: 1px solid #e2e8f0; font-size: 0.88rem; }
    .utg-box { display: inline-block; background-color: #dcfce7; color: #14532d; border: 1.5px solid #16a34a; font-weight: 800; padding: 5px 10px; border-radius: 6px; text-align: center; min-width: 105px; font-size: 0.84rem; }
    .warn-70 { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; padding: 2px 8px; border-radius: 5px; font-size: 0.78rem; font-weight: 700; margin-left: 6px; }
    .live-pill { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; display: inline-block; margin-bottom: 8px; }
    .fallback-pill { background-color: #fef9c3; color: #854d0e; border: 1px solid #fde047; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; display: inline-block; margin-bottom: 8px; }
    .rank-pill-a { background-color: #166534; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; margin-right: 3px; }
    .rank-pill-b { background-color: #0284c7; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; margin-right: 3px; }
    .rank-pill-c { background-color: #64748b; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; margin-right: 3px; }
    .pt-pill-1 { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    .pt-pill-2 { background-color: #fef9c3; color: #854d0e; border: 1px solid #fde047; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    .pt-pill-3 { background-color: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    div.stButton > button[kind="primary"] { background-color: #166534 !important; color: #ffffff !important; border: none !important; font-weight: 700 !important; }
    div.stButton > button[kind="primary"]:hover { background-color: #14532d !important; color: #ffffff !important; }
</style>
""", unsafe_allow_html=True)

SAVE_FILE = "mina_spel_resultat.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "application/json", "Referer": "https://atg.se"}
PROXIES = {
    "http": "http://webshare.io",
    "https": "http://webshare.io"
}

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
    st.session_state.trav_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
if "trav_selected" not in st.session_state:
    st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = {}

@st.cache_data(ttl=300)
def fetch_atg_games(date_str):
    available = {}
    live_ok = False
    atg_base = "https://atg.se"

    def parse_game_id(gtype, gid):
        gr = requests.get(f"{atg_base}/games/{gid}", headers=HEADERS, proxies=PROXIES, timeout=15)
        if gr.status_code != 200:
            return None
        races = []
        for idx, race in enumerate(gr.json().get("races", []), start=1):
            starts_raw = []
            scratched_nrs = []
            for s in race.get("starts", []):
                nr = int(s.get("number", 0))
                hname = s.get("horse", {}).get("name", f"Häst {nr}")
                if bool(s.get("scratched", False)):
                    scratched_nrs.append(nr)
                pools = s.get("pools", {})
                g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
                dist = int(round((g_pool.get("betDistribution", 0) or 0) / 100.0))
                v_odds = (pools.get("vinnare", {}).get("odds", 0) or 0) / 100.0
                odds_p = int(round(min(85, max(1, (82.0 / v_odds) if v_odds > 1.0 else dist))))
                starts_raw.append((nr, hname, max(1, dist), max(1, odds_p), round(v_odds, 2)))
            starts_raw.sort(key=lambda x: x[3], reverse=True)
            horses_fmt = []
            for r_i, (nr, hname, dist, odds_p, v_odds) in enumerate(starts_raw):
                ev = odds_p - dist
                rk = "A" if r_i < 2 else ("B" if r_i < 4 else "C")
                pt = 1 if r_i == 0 else (1 if ev >= 4 else (2 if r_i < 4 else 3))
                horses_fmt.append((nr, hname, dist, odds_p, rk, pt, v_odds))
            if horses_fmt:
                races.append({"avd": idx, "dist": race.get("name", f"Avd {idx}"), "horses": horses_fmt, "scratched": scratched_nrs})
        return races if races else None

    try:
        r = requests.get(f"{atg_base}/calendar/day/{date_str}", headers=HEADERS, proxies=PROXIES, timeout=15)
        if r.status_code == 200:
            games = r.json().get("games", {})
            for gtype in ["V75", "V85", "V86", "V64", "GS75", "V5", "V4"]:
                for g in games.get(gtype, []):
                    gid = g.get("id")
                    if gid:
                        races = parse_game_id(gtype, gid)
                        if races:
                            available[f"{gtype} · {gid}"] = {"type": gtype, "races": races}
                            live_ok = True
    except Exception:
        pass

    for gtype in ["V75", "V86", "V64", "GS75"]:
        if not any(v["type"] == gtype for v in available.values()):
            try:
                pr = requests.get(f"{atg_base}/products/{gtype}", headers=HEADERS, proxies=PROXIES, timeout=12)
                if pr.status_code == 200:
                    pdata = pr.json()
                    cand_ids = [g.get("id") for g in pdata.get("upcoming", []) if g.get("id")]
                    if not cand_ids:
                        cand_ids = [g.get("id") for g in pdata.get("results", [])[:1] if g.get("id")]
                    for gid in cand_ids[:1]:
                        races = parse_game_id(gtype, gid)
                        if races:
                            available[f"{gtype} · {gid}"] = {"type": gtype, "races": races}
                            live_ok = True
            except Exception:
                pass
    fallback_v75 = [
        {"avd": 1, "dist": "2140m Auto · Gulddivisionen", "scratched": [], "horses": [
            (1, "Global Dubhe", 44, 49, "A", 1, 1.75), (4, "Castor The Star", 28, 26, "A", 2, 3.30),
            (7, "Mellby Jinx", 16, 15, "B", 2, 5.80), (2, "Click Bait", 6, 5, "B", 3, 14.0),
            (5, "Beartime", 4, 3, "C", 3, 21.0), (3, "Phoenix Photo", 2, 2, "C", 3, 35.0)
        ]},
        {"avd": 2, "dist": "2140m Volt · Klass I", "scratched": [], "horses": [
            (3, "Stens Rubin", 73, 58, "A", 1, 1.48), (5, "Eldorado B.", 12, 18, "A", 1, 4.80),
            (8, "Underground Artist", 9, 14, "B", 2, 6.20), (1, "Dajanov", 6, 10, "B", 2, 8.90),
            (4, "Kaxig In", 3, 2, "C", 3, 28.0), (9, "Global Etalon", 2, 2, "C", 3, 32.0)
        ]},
        {"avd": 3, "dist": "1640m Auto · Silverdivisionen", "scratched": [], "horses": [
            (2, "Hightrack", 36, 42, "A", 1, 2.05), (6, "Decision Maker", 34, 31, "A", 2, 2.80),
            (10, "Great Skills", 20, 18, "B", 2, 4.90), (1, "Lozano di Quattro", 5, 5, "B", 3, 15.0),
            (4, "Four Guys Dream", 3, 2, "C", 3, 29.0), (7, "Aetos Kronos", 2, 2, "C", 3, 34.0)
        ]},
        {"avd": 4, "dist": "2140m Volt · Kallblodsdivisionen", "scratched": [], "horses": [
            (4, "Månlykke A.M.", 52, 57, "A", 1, 1.52), (2, "Stjärnblomster", 24, 22, "A", 2, 3.90),
            (9, "Bäcklös Uriel", 14, 13, "B", 2, 6.70), (6, "Grisle Odin G.L.", 6, 5, "B", 3, 14.5),
            (1, "Tekno Jerven", 4, 3, "C", 3, 22.0)
        ]},
        {"avd": 5, "dist": "2640m Auto · Bronsdivisionen", "scratched": [], "horses": [
            (1, "Savastano", 31, 36, "A", 1, 2.35), (5, "Chapuy", 29, 28, "A", 2, 3.10),
            (8, "Souvenir d'Inverne", 22, 21, "B", 2, 4.10), (3, "Eolo Wise As", 10, 9, "B", 3, 9.80),
            (11, "King Of Everything", 8, 6, "C", 3, 13.5)
        ]},
        {"avd": 6, "dist": "2140m Auto · Diamantstoet", "scratched": [], "horses": [
            (6, "Joviality", 71, 59, "A", 1, 1.45), (2, "Felicia Zet", 14, 19, "A", 1, 4.50),
            (9, "Clarissa", 9, 14, "B", 2, 6.40), (4, "Queen Belina", 4, 5, "B", 3, 16.0),
            (7, "Aurelia Express", 2, 3, "C", 3, 26.0)
        ]},
        {"avd": 7, "dist": "2140m Auto · Klass II", "scratched": [], "horses": [
            (3, "Competivo", 48, 54, "A", 1, 1.62), (7, "Global Fighter", 23, 21, "A", 2, 4.05),
            (1, "Natorp Bo", 16, 15, "B", 2, 5.70), (5, "Ready Tonight", 8, 6, "B", 3, 13.0),
            (10, "Swish The Cash", 5, 4, "C", 3, 19.5)
        ]},
    ]
    for gt, n_avd in [("V75", 7), ("V86", 8), ("V64", 6), ("GS75", 7)]:
        if not any(v["type"] == gt for v in available.values()):
            available[f"{gt} · {date_str} (Omgångsmall)"] = {
                "type": gt,
                "races": [dict(fallback_v75[i % 7], avd=i + 1) for i in range(n_avd)]
            }

    return available, live_ok

@st.cache_data(ttl=300)
def fetch_svs_rounds():
    rounds = {}
    live_ok = False
    for prod, label in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset"), ("topptipsetextra", "Topptipset")]:
        try:
            svs_base = "https://svenskaspel.se"
            url = f"{svs_base}/{prod}/draws"
            r = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=8)
            if r.status_code == 200:
                for d in r.json().get("draws", []):
                    dnum = d.get("drawNumber")
                    comment = d.get("drawComment", "")
                    close_time = d.get("regCloseTime", "")[:16].replace("T", " ")
                    matches = []
                    for ev in d.get("drawEvents", []):
                        nr = ev.get("eventNumber")
                        desc = ev.get("eventDescription", f"Match {nr}")
                        sf = ev.get("svenskaFolket", {})
                        s1 = int(sf.get("one", 34) or 34)
                        sx = int(sf.get("x", 33) or 33)
                        s2 = max(1, 100 - s1 - sx)
                        odds = ev.get("odds", {})
                        try:
                            o1 = float(str(odds.get("one", "2.80")).replace(",", "."))
                            ox = float(str(odds.get("x", "3.30")).replace(",", "."))
                            o2 = float(str(odds.get("two", "2.60")).replace(",", "."))
                            inv = (1 / o1) + (1 / ox) + (1 / o2)
                            p1 = round((1 / o1) / inv * 100)
                            px = round((1 / ox) / inv * 100)
                            p2 = 100 - p1 - px
                        except Exception:
                            p1, px, p2 = s1, sx, s2
                        matches.append({"nr": nr, "match": desc, "s1": s1, "sx": sx, "s2": s2, "o1": p1, "ox": px, "o2": p2})
                    if matches:
                        extra_tag = " [Extra]" if prod == "topptipsetextra" and "extra" not in comment.lower() else ""
                        title = f"{label}{extra_tag} · Omg {dnum} ({close_time}) {comment}".strip()
                        rounds[title] = {"game_type": label, "rows": len(matches), "matches": matches}
                        live_ok = True
        except Exception:
            pass

    if not rounds:
        rounds["Stryktipset · Lör 5 dec (Omg 4982 · 17 Mkr Jackpot)"] = {
            "game_type": "Stryktipset", "rows": 13,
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
        }
        rounds["Europatipset · Sön 6 dec (Omg 2419 · 4 Mkr Jackpot)"] = {
            "game_type": "Europatipset", "rows": 13,
            "matches": [{"nr": i, "match": f"Europamatch {i}", "s1": 45 + (i % 15), "sx": 27, "s2": 28 - (i % 15), "o1": 43 + (i % 12), "ox": 28, "o2": 29 - (i % 12)} for i in range(1, 14)]
        }
        rounds["Topptipset · Fre 4 dec (Kväll · 250 000 kr Extra)"] = {
            "game_type": "Topptipset", "rows": 8,
            "matches": [{"nr": i, "match": f"Toppmatch Fredag {i}", "s1": 42 + (i % 14), "sx": 28, "s2": 30 - (i % 14), "o1": 46 + (i % 10), "ox": 27, "o2": 27 - (i % 10)} for i in range(1, 9)]
        }
        rounds["Topptipset · Lör 5 dec (Premier League & Championship)"] = {
            "game_type": "Topptipset", "rows": 8,
            "matches": [{"nr": i, "match": f"Toppmatch Lördag {i}", "s1": 52 + (i % 18), "sx": 24, "s2": 24 - (i % 18), "o1": 48 + (i % 14), "ox": 26, "o2": 26 - (i % 14)} for i in range(1, 9)]
        }

    return rounds, live_ok

SPORT_SYSTEM_SPECS = {
    "Reducera Fritt · Tillsammans (4-6-3)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Reducera Fritt · Privat (4-6-3)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Reducera Fritt (Anpassat radantal)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "R-4-4-144 (12)": {"target": 144, "hel": 4, "halv": 4, "is_rf": False, "has_utg": False},
    "R-3-3-96 (12)": {"target": 96, "hel": 3, "halv": 3, "is_rf": False, "has_utg": False},
    "R-4-3-72 (12)": {"target": 72, "hel": 4, "halv": 3, "is_rf": False, "has_utg": False},
    "R-3-2-48 (12)": {"target": 48, "hel": 3, "halv": 2, "is_rf": False, "has_utg": False},
    "U-4-4-144 (12)": {"target": 144, "hel": 3, "halv": 6, "is_rf": False, "has_utg": True},
    "U-3-3-96 (12)": {"target": 96, "hel": 3, "halv": 6, "is_rf": False, "has_utg": True},
    "Matematiskt system": {"target": None, "hel": 3, "halv": 4, "is_rf": False, "has_utg": False},
}

def exact_percentages(weights_dict, active_signs):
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
def build_payout_chart(prob_pairs):
    buckets = ["0 - 5k", "5k - 15k", "15k - 50k", "50k - 100k", "100k - 250k", "250k - 500k", "500k - 1m", "1m+"]
    edges = [0, 5000, 15000, 50000, 100000, 250000, 500000, 1000000, float("inf")]
    p_cnt, o_cnt = {b: 0 for b in buckets}, {b: 0 for b in buckets}
    for ps, po in prob_pairs:
        ep = min(15000000.0, (0.65 / max(1e-9, ps)) * 0.42)
        eo = min(15000000.0, (0.65 / max(1e-9, po)) * 0.42)
        for i in range(len(buckets)):
            if edges[i] <= ep < edges[i + 1]:
                p_cnt[buckets[i]] += 1
            if edges[i] <= eo < edges[i + 1]:
                o_cnt[buckets[i]] += 1
    n = max(1, len(prob_pairs))
    return pd.DataFrame({"Intervall": buckets, "Odds (%)": [round(o_cnt[b] / n * 100, 1) for b in buckets], "Utdelning (%)": [round(p_cnt[b] / n * 100, 1) for b in buckets]}).set_index("Intervall")

def generate_sport_system(matches, system_name, target_rows, u1_r, u2_r, u3_r, game_type, pay_min, pay_max):
    spec = SPORT_SYSTEM_SPECS[system_name]
    n_m = len(matches)
    n_hel = min(spec["hel"], n_m)
    n_halv = min(spec["halv"], n_m - n_hel)
    analyses = []
    for m in matches:
        ev = {s: m[f"o{s.lower()}"] - m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        op = {s: m[f"o{s.lower()}"] for s in ["1", "X", "2"]}
        sp = {s: m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        top_s = max(["1", "X", "2"], key=lambda s: sp[s])
        trap = (sp[top_s] >= 70 and ev[top_s] < 0)
        best_s = max(["1", "X", "2"], key=lambda s: op[s] + ev[s] * 1.5)
        score = -999 if trap else (op[best_s] + ev[best_s] * 2.0)
        best_ev_s = max(["1", "X", "2"], key=lambda s: ev[s])
        val_ratio = round(op[best_ev_s] / max(1, sp[best_ev_s]), 2)
        analyses.append({"m": m, "ev": ev, "op": op, "sp": sp, "top_s": top_s, "trap": trap, "score": score, "best_ev_s": best_ev_s, "val_ratio": val_ratio})

    ranked = sorted(range(n_m), key=lambda i: analyses[i]["score"], reverse=True)
    n_spik = max(0, n_m - n_hel - n_halv)
    spik_idx = set(ranked[:n_spik])
    rem = [i for i in ranked if i not in spik_idx]
    halv_idx = set(rem[:n_halv])
    hel_idx = set(rem[n_halv:])

    hel_sorted = sorted(list(hel_idx))
    halv_sorted = sorted(list(halv_idx))
    utg_grp_map = {}
    for g_nr in range(1, 4):
        if g_nr - 1 < len(hel_sorted):
            utg_grp_map[hel_sorted[g_nr - 1]] = f"Utgång {g_nr}"
        for h_i in halv_sorted[(g_nr - 1) * 2: g_nr * 2]:
            utg_grp_map[h_i] = f"Utgång {g_nr}"
    plan, sign_sets = [], []
    for i, item in enumerate(analyses):
        m, ev, op, sp, best_ev_s = item["m"], item["ev"], item["op"], item["sp"], item["best_ev_s"]
        if i in spik_idx:
            chosen = [max(["1", "X", "2"], key=lambda s: op[s] + ev[s] * 1.5)]
        elif i in halv_idx:
            if item["trap"]:
                ts = item["top_s"]
                ob = max([s for s in ["1", "X", "2"] if s != ts], key=lambda s: ev[s] + op[s] * 0.4)
                chosen = [s for s in ["1", "X", "2"] if s in [ts, ob]]
            else:
                t2 = sorted(["1", "X", "2"], key=lambda s: op[s] + ev[s] * 1.6, reverse=True)[:2]
                chosen = [s for s in ["1", "X", "2"] if s in t2]
        else:
            chosen = ["1", "X", "2"]

        if len(chosen) == 1:
            utg_list = chosen
        elif len(chosen) == 2:
            if item["trap"]:
                nt = [s for s in chosen if s != item["top_s"]]
                utg_list = nt if nt else [chosen[0]]
            else:
                utg_list = [best_ev_s] if best_ev_s in chosen else [chosen[0]]
        else:
            sev = sorted(["1", "X", "2"], key=lambda s: ev[s], reverse=True)
            utg_list = [s for s in ["1", "X", "2"] if s in sev[:2]] if ev[sev[1]] >= 3 else [sev[0]]

        rf_pct = exact_percentages({s: max(10, op[s] + ev[s] * 1.8) for s in ["1", "X", "2"]}, chosen)
        plan.append({
            "nr": m["nr"], "match": m["match"], "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%", "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%",
            "chosen": chosen, "utg_group": utg_grp_map.get(i, "–"), "utg": "".join(utg_list), "utg_list": utg_list, "rf": rf_pct,
            "best_ev": f"{best_ev_s} ({ev[best_ev_s]:+d}%)", "best_ev_val": ev[best_ev_s], "worst_ev_val": min(ev.values()),
            "min_odds": round(100.0 / max(1, max(op.values())), 2), "val_ratio": item["val_ratio"], "trap": item["trap"],
            "trap_label": f">{sp[item['top_s']]}% FÄLL-LÄGE ({item['top_s']} {sp[item['top_s']]}%)" if item["trap"] else ""
        })
        sign_sets.append(chosen)
    base_combos = list(itertools.product(*sign_sets))
    if spec["has_utg"]:
        utg_filt = []
        for c in base_combos:
            h1 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 1" and s in plan[i]["utg_list"])
            h2 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 2" and s in plan[i]["utg_list"])
            h3 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 3" and s in plan[i]["utg_list"])
            if (u1_r[0] <= h1 <= u1_r[1]) and (u2_r[0] <= h2 <= u2_r[1]) and (u3_r[0] <= h3 <= u3_r[1]):
                utg_filt.append(c)
        if not utg_filt:
            utg_filt = base_combos
    else:
        utg_filt = base_combos

    pay_filt = [c for c in utg_filt if pay_min <= (0.65 / np.prod([max(0.03, matches[i][f"s{s.lower()}"] / 100.0) for i, s in enumerate(c)])) * 0.42 <= pay_max]
    if not pay_filt:
        pay_filt = utg_filt

    desired = spec["target"] if spec["target"] is not None else target_rows
    if len(pay_filt) > desired:
        step = len(pay_filt) / desired
        final_rows = [pay_filt[int(i * step)] for i in range(desired)]
    else:
        final_rows = pay_filt

    prob_pairs = [(np.prod([max(0.03, matches[i][f"s{s.lower()}"] / 100.0) for i, s in enumerate(r)]), np.prod([max(0.03, matches[i][f"o{s.lower()}"] / 100.0) for i, s in enumerate(r)])) for r in final_rows]
    txt_out = "\n".join([game_type] + ["E," + ",".join(r) for r in final_rows])
    return plan, txt_out, len(base_combos), len(final_rows), build_payout_chart(prob_pairs)


st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
st.caption("Enhetlig analysmotor: 7-stegs EV+ + Gambling Chain (>70 %-spärr) · Marknadsodds mot streckprocent")

tabs = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "🏒 Daily 5 · Big 9 · Singel EV+",
    "📊 Mina Spel & Resultat"
])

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

with tabs[1]:
    st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")
    games_dict, is_atg_live = fetch_atg_games(st.session_state.trav_date)
    if is_atg_live:
        st.markdown("<span class='live-pill'>🟢 Live-data hämtad från ATG</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservläge (ATG-API ej nåbart från servern – omgångsmall laddad)</span>", unsafe_allow_html=True)
    ct1, ct2, ct3, ct4 = st.columns([1.6, 1.2, 1.3, 1.1])
    with ct1:
        trav_pool = st.selectbox("Omgång / Spelform", list(games_dict.keys()), key="trav_pool_sel")
    game_data = games_dict[trav_pool]
    gtype, races = game_data["type"], game_data["races"]
    with ct2:
        radpris = 0.50 if gtype in ["V75", "V85", "GS75"] else (0.25 if gtype == "V86" else 1.00)
        max_insats = st.number_input("Max insats (kr)", min_value=24, max_value=25000, value=384, step=24, key="trav_budget")
    with ct3:
        min_pts = st.number_input("Min poängsumma (1–3p)", min_value=4, max_value=24, value=8)
        max_pts = st.number_input("Max poängsumma (1–3p)", min_value=4, max_value=24, value=12)
    with ct4:
        st.write("")
        build_trav = st.button("⚙️ Bygg system", type="primary", key="build_trav_btn")

    pool_key = f"{trav_pool}_{st.session_state.trav_date}_{int(max_insats)}"
    if pool_key not in st.session_state.trav_selected or build_trav:
        sel_map, scr_map = {}, {}
        locked_spikar = set()
        budget_rows = max(1, int(max_insats // radpris))
        active_by_avd = {}
        for idx, r in enumerate(races):
            scr_list = r.get("scratched", [])
            horses = [h for h in r["horses"] if h[0] not in scr_list]
            active_by_avd[idx + 1] = horses
            top_h = horses[0]
            if top_h[2] >= 70 and (top_h[3] - top_h[2]) < 0:
                picks = [h[0] for h in horses[1:3]]
            elif (top_h[3] - top_h[2]) >= 4 and top_h[2] >= 40:
                picks = [top_h[0]]
                locked_spikar.add(idx + 1)
            else:
                picks = [h[0] for h in horses[:2]]
            sel_map[idx + 1] = sorted(picks)
            scr_map[idx + 1] = list(scr_list)

        while np.prod([max(1, len(v)) for v in sel_map.values()]) > budget_rows:
            longest_avd = max(sel_map.keys(), key=lambda k: len(sel_map[k]))
            if len(sel_map[longest_avd]) <= 1:
                break
            sel_map[longest_avd] = sel_map[longest_avd][:-1]

        while True:
            cur_rows = np.prod([max(1, len(v)) for v in sel_map.values()])
            candidates = []
            for avd_i, horses in active_by_avd.items():
                if avd_i in locked_spikar:
                    continue
                rem_h = [h for h in horses if h[0] not in sel_map[avd_i] and not (h[2] >= 70 and (h[3] - h[2]) < 0)]
                if rem_h:
                    new_rows = (cur_rows // len(sel_map[avd_i])) * (len(sel_map[avd_i]) + 1)
                    if new_rows <= budget_rows:
                        next_h = rem_h[0]
                        candidates.append((next_h[3] - next_h[2] + next_h[3] * 0.3, avd_i, next_h[0]))
            if not candidates:
                break
            candidates.sort(reverse=True)
            _, best_avd, best_h_nr = candidates[0]
            sel_map[best_avd] = sorted(sel_map[best_avd] + [best_h_nr])

        st.session_state.trav_selected[pool_key] = sel_map
        st.session_state.trav_scratched[pool_key] = scr_map

    sel_map = st.session_state.trav_selected[pool_key]
    scr_map = st.session_state.trav_scratched[pool_key]

    avd_lists = [sel_map[i + 1] if sel_map[i + 1] else [races[i]["horses"][0][0]] for i in range(len(races))]
    pts_lookup = [{h[0]: (1 if h_i == 0 else h[5]) for h_i, h in enumerate(r["horses"])} for r in races]

    all_trav_combos = list(itertools.product(*avd_lists))
    valid_trav_combos = [c for c in all_trav_combos if min_pts <= sum(pts_lookup[i].get(hn, 2) for i, hn in enumerate(c)) <= max_pts]
    if not valid_trav_combos:
        valid_trav_combos = all_trav_combos

    final_trav_rows = len(valid_trav_combos)
    total_trav_cost = round(final_trav_rows * radpris, 2)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Grundrader", f"{len(all_trav_combos)} rader")
    m2.metric("Efter poängvillkor (1–3p)", f"{final_trav_rows} rader")
    m3.metric("Kupongkostnad", f"{total_trav_cost:.2f} kr")
    m4.metric("Kvar till maxbudget", f"{max_insats - total_trav_cost:+.2f} kr")

    hdr_cols = st.columns([1.4] + [0.65] * len(races) + [1.0])
    hdr_cols[0].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 8px;border-radius:6px;font-weight:800;text-align:center;'>{gtype}<br><span style='font-size:0.75rem;font-weight:500;'>Hästar</span></div>", unsafe_allow_html=True)
    for i, r in enumerate(races):
        cnt = len(sel_map[i + 1])
        hdr_cols[i + 1].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 4px;border-radius:6px;font-weight:800;text-align:center;'>{i+1}<br><span style='font-size:0.8rem;font-weight:600;'>{cnt}</span></div>", unsafe_allow_html=True)
    hdr_cols[-1].markdown("<div style='background:#0b4f8a;color:#fff;padding:6px 4px;border-radius:6px;font-weight:800;text-align:center;'>Val<br><span style='font-size:0.75rem;'>Snabb</span></div>", unsafe_allow_html=True)
    trav_value_items = []
    for idx, r in enumerate(races):
        avd_nr = idx + 1
        horses = r["horses"]
        top_h = horses[0]
        is_trap = (top_h[2] >= 70 and (top_h[3] - top_h[2]) < 0)
        trap_html = f"<span class='warn-70'>⚠️ >70% FÄLL-LÄGE: #{top_h[0]} {top_h[1]}</span>" if is_trap else ""
        rank_a = [str(h[0]) for h in horses if h[4] == "A"]
        rank_b = [str(h[0]) for h in horses if h[4] == "B"]
        rank_c = [str(h[0]) for h in horses if h[4] == "C"]
        pts_html = "".join([f"<span class='pt-pill-{1 if hi==0 else h[5]}'>#{h[0]} ({1 if hi==0 else h[5]}p)</span>" for hi, h in enumerate(horses)])
        for h in horses:
            if h[0] not in scr_map[avd_nr]:
                trav_value_items.append({"label": f"Avd {avd_nr} · #{h[0]} {h[1]}", "odds": h[6] if len(h) > 6 else 2.0, "ev": h[3] - h[2]})
        row_cols = st.columns([1.4] + [0.65] * 15 + [1.0])
        row_cols[0].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 6px;border-radius:6px;font-weight:800;text-align:center;font-size:0.85rem;'>{gtype}-{avd_nr}</div>", unsafe_allow_html=True)
        for h_num in range(1, 16):
            with row_cols[h_num]:
                is_sel = h_num in sel_map[avd_nr]
                is_scr = h_num in scr_map[avd_nr]
                lbl = f"̶{h_num}̶" if is_scr else f"{h_num}"
                if st.button(lbl, key=f"tr_{pool_key}_{avd_nr}_{h_num}", type="primary" if is_sel else "secondary", use_container_width=True):
                    if not is_scr:
                        if is_sel and len(sel_map[avd_nr]) > 1:
                            sel_map[avd_nr].remove(h_num)
                        elif not is_sel:
                            sel_map[avd_nr] = sorted(sel_map[avd_nr] + [h_num])
                        st.rerun()

        with row_cols[-1]:
            if st.button("ALLA", key=f"alla_{pool_key}_{avd_nr}", use_container_width=True):
                active_nrs = sorted([h[0] for h in horses if h[0] not in scr_map[avd_nr]])
                sel_map[avd_nr] = active_nrs if len(sel_map[avd_nr]) < len(active_nrs) else [active_nrs[0]]
                st.rerun()

        horse_lines = " &nbsp;·&nbsp; ".join([f"<strong>#{h[0]} {h[1]}</strong> <span style='color:#475569;'>(Streck {h[2]}% | Odds {h[3]}% | EV {h[3]-h[2]:+d}%)</span>" for h in sorted(horses, key=lambda x: x[0])])
        st.markdown(f"<div class='card' style='padding:10px 14px; margin-top:-6px; margin-bottom:10px;'><div style='display:flex; justify-content:space-between; flex-wrap:wrap; font-size:0.84rem;'><div><strong>{r['dist']}</strong> {trap_html}</div><div><span class='rank-pill-a'>A: {', '.join(rank_a)}</span><span class='rank-pill-b'>B: {', '.join(rank_b)}</span><span class='rank-pill-c'>C: {', '.join(rank_c)}</span> &nbsp;|&nbsp; {pts_html}</div></div><div style='margin-top:6px; font-size:0.83rem; line-height:1.5;'>{horse_lines}</div></div>", unsafe_allow_html=True)

    if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_btn"):
        st.session_state.submitted_bets.append({
            "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Spelform": f"{trav_pool} ({st.session_state.trav_date})",
            "Typ": "Trav", "Rader": final_trav_rows, "Insats (kr)": total_trav_cost, "Vinst (kr)": 0.0, "Status": "Inlämnad"
        })
        save_bets(st.session_state.submitted_bets)
        st.success("✅ Travkupongen sparad i Mina Spel & Resultat!")

    with st.expander("🎯 Enskilda spel (Vinnare / Plats EV+ i denna omgång)", expanded=False):
        trav_value_items.sort(key=lambda x: x["ev"], reverse=True)
        if trav_value_items:
            tv_labels = [f"{x['label']} · Odds {x['odds']:.2f} (EV {x['ev']:+d}%)" for x in trav_value_items]
            sel_tv_idx = st.selectbox("Välj häst (sorterad på högst EV+)", range(len(tv_labels)), format_func=lambda i: tv_labels[i], key="trav_single_sel")
            chosen_tv = trav_value_items[sel_tv_idx]
            tv_col1, tv_col2, tv_col3 = st.columns(3)
            with tv_col1:
                tv_bet_type = st.selectbox("Speltyp", ["Vinnare", "Plats"], key="trav_single_type")
            with tv_col2:
                tv_stake = st.number_input("Insats (kr)", min_value=10, max_value=10000, value=100, step=10, key="trav_single_stake")
            with tv_col3:
                st.write("")
                if st.button("✅ Lägg till enskilt travspel", type="primary", key="submit_trav_single_btn"):
                    st.session_state.submitted_bets.append({
                        "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "Spelform": f"Trav {tv_bet_type}: {chosen_tv['label']} @ {chosen_tv['odds']:.2f}",
                        "Typ": "Enskilt spel", "Rader": 1, "Insats (kr)": float(tv_stake), "Vinst (kr)": 0.0, "Status": "Inlämnad"
                    })
                    save_bets(st.session_state.submitted_bets)
                    st.success("✅ Enskilt travspel sparat i Mina Spel & Resultat!")

with tabs[2]:
    st.subheader("⚽ Stryktipset · Europatipset · Topptipset")
    rounds_dict, is_svs_live = fetch_svs_rounds()
    if is_svs_live:
        st.markdown("<span class='live-pill'>🟢 Live-data hämtad från Svenska Spel</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservläge (Svenska Spel API ej nåbart – omgångsmall laddad)</span>", unsafe_allow_html=True)

    cs1, cs2, cs3, cs4 = st.columns([2.2, 1.8, 1.1, 1.1])
    with cs1:
        selected_round_name = st.selectbox("Välj omgång", list(rounds_dict.keys()), key="sport_round_sel")
    round_data = rounds_dict[selected_round_name]
    game_type, n_matches = round_data["game_type"], round_data["rows"]
    available_systems = [s for s in SPORT_SYSTEM_SPECS.keys() if not (game_type == "Topptipset" and "Reducera Fritt" in s)]
    with cs2:
        selected_system = st.selectbox("Spelsätt / Reducering", available_systems, key="sport_sys_sel")
    base_spec = SPORT_SYSTEM_SPECS[selected_system]
    with cs3:
        budget_kr = st.number_input("Spelbudget (kr)", min_value=16, max_value=10000, value=192 if game_type != "Topptipset" else 48, step=16, key="sport_budget_kr")
    calc_target_rows = base_spec["target"] if base_spec["target"] is not None else int(budget_kr)

    if base_spec["target"] is None and game_type != "Topptipset":
        if budget_kr <= 64:
            dyn_hel, dyn_halv = 2, 5
        elif budget_kr <= 128:
            dyn_hel, dyn_halv = 3, 6
        elif budget_kr <= 256:
            dyn_hel, dyn_halv = 4, 6
        elif budget_kr <= 512:
            dyn_hel, dyn_halv = 5, 6
        else:
            dyn_hel, dyn_halv = 6, 6
    else:
        dyn_hel, dyn_halv = base_spec["hel"], base_spec["halv"]

    SPORT_SYSTEM_SPECS[selected_system]["hel"] = dyn_hel
    SPORT_SYSTEM_SPECS[selected_system]["halv"] = dyn_halv
    spec = SPORT_SYSTEM_SPECS[selected_system]

    n_hel_p = min(spec["hel"], n_matches)
    n_halv_p = min(spec["halv"], n_matches - n_hel_p)
    preview_base_rows = (3 ** n_hel_p) * (2 ** n_halv_p)

    with cs4:
        st.metric("Grundrader → Mål", f"{preview_base_rows} → {calc_target_rows}")

    st.button("⚙️ Bygg system", type="primary", key="build_sport_btn")

    plan, txt_export, base_rows, actual_rows, df_dist = generate_sport_system(
        round_data["matches"], selected_system, calc_target_rows, (0, 3), (0, 3), (0, 3), game_type, 0.0, 20000000.0
    )

    st.markdown(f"### 📋 {selected_round_name} · **{selected_system}**")
    st.caption(f"Grundrader (matematisk ram): **{base_rows} rader** · Efter reducering & villkor: **{actual_rows} rader ({actual_rows} kr)**")

    with st.expander("🔍 Analys & Info · Oddsfavoriter · Bäst & Sämst streckvärde", expanded=True):
        show_val_dots = st.toggle("Visa värdeindikator på kupongen (1.10+ grön · 0.95–1.09 gul · <0.85 röd)", value=True)
        ai1, ai2, ai3 = st.columns(3)
        with ai1:
            st.markdown("**Största oddsfavoriterna**")
            for item in sorted(plan, key=lambda x: x["min_odds"])[:3]:
                st.write(f"#{item['nr']} {item['match']} — **{item['min_odds']:.2f}**")
        with ai2:
            st.markdown("**Bäst streckvärde (EV+)**")
            for item in sorted(plan, key=lambda x: x["best_ev_val"], reverse=True)[:3]:
                st.write(f"#{item['nr']} {item['match']} — **+{item['best_ev_val']}%**")
        with ai3:
            st.markdown("**Sämst streckvärde (Fäll-läge)**")
            for item in sorted(plan, key=lambda x: x["worst_ev_val"])[:3]:
                st.write(f"#{item['nr']} {item['match']} — **{item['worst_ev_val']}%**")

    for row in plan:
        c1, c2, c3, c4, c5 = st.columns([2.5, 1.3, 2.4, 1.3, 1.0])
        val_dot = ("🟢 " if row["val_ratio"] >= 1.10 else ("🟡 " if row["val_ratio"] >= 0.95 else ("🟠 " if row["val_ratio"] >= 0.85 else "🔴 "))) if show_val_dots else ""
        trap_badge = f"<span class='warn-70'>⚠️ {row['trap_label']}</span>" if row["trap"] else ""
        c1.markdown(f"{val_dot}**{row['nr']}. {row['match']}** {trap_badge}", unsafe_allow_html=True)
        c2.caption(f"S: {row['streck_str']} | O: {row['odds_str']}")
        pills_html = ""
        for s in ["1", "X", "2"]:
            cls = "sign-active" if s in row["chosen"] else "sign-inactive"
            lbl = f"{s} · {row['rf'][s]}%" if spec["is_rf"] else s
            pills_html += f"<span class='{cls}'>{lbl}</span>"
        c3.markdown(pills_html, unsafe_allow_html=True)
        if spec["has_utg"]:
            utg_disp = f"{row['utg_group']}: {row['utg']}" if row["utg_group"] != "–" else f"Spik: {row['utg']}"
            c4.markdown(f"<span class='utg-box'>{utg_disp}</span>", unsafe_allow_html=True)
        else:
            c4.caption(f"Kvot: {row['val_ratio']:.2f}")
        c5.markdown(f"**{row['best_ev']}**")
    st.divider()
    ex1, ex2 = st.columns(2)
    with ex1:
        st.download_button(label=f"📥 Ladda ner .txt-fil ({actual_rows} rader)", data=txt_export, file_name=f"{game_type.lower()}_{actual_rows}rader.txt", mime="text/plain")
    with ex2:
        if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_btn"):
            st.session_state.submitted_bets.append({
                "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Spelform": f"{selected_round_name} ({selected_system})",
                "Typ": "Sport", "Rader": actual_rows, "Insats (kr)": float(actual_rows), "Vinst (kr)": 0.0, "Status": "Inlämnad"
            })
            save_bets(st.session_state.submitted_bets)
            st.success("✅ Kupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")

with tabs[3]:
    st.subheader("🏒 Daily 5 · Big 9 · Singel & Dubbel EV+")
    st.info("**Skärpt NHL- & Gambling Chain-regel:** Lås aldrig NHL enbart på U 5.5 (p.g.a. Empty Net-mål), och fäll/gardera överstreckade >65–70 %-favoriter.")
    cd1, cd2 = st.columns([1.3, 1.2])
    with cd1:
        raw_paste = st.text_area("📋 Klistra in matcher & streckprocent från ATG (t.ex. 'NY Rangers - San Jose 62 18 20')", height=150)
        if st.button("⚙️ Analysera Daily 5 / Big 9", type="primary", key="analyze_d5_btn"):
            parsed_rows = []
            for idx, ln in enumerate([l.strip() for l in raw_paste.splitlines() if l.strip()], start=1):
                nums = re.findall(r"\b\d{1,2}\b", ln)
                name = re.sub(r"\b\d{1,2}%?\b", "", ln).strip(" -|:")
                p1, px, p2 = (int(nums[-3]), int(nums[-2]), int(nums[-1])) if len(nums) >= 3 else (45, 25, 30)
                drag = "⚠️ >70% FÄLL-LÄGE → Gardera 2U + 2Ö" if p1 >= 70 else ("⚠️ >70% FÄLL-LÄGE → Gardera 1U + 1Ö" if p2 >= 70 else ("Helgarderat: 1Ö, 1U, 2Ö, 2U" if abs(p1 - p2) <= 14 else ("Empty Net-skydd: 1Ö, 1U + XU" if p1 > p2 else "Empty Net-skydd: 2Ö, 2U + XU")))
                parsed_rows.append({"Match": idx, "Möte": name or f"Match {idx}", "Streck (1-X-2)": f"{p1}-{px}-{p2}%", "EV+-drag": drag})
            if parsed_rows:
                st.dataframe(pd.DataFrame(parsed_rows), use_container_width=True, hide_index=True)
        up_img = st.file_uploader("Eller ladda upp skärmdump (PNG / JPG)", type=["png", "jpg", "jpeg"])
        if up_img is not None:
            st.image(up_img, caption="Uppladdad kupong", use_container_width=True)
    with cd2:
        st.markdown("#### 🎯 EV+- & Kelly-insatskalkylator (Enskilda spel)")
        match_lbl = st.text_input("Match / Spelobjekt", value="Columbus Blue Jackets ML (borta mot Carolina)")
        bookie_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.85, step=0.05)
        true_prob_pct = st.slider("Din bedömda vinstchans (%)", min_value=5, max_value=95, value=40)
        bankroll = st.number_input("Spelkassa (kr)", min_value=100, max_value=500000, value=5000, step=100)
        ev_pct = round(true_prob_pct - (100.0 / bookie_odds), 1)
        kelly_q = round(max(0.0, ((bookie_odds - 1.0) * (true_prob_pct / 100.0) - (1.0 - true_prob_pct / 100.0)) / (bookie_odds - 1.0)) * 0.25 * bankroll, 0)
        if bookie_odds < 1.65 and ev_pct < 4.0:
            st.error(f"⛔ Oddsgolvspärr: Oddset ({bookie_odds:.2f}) är under 1.65 utan minst +4 % EV (EV: {ev_pct:+.1f} %).")
        elif ev_pct <= 0:
            st.warning(f"⚠️ Inget spelvärde: EV {ev_pct:+.1f} %.")
        else:
            st.success(f"✅ Spelvärde hittat! EV: **{ev_pct:+.1f} %** · Insats (1/4 Kelly): **{kelly_q:.0f} kr**")
            if st.button("✅ Markera enskilt spel som inlämnat", type="primary", key="submit_single_btn"):
                st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"Singel EV+: {match_lbl} @ {bookie_odds:.2f}", "Typ": "Enskilt spel", "Rader": 1, "Insats (kr)": float(kelly_q), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Spelet loggat i Mina Spel & Resultat!")

with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat")
    if not st.session_state.submitted_bets:
        st.info("Inga inlämnade spel registrerade ännu.")
    else:
        edited_df = st.data_editor(pd.DataFrame(st.session_state.submitted_bets), use_container_width=True, num_rows="dynamic", key="bets_editor_main")
        st.session_state.submitted_bets = edited_df.to_dict("records")
        save_bets(st.session_state.submitted_bets)
        tot_i, tot_v = edited_df["Insats (kr)"].sum(), edited_df["Vinst (kr)"].sum()
        cm1, cm2, cm3 = st.columns(3)
        cm1.metric("Total Insats", f"{tot_i:,.0f} kr")
        cm2.metric("Total Vinst", f"{tot_v:,.0f} kr")
        cm3.metric("Summa (Netto)", f"{tot_v - tot_i:+,.0f} kr", delta=f"{tot_v - tot_i:+,.0f} kr")
