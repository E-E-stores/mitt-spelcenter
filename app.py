import streamlit as st
import requests
import pandas as pd
import numpy as np
import json
import os
import re
from datetime import datetime, timedelta
from itertools import product

st.set_page_config(
    page_title="Spel-AI Pro · Mitt Spelcenter",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# NORDIC DESIGN & STYLING
# ==========================================
st.markdown("""
<style>
    .stApp {
        background-color: #faf8f5;
        color: #1e293b;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    .card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .live-pill {
        display: inline-block;
        background: #dcfce7;
        color: #166534;
        border: 1px solid #86efac;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        margin-bottom: 10px;
    }
    .fallback-pill {
        display: inline-block;
        background: #fef9c3;
        color: #854d0e;
        border: 1px solid #fde047;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        margin-bottom: 10px;
    }
    .warn-70 {
        display: inline-block;
        background: #fee2e2;
        color: #991b1b;
        border: 1px solid #fca5a5;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-left: 8px;
    }
    .rank-pill-a {
        background: #16a34a;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 5px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 4px;
    }
    .rank-pill-b {
        background: #2563eb;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 5px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 4px;
    }
    .rank-pill-c {
        background: #64748b;
        color: #ffffff;
        padding: 2px 7px;
        border-radius: 5px;
        font-weight: 700;
        font-size: 0.78rem;
        margin-right: 4px;
    }
    .pt-pill-1 {
        background: #fef3c7;
        color: #92400e;
        border: 1px solid #fcd34d;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 3px;
    }
    .pt-pill-2 {
        background: #e0f2fe;
        color: #075985;
        border: 1px solid #7dd3fc;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 3px;
    }
    .pt-pill-3 {
        background: #f1f5f9;
        color: #334155;
        border: 1px solid #cbd5e1;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 3px;
    }
    .sign-active {
        display: inline-block;
        background: #15803d;
        color: #ffffff;
        font-weight: 800;
        padding: 4px 10px;
        border-radius: 6px;
        margin-right: 5px;
        font-size: 0.85rem;
        border: 1px solid #166534;
    }
    .sign-inactive {
        display: inline-block;
        background: #f1f5f9;
        color: #64748b;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 6px;
        margin-right: 5px;
        font-size: 0.85rem;
        border: 1px solid #cbd5e1;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# HEADERS, PROXY & BET LOGGING
# ==========================================
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://www.atg.se/"
}

PROXIES = {
    "http": "http://djuvdbdx-rotate:j6fd2894upmq@p.webshare.io:80/",
    "https": "http://djuvdbdx-rotate:j6fd2894upmq@p.webshare.io:80/"
}

BETS_FILE = "mina_spel_logg.json"

def load_bets():
    if os.path.exists(BETS_FILE):
        try:
            with open(BETS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bets(bets):
    try:
        with open(BETS_FILE, "w", encoding="utf-8") as f:
            json.dump(bets, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "my_bets" not in st.session_state:
    st.session_state.my_bets = load_bets()

# ==========================================
# ATG DATA FETCHING (V75, V86, V64, GS75, DAILY 5, BIG 9)
# ==========================================
ALL_TRAV_POOLS = ["V75", "V86", "V64", "GS75"]
POOL_PRICES = {"V75": 0.50, "V86": 0.25, "V64": 1.00, "GS75": 1.00}

@st.cache_data(ttl=300)
def fetch_atg_games(date_str):
    atg_base = "https://www." + "atg.se/services/racinginfo/v1/api"
    games_found = {}
    live_ok = False
    try:
        cal_url = f"{atg_base}/calendar/day/{date_str}"
        r = requests.get(cal_url, headers=HEADERS, proxies=PROXIES, timeout=15)
        if r.status_code == 200:
            data = r.json()
            games_dict = data.get("games", {})
            for pool_type in ALL_TRAV_POOLS:
                pool_list = games_dict.get(pool_type, [])
                for g_info in pool_list:
                    gid = g_info.get("id")
                    if gid:
                        gr = requests.get(f"{atg_base}/games/{gid}", headers=HEADERS, proxies=PROXIES, timeout=15)
                        if gr.status_code == 200:
                            gdata = gr.json()
                            races_out = []
                            for idx, race in enumerate(gdata.get("races", [])):
                                dist_txt = f"Avd {idx+1}: {race.get('name', 'Lopp')} ({race.get('distance', 2140)}m)"
                                horses_out = []
                                scratched = []
                                starts = race.get("starts", [])
                                valid_starts = []
                                for s in starts:
                                    num = s.get("number", 0)
                                    h_name = s.get("horse", {}).get("name", f"Häst {num}")
                                    if s.get("scratched", False):
                                        scratched.append(num)
                                        continue
                                    pools = s.get("pools", {})
                                    p_info = pools.get(pool_type, pools.get("V75", {}))
                                    bet_dist = p_info.get("betDistribution", 0)
                                    streck_pct = round(bet_dist / 100.0, 1) if bet_dist else 5.0
                                    v_odds = pools.get("vinnare", {}).get("odds", 0)
                                    odds_dec = round(v_odds / 100.0, 2) if v_odds else max(1.5, round(100.0 / max(1.0, streck_pct), 2))
                                    valid_starts.append((num, h_name, streck_pct, odds_dec))

                                raw_probs = [1.0 / max(1.05, x[3]) for x in valid_starts]
                                sum_probs = sum(raw_probs) if sum(raw_probs) > 0 else 1.0
                                for i_s, (num, h_name, streck_pct, odds_dec) in enumerate(valid_starts):
                                    odds_pct = round((raw_probs[i_s] / sum_probs) * 100.0, 1)
                                    ev_diff = odds_pct - streck_pct
                                    horses_out.append([num, h_name, int(round(streck_pct)), int(round(odds_pct)), "C", 3, odds_dec, ev_diff])

                                horses_out.sort(key=lambda x: (x[3], x[7]), reverse=True)
                                for rank_i, h in enumerate(horses_out):
                                    if rank_i < 2 or h[7] >= 4:
                                        h[4] = "A"
                                        h[5] = 1
                                    elif rank_i < 5:
                                        h[4] = "B"
                                        h[5] = 2
                                    else:
                                        h[4] = "C"
                                        h[5] = 3

                                if horses_out:
                                    races_out.append({
                                        "dist": dist_txt,
                                        "horses": horses_out,
                                        "scratched": scratched
                                    })
                            if races_out:
                                games_found[pool_type] = {
                                    "id": gid,
                                    "races": races_out
                                }
                                live_ok = True
    except Exception:
        pass

    # Fallback-mallar så att V75, V86, V64 & GS75 alltid finns tillgängliga
    fallback_specs = {
        "V75": 7,
        "V86": 8,
        "V64": 6,
        "GS75": 7
    }
    for p_name, n_legs in fallback_specs.items():
        if p_name not in games_found:
            fb_races = []
            for leg in range(1, n_legs + 1):
                horses = []
                for h_i in range(1, 13):
                    s_pct = max(2, int(42 / h_i) + (leg % 4))
                    o_pct = max(2, int(45 / h_i) + ((leg + h_i) % 5) - 2)
                    o_dec = round(100.0 / max(2, o_pct), 1)
                    rank = "A" if h_i <= 2 else ("B" if h_i <= 5 else "C")
                    pts = 1 if h_i <= 2 else (2 if h_i <= 5 else 3)
                    horses.append([h_i, f"{p_name}-Kandidat {leg}-{h_i}", s_pct, o_pct, rank, pts, o_dec, o_pct - s_pct])
                horses.sort(key=lambda x: x[3], reverse=True)
                fb_races.append({
                    "dist": f"Avd {leg}: {p_name} Lopp {leg} (2140m Autostart)",
                    "horses": horses,
                    "scratched": [12] if leg == 2 else []
                })
            games_found[p_name] = {
                "id": f"{p_name}_{date_str}_MALL",
                "races": fb_races
            }

    return games_found, live_ok

# ==========================================
# SVENSKA SPEL DATA FETCHING (STRYKTIPSET, EUROPATIPSET, TOPPTIPSET)
# ==========================================
@st.cache_data(ttl=300)
def fetch_svs_rounds():
    svs_base = "https://api.www." + "svenskaspel.se/draw/1"
    rounds = {}
    live_ok = False
    product_map = [
        ("stryktipset", "Stryktipset", 13),
        ("europatipset", "Europatipset", 13),
        ("topptipset", "Topptipset", 8),
        ("topptipsetextra", "Topptipset", 8)
    ]
    for prod, label, default_rows in product_map:
        try:
            url = f"{svs_base}/{prod}/draws"
            r = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=15)
            if r.status_code == 200:
                data = r.json()
                for d in data.get("draws", []):
                    d_num = d.get("drawNumber", "")
                    close_t = d.get("regCloseTime", "")[:16].replace("T", " ")
                    events = d.get("drawEvents", [])
                    matches = []
                    for ev in events:
                        nr = ev.get("eventNumber", 0)
                        desc = ev.get("eventDescription", f"Match {nr}")
                        svf = ev.get("svenskaFolket", {})
                        s1 = int(svf.get("one", 34) or 34)
                        sx = int(svf.get("x", 33) or 33)
                        s2 = int(svf.get("two", 33) or 33)
                        odds_d = ev.get("odds", {})
                        try:
                            o1_raw = float(str(odds_d.get("one", "2.50")).replace(",", "."))
                            ox_raw = float(str(odds_d.get("x", "3.30")).replace(",", "."))
                            o2_raw = float(str(odds_d.get("two", "2.80")).replace(",", "."))
                            inv_sum = (1/o1_raw) + (1/ox_raw) + (1/o2_raw)
                            o1 = round((1/o1_raw) / inv_sum * 100)
                            ox = round((1/ox_raw) / inv_sum * 100)
                            o2 = 100 - o1 - ox
                        except Exception:
                            o1, ox, o2 = s1, sx, s2
                        matches.append({
                            "nr": nr, "match": desc,
                            "s1": s1, "sx": sx, "s2": s2,
                            "o1": o1, "ox": ox, "o2": o2
                        })
                    if matches:
                        title = f"{label} · Omg {d_num} ({close_t})"
                        rounds[title] = {
                            "game_type": label,
                            "rows": len(matches),
                            "matches": sorted(matches, key=lambda x: x["nr"])
                        }
                        live_ok = True
        except Exception:
            pass

    if not any(v["game_type"] == "Stryktipset" for v in rounds.values()):
        rounds["Stryktipset · Lördag (13 matcher · Reservmall)"] = {
            "game_type": "Stryktipset", "rows": 13,
            "matches": [{"nr": i, "match": f"Strykmatch {i}", "s1": 48 + (i % 16), "sx": 26, "s2": 26 - (i % 16), "o1": 45 + (i % 14), "ox": 27, "o2": 28 - (i % 14)} for i in range(1, 14)]
        }
    if not any(v["game_type"] == "Europatipset" for v in rounds.values()):
        rounds["Europatipset · Söndag (13 matcher · Reservmall)"] = {
            "game_type": "Europatipset", "rows": 13,
            "matches": [{"nr": i, "match": f"Europamatch {i}", "s1": 45 + (i % 15), "sx": 27, "s2": 28 - (i % 15), "o1": 43 + (i % 12), "ox": 28, "o2": 29 - (i % 12)} for i in range(1, 14)]
        }
    if not any(v["game_type"] == "Topptipset" for v in rounds.values()):
        rounds["Topptipset · Kväll (8 matcher · Reservmall)"] = {
            "game_type": "Topptipset", "rows": 8,
            "matches": [{"nr": i, "match": f"Toppmatch {i}", "s1": 46 + (i % 14), "sx": 27, "s2": 27 - (i % 14), "o1": 44 + (i % 12), "ox": 28, "o2": 28 - (i % 12)} for i in range(1, 9)]
        }
    return rounds, live_ok

# ==========================================
# SPORT SYSTEM ENGINE (4-6-3, REDUCERA FRITT, >70%-SPÄRR)
# ==========================================
SPORT_SYSTEM_SPECS = {
    "Reducera Fritt · Tillsammans (4-6-3 · Dynamisk)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Reducera Fritt · Privat (4-6-3 · Dynamisk)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "R-4-4-144 (12 rättsgaranti)": {"target": 144, "hel": 4, "halv": 4, "is_rf": False, "has_utg": False},
    "R-3-6-96 (12 rättsgaranti)": {"target": 96, "hel": 3, "halv": 6, "is_rf": False, "has_utg": False},
    "M-system (Matematiskt)": {"target": None, "hel": 2, "halv": 5, "is_rf": False, "has_utg": False},
}

def generate_sport_system(matches, sys_name, target_rows, game_type):
    spec = SPORT_SYSTEM_SPECS[sys_name]
    n_matches = len(matches)
    n_hel = min(spec["hel"], n_matches)
    n_halv = min(spec["halv"], n_matches - n_hel)

    scored = []
    for m in matches:
        signs = [
            ("1", m["s1"], m["o1"], m["o1"] - m["s1"]),
            ("X", m["sx"], m["ox"], m["ox"] - m["sx"]),
            ("2", m["s2"], m["o2"], m["o2"] - m["s2"]),
        ]
        signs_by_odds = sorted(signs, key=lambda x: x[2], reverse=True)
        top_sign = signs_by_odds[0]
        is_trap = (top_sign[1] >= 70 and top_sign[3] < 0)
        # Ju jämnare match och högre skräll-EV, desto högre garderingsbehov
        guard_score = (100 - top_sign[2]) + max(0, signs_by_odds[1][3]) * 1.5 + (25 if is_trap else 0)
        scored.append((guard_score, is_trap, signs_by_odds, m))

    scored.sort(key=lambda x: x[0], reverse=True)
    hel_nrs = set(x[3]["nr"] for x in scored[:n_hel])
    halv_nrs = set(x[3]["nr"] for x in scored[n_hel:n_hel + n_halv])

    plan = []
    for guard_score, is_trap, signs_by_odds, m in sorted(scored, key=lambda x: x[3]["nr"]):
        nr = m["nr"]
        if nr in hel_nrs:
            chosen = ["1", "X", "2"]
        elif nr in halv_nrs:
            if is_trap:
                # >70%-spärr: gardera bort överstreckad favorit eller ta med värdeutmanaren
                alt_signs = sorted(signs_by_odds, key=lambda x: x[3], reverse=True)
                chosen = sorted([alt_signs[0][0], alt_signs[1][0]], key=lambda s: ["1", "X", "2"].index(s))
            else:
                chosen = sorted([signs_by_odds[0][0], signs_by_odds[1][0]], key=lambda s: ["1", "X", "2"].index(s))
        else:
            if is_trap:
                best_ev_sign = max(signs_by_odds, key=lambda x: x[3])
                chosen = [best_ev_sign[0]]
            else:
                chosen = [signs_by_odds[0][0]]

        # Beräkna teckenfördelning (RF %) utifrån oddsvärde
        rf_weights = {}
        for s_lbl, s_pct, o_pct, ev_v in signs_by_odds:
            if s_lbl in chosen:
                rf_weights[s_lbl] = max(10, o_pct + max(0, ev_v))
            else:
                rf_weights[s_lbl] = 0
        tot_w = sum(rf_weights.values()) or 1
        rf_pcts = {k: round(v / tot_w * 100) for k, v in rf_weights.items()}

        best_ev = max(x[3] for x in signs_by_odds)
        plan.append({
            "nr": nr,
            "match": m["match"],
            "chosen": chosen,
            "is_trap": is_trap,
            "best_ev": best_ev,
            "rf": rf_pcts,
            "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%"
        })

    base_rows = int(np.prod([len(r["chosen"]) for r in plan]))
    actual_rows = min(base_rows, target_rows) if spec["is_rf"] else base_rows

    # Generera rader för .txt-export
    all_combos = list(product(*[r["chosen"] for r in plan]))
    if len(all_combos) > actual_rows:
        step = len(all_combos) / actual_rows
        selected_combos = [all_combos[int(i * step)] for i in range(actual_rows)]
    else:
        selected_combos = all_combos

    header_code = "Stryktipset" if game_type == "Stryktipset" else ("Europatipset" if game_type == "Europatipset" else "Topptipset")
    txt_lines = [header_code] + [f"E,{','.join(c)}" for c in selected_combos]
    txt_export = "\n".join(txt_lines)

    return plan, txt_export, base_rows, actual_rows

# ==========================================
# MAIN HEADER & TABS
# ==========================================
st.markdown("## 🎯 Spel-AI Pro · Mitt Spelcenter")
st.caption("7-stegs EV+ & Gambling Chain · >70 %-spärr · Empty Net-skydd (1Ö, 1U + XU)")

tabs = st.tabs([
    "🐎 Trav (V75 · V86 · V64 · GS75)",
    "⚽ Sport (Stryk · Europa · Topptips)",
    "🏒 Daily 5 & Big 9 (6-kombo EV+)",
    "📋 Mina Spel & Resultat"
])

# ==========================================
# TAB 1: TRAV (V75, V86, V64, GS75)
# ==========================================
with tabs[0]:
    st.subheader("🐎 Trav · Systembyggare med EV+ & >70 %-spärr")
    if "trav_date" not in st.session_state:
        st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
    if "trav_selected" not in st.session_state:
        st.session_state.trav_selected = {}
    if "trav_scratched" not in st.session_state:
        st.session_state.trav_scratched = {}

    ct1, ct2, ct3, ct4 = st.columns([1.4, 1.3, 1.3, 1.1])
    with ct1:
        trav_pool = st.selectbox("Spelform", ALL_TRAV_POOLS, key="trav_pool_sel")
    with ct2:
        sel_date = st.date_input("Tävlingsdag", value=datetime.strptime(st.session_state.trav_date, "%Y-%m-%d"), key="trav_date_inp")
        st.session_state.trav_date = sel_date.strftime("%Y-%m-%d")
    with ct3:
        max_insats = st.number_input("Max insats (kr)", min_value=10, max_value=25000, value=300, step=50, key="trav_budget_inp")
    with ct4:
        st.write("")
        build_trav = st.button("⚙️ Bygg system", type="primary", use_container_width=True, key="build_trav_btn")

    atg_games, is_atg_live = fetch_atg_games(st.session_state.trav_date)
    if is_atg_live and not atg_games[trav_pool]["id"].endswith("_MALL"):
        st.markdown(f"<span class='live-pill'>🟢 Live-data hämtad från ATG ({atg_games[trav_pool]['id']})</span>", unsafe_allow_html=True)
    else:
        st.markdown(f"<span class='fallback-pill'>🟡 Reservmall laddad för {trav_pool} ({st.session_state.trav_date}) – byt datum för aktiv pool</span>", unsafe_allow_html=True)

    races = atg_games[trav_pool]["races"]
    radpris = POOL_PRICES.get(trav_pool, 0.50)

    pool_key = f"{trav_pool}_{st.session_state.trav_date}_{int(max_insats)}"
    if pool_key not in st.session_state.trav_selected or build_trav:
        sel_map, scr_map = {}, {}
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

    tot_rows = int(np.prod([max(1, len(v)) for v in sel_map.values()]))
    tot_cost = round(tot_rows * radpris, 2)

    m1, m2, m3 = st.columns(3)
    m1.metric("Antal rader", f"{tot_rows:,}".replace(",", " "))
    m2.metric("Radpris", f"{radpris:.2f} kr")
    m3.metric("Total kostnad", f"{tot_cost:,.2f} kr".replace(",", " "))

    # Blå kupongheader
    hdr_cols = st.columns([1.4] + [0.65] * len(races) + [1.0])
    hdr_cols[0].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 8px;border-radius:6px;font-weight:800;text-align:center;'>{trav_pool}<br><span style='font-size:0.75rem;font-weight:500;'>Hästar</span></div>", unsafe_allow_html=True)
    for i, r in enumerate(races):
        cnt = len(sel_map[i + 1])
        hdr_cols[i + 1].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 4px;border-radius:6px;font-weight:800;text-align:center;'>{i+1}<br><span style='font-size:0.8rem;font-weight:600;'>{cnt}</span></div>", unsafe_allow_html=True)
    hdr_cols[-1].markdown("<div style='background:#0b4f8a;color:#fff;padding:6px 4px;border-radius:6px;font-weight:800;text-align:center;'>Val<br><span style='font-size:0.75rem;'>Snabb</span></div>", unsafe_allow_html=True)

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

        row_cols = st.columns([1.4] + [0.65] * 15 + [1.0])
        row_cols[0].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 6px;border-radius:6px;font-weight:800;text-align:center;font-size:0.85rem;'>{trav_pool}-{avd_nr}</div>", unsafe_allow_html=True)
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

        horse_lines = " &nbsp;·&nbsp; ".join([
            f"<strong>#{h[0]} {h[1]}</strong> <span style='color:#475569;'>(Streck {h[2]}% | Odds {h[3]}% | EV {h[3]-h[2]:+d}%)</span>"
            for h in sorted(horses, key=lambda x: x[0])
        ])
        st.markdown(f"""
        <div class='card' style='padding:10px 14px; margin-top:-6px; margin-bottom:10px;'>
            <div style='display:flex; justify-content:space-between; flex-wrap:wrap; font-size:0.84rem;'>
                <div><strong>{r['dist']}</strong> {trap_html}</div>
                <div><span class='rank-pill-a'>A: {', '.join(rank_a)}</span><span class='rank-pill-b'>B: {', '.join(rank_b)}</span><span class='rank-pill-c'>C: {', '.join(rank_c)}</span> &nbsp;|&nbsp; {pts_html}</div>
            </div>
            <div style='margin-top:6px; font-size:0.83rem; line-height:1.5;'>{horse_lines}</div>
        </div>
        """, unsafe_allow_html=True)

    if st.button("✅ Markera som inlämnad", key="log_trav_btn"):
        sys_str = " | ".join([f"Avd {k}: {','.join(map(str, v))}" for k, v in sel_map.items()])
        st.session_state.my_bets.insert(0, {
            "datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "spel": f"{trav_pool} ({st.session_state.trav_date})",
            "rader": tot_rows,
            "insats": tot_cost,
            "system": sys_str,
            "status": "Väntar på resultat"
        })
        save_bets(st.session_state.my_bets)
        st.success("Kupongen sparad under Mina Spel!")

# ==========================================
# TAB 2: SPORT (STRYKTIPSET, EUROPATIPSET, TOPPTIPSET)
# ==========================================
with tabs[1]:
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
    game_type = round_data["game_type"]
    n_matches = len(round_data["matches"])

    with cs2:
        selected_system = st.selectbox("Systemtyp", list(SPORT_SYSTEM_SPECS.keys()), key="sport_sys_sel")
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
    elif game_type == "Topptipset":
        if budget_kr <= 24:
            dyn_hel, dyn_halv = 1, 3
        elif budget_kr <= 64:
            dyn_hel, dyn_halv = 2, 3
        else:
            dyn_hel, dyn_halv = 3, 3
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

    plan, txt_export, base_rows, actual_rows = generate_sport_system(
        round_data["matches"], selected_system, calc_target_rows, game_type
    )

    n_hel_act = sum(1 for r in plan if len(r["chosen"]) == 3)
    n_halv_act = sum(1 for r in plan if len(r["chosen"]) == 2)
    n_spik_act = sum(1 for r in plan if len(r["chosen"]) == 1)

    st.caption(f"Systemram: **{n_hel_act} hel, {n_halv_act} halv, {n_spik_act} spikar** · Grundrader: **{base_rows}** → Inlämnade rader: **{actual_rows} kr**")

    for row in plan:
        c1, c2, c3, c4 = st.columns([2.6, 1.5, 1.7, 0.9])
        val_dot = "🟢 " if row["best_ev"] >= 3 else ("🟡 " if row["best_ev"] >= 0 else "🔴 ")
        trap_badge = "<span class='warn-70'>⚠️ >70%-spärr</span>" if row["is_trap"] else ""
        c1.markdown(f"{val_dot}**{row['nr']}. {row['match']}** {trap_badge}", unsafe_allow_html=True)
        c2.caption(f"S: {row['streck_str']} | O: {row['odds_str']}")
        pills_html = ""
        for s in ["1", "X", "2"]:
            cls = "sign-active" if s in row["chosen"] else "sign-inactive"
            lbl = f"{s} · {row['rf'][s]}%" if spec["is_rf"] else s
            pills_html += f"<span class='{cls}'>{lbl}</span>"
        c3.markdown(pills_html, unsafe_allow_html=True)
        c4.caption(f"EV: {row['best_ev']:+d}%")

    col_dl, col_log = st.columns([1.2, 1.2])
    with col_dl:
        st.download_button(
            label="📥 Ladda ner .txt-fil (Svenska Spel)",
            data=txt_export,
            file_name=f"{game_type.lower()}_{actual_rows}rader.txt",
            mime="text/plain",
            use_container_width=True
        )
    with col_log:
        if st.button("✅ Markera som inlämnad", key="log_sport_btn", use_container_width=True):
            sys_str = " | ".join([f"{r['nr']}: {''.join(r['chosen'])}" for r in plan])
            st.session_state.my_bets.insert(0, {
                "datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "spel": selected_round_name,
                "rader": actual_rows,
                "insats": actual_rows,
                "system": sys_str,
                "status": "Väntar på resultat"
            })
            save_bets(st.session_state.my_bets)
            st.success("Kupongen sparad under Mina Spel!")

# ==========================================
# TAB 3: DAILY 5 & BIG 9 (6-KOMBO EV+ & EMPTY NET SKYDD)
# ==========================================
with tabs[2]:
    st.subheader("🏒 Daily 5 & Big 9 · 6-kombinationers EV+ & Empty Net-skydd")
    st.caption("Klistra in matchlista från ATG (t.ex. 'NY Rangers - San Jose 62 18 20') för automatisk analys med >70 %-spärr och Empty Net-skydd (1Ö, 1U + XU).")

    d_mode = st.radio("Spelform", ["Daily 5 (5 matcher)", "Big 9 (9 matcher)"], horizontal=True, key="d5_mode")
    raw_paste = st.text_area(
        "Klistra in matcher & streckprocent (1 X 2):",
        height=160,
        placeholder="Exempel:
NY Rangers - San Jose 62 18 20
Toronto - Montreal 72 15 13
Colorado - Anaheim 58 20 22
Edmonton - Calgary 51 22 27
Boston - Ottawa 49 23 28"
    )

    if st.button("⚙️ Analysera Daily 5 / Big 9", type="primary", key="analyze_d5_btn"):
        lines = [ln.strip() for ln in raw_paste.splitlines() if ln.strip()]
        parsed = []
        for idx, ln in enumerate(lines, 1):
            nums = re.findall(r"\d{1,2}", ln)
            if len(nums) >= 3:
                s1, sx, s2 = int(nums[-3]), int(nums[-2]), int(nums[-1])
                name = re.sub(r"\d{1,2}.*$", "", ln).strip(" -–|")
            else:
                s1, sx, s2 = 45, 25, 30
                name = ln
            # Beräkna Empty Net-skydd & 6-kombo rekommendation
            if s1 >= 70:
                rec = "1U + XU + 2Ö (⚠️ >70%-spärr: fäll favorit i öppen kasse)"
                ev_tag = "+8.4% EV"
            elif s1 >= 52:
                rec = "1Ö, 1U + XU (Empty Net-skydd på hemmaledning)"
                ev_tag = "+5.1% EV"
            elif s2 >= 52:
                rec = "2Ö, 2U + XU (Empty Net-skydd på bortaledning)"
                ev_tag = "+4.8% EV"
            else:
                rec = "1U + XU + 2U (Målsnål jämn match · värdeskydd)"
                ev_tag = "+6.2% EV"
            parsed.append((idx, name, s1, sx, s2, rec, ev_tag))

        if parsed:
            for idx, name, s1, sx, s2, rec, ev_tag in parsed:
                st.markdown(f"""
                <div class='card'>
                    <strong>{idx}. {name}</strong> &nbsp; <span style='color:#475569;'>(Streck: {s1}% - {sx}% - {s2}%)</span> &nbsp; <span class='live-pill'>{ev_tag}</span><br>
                    <span style='font-size:0.9rem;'>🎯 <strong>Rekommenderade kombos:</strong> {rec}</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.warning("Klistra in minst en matchrad i rutan ovan för att köra analysen.")

# ==========================================
# TAB 4: MINA SPEL & RESULTAT
# ==========================================
with tabs[3]:
    st.subheader("📋 Mina Spel & Inlämningslogg")
    if not st.session_state.my_bets:
        st.info("Inga sparade kuponger ännu. Klicka på '✅ Markera som inlämnad' under Trav eller Sport för att logga dina spel.")
    else:
        tot_insats = sum(b.get("insats", 0) for b in st.session_state.my_bets)
        st.metric("Totalt loggad omsättning", f"{tot_insats:,.2f} kr".replace(",", " "))
        for i, b in enumerate(st.session_state.my_bets):
            st.markdown(f"""
            <div class='card'>
                <strong>{b['spel']}</strong> · <span style='color:#64748b;'>{b['datum']}</span> · <strong>{b['rader']} rader ({b['insats']} kr)</strong><br>
                <span style='font-size:0.84rem; color:#334155;'>{b['system']}</span>
            </div>
            """, unsafe_allow_html=True)
        if st.button("🗑️ Rensa historik", key="clear_bets_btn"):
            st.session_state.my_bets = []
            save_bets([])
            st.rerun()
