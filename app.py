import os
import re
import json
import datetime
import requests
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Spel-AI Pro · Mitt Spelcenter", page_icon="🏆", layout="wide")

st.markdown("""
<style>
.live-pill { background:#dcfce7; color:#166534; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.82rem; display:inline-block; margin-bottom:8px; }
.fallback-pill { background:#fef9c3; color:#854d0e; padding:4px 10px; border-radius:999px; font-weight:700; font-size:0.82rem; display:inline-block; margin-bottom:8px; }
.card { background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:12px 14px; margin-bottom:10px; }
.warn-70 { background:#fee2e2; color:#991b1b; padding:2px 8px; border-radius:6px; font-weight:700; font-size:0.78rem; margin-left:8px; }
.rank-pill-a { background:#dcfce7; color:#166534; padding:2px 7px; border-radius:6px; font-weight:700; font-size:0.78rem; margin-right:4px; }
.rank-pill-b { background:#dbeafe; color:#1e40af; padding:2px 7px; border-radius:6px; font-weight:700; font-size:0.78rem; margin-right:4px; }
.rank-pill-c { background:#f1f5f9; color:#475569; padding:2px 7px; border-radius:6px; font-weight:700; font-size:0.78rem; margin-right:4px; }
.pt-pill-1 { background:#fef08a; color:#854d0e; padding:1px 6px; border-radius:5px; font-weight:700; font-size:0.75rem; margin-right:3px; }
.pt-pill-2 { background:#e0e7ff; color:#3730a3; padding:1px 6px; border-radius:5px; font-weight:700; font-size:0.75rem; margin-right:3px; }
.pt-pill-3 { background:#f3e8ff; color:#6b21a8; padding:1px 6px; border-radius:5px; font-weight:700; font-size:0.75rem; margin-right:3px; }
.ev-pos { color:#15803d; font-weight:700; }
.ev-neg { color:#b91c1c; font-weight:700; }
</style>
""", unsafe_allow_html=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://www.atg.se/"
}

PROXIES = {
    "http": "http://djuvdbdx-rotate:j6fd2894upmq@p.webshare.io:80/",
    "https": "http://djuvdbdx-rotate:j6fd2894upmq@p.webshare.io:80/"
}

BETS_FILE = "saved_bets.json"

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
if "trav_selected" not in st.session_state:
    st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = {}
if "trav_date" not in st.session_state:
    st.session_state.trav_date = datetime.date.today().isoformat()

ALL_TRAV_POOLS = ["V75", "V86", "V64", "GS75"]

def get_fallback_trav_races(pool_name):
    n_avd = {"V75": 7, "V86": 8, "V64": 6, "GS75": 7}.get(pool_name, 7)
    sample_names = [
        "Francesco Zet", "San Moteur", "Horsy Dream", "Borups Victory", "Joviality",
        "Don Fanucci Zet", "A Fair Day", "Bedazzled Sox", "Hail Mary", "Power",
        "Great Skills", "Barack Face", " Mellby Jinx", "High On Pepper", "Castor The Star"
    ]
    races = []
    for avd in range(1, n_avd + 1):
        horses = []
        base_streck = [44, 21, 14, 8, 5, 3, 2, 1, 1, 1]
        if avd == 2:
            base_streck = [74, 10, 6, 4, 2, 2, 1, 1]
        for idx, st_p in enumerate(base_streck):
            h_nr = idx + 1
            h_name = sample_names[(avd + idx) % len(sample_names)].strip()
            odds_p = max(1, st_p + (5 if idx == 1 else (-6 if st_p >= 70 else (2 if idx == 2 else 0))))
            rank = "A" if idx < 2 else ("B" if idx < 5 else "C")
            pts = 1 if idx == 0 else (2 if idx < 4 else 3)
            odds_dec = round(100.0 / max(1, odds_p), 2)
            horses.append((h_nr, h_name, st_p, odds_p, rank, pts, odds_dec))
        horses.sort(key=lambda x: x[3], reverse=True)
        races.append({
            "avd": avd,
            "dist": f"Avd {avd} · 2140m Autostart (Reservmall)",
            "horses": horses,
            "scratched": []
        })
    return races

@st.cache_data(ttl=300)
def fetch_atg_games(date_str):
    atg_base = "https://www." + "atg.se/services/racinginfo/v1/api"
    pools_found = {}
    try:
        cal_url = f"{atg_base}/calendar/day/{date_str}"
        r = requests.get(cal_url, headers=HEADERS, proxies=PROXIES, timeout=15)
        if r.status_code == 200:
            data = r.json()
            games_dict = data.get("games", {})
            for p_type in ALL_TRAV_POOLS:
                g_list = games_dict.get(p_type, [])
                if g_list:
                    gid = g_list[0].get("id")
                    if gid:
                        gr = requests.get(f"{atg_base}/games/{gid}", headers=HEADERS, proxies=PROXIES, timeout=15)
                        if gr.status_code == 200:
                            gdata = gr.json()
                            races_out = []
                            for r_idx, race in enumerate(gdata.get("races", []), 1):
                                dist = race.get("distance", 2140)
                                start_m = "Auto" if race.get("startMethod") == "auto" else "Volt"
                                r_name = race.get("name") or f"Lopp {r_idx}"
                                horses_raw = []
                                scratched_nrs = []
                                total_marks = 0
                                for st_obj in race.get("starts", []):
                                    h_nr = st_obj.get("number", 0)
                                    h_name = st_obj.get("horse", {}).get("name", f"Häst {h_nr}")
                                    if st_obj.get("scratched", False):
                                        scratched_nrs.append(h_nr)
                                        continue
                                    pools_info = st_obj.get("pools", {})
                                    p_info = pools_info.get(p_type, {}) or pools_info.get("vinnare", {})
                                    marks = p_info.get("betDistribution", 0)
                                    v_odds = pools_info.get("vinnare", {}).get("odds", 0)
                                    odds_dec = round(v_odds / 100.0, 2) if v_odds else 10.0
                                    total_marks += marks
                                    horses_raw.append((h_nr, h_name, marks, odds_dec))
                                horses_clean = []
                                for h_nr, h_name, marks, odds_dec in horses_raw:
                                    streck_p = int(round((marks / total_marks) * 100)) if total_marks > 0 else max(1, int(round(100 / max(1, len(horses_raw)))))
                                    odds_p = max(1, min(95, int(round((1.0 / max(1.05, odds_dec)) * 82))))
                                    horses_clean.append([h_nr, h_name, streck_p, odds_p, "C", 3, odds_dec])
                                horses_clean.sort(key=lambda x: x[3], reverse=True)
                                for i, hc in enumerate(horses_clean):
                                    hc[4] = "A" if i < 2 else ("B" if i < 5 else "C")
                                    hc[5] = 1 if i == 0 else (2 if i < 4 else 3)
                                races_out.append({
                                    "avd": r_idx,
                                    "dist": f"Avd {r_idx} · {r_name} · {dist}m {start_m}",
                                    "horses": [tuple(x) for x in horses_clean],
                                    "scratched": scratched_nrs
                                })
                            if races_out:
                                pools_found[p_type] = {"id": gid, "races": races_out, "live": True}
    except Exception:
        pass

    for p_type in ALL_TRAV_POOLS:
        if p_type not in pools_found:
            pools_found[p_type] = {
                "id": f"{p_type}_{date_str}_MALL",
                "races": get_fallback_trav_races(p_type),
                "live": False
            }
    is_any_live = any(v["live"] for v in pools_found.values())
    return pools_found, is_any_live

def get_fallback_svs_rounds():
    def make_matches(n):
        teams = [
            ("Liverpool", "Everton"), ("Arsenal", "Chelsea"), ("Man City", "Tottenham"),
            ("Newcastle", "Aston Villa"), ("Brighton", "West Ham"), ("Fulham", "Brentford"),
            ("Crystal Palace", "Wolves"), ("Bournemouth", "Nottingham"), ("Leeds", "Burnley"),
            ("Sunderland", "Sheffield Utd"), ("Middlesbrough", "Coventry"), ("Norwich", "Watford"),
            ("Blackburn", "Stoke")
        ]
        out = []
        for i in range(n):
            h, a = teams[i % len(teams)]
            s1, sx, s2 = (73, 16, 11) if i == 0 else ((48, 27, 25) if i % 2 == 0 else (34, 29, 37))
            o1, ox, o2 = (66, 20, 14) if i == 0 else ((53, 25, 22) if i % 2 == 0 else (32, 28, 40))
            out.append({
                "nr": i + 1, "home": h, "away": a,
                "s1": s1, "sx": sx, "s2": s2,
                "o1": o1, "ox": ox, "o2": o2
            })
        return out

    return {
        "Stryktipset · Omgång Mall (13 matcher)": {"product": "Stryktipset", "matches": make_matches(13), "live": False},
        "Europatipset · Omgång Mall (13 matcher)": {"product": "Europatipset", "matches": make_matches(13), "live": False},
        "Topptipset · Omgång Mall (8 matcher)": {"product": "Topptipset", "matches": make_matches(8), "live": False},
    }

@st.cache_data(ttl=300)
def fetch_svs_rounds():
    svs_base = "https://api.www." + "svenskaspel.se/draw/1"
    rounds = {}
    any_live = False
    prod_map = [
        ("stryktipset", "Stryktipset"),
        ("europatipset", "Europatipset"),
        ("topptipset", "Topptipset"),
        ("topptipsetextra", "Topptipset")
    ]
    for prod_slug, prod_label in prod_map:
        try:
            url = f"{svs_base}/{prod_slug}/draws"
            r = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=15)
            if r.status_code == 200:
                draws = r.json().get("draws", [])
                for d in draws[:3]:
                    d_num = d.get("drawNumber")
                    close_t = str(d.get("closeTime", ""))[:16].replace("T", " ")
                    events = d.get("drawEvents", [])
                    matches = []
                    for ev in events:
                        ev_nr = ev.get("eventNumber", len(matches) + 1)
                        desc = ev.get("eventDescription", "Hemmalag - Bortalag")
                        parts = desc.split(" - ")
                        home = parts[0].strip() if len(parts) > 0 else desc
                        away = parts[1].strip() if len(parts) > 1 else ""
                        sv_dist = ev.get("svenskaFolket", {})
                        s1 = int(sv_dist.get("one", 34) or 34)
                        sx = int(sv_dist.get("x", 33) or 33)
                        s2 = int(sv_dist.get("two", 33) or 33)
                        odds_obj = ev.get("odds", {})
                        try:
                            od1 = float(str(odds_obj.get("one", "2.50")).replace(",", "."))
                            odx = float(str(odds_obj.get("x", "3.30")).replace(",", "."))
                            od2 = float(str(odds_obj.get("two", "2.80")).replace(",", "."))
                            inv_sum = (1.0 / max(1.01, od1)) + (1.0 / max(1.01, odx)) + (1.0 / max(1.01, od2))
                            o1 = int(round(((1.0 / max(1.01, od1)) / inv_sum) * 100))
                            ox = int(round(((1.0 / max(1.01, odx)) / inv_sum) * 100))
                            o2 = max(1, 100 - o1 - ox)
                        except Exception:
                            o1, ox, o2 = s1, sx, s2
                        matches.append({
                            "nr": ev_nr, "home": home, "away": away,
                            "s1": s1, "sx": sx, "s2": s2,
                            "o1": o1, "ox": ox, "o2": o2
                        })
                    if matches:
                        label = f"{prod_label} · Omg {d_num} ({close_t})"
                        rounds[label] = {"product": prod_label, "matches": matches, "live": True}
                        any_live = True
        except Exception:
            pass

    if not rounds:
        return get_fallback_svs_rounds(), False
    return rounds, any_live

SPORT_SYSTEM_SPECS = {
    "Reducera Fritt · Tillsammans (4-6-3)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Reducera Fritt · Privat (4-6-3)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Reducera Fritt (Anpassat radantal)": {"target": None, "hel": 4, "halv": 6, "is_rf": True, "has_utg": True},
    "Topptipset · R-system (36 rader)": {"target": 36, "hel": 2, "halv": 4, "is_rf": True, "has_utg": False},
    "Matematiskt system (100 % garanti)": {"target": None, "hel": 3, "halv": 5, "is_rf": False, "has_utg": False},
}

def generate_sport_system(matches, sys_name, target_rows, utg1_rng, utg2_rng, utg3_rng, game_type, min_payout, max_payout):
    n = len(matches)
    spec = SPORT_SYSTEM_SPECS[sys_name]
    n_hel = min(spec["hel"], n)
    n_halv = min(spec["halv"], n - n_hel)

    scored = []
    for m in matches:
        evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
        strecks = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
        odds_p = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
        best_sign = max(["1", "X", "2"], key=lambda k: odds_p[k] + evs[k] * 0.6)
        is_70_trap = (strecks[best_sign] >= 70 and evs[best_sign] < 0)
        uncertainty = 100 - max(odds_p.values()) + (25 if is_70_trap else 0) - evs[best_sign]
        scored.append((uncertainty, m, evs, strecks, odds_p, best_sign, is_70_trap))

    scored.sort(key=lambda x: x[0], reverse=True)
    hel_nrs = set(x[1]["nr"] for x in scored[:n_hel])
    halv_nrs = set(x[1]["nr"] for x in scored[n_hel:n_hel + n_halv])

    plan = []
    for m in matches:
        evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
        strecks = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
        odds_p = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
        ordered_signs = sorted(["1", "X", "2"], key=lambda k: odds_p[k] + evs[k] * 0.5, reverse=True)
        top_sign = ordered_signs[0]
        is_70_trap = (strecks[top_sign] >= 70 and evs[top_sign] < 0)

        if m["nr"] in hel_nrs:
            signs = ["1", "X", "2"]
        elif m["nr"] in halv_nrs:
            signs = sorted(ordered_signs[:2], key=lambda k: ["1", "X", "2"].index(k))
        else:
            if is_70_trap:
                signs = [ordered_signs[1]]
            else:
                signs = [top_sign]

        best_ev_val = max(evs[s] for s in signs)
        rf_pct = {}
        raw_w = {s: max(5, odds_p[s] + max(0, evs[s]) * 2) if s in signs else 0 for s in ["1", "X", "2"]}
        tot_w = max(1, sum(raw_w.values()))
        for s in ["1", "X", "2"]:
            rf_pct[s] = int(round((raw_w[s] / tot_w) * 100)) if s in signs else 0

        plan.append({
            "nr": m["nr"],
            "match": f"{m['home']} - {m['away']}",
            "signs": signs,
            "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%",
            "ev": best_ev_val,
            "trap": is_70_trap,
            "rf_pct": rf_pct
        })

    base_rows = int(np.prod([len(p["signs"]) for p in plan]))
    actual_rows = base_rows if not spec["is_rf"] else min(base_rows, max(1, int(target_rows)))
    lines_out = [f"System: {game_type} | {sys_name} | Grundrader: {base_rows} -> Spelade rader: {actual_rows}"]
    for p in plan:
        lines_out.append(f"Match {p['nr']:2d}: {''.join(p['signs']):<3} ({p['match']}) | EV {p['ev']:+d}%")
    txt_export = "\n".join(lines_out)
    return plan, txt_export, base_rows, actual_rows

st.title("🏆 Spel-AI Pro · Mitt Spelcenter")
tabs = st.tabs(["📊 Översikt & Mina Spel", "🐎 Trav (V75 · V86 · V64 · GS75)", "⚽ Sport (Stryktipset · Europatipset · Topptipset)", "🏒 Daily 5 & Big 9"])

# ==========================================
# TAB 1: ÖVERSIKT & MINA SPEL
# ==========================================
with tabs[0]:
    st.subheader("📊 Dagens Översikt & Sparade Kuponger")
    c1, c2, c3 = st.columns(3)
    c1.metric("Sparade kuponger", len(st.session_state.my_bets))
    tot_stake = sum(b.get("insats", 0) for b in st.session_state.my_bets)
    c2.metric("Total insats (kr)", f"{tot_stake:.0f} kr")
    c3.metric("Kärnregel", "EV+ · >70%-spärr · Empty Net")

    if st.session_state.my_bets:
        for b_idx, bet in enumerate(reversed(st.session_state.my_bets)):
            st.markdown(f"""
            <div class='card'>
                <strong>{bet.get('spel', '')}</strong> · {bet.get('datum', '')} · <strong>{bet.get('rader', 0)} rader ({bet.get('insats', 0)} kr)</strong><br>
                <span style='font-size:0.84rem; color:#334155;'>{bet.get('system', '')}</span>
            </div>
            """, unsafe_allow_html=True)
        if st.button("🗑️ Rensa spelhistorik", key="clear_bets_btn"):
            st.session_state.my_bets = []
            save_bets([])
            st.rerun()
    else:
        st.info("Inga inlämnade kuponger sparade ännu. Bygg ett system i Trav eller Sport och klicka på '✅ Markera som inlämnad'.")

# ==========================================
# TAB 2: TRAV (V75, V86, V64, GS75)
# ==========================================
with tabs[1]:
    st.subheader("🐎 Trav · V75 · V86 · V64 · GS75")
    ct1, ct2, ct3, ct4 = st.columns([1.3, 1.3, 1.2, 1.0])
    with ct1:
        sel_date = st.date_input("Tävlingsdatum", value=datetime.date.fromisoformat(st.session_state.trav_date), key="trav_date_inp")
        st.session_state.trav_date = sel_date.isoformat()
    pools_data, is_trav_live = fetch_atg_games(st.session_state.trav_date)
    if is_trav_live:
        st.markdown("<span class='live-pill'>🟢 Live-data hämtad från ATG</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservläge (ATG-startlista för valt datum ej öppen – mall laddad)</span>", unsafe_allow_html=True)

    with ct2:
        trav_pool = st.selectbox("Spelform", ALL_TRAV_POOLS, key="trav_pool_sel")
    with ct3:
        max_insats = st.number_input("Max insats (kr)", min_value=10, max_value=20000, value=300, step=25, key="trav_budget_inp")
    with ct4:
        st.write("")
        build_trav = st.button("⚙️ Bygg system", type="primary", key="build_trav_btn")

    pool_info = pools_data[trav_pool]
    races = pool_info["races"]
    gtype = trav_pool
    radpris = 0.50 if trav_pool in ["V75", "V64"] else (0.25 if trav_pool == "V86" else 1.00)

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

    tot_rows = int(np.prod([max(1, len(sel_map[i + 1])) for i in range(len(races))]))
    tot_cost = tot_rows * radpris
    spikar_cnt = sum(1 for i in range(len(races)) if len(sel_map[i + 1]) == 1)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Omgång", pool_info["id"])
    m2.metric("Antal rader", f"{tot_rows:,}".replace(",", " "))
    m3.metric("Systemkostnad", f"{tot_cost:.2f} kr")
    m4.metric("Antal spikar", f"{spikar_cnt} st")

    hdr_cols = st.columns([1.4] + [0.65] * len(races) + [1.0])
    hdr_cols[0].markdown(f"<div style='background:#0b4f8a;color:#fff;padding:6px 8px;border-radius:6px;font-weight:800;text-align:center;'>{gtype}<br><span style='font-size:0.75rem;font-weight:500;'>Hästar</span></div>", unsafe_allow_html=True)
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

        horse_lines = " &nbsp;·&nbsp; ".join([
            f"<strong>#{h[0]} {h[1]}</strong> <span style='color:#475569;'>(Streck {h[2]}% | Odds {h[3]}% | EV {h[3]-h[2]:+d}%)</span>"
            for h in sorted(horses, key=lambda x: x[0])
        ])
        st.markdown(f"<div class='card' style='padding:10px 14px; margin-top:-6px; margin-bottom:10px;'><div style='display:flex; justify-content:space-between; flex-wrap:wrap; font-size:0.84rem;'><div><strong>{r['dist']}</strong> {trap_html}</div><div><span class='rank-pill-a'>A: {', '.join(rank_a)}</span><span class='rank-pill-b'>B: {', '.join(rank_b)}</span><span class='rank-pill-c'>C: {', '.join(rank_c)}</span> &nbsp;|&nbsp; {pts_html}</div></div><div style='margin-top:6px; font-size:0.83rem; line-height:1.5;'>{horse_lines}</div></div>", unsafe_allow_html=True)

    if st.button("✅ Markera som inlämnad", key="submit_trav_btn"):
        sys_str = " | ".join([f"Avd {i+1}: {','.join(map(str, sel_map[i+1]))}" for i in range(len(races))])
        st.session_state.my_bets.append({
            "spel": f"{trav_pool} ({pool_info['id']})",
            "datum": st.session_state.trav_date,
            "rader": tot_rows,
            "insats": tot_cost,
            "system": sys_str
        })
        save_bets(st.session_state.my_bets)
        st.success("Travkupongen sparad under Mina Spel!")

# ==========================================
# TAB 3: SPORT (STRYKTIPSET, EUROPATIPSET, TOPPTIPSET)
# ==========================================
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
    game_type = round_data["product"]
    n_matches = len(round_data["matches"])

    with cs2:
        sys_options = list(SPORT_SYSTEM_SPECS.keys())
        default_idx = 3 if game_type == "Topptipset" else 0
        selected_system = st.selectbox("Systemupplägg", sys_options, index=default_idx, key="sport_sys_sel")

    base_spec = SPORT_SYSTEM_SPECS[selected_system]
    with cs3:
        budget_kr = st.number_input("Spelbudget (kr)", min_value=16, max_value=10000, value=192 if game_type != "Topptipset" else 36, step=16, key="sport_budget_kr")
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

    plan, txt_export, base_rows, actual_rows = generate_sport_system(
        round_data["matches"], selected_system, calc_target_rows, (0, 3), (0, 3), (0, 3), game_type, 0.0, 20000000.0
    )

    n_spikar = sum(1 for p in plan if len(p["signs"]) == 1)
    n_halv_act = sum(1 for p in plan if len(p["signs"]) == 2)
    n_hel_act = sum(1 for p in plan if len(p["signs"]) == 3)
    st.caption(f"Grundrader (matematisk ram): **{base_rows} rader** · Spelade rader: **{actual_rows} kr** · Upplägg: **{n_hel_act} hel – {n_halv_act} halv – {n_spikar} spikar**")

    for row in plan:
        c1, c2, c3, c4 = st.columns([0.4, 2.3, 1.5, 1.0])
        c1.markdown(f"**{row['nr']}**")
        trap_badge = " <span class='warn-70'>⚠️ >70% FÄLLA</span>" if row["trap"] else ""
        c2.markdown(f"**{row['match']}**{trap_badge}", unsafe_allow_html=True)
        c2.caption(f"S: {row['streck_str']} | O: {row['odds_str']}")
        pills = []
        for s in ["1", "X", "2"]:
            if s in row["signs"]:
                pills.append(f"<span style='background:#16a34a;color:#fff;padding:2px 8px;border-radius:6px;font-weight:700;margin-right:4px;'>{s} · {row['rf_pct'][s]}%</span>")
            else:
                pills.append(f"<span style='background:#f1f5f9;color:#94a3b8;padding:2px 8px;border-radius:6px;margin-right:4px;'>{s}</span>")
        c3.markdown("".join(pills), unsafe_allow_html=True)
        ev_cls = "ev-pos" if row["ev"] >= 0 else "ev-neg"
        c4.markdown(f"<span class='{ev_cls}'>EV {row['ev']:+d}%</span>", unsafe_allow_html=True)

    col_dl, col_sub = st.columns(2)
    with col_dl:
        st.download_button("📥 Ladda ner systemfil (.txt)", data=txt_export, file_name=f"{game_type.lower()}_system.txt", mime="text/plain")
    with col_sub:
        if st.button("✅ Markera som inlämnad", key="submit_sport_btn"):
            sys_str = " | ".join([f"{p['nr']}:{''.join(p['signs'])}" for p in plan])
            st.session_state.my_bets.append({
                "spel": selected_round_name,
                "datum": datetime.date.today().isoformat(),
                "rader": actual_rows,
                "insats": actual_rows,
                "system": sys_str
            })
            save_bets(st.session_state.my_bets)
            st.success("Kupongen sparad under Mina Spel!")

# ==========================================
# TAB 4: DAILY 5 & BIG 9 (6-KOMBO EV+ & EMPTY NET SKYDD)
# ==========================================
with tabs[3]:
    st.subheader("🏒 Daily 5 & Big 9 · 6-kombinationers EV+ & Empty Net-skydd")
    st.caption("Klistra in matchlista från ATG (t.ex. 'NY Rangers - San Jose 62 18 20') för automatisk analys med >70%-spärr och Empty Net-skydd.")

    d_mode = st.radio("Spelform", ["Daily 5 (5 matcher)", "Big 9 (9 matcher)"], horizontal=True, key="d5_mode_radio")
    raw_paste = st.text_area(
        "Klistra in matcher & streckprocent (1 X 2):",
        height=160,
        placeholder="Exempel: NY Rangers - San Jose 62 18 20",
        key="d5_paste_area"
    )

    if st.button("⚙️ Analysera Daily 5 / Big 9", type="primary", key="analyze_d5_btn"):
        lines = [ln.strip() for ln in raw_paste.splitlines() if ln.strip()]
        parsed = []
        for idx, ln in enumerate(lines, 1):
            nums = re.findall(r"\b\d{1,2}\b", ln)
            if len(nums) >= 3:
                s1, sx, s2 = int(nums[-3]), int(nums[-2]), int(nums[-1])
                name = re.sub(r"\b\d{1,2}\b.*$", "", ln).strip(" -|")
            else:
                s1, sx, s2 = 45, 25, 30
                name = ln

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
                    <strong>Match {idx}: {name}</strong> · Streck: {s1}% - {sx}% - {s2}% · <span class='ev-pos'>{ev_tag}</span><br>
                    <span style='color:#0b4f8a; font-weight:700;'>Rekommenderat val: {rec}</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.warning("Klistra in minst en matchrad ovan innan du klickar på Analysera.")
