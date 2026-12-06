import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
import re
import math
import requests
from datetime import datetime, timedelta

st.set_page_config(
    page_title="Spel-AI Pro | Helautomatisk 1-klickskupong",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #f7f6f2; color: #0f172a; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; background-color: #efede6; padding: 6px; border-radius: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: #ffffff; color: #0f172a; border-radius: 8px; padding: 8px 14px; font-weight: 600; border: 1px solid #cbd5e1; }
    .stTabs [aria-selected="true"] { background-color: #166534 !important; color: #ffffff !important; border-color: #166534 !important; }
    .card { background-color: #ffffff; padding: 14px 18px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04); margin-bottom: 10px; }
    .side-card { background-color: #ffffff; padding: 12px 14px; border-radius: 10px; border: 1px solid #cbd5e1; margin-bottom: 10px; }
    .sign-active { display: inline-block; background-color: #166534; color: #ffffff; font-weight: 700; padding: 5px 10px; border-radius: 6px; margin-right: 4px; min-width: 66px; text-align: center; font-size: 0.86rem; }
    .sign-inactive { display: inline-block; background-color: #f1f5f9; color: #64748b; font-weight: 500; padding: 5px 10px; border-radius: 6px; margin-right: 4px; min-width: 66px; text-align: center; border: 1px solid #e2e8f0; font-size: 0.86rem; }
    .utg-box { display: inline-block; background-color: #dcfce7; color: #14532d; border: 1.5px solid #16a34a; font-weight: 800; padding: 4px 9px; border-radius: 6px; text-align: center; min-width: 105px; font-size: 0.82rem; }
    .badge-red { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; padding: 2px 8px; border-radius: 5px; font-size: 0.76rem; font-weight: 700; margin-left: 5px; }
    .badge-yellow { background-color: #fefce8; color: #a16207; border: 1px solid #fde047; padding: 2px 8px; border-radius: 5px; font-size: 0.76rem; font-weight: 700; margin-left: 5px; }
    .badge-green { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; padding: 2px 8px; border-radius: 5px; font-size: 0.76rem; font-weight: 700; margin-left: 5px; }
    .badge-blue { background-color: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd; padding: 2px 8px; border-radius: 5px; font-size: 0.76rem; font-weight: 700; margin-left: 5px; }
    .live-pill { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; display: inline-block; margin-bottom: 8px; }
    .fallback-pill { background-color: #fef9c3; color: #854d0e; border: 1px solid #fde047; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; display: inline-block; margin-bottom: 8px; }
    .rank-a { background-color: #166534; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    .rank-b { background-color: #0284c7; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    .rank-c { background-color: #64748b; color: #ffffff; padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; margin-right: 3px; }
    .pt-3 { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.76rem; margin-right: 3px; }
    .pt-2 { background-color: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.76rem; margin-right: 3px; }
    .pt-1 { background-color: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.76rem; margin-right: 3px; }
    .comment-txt { color: #334155; font-size: 0.85rem; margin-top: 6px; font-style: italic; }
    div.stButton > button[kind="primary"] { background-color: #166534 !important; color: #ffffff !important; border: none !important; font-weight: 700 !important; }
</style>
""", unsafe_allow_html=True)

SAVE_FILE = "mina_spel_resultat.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8",
    "Referer": "https://atg.se"
}
_P_USER = "djuvdbdx-rotate:j6fd2894upmq"
_P_HOST = "p.webshare.io:80"
PROXIES = {
    "http": "http://" + _P_USER + "@" + _P_HOST + "/",
    "https": "http://" + _P_USER + "@" + _P_HOST + "/"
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
    st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
if "trav_selected" not in st.session_state:
    st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = {}

def balanced_3factor_score(prob_odds, prob_form, prob_streck):
    """45 % skarpa odds + 30 % form/förutsättningar + 25 % spelvärde (EV+)."""
    p_o = max(0.005, float(prob_odds))
    p_f = max(0.005, float(prob_form))
    p_s = max(0.005, float(prob_streck))
    ev_component = max(0.005, min(0.95, p_o + (p_o - p_s) * 0.85))
    return max(0.005, 0.45 * p_o + 0.30 * p_f + 0.25 * ev_component)
TRAV_RADPRISER = {
    "V85": 0.60, "V75": 0.60, "V86": 0.25, "V64": 1.00,
    "V65": 1.00, "GS75": 1.00, "V5": 1.00, "V4": 2.00, "V3": 10.00
}
OPEN_STRETCH_BANOR = {"åby", "aby", "axevalla"}

def trav_form_och_forutsattningar(hast, lopp):
    """
    Behåller datorfilens exakta poänglogik för startspår, distans, auto vs volt,
    skor/vagn och senaste 5 starterna, samt lägger till Open Stretch-bonus
    (Åby, Axevalla) och skärpt spetsgaranti på 1640m Auto.
    """
    score = 0.0
    tags = []
    bana = str(lopp.get("track", "")).strip().lower()
    has_open_stretch = any(b in bana for b in OPEN_STRETCH_BANOR)
    spur = int(hast.get("spar", hast.get("nr", 99)))
    auto = bool(lopp.get("auto", True))
    distance = int(lopp.get("distance", 2140))

    if auto:
        base_spur = {4: 0.015, 5: 0.025, 6: 0.020}.get(spur, 0.0)
        if spur == 9:
            base_spur -= 0.025
        if distance <= 1640 and spur >= 10:
            base_spur -= 0.030
        if distance <= 1640 and spur == 1 and has_open_stretch:
            if hast.get("win_pct", 0) < 22.0:
                base_spur -= 0.018
                tags.append("Sårbar spets Åby/Axevalla")
            else:
                base_spur += 0.015
                tags.append("Spetsgaranti + Open Stretch")
    else:
        base_spur = {1: 0.015, 3: 0.015, 6: 0.012, 7: 0.012}.get(spur, 0.0)
        if spur in (2, 4, 5):
            base_spur -= 0.014

    if has_open_stretch and distance >= 2140 and spur in (1, 8, 9, 10, 14, 15):
        base_spur += 0.022
        tags.append("Open Stretch-gynnad")

    score += base_spur

    win_pct = float(hast.get("win_pct", 10.0))
    kusk_pct = float(hast.get("kusk_pct", 10.0))
    intjanat = float(hast.get("intjanat", 0.0))
    if intjanat >= 25000:
        score += 0.022
        tags.append("Hög klass")
    if win_pct >= 25.0:
        score += 0.025
        tags.append("Stark segerprofil")
    elif win_pct < 8.0 and hast.get("starts", 0) >= 8:
        score -= 0.020
        tags.append("Få segrar")
    if kusk_pct >= 16.0:
        score += 0.015
        tags.append("Toppkusk")

    recent = hast.get("recent_starts", [])
    if recent:
        old_spurs = [int(x.get("postPosition", 0)) for x in recent[:5] if x.get("postPosition")]
        if old_spurs and min(old_spurs) >= 8 and 1 <= spur <= 6:
            score += 0.025
            tags.append("Dold form (spårförbättring)")

    barfota = int(hast.get("barfota", 0))
    if barfota == 2:
        score += 0.020
        tags.append("Barfota runt om")
    elif barfota == 1:
        score += 0.010
        tags.append("Barfota fram/bak")

    sulky = str(hast.get("sulky", "")).lower()
    if auto and any(x in sulky for x in ("american", "amerikansk", "jänk")):
        score += 0.014
        tags.append("Jänkarvagn")

    mult = max(0.82, min(1.22, 1.0 + score))
    return mult, tags

def is_safe_trav_spike(horse, race_dist_txt=""):
    """Trygg spikregel: minst 33 % verklig vinstchans på ATG-oddset + EV >= -1 % och ej sårbart spår."""
    odds_p = float(horse.get("odds_prob", 0))
    ev = float(horse.get("ev", -99))
    spar = int(horse.get("spar", 99))
    vulnerable = ("1640m" in race_dist_txt and spar >= 10) or ("Sårbar spets" in " ".join(horse.get("tags", [])))
    return (odds_p >= 33.0) and (ev >= -1.0) and (not vulnerable)

def generate_trav_comment(race, selected_nrs):
    horses = [h for h in race["horses"] if not h["scratched"]]
    sel_horses = [h for h in horses if h["nr"] in selected_nrs]
    top_h = horses[0]
    if len(sel_horses) == 1:
        sp = sel_horses[0]
        tag_str = f" ({', '.join(sp['tags'][:2])})" if sp["tags"] else ""
        return f"Spik på #{sp['nr']} {sp['namn']} med {sp['odds_prob']:.0f}% verklig vinstchans och {sp['ev']:+.1f}% EV{tag_str}."
    if top_h["streck"] >= 68 and top_h["ev"] <= -10 and top_h["nr"] not in selected_nrs:
        return f"Fäller överspelade #{top_h['nr']} {top_h['namn']} ({top_h['streck']:.0f}% streck, {top_h['ev']:+.0f}% EV) och låser på {', '.join('#'+str(h['nr'])+' '+h['namn'] for h in sel_horses)}."
    names = ", ".join(f"#{h['nr']} {h['namn']}" for h in sel_horses[:3])
    extra = f" samt {len(sel_horses)-3} drag" if len(sel_horses) > 3 else ""
    return f"Garderar med {names}{extra} där 3-faktormodellen ser starkast kombination av form och spelvärde."
@st.cache_data(ttl=240)
def fetch_atg_games(date_str):
    available = {}
    try:
        atg_base = "https://www." + "atg.se/services/racinginfo/v1/api"


        r = requests.get(f"{atg_base}/calendar/day/{date_str}", headers=HEADERS, proxies=PROXIES, timeout=12)
        if r.status_code == 200:
            games = r.json().get("games", {})
            for gtype in ["V85", "V75", "V86", "V64", "V65", "GS75", "V5", "V4", "V3"]:
                for g in games.get(gtype, []):
                    gid = g.get("id")
                    if not gid:
                        continue
                    gr = requests.get(f"{atg_base}/games/{gid}", headers=HEADERS, proxies=PROXIES, timeout=12)
                    if gr.status_code != 200:
                        continue
                    gjson = gr.json()
                    races = []
                    for idx, race in enumerate(gjson.get("races", []), start=1):
                        track_name = (race.get("track") or {}).get("name") or (g.get("track") or {}).get("name") or "ATG"
                        distance = int(race.get("distance") or 2140)
                        start_method = "Auto" if race.get("startMethod") == "auto" else "Volt"
                        lopp_info = {"track": track_name, "distance": distance, "auto": (start_method == "Auto")}
                        r_month = int(date_str[5:7]) if len(date_str) >= 7 else datetime.now().month
                        country = str((race.get("track") or {}).get("countryCode") or "SE").upper()
                        barfota_forbud = (country in ("SE", "SWE") and r_month in (12, 1, 2))

                        raw_horses, scratched_nrs = [], []
                        for s in race.get("starts", []):
                            nr = int(s.get("number", 0))
                            spar = int(s.get("postPosition", nr))
                            hname = s.get("horse", {}).get("name", f"Häst {nr}")
                            kusk = " ".join(str(s.get("driver", {}).get(k, "")) for k in ("firstName", "lastName")).strip()
                            if bool(s.get("scratched", False)):
                                scratched_nrs.append(nr)
                            pools = s.get("pools", {})
                            g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
                            streck_pct = max(0.5, (g_pool.get("betDistribution", 0) or 0) / 100.0)
                            v_odds = (pools.get("vinnare", {}).get("odds", 0) or pools.get("WIN", {}).get("odds", 0) or 0) / 100.0
                            if v_odds <= 1.0:
                                v_odds = max(1.15, round(82.0 / streck_pct, 2))
                            odds_prob = min(0.88, max(0.01, (1.0 / v_odds) * 0.82))

                            h_stats = s.get("horse", {}).get("statistics", {}).get("life", {})
                            starts_cnt = int(h_stats.get("starts", 0) or 0)
                            wins_cnt = int((h_stats.get("placings") or {}).get("first", 0) or 0)
                            win_pct = (wins_cnt / starts_cnt * 100.0) if starts_cnt > 0 else 10.0
                            intjanat = ((h_stats.get("earnings", 0) or 0) / 100.0 / starts_cnt) if starts_cnt > 0 else 0.0

                            d_years = s.get("driver", {}).get("statistics", {}).get("years", {})
                            latest_y = sorted(d_years.keys())[-1] if d_years else None
                            kusk_pct = float(d_years[latest_y].get("winPercentage", 1000)) / 100.0 if latest_y else 10.0

                            shoes = s.get("horse", {}).get("shoes", {})
                            barfota = 0 if barfota_forbud else ((0 if (shoes.get("front") or {}).get("hasShoe", True) else 1) + (0 if (shoes.get("back") or {}).get("hasShoe", True) else 1))
                            sulky = (s.get("horse", {}).get("sulky") or {}).get("type", {}).get("text", "")

                            mult, tags = trav_form_och_forutsattningar({
                                "nr": nr, "spar": spar, "win_pct": win_pct, "starts": starts_cnt,
                                "intjanat": intjanat, "kusk_pct": kusk_pct, "barfota": barfota,
                                "sulky": sulky, "recent_starts": s.get("horse", {}).get("results", [])
                            }, lopp_info)

                            form_prob = min(0.90, max(0.01, odds_prob * mult))
                            score_3f = balanced_3factor_score(odds_prob, form_prob, streck_pct / 100.0)
                            raw_horses.append({
                                "nr": nr, "spar": spar, "namn": hname, "kusk": kusk,
                                "streck": round(streck_pct, 1), "odds_prob": round(odds_prob * 100, 1),
                                "score_3f": score_3f, "odds": round(v_odds, 2), "tags": tags,
                                "scratched": bool(s.get("scratched", False))
                            })

                        active_sum = sum(h["score_3f"] for h in raw_horses if not h["scratched"]) or 1.0
                        for h in raw_horses:
                            h["ai_pct"] = round((h["score_3f"] / active_sum) * 100.0, 1) if not h["scratched"] else 0.0
                            h["ev"] = round(h["odds_prob"] - h["streck"], 1)

                        raw_horses.sort(key=lambda x: (not x["scratched"], x["ai_pct"]), reverse=True)
                        for rank_i, h in enumerate(raw_horses):
                            h["rank"] = "STR" if h["scratched"] else ("A" if rank_i < 2 else ("B" if rank_i < 4 else "C"))
                            h["pts"] = 1 if h["scratched"] else (3 if rank_i < 2 else (2 if rank_i < 4 else 1))

                        if raw_horses:
                            races.append({"avd": idx, "track": track_name, "dist": f"{track_name} · {distance}m {start_method}", "horses": raw_horses, "scratched": scratched_nrs})
                    if races:
                        available[f"{gtype} · {races[0]['track']} ({gid})"] = {"type": gtype, "races": races}
            if available:
                return available, True
    except Exception:
        pass
    return get_trav_fallback(date_str), False

def get_trav_fallback(date_str):
    def mk(avd, track, dist_txt, h_tuples):
        horses = []
        for idx_h, (nr, namn, kusk, streck, odds_p, odds, tags) in enumerate(h_tuples):
            ev = round(odds_p - streck, 1)
            horses.append({"nr": nr, "spar": nr, "namn": namn, "kusk": kusk, "streck": streck, "odds_prob": odds_p, "ai_pct": round(0.55 * odds_p + 0.45 * (odds_p + ev * 0.2), 1), "odds": odds, "ev": ev, "rank": "A" if idx_h < 2 else ("B" if idx_h < 4 else "C"), "pts": 3 if idx_h < 2 else (2 if idx_h < 4 else 1), "tags": tags, "scratched": False})
        return {"avd": avd, "track": track, "dist": f"{track} · {dist_txt}", "horses": horses, "scratched": []}

    fb = [
        mk(1, "Åby", "2140m Auto · Gulddivisionen", [(1, "Global Dubhe", "J. Untersteiner", 41.0, 46.0, 1.80, ["Open Stretch-gynnad"]), (4, "Castor The Star", "M.A. Djuse", 28.0, 26.0, 3.20, ["Toppkusk"]), (8, "Mellby Jinx", "E. Adielsson", 16.0, 17.0, 4.90, ["Open Stretch-gynnad"]), (2, "Click Bait", "P. Lennartsson", 8.0, 6.0, 13.5, [])]),
        mk(2, "Åby", "2140m Volt · Klass I", [(3, "Stens Rubin", "J. Untersteiner", 71.0, 56.0, 1.50, ["Överstreckad favorit"]), (5, "Eldorado B.", "C.J. Jepson", 12.0, 19.0, 4.40, ["Dold form"]), (9, "Underground Artist", "R.N. Skoglund", 10.0, 15.0, 5.50, ["Open Stretch-gynnad"]), (1, "Dajanov", "S. Persson", 7.0, 10.0, 8.20, [])]),
        mk(3, "Åby", "1640m Auto · Silverdivisionen", [(4, "Hightrack", "M.A. Djuse", 35.0, 41.0, 2.05, ["Spetsgaranti + Open Stretch"]), (6, "Decision Maker", "C.J. Jepson", 33.0, 30.0, 2.75, ["Toppkusk"]), (1, "Great Skills", "D. Wäjersten", 21.0, 19.0, 4.30, ["Sårbar spets Åby/Axevalla"]), (10, "Lozano di Quattro", "T. Uhrberg", 11.0, 10.0, 8.40, [])]),
        mk(4, "Åby", "2140m Volt · Kallblod", [(4, "Månlykke A.M.", "G. Melander", 49.0, 54.0, 1.55, ["Hög klass"]), (2, "Stjärnblomster", "M.A. Djuse", 25.0, 23.0, 3.60, ["Toppkusk"]), (9, "Bäcklös Uriel", "J. Kontio", 16.0, 15.0, 5.50, ["Open Stretch-gynnad"]), (6, "Grisle Odin G.L.", "Ö. Kihlström", 10.0, 8.0, 10.5, [])]),
        mk(5, "Åby", "2640m Auto · Bronsdivisionen", [(5, "Savastano", "Ö. Kihlström", 32.0, 38.0, 2.20, ["Stark segerprofil"]), (1, "Chapuy", "Å. Lindblom", 28.0, 27.0, 3.05, ["Open Stretch-gynnad"]), (8, "Souvenir d'Inverne", "C.J. Jepson", 22.0, 21.0, 3.95, ["Open Stretch-gynnad"]), (3, "Eolo Wise As", "A. Lövdal", 18.0, 14.0, 5.90, [])]),
        mk(6, "Åby", "2140m Auto · Diamantstoet", [(6, "Joviality", "E. Adielsson", 69.0, 57.0, 1.48, ["Överstreckad favorit"]), (2, "Felicia Zet", "Ö. Kihlström", 14.0, 21.0, 3.95, ["Toppkusk"]), (9, "Clarissa", "M.A. Djuse", 11.0, 15.0, 5.50, ["Open Stretch-gynnad"]), (4, "Queen Belina", "J. Untersteiner", 6.0, 7.0, 11.8, [])]),
        mk(7, "Åby", "2140m Auto · Klass II", [(3, "Competivo", "M.A. Djuse", 45.0, 51.0, 1.65, ["Stark segerprofil"]), (7, "Global Fighter", "J. Untersteiner", 24.0, 22.0, 3.75, []), (1, "Natorp Bo", "C.J. Jepson", 18.0, 17.0, 4.85, ["Open Stretch-gynnad"]), (10, "Ready Tonight", "D. Wäjersten", 13.0, 10.0, 8.20, [])]),
    ]
    return {
        f"V75 · Åby ({date_str} · Omgångsmall)": {"type": "V75", "races": fb},
        f"V85 · Åby ({date_str} · Omgångsmall)": {"type": "V85", "races": [fb[i % 7] for i in range(8)]},
        f"V86 · Åby ({date_str} · Omgångsmall)": {"type": "V86", "races": [fb[i % 7] for i in range(8)]},
        f"V64 · Åby ({date_str} · Omgångsmall)": {"type": "V64", "races": fb[:6]},
        f"V65 · Åby ({date_str} · Omgångsmall)": {"type": "V65", "races": fb[:6]},
        f"GS75 · Åby ({date_str} · Omgångsmall)": {"type": "GS75", "races": fb},
        f"V5 · Åby ({date_str} · Omgångsmall)": {"type": "V5", "races": fb[:5]},
        f"V4 · Åby ({date_str} · Omgångsmall)": {"type": "V4", "races": fb[:4]},
        f"V3 · Åby ({date_str} · Omgångsmall)": {"type": "V3", "races": fb[:3]},
    }
SPORT_SYSTEM_SPECS = {
    "Jokersystemet (3 × [1 Hel + 2 Halv], Min 2 – Max 2)": {"target": 192, "hel": 4, "halv": 6, "mode": "joker"},
    "Reducera Fritt (192 rader · Ombud / Tillsammans)": {"target": 192, "hel": 4, "halv": 6, "mode": "rf"},
    "Reducera Fritt (Anpassad insats)": {"target": None, "hel": 4, "halv": 6, "mode": "rf"},
    "R 4-0-16 (12 rätt)": {"target": 16, "hel": 4, "halv": 0, "mode": "ru"},
    "R 0-7-16 (12 rätt)": {"target": 16, "hel": 0, "halv": 7, "mode": "ru"},
    "R 3-3-24 (12 rätt)": {"target": 24, "hel": 3, "halv": 3, "mode": "ru"},
    "R 4-4-144 (12 rätt)": {"target": 144, "hel": 4, "halv": 4, "mode": "ru"},
    "R 5-4-288 (12 rätt)": {"target": 288, "hel": 5, "halv": 4, "mode": "ru"},
    "R 6-4-648 (12 rätt)": {"target": 648, "hel": 6, "halv": 4, "mode": "ru"},
    "R 7-0-243 (12 rätt)": {"target": 243, "hel": 7, "halv": 0, "mode": "ru"},
    "R 8-0-729 (12 rätt)": {"target": 729, "hel": 8, "halv": 0, "mode": "ru"},
    "U 0-7-12 (12 rätt)": {"target": 12, "hel": 0, "halv": 7, "mode": "ru"},
    "U 3-5-36 (12 rätt)": {"target": 36, "hel": 3, "halv": 5, "mode": "ru"},
    "U 4-5-72 (12 rätt)": {"target": 72, "hel": 4, "halv": 5, "mode": "ru"},
    "U 4-6-144 (12 rätt)": {"target": 144, "hel": 4, "halv": 6, "mode": "ru"},
    "U 5-5-192 (12 rätt)": {"target": 192, "hel": 5, "halv": 5, "mode": "ru"},
    "U 6-5-384 (12 rätt)": {"target": 384, "hel": 6, "halv": 5, "mode": "ru"},
    "Topptipset Reducerat (2 spikar + 2×[1 Hel + 2 Halv] = 16 rader)": {"target": 16, "hel": 2, "halv": 4, "mode": "topp"},
    "Matematiskt system": {"target": None, "hel": 3, "halv": 4, "mode": "math"},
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

@st.cache_data(ttl=240)
def fetch_svs_rounds():
    rounds = {}
    live_ok = False
    for prod, label in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset")]:
        urls = [
            "https://api.spela." + f"svenskaspel.se/draw/1/{prod}/draws",
            "https://api.www." + f"svenskaspel.se/draw/1/{prod}/draws"
        ]

        for url in urls:
            try:
                r = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=10)
                if r.status_code == 200:
                    for d in r.json().get("draws", []):
                        dnum = d.get("drawNumber") or d.get("id")
                        comment = d.get("drawComment") or d.get("productName") or ""
                        close_time = str(d.get("regCloseTime") or d.get("closeTime") or "")[:16].replace("T", " ")
                        matches = []
                        for ev in d.get("drawEvents", []):
                            nr = ev.get("eventNumber")
                            desc = ev.get("eventDescription", f"Match {nr}")
                            sf = ev.get("svenskaFolket") or ev.get("distribution") or {}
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
                            title = f"{label} · Omg {dnum} ({close_time}) {comment}".strip()
                            rounds[title] = {"game_type": label, "rows": len(matches), "matches": matches}
                            live_ok = True
                    if live_ok:
                        break
            except Exception:
                pass
    if not rounds:
        return get_svs_fallback(), False
    return rounds, live_ok
def get_svs_fallback():
    return {
        "Stryktipset · Lördag (17 Mkr Jackpot · Omgångsmall)": {
            "game_type": "Stryktipset", "rows": 13,
            "matches": [
                {"nr": 1, "match": "Arsenal – Everton", "s1": 76, "sx": 15, "s2": 9, "o1": 62, "ox": 22, "o2": 16},
                {"nr": 2, "match": "Man United – Aston Villa", "s1": 46, "sx": 26, "s2": 28, "o1": 49, "ox": 26, "o2": 25},
                {"nr": 3, "match": "Newcastle – Crystal Palace", "s1": 66, "sx": 19, "s2": 15, "o1": 57, "ox": 23, "o2": 20},
                {"nr": 4, "match": "Leeds – Ipswich", "s1": 54, "sx": 24, "s2": 22, "o1": 58, "ox": 23, "o2": 19},
                {"nr": 5, "match": "Nottingham – Brighton", "s1": 34, "sx": 28, "s2": 38, "o1": 35, "ox": 28, "o2": 37},
                {"nr": 6, "match": "Bournemouth – Hull", "s1": 65, "sx": 20, "s2": 15, "o1": 67, "ox": 19, "o2": 14},
                {"nr": 7, "match": "Millwall – QPR", "s1": 41, "sx": 29, "s2": 30, "o1": 39, "ox": 31, "o2": 30},
                {"nr": 8, "match": "Charlton – Birmingham", "s1": 24, "sx": 27, "s2": 49, "o1": 25, "ox": 27, "o2": 48},
                {"nr": 9, "match": "Norwich – Wrexham", "s1": 51, "sx": 26, "s2": 23, "o1": 52, "ox": 26, "o2": 22},
                {"nr": 10, "match": "Portsmouth – West Brom", "s1": 29, "sx": 28, "s2": 43, "o1": 33, "ox": 29, "o2": 38},
                {"nr": 11, "match": "Stoke – Blackburn", "s1": 49, "sx": 27, "s2": 24, "o1": 39, "ox": 29, "o2": 32},
                {"nr": 12, "match": "Wolves – Southampton", "s1": 53, "sx": 25, "s2": 22, "o1": 54, "ox": 25, "o2": 21},
                {"nr": 13, "match": "Peterborough – Oxford", "s1": 28, "sx": 28, "s2": 44, "o1": 35, "ox": 27, "o2": 38},
            ]
        },
        "Europatipset · Söndag (4 Mkr Jackpot · Omgångsmall)": {
            "game_type": "Europatipset", "rows": 13,
            "matches": [
                {"nr": 1, "match": "Inter – Napoli", "s1": 55, "sx": 25, "s2": 20, "o1": 47, "ox": 28, "o2": 25},
                {"nr": 2, "match": "Real Sociedad – Athletic Bilbao", "s1": 38, "sx": 31, "s2": 31, "o1": 36, "ox": 33, "o2": 31},
                {"nr": 3, "match": "Liverpool – Chelsea", "s1": 59, "sx": 22, "s2": 19, "o1": 56, "ox": 23, "o2": 21},
                {"nr": 4, "match": "AIK – Hammarby", "s1": 42, "sx": 27, "s2": 31, "o1": 37, "ox": 30, "o2": 33},
                {"nr": 5, "match": "Malmö FF – Häcken", "s1": 64, "sx": 20, "s2": 16, "o1": 63, "ox": 20, "o2": 17},
                {"nr": 6, "match": "Djurgården – IFK Göteborg", "s1": 57, "sx": 23, "s2": 20, "o1": 52, "ox": 25, "o2": 23},
                {"nr": 7, "match": "Villarreal – Real Betis", "s1": 48, "sx": 26, "s2": 26, "o1": 46, "ox": 27, "o2": 27},
                {"nr": 8, "match": "Roma – Lazio", "s1": 44, "sx": 28, "s2": 28, "o1": 39, "ox": 31, "o2": 30},
                {"nr": 9, "match": "Lyon – Marseille", "s1": 35, "sx": 27, "s2": 38, "o1": 37, "ox": 27, "o2": 36},
                {"nr": 10, "match": "Freiburg – Frankfurt", "s1": 39, "sx": 28, "s2": 33, "o1": 38, "ox": 28, "o2": 34},
                {"nr": 11, "match": "Elfsborg – Sirius", "s1": 56, "sx": 23, "s2": 21, "o1": 55, "ox": 23, "o2": 22},
                {"nr": 12, "match": "Norrköping – Mjällby", "s1": 33, "sx": 28, "s2": 39, "o1": 36, "ox": 28, "o2": 36},
                {"nr": 13, "match": "Braga – Sporting CP", "s1": 21, "sx": 23, "s2": 56, "o1": 24, "ox": 25, "o2": 51},
            ]
        },
        "Topptipset · Kväll (250 000 kr Extra · Omgångsmall)": {
            "game_type": "Topptipset", "rows": 8,
            "matches": [
                {"nr": 1, "match": "Aston Villa – West Ham", "s1": 62, "sx": 21, "s2": 17, "o1": 58, "ox": 23, "o2": 19},
                {"nr": 2, "match": "Atalanta – Fiorentina", "s1": 56, "sx": 24, "s2": 20, "o1": 54, "ox": 24, "o2": 22},
                {"nr": 3, "match": "Sevilla – Celta Vigo", "s1": 49, "sx": 26, "s2": 25, "o1": 41, "ox": 29, "o2": 30},
                {"nr": 4, "match": "Lens – Lille", "s1": 38, "sx": 30, "s2": 32, "o1": 36, "ox": 32, "o2": 32},
                {"nr": 5, "match": "Sunderland – Middlesbrough", "s1": 43, "sx": 28, "s2": 29, "o1": 42, "ox": 29, "o2": 29},
                {"nr": 6, "match": "Getafe – Osasuna", "s1": 40, "sx": 32, "s2": 28, "o1": 38, "ox": 33, "o2": 29},
                {"nr": 7, "match": "Torino – Bologna", "s1": 33, "sx": 31, "s2": 36, "o1": 34, "ox": 31, "o2": 35},
                {"nr": 8, "match": "St. Pauli – Mainz", "s1": 36, "sx": 28, "s2": 36, "o1": 39, "ox": 28, "o2": 33},
            ]
        }
    }
def generate_sport_system(matches, system_name, target_rows, u1_r, u2_r, u3_r, game_type):
    spec = SPORT_SYSTEM_SPECS[system_name]
    mode = spec["mode"]
    if mode in ("joker", "rf") and n_m >= 13 and (spec["target"] == 192 or (target_rows is not None and target_rows >= 192)):
        n_hel, n_halv = 4, 6
    else:
        n_hel = min(spec["hel"], n_m)
        n_halv = min(spec["halv"], n_m - n_hel)

    mode = spec["mode"]

    analyses = []
    for m in matches:
        ev = {s: m[f"o{s.lower()}"] - m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        op = {s: m[f"o{s.lower()}"] for s in ["1", "X", "2"]}
        sp = {s: m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        fp = {"1": min(90, op["1"] * 1.04), "X": op["X"] * 1.02, "2": op["2"] * 0.96}
        score_3f = {s: balanced_3factor_score(op[s] / 100.0, fp[s] / 100.0, sp[s] / 100.0) for s in ["1", "X", "2"]}

        top_s = max(["1", "X", "2"], key=lambda s: sp[s])
        top_ev = ev[top_s]
        is_fall = (top_ev <= -13)
        is_warn = (-12 <= top_ev <= -7)
        best_ev_s = max(["1", "X", "2"], key=lambda s: ev[s])
        has_ev_plus = (ev[best_ev_s] >= 4)
        is_even_or_derby = (abs(op["1"] - op["2"]) <= 12) or (op["X"] >= 29)

        best_s = max(["1", "X", "2"], key=lambda s: score_3f[s])
        spike_score = -999.0 if (is_fall or is_warn or (best_s == "2" and ev["2"] < 0)) else (score_3f[best_s] * 100.0 + (4.0 if best_s == "1" else 0.0))
        val_ratio = round(op[best_ev_s] / max(1, sp[best_ev_s]), 2)

        analyses.append({
            "m": m, "ev": ev, "op": op, "sp": sp, "score_3f": score_3f,
            "top_s": top_s, "is_fall": is_fall, "is_warn": is_warn,
            "best_ev_s": best_ev_s, "has_ev_plus": has_ev_plus,
            "is_even": is_even_or_derby, "spike_score": spike_score, "val_ratio": val_ratio
        })

    ranked = sorted(range(n_m), key=lambda i: analyses[i]["spike_score"], reverse=True)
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
    for extra_hel in hel_sorted[3:]:
        utg_grp_map[extra_hel] = "Fri hel"

    grp_fav_count = {"Utgång 1": 0, "Utgång 2": 0, "Utgång 3": 0}

    for i, item in enumerate(analyses):
        m, ev, op, sp, s3f = item["m"], item["ev"], item["op"], item["sp"], item["score_3f"]
        best_ev_s = item["best_ev_s"]
        if i in spik_idx:
            chosen = [max(["1", "X", "2"], key=lambda s: s3f[s])]
        elif i in halv_idx:
            if item["is_fall"] or item["is_warn"]:
                ts = item["top_s"]
                alt = max([s for s in ["1", "X", "2"] if s != ts], key=lambda s: ev[s] + op[s] * 0.4)
                chosen = [s for s in ["1", "X", "2"] if s in [ts, alt]]
            elif item["is_even"]:
                fav_side = "1" if op["1"] >= op["2"] else "2"
                chosen = [s for s in ["1", "X", "2"] if s in [fav_side, "X"]]
            else:
                t2 = sorted(["1", "X", "2"], key=lambda s: s3f[s], reverse=True)[:2]
                chosen = [s for s in ["1", "X", "2"] if s in t2]
        else:
            chosen = ["1", "X", "2"]

        grp = utg_grp_map.get(i, "–")
        if len(chosen) == 1:
            utg_list = chosen
        elif grp in grp_fav_count:
            fav_c = max(chosen, key=lambda s: op[s])
            ev_c = max(chosen, key=lambda s: ev[s])
            if grp_fav_count[grp] < 1 and not item["is_fall"] and fav_c == ev_c:
                utg_list = [fav_c]
                grp_fav_count[grp] += 1
            elif grp_fav_count[grp] >= 1:
                non_favs = [s for s in chosen if s != fav_c]
                utg_list = [max(non_favs, key=lambda s: ev[s])] if non_favs else [ev_c]
            else:
                utg_list = [ev_c]
                if ev_c == fav_c:
                    grp_fav_count[grp] += 1
        else:
            utg_list = [best_ev_s] if best_ev_s in chosen else [chosen[0]]

        if len(chosen) == 1:
            comment = f"Spikas på {chosen[0]} ({op[chosen[0]]}% chans, {ev[chosen[0]]:+d}% EV) – stabilt 3-faktorstöd."
        elif item["is_fall"]:
            comment = f"Grov överstreckning på {item['top_s']} ({sp[item['top_s']]}% mot {op[item['top_s']]}% chans). Garderas med {best_ev_s} ({ev[best_ev_s]:+d}% EV)."
        elif item["is_warn"]:
            comment = f"Varning på {item['top_s']} ({ev[item['top_s']]:+d}% EV). Tar höjd med {''.join(chosen)}."
        elif item["is_even"]:
            comment = f"Jämn matchbild ({op['1']}-{op['X']}-{op['2']}%) – aktivt krysskydd inkluderat."
        else:
            comment = f"Bästa spelvärde på {best_ev_s} ({ev[best_ev_s]:+d}% EV) i en öppen uppgörelse."

        rf_pct = exact_percentages({s: max(10, s3f[s] * 100.0 + ev[s] * 1.4) for s in ["1", "X", "2"]}, chosen)
        plan.append({
            "nr": m["nr"], "match": m["match"], "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%", "chosen": chosen, "utg_group": grp,
            "utg": "".join(utg_list), "utg_list": utg_list, "rf": rf_pct,
            "best_ev": f"{best_ev_s} ({ev[best_ev_s]:+d}%)", "best_ev_val": ev[best_ev_s],
            "worst_ev_val": min(ev.values()), "min_odds": round(100.0 / max(1, max(op.values())), 2),
            "val_ratio": item["val_ratio"], "is_fall": item["is_fall"], "is_warn": item["is_warn"],
            "has_ev_plus": item["has_ev_plus"], "top_s": item["top_s"], "top_ev": ev[item["top_s"]], "comment": comment
        })
        sign_sets.append(chosen)

    base_combos = list(itertools.product(*sign_sets))
    if mode in ("joker", "rf", "topp"):
        utg_filt = []
        for c in base_combos:
            h1 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 1" and s in plan[i]["utg_list"])
            h2 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 2" and s in plan[i]["utg_list"])
            h3 = sum(1 for i, s in enumerate(c) if plan[i]["utg_group"] == "Utgång 3" and s in plan[i]["utg_list"])
            if mode == "topp" and (h1 == 2) and (h2 == 2):
                utg_filt.append(c)
            elif mode != "topp" and (u1_r[0] <= h1 <= u1_r[1]) and (u2_r[0] <= h2 <= u2_r[1]) and (u3_r[0] <= h3 <= u3_r[1]):
                utg_filt.append(c)
        if not utg_filt:
            utg_filt = base_combos
    else:
        utg_filt = base_combos

    desired = spec["target"] if spec["target"] is not None else target_rows
    if mode != "math" and len(utg_filt) > desired:
        step = len(utg_filt) / desired
        final_rows = [utg_filt[int(i * step)] for i in range(desired)]
    else:
        final_rows = utg_filt

    txt_out = "\n".join([game_type] + ["E," + ",".join(r) for r in final_rows])
    return plan, txt_out, len(base_combos), len(final_rows)
KAMBI_URL = "https://eu-offering-api." + "https://kambicdn.com{sport}/all/all/all/matches.json?lang=sv_SE&market=SE&client_id=2&channel_id=1&includeParticipants=true&useCombined=true"

@st.cache_data(ttl=240)
def fetch_atg_sport_pool(sport_key="football", count=5):
    sport_path = "ice_hockey" if sport_key == "hockey" else "football"
    try:
        r = requests.get(KAMBI_URL.format(sport=sport_path), headers=HEADERS, proxies=PROXIES, timeout=10)
        if r.status_code == 200:
            events = r.json().get("events", [])
            parsed = []
            for item in events:
                ev = item.get("event", {})
                comp = str(ev.get("group") or ev.get("englishName") or "")
                if any(x in comp.lower() for x in ("esport", "virtual", "2x4", "2x6")):
                    continue
                home, away = ev.get("homeName") or "", ev.get("awayName") or ""
                if not home or not away:
                    continue
                offers = item.get("betOffers", [])
                o1 = ox = o2 = None
                ov = un = 1.90
                target_line = 5.5 if sport_key == "hockey" else 2.5
                for off in offers:
                    outcomes = off.get("outcomes", [])
                    crit = off.get("criterion", {})
                    if len(outcomes) == 3 and not o1:
                        for oc in outcomes:
                            t, pr = oc.get("type", ""), (oc.get("odds") or 0) / 1000.0
                            if pr > 1.0:
                                if t == "OT_ONE": o1 = pr
                                elif t == "OT_CROSS": ox = pr
                                elif t == "OT_TWO": o2 = pr
                    elif any(oc.get("type") in ("OT_OVER", "OT_UNDER") for oc in outcomes):
                        line = (crit.get("line") or 0) / 1000.0
                        if abs(line - target_line) < 0.01:
                            for oc in outcomes:
                                pr = (oc.get("odds") or 0) / 1000.0
                                if pr > 1.0:
                                    if oc.get("type") == "OT_OVER": ov = pr
                                    elif oc.get("type") == "OT_UNDER": un = pr
                if o1 and ox and o2:
                    inv = (1 / o1) + (1 / ox) + (1 / o2)
                    p1, px, p2 = round((1 / o1) / inv * 100), round((1 / ox) / inv * 100), round((1 / o2) / inv * 100)
                    inv_ou = (1 / ov) + (1 / un)
                    po, pu = round((1 / ov) / inv_ou * 100), round((1 / un) / inv_ou * 100)
                    s1 = min(85, p1 + (4 if p1 > 50 else -2))
                    parsed.append({
                        "match": f"{home} – {away}", "comp": comp, "o1": o1, "ox": ox, "o2": o2,
                        "ov": ov, "un": un, "p1": p1, "px": px, "p2": p2, "po": po, "pu": pu,
                        "s1": s1, "sx": px, "s2": max(5, 100 - s1 - px)
                    })
                if len(parsed) >= count:
                    break
            if len(parsed) >= count:
                return parsed[:count], True
    except Exception:
        pass

    if sport_key == "hockey":
        return [
            {"match": "NY Rangers – San Jose Sharks", "comp": "NHL", "o1": 1.52, "ox": 4.80, "o2": 5.20, "ov": 1.75, "un": 2.08, "p1": 60, "px": 19, "p2": 21, "po": 54, "pu": 46, "s1": 74, "sx": 14, "s2": 12},
            {"match": "Colorado Avalanche – Calgary Flames", "comp": "NHL", "o1": 1.68, "ox": 4.40, "o2": 4.20, "ov": 1.72, "un": 2.12, "p1": 55, "px": 21, "p2": 24, "po": 55, "pu": 45, "s1": 64, "sx": 18, "s2": 18},
            {"match": "Toronto Maple Leafs – Tampa Bay", "comp": "NHL", "o1": 2.25, "ox": 4.10, "o2": 2.65, "ov": 1.68, "un": 2.18, "p1": 42, "px": 23, "p2": 35, "po": 56, "pu": 44, "s1": 44, "sx": 22, "s2": 34},
            {"match": "Frölunda HC – Färjestad BK", "comp": "SHL", "o1": 2.15, "ox": 3.95, "o2": 2.85, "ov": 2.05, "un": 1.76, "p1": 44, "px": 24, "p2": 32, "po": 46, "pu": 54, "s1": 45, "sx": 24, "s2": 31},
            {"match": "Skellefteå AIK – Luleå HF", "comp": "SHL", "o1": 2.05, "ox": 3.90, "o2": 3.05, "ov": 2.15, "un": 1.68, "p1": 46, "px": 24, "p2": 30, "po": 44, "pu": 56, "s1": 54, "sx": 22, "s2": 24},
        ], False
    return [
        {"match": "Arsenal – Everton", "comp": "Premier League", "o1": 1.38, "ox": 4.90, "o2": 8.50, "ov": 1.74, "un": 2.10, "p1": 68, "px": 19, "p2": 13, "po": 55, "pu": 45, "s1": 81, "sx": 12, "s2": 7},
        {"match": "Liverpool – Chelsea", "comp": "Premier League", "o1": 1.72, "ox": 4.05, "o2": 4.45, "ov": 1.62, "un": 2.30, "p1": 55, "px": 23, "p2": 22, "po": 59, "pu": 41, "s1": 57, "sx": 22, "s2": 21},
        {"match": "Inter – Napoli", "comp": "Serie A", "o1": 1.95, "ox": 3.55, "o2": 3.90, "ov": 1.98, "un": 1.84, "p1": 48, "px": 26, "p2": 26, "po": 48, "pu": 52, "s1": 55, "sx": 24, "s2": 21},
        {"match": "Real Sociedad – Athletic Bilbao", "comp": "La Liga", "o1": 2.55, "ox": 3.10, "o2": 2.95, "ov": 2.25, "un": 1.64, "p1": 37, "px": 30, "p2": 33, "po": 42, "pu": 58, "s1": 39, "sx": 30, "s2": 31},
        {"match": "Bayern München – RB Leipzig", "comp": "Bundesliga", "o1": 1.55, "ox": 4.60, "o2": 5.30, "ov": 1.48, "un": 2.65, "p1": 61, "px": 21, "p2": 18, "po": 64, "pu": 36, "s1": 63, "sx": 20, "s2": 17},
        {"match": "Atalanta – Fiorentina", "comp": "Serie A", "o1": 1.82, "ox": 3.75, "o2": 4.20, "ov": 1.78, "un": 2.04, "p1": 52, "px": 25, "p2": 23, "po": 53, "pu": 47, "s1": 51, "sx": 25, "s2": 24},
        {"match": "Villarreal – Real Betis", "comp": "La Liga", "o1": 2.05, "ox": 3.60, "o2": 3.50, "ov": 1.85, "un": 1.95, "p1": 46, "px": 26, "p2": 28, "po": 51, "pu": 49, "s1": 45, "sx": 27, "s2": 28},
        {"match": "Lyon – Marseille", "comp": "Ligue 1", "o1": 2.45, "ox": 3.45, "o2": 2.80, "ov": 1.72, "un": 2.12, "p1": 38, "px": 27, "p2": 35, "po": 55, "pu": 45, "s1": 36, "sx": 28, "s2": 36},
        {"match": "Malmö FF – Häcken", "comp": "Allsvenskan", "o1": 1.62, "ox": 4.15, "o2": 4.95, "ov": 1.66, "un": 2.22, "p1": 58, "px": 23, "p2": 19, "po": 57, "pu": 43, "s1": 62, "sx": 21, "s2": 17},
    ][:count], False
st.markdown("## 🏆 Spel-AI Pro · Helautomatisk 1-klickskupong")
st.caption("Balanserad 3-faktormodell (45 % skarpa odds · 30 % form & förutsättningar · 25 % EV+) · Open Stretch & Jokersystemet")

tabs = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "🎯 Enskilda Spel (Trav & Sport EV+)",
    "🏒 Daily 5 & Big 9 (ATG Sport)",
    "📊 Mina Spel & Resultat"
])

with tabs[0]:
    st.subheader("📅 Tävlingskalender · Snabbval till Travbyggaren")
    c1, c2, c3 = st.columns(3)
    d0 = datetime.now().strftime("%Y-%m-%d")
    d1 = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    d2 = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    with c1:
        st.markdown(f"<div class='card'><h4>🔥 I dag ({d0})</h4><p>V86 / V64 / V5 · Topptipset · Daily 5</p></div>", unsafe_allow_html=True)
        if st.button("Ladda I dag i Travbyggaren", key="cal_d0", use_container_width=True):
            st.session_state.trav_date = d0
            st.success(f"Datum satt till {d0}!")
    with c2:
        st.markdown(f"<div class='card'><h4>⭐ I morgon ({d1})</h4><p>V75 / V85 · Stryktipset · Big 9</p></div>", unsafe_allow_html=True)
        if st.button("Ladda I morgon i Travbyggaren", key="cal_d1", use_container_width=True):
            st.session_state.trav_date = d1
            st.success(f"Datum satt till {d1}!")
    with c3:
        st.markdown(f"<div class='card'><h4>📆 Övermorgon ({d2})</h4><p>GS75 / V64 · Europatipset · Daily 5</p></div>", unsafe_allow_html=True)
        if st.button("Ladda Övermorgon i Travbyggaren", key="cal_d2", use_container_width=True):
            st.session_state.trav_date = d2
            st.success(f"Datum satt till {d2}!")

with tabs[1]:
    st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")
    games_dict, is_atg_live = fetch_atg_games(st.session_state.trav_date)
    if is_atg_live:
        st.markdown("<span class='live-pill'>🟢 Live-data hämtad från ATG (odds, streck, spår, balans & strykningar)</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservläge (ATG-API ej nåbart – Åby Open Stretch-mall aktiv)</span>", unsafe_allow_html=True)

    ct1, ct2, ct3 = st.columns([1.8, 1.1, 1.1])
    with ct1:
        trav_pool = st.selectbox("Omgång / Streckspel", list(games_dict.keys()), key="trav_pool_sel")
    game_data = games_dict[trav_pool]
    gtype, races = game_data["type"], game_data["races"]
    radpris = TRAV_RADPRISER.get(gtype, 0.60)
    with ct2:
        max_insats = st.number_input(f"Max insats kr (radpris {radpris:.2f} kr)", min_value=12, max_value=25000, value=360, step=12, key="trav_budget")
    with ct3:
        st.write("")
        build_trav = st.button("⚡ 1-Klicks-kupong (Omanalysera)", type="primary", key="build_trav_btn", use_container_width=True)

    pool_key = f"{trav_pool}_{st.session_state.trav_date}"
    if pool_key not in st.session_state.trav_selected or build_trav:
        sel_map, scr_map = {}, {}
        budget_rows = max(1, int(max_insats // radpris))
        target_spikes = 2 if len(races) >= 7 else (1 if len(races) >= 5 else 0)
        spike_candidates = []
        for idx, r in enumerate(races):
            active = [h for h in r["horses"] if not h["scratched"]]
            if active and is_safe_trav_spike(active[0], r["dist"]):
                spike_candidates.append((active[0]["ai_pct"] + active[0]["ev"], idx))
        spike_candidates.sort(reverse=True)
        chosen_spike_avds = {idx for _, idx in spike_candidates[:target_spikes]}

        for idx, r in enumerate(races):
            scr_list = r.get("scratched", [])
            horses = [h for h in r["horses"] if not h["scratched"]]
            top_h = horses[0]
            if idx in chosen_spike_avds:
                picks = [top_h["nr"]]
            elif top_h["streck"] >= 68 and top_h["ev"] <= -10:
                picks = [h["nr"] for h in horses[1:4]]
            else:
                picks = [h["nr"] for h in horses[:3]]
            sel_map[idx + 1] = sorted(picks)
            scr_map[idx + 1] = list(scr_list)

        while np.prod([max(1, len(v)) for v in sel_map.values()]) > budget_rows:
            guardable = [k for k, v in sel_map.items() if len(v) > 1]
            if not guardable:
                break
            longest_avd = max(guardable, key=lambda k: len(sel_map[k]))
            sel_map[longest_avd] = sel_map[longest_avd][:-1]

        st.session_state.trav_selected[pool_key] = sel_map
        st.session_state.trav_scratched[pool_key] = scr_map
    sel_map = st.session_state.trav_selected[pool_key]
    scr_map = st.session_state.trav_scratched[pool_key]

    avd_lists = [sel_map[i + 1] if sel_map[i + 1] else [races[i]["horses"][0]["nr"]] for i in range(len(races))]
    final_trav_rows = len(list(itertools.product(*avd_lists)))
    total_trav_cost = round(final_trav_rows * radpris, 2)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Systemtyp", f"Rakt {gtype} ({sum(1 for v in sel_map.values() if len(v)==1)} spikar)")
    m2.metric("Antal rader", f"{final_trav_rows} rader")
    m3.metric("Kupongkostnad", f"{total_trav_cost:.2f} kr")
    m4.metric("Kvar till maxbudget", f"{max_insats - total_trav_cost:+.2f} kr")
    st.session_state["active_trav_analysis"] = {"pool": trav_pool, "date": st.session_state.trav_date, "races": races}

    col_main, col_side = st.columns([2.35, 1.0])
    spike_summary_lines, faded_summary_lines = [], []

    with col_main:
        for idx, r in enumerate(races):
            avd_nr = idx + 1
            horses = r["horses"]
            top_h = horses[0]
            is_fall = (top_h["streck"] >= 68 and top_h["ev"] <= -10)
            is_warn = (top_h["streck"] >= 58 and -10 < top_h["ev"] <= -6)
            badge_html = ""
            if len(sel_map[avd_nr]) == 1:
                sp_h = next((h for h in horses if h["nr"] == sel_map[avd_nr][0]), top_h)
                badge_html = f"<span class='badge-green'>🔒 SPIK: #{sp_h['nr']} {sp_h['namn']}</span>"
                spike_summary_lines.append(f"Avd {avd_nr}: #{sp_h['nr']} {sp_h['namn']} ({sp_h['odds_prob']:.0f}% vinstchans, {sp_h['ev']:+.0f}% EV)")
            elif is_fall:
                badge_html = f"<span class='badge-red'>⚠️ FÄLL FAVORIT: #{top_h['nr']} {top_h['namn']} ({top_h['streck']:.0f}% streck / {top_h['ev']:+.0f}% EV)</span>"
                if top_h["nr"] not in sel_map[avd_nr]:
                    faded_summary_lines.append(f"Avd {avd_nr}: #{top_h['nr']} {top_h['namn']} ({top_h['streck']:.0f}% streck mot {top_h['odds_prob']:.0f}% chans)")
            elif is_warn:
                badge_html = f"<span class='badge-yellow'>⚡ VARNING PÅ FAVORIT: #{top_h['nr']} {top_h['namn']} ({top_h['ev']:+.0f}% EV)</span>"

            comment_txt = generate_trav_comment(r, sel_map[avd_nr])
            st.markdown(f"<div class='card'><div><strong>Avd {avd_nr}</strong> · {r['dist']} · <strong>Uttagna: {sel_map[avd_nr]}</strong> {badge_html}</div><div class='comment-txt'>💬 {comment_txt}</div></div>", unsafe_allow_html=True)
            btn_cols = st.columns(15)
            for h_num in range(1, 16):
                with btn_cols[h_num - 1]:
                    is_sel, is_scr = (h_num in sel_map[avd_nr]), (h_num in scr_map[avd_nr])
                    if st.button(f"🚫{h_num}" if is_scr else f"{h_num}", key=f"tr_{pool_key}_{avd_nr}_{h_num}", type="primary" if is_sel else "secondary", use_container_width=True):
                        if not is_scr:
                            if is_sel and len(sel_map[avd_nr]) > 1:
                                sel_map[avd_nr].remove(h_num)
                            elif not is_sel and len(sel_map[avd_nr]) < 5:
                                sel_map[avd_nr] = sorted(sel_map[avd_nr] + [h_num])
                            st.rerun()

    with col_side:
        st.markdown("### 📊 A-B-C-rank & Poäng (1–3)")
        st.caption("3p = A-häst / Spik · 2p = B-häst / EV+ · 1p = C-häst / Rensare")
        for idx, r in enumerate(races):
            avd_nr = idx + 1
            rows_html = ""
            for h in r["horses"][:6]:
                if h["scratched"]:
                    rows_html += f"<div style='color:#dc2626;text-decoration:line-through;font-size:0.8rem;'>#{h['nr']} {h['namn']} (Struken)</div>"
                else:
                    rows_html += f"<div style='font-size:0.81rem;margin-bottom:3px;'><span class='rank-{h['rank'].lower()}'>{h['rank']}</span><span class='pt-{h['pts']}'>{h['pts']}p</span><strong>#{h['nr']} {h['namn']}</strong> · S:{h['streck']:.0f}% O:{h['odds_prob']:.0f}% ({h['ev']:+.0f}%)</div>"
            st.markdown(f"<div class='side-card'><strong>Avd {avd_nr}</strong>{rows_html}</div>", unsafe_allow_html=True)

    share_lines = [f"🐎 {trav_pool} ({st.session_state.trav_date}) – {final_trav_rows} rader ({total_trav_cost:.0f} kr)"]
    share_lines.append("🔒 Spikar: " + (", ".join(spike_summary_lines) if spike_summary_lines else "Garderat system utan spik"))
    if faded_summary_lines:
        share_lines.append("⚠️ Fällda favoriter: " + " | ".join(faded_summary_lines))
    for idx, r in enumerate(races):
        share_lines.append(f"Avd {idx+1}: {sel_map[idx+1]} – {generate_trav_comment(r, sel_map[idx+1])}")
    trav_share_text = "\n".join(share_lines)

    b_col1, b_col2 = st.columns(2)
    with b_col1:
        with st.popover("📋 Kopiera sammanfattning till andelsköpare", use_container_width=True):
            st.caption("Klicka på kopieringsikonen uppe till höger i rutan för att klistra in i Tillsammans-chatten:")
            st.code(trav_share_text, language="text")
    with b_col2:
        if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_btn", use_container_width=True):
            st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{trav_pool} ({st.session_state.trav_date})", "Typ": "Trav", "Rader": final_trav_rows, "Insats (kr)": total_trav_cost, "Vinst (kr)": 0.0, "Status": "Inlämnad"})
            save_bets(st.session_state.submitted_bets)
            st.success("✅ Kupongen har loggats i Mina Spel & Resultat!")
with tabs[2]:
    st.subheader("⚽ Stryktipset · Europatipset · Topptipset (Live Svenska Spel-data)")
    rounds_dict, is_svs_live = fetch_svs_rounds()
    if is_svs_live:
        st.markdown("<span class='live-pill'>🟢 Live-data hämtad från Svenska Spel (Svenska Folket & Marknadsodds)</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservläge (Svenska Spel API ej nåbart – komplett omgångsmall aktiv)</span>", unsafe_allow_html=True)

    cs1, cs2, cs3, cs4 = st.columns([2.2, 2.0, 1.0, 1.1])
    with cs1:
        selected_round_name = st.selectbox("Välj omgång", list(rounds_dict.keys()), key="sport_round_sel")
    round_data = rounds_dict[selected_round_name]
    game_type, n_matches = round_data["game_type"], round_data["rows"]

    if game_type == "Topptipset":
        avail_systems = ["Topptipset Reducerat (2 spikar + 2×[1 Hel + 2 Halv] = 16 rader)", "Matematiskt system"]
    else:
        avail_systems = [s for s in SPORT_SYSTEM_SPECS.keys() if "Topptipset" not in s]

    with cs2:
        selected_system = st.selectbox("Spelsätt (R- / U- / 192 / Jokersystemet)", avail_systems, key="sport_sys_sel")
    spec = SPORT_SYSTEM_SPECS[selected_system]
    with cs3:
        budget_kr = st.number_input("Budget (kr)", min_value=1, max_value=10000, value=192 if game_type != "Topptipset" else 16, step=16, key="sport_budget_kr")
    with cs4:
        calc_target_rows = spec["target"] if spec["target"] is not None else int(budget_kr)
        st.write("")
        st.button("⚡ 1-Klicks-kupong", type="primary", key="build_sport_btn", use_container_width=True)

    if spec["mode"] in ("joker", "rf"):
        st.markdown("**🎯 Jokersystemet / Utgångsgrupper (3 × [1 Hel + 2 Halv] · Balanserad 1 favorit + 2 EV+-drag per grupp)**")
        ug1, ug2, ug3 = st.columns(3)
        with ug1:
            u1_range = st.slider("Utgång 1 · Min–Max träffar", 0, 3, (2, 2), key="u1_sl")
        with ug2:
            u2_range = st.slider("Utgång 2 · Min–Max träffar", 0, 3, (2, 2), key="u2_sl")
        with ug3:
            u3_range = st.slider("Utgång 3 · Min–Max träffar", 0, 3, (2, 2), key="u3_sl")
    else:
        u1_range = u2_range = u3_range = (0, 3)

    plan, txt_export, base_rows, actual_rows = generate_sport_system(
        round_data["matches"], selected_system, calc_target_rows, u1_range, u2_range, u3_range, game_type
    )

    sm1, sm2, sm3 = st.columns(3)
    sm1.metric("Grundrader (matematisk ram)", f"{base_rows} rader")
    sm2.metric("Inlämningsklara enkelrader", f"{actual_rows} rader")
    sm3.metric("Total kostnad", f"{actual_rows} kr")
    st.session_state["active_sport_analysis"] = {"round": selected_round_name, "plan": plan}

    sport_spikes, sport_fades = [], []
    for row in plan:
        c1, c2, c3, c4, c5 = st.columns([2.6, 1.3, 2.3, 1.3, 1.0])
        badges = ""
        if row["is_fall"]:
            badges += f"<span class='badge-red'>🔴 FAVORIT ATT FÄLLA ({row['top_s']} {row['top_ev']:+d}%)</span>"
            sport_fades.append(f"Match {row['nr']} {row['match']} ({row['top_s']} {row['top_ev']:+d}% EV)")
        elif row["is_warn"]:
            badges += f"<span class='badge-yellow'>🟡 VARNING PÅ FAVORIT ({row['top_s']} {row['top_ev']:+d}%)</span>"
        if row["has_ev_plus"]:
            badges += f"<span class='badge-green'>🟢 EV+ DRAG ({row['best_ev']})</span>"
        if len(row["chosen"]) == 1:
            sport_spikes.append(f"Match {row['nr']} {row['match']} ({row['chosen'][0]})")

        c1.markdown(f"**{row['nr']}. {row['match']}** {badges}<div class='comment-txt'>💬 {row['comment']}</div>", unsafe_allow_html=True)
        c2.caption(f"Streck: {row['streck_str']}\nOdds: {row['odds_str']}")

        pills_html = ""
        for s in ["1", "X", "2"]:
            cls = "sign-active" if s in row["chosen"] else "sign-inactive"
            lbl = f"{s} · {row['rf'][s]}%" if spec["mode"] == "rf" else s
            pills_html += f"<span class='{cls}'>{lbl}</span>"
        c3.markdown(pills_html, unsafe_allow_html=True)
        c3.markdown(pills_html, unsafe_allow_html=True)
        if spec["mode"] in ("joker", "rf", "topp"):
            if row["utg_group"] == "Fri hel":
                utg_disp = "Fri hel (1X2)"
            elif row["utg_group"] != "–":
                utg_disp = f"{row['utg_group']}: {row['utg']}"
            else:
                utg_disp = f"Spik: {row['utg']}"
            c4.markdown(f"<span class='utg-box'>{utg_disp}</span>", unsafe_allow_html=True)
        else:
            c4.caption(f"Värdekvot: {row['val_ratio']:.2f}")
        c5.markdown(f"**{row['best_ev']}**")

        else:
            c4.caption(f"Värdekvot: {row['val_ratio']:.2f}")
        c5.markdown(f"**{row['best_ev']}**")

    st.divider()
    sport_share_lines = [f"⚽ {selected_round_name} · {selected_system} ({actual_rows} rader / {actual_rows} kr)"]
    sport_share_lines.append("🔒 Spikar: " + (", ".join(sport_spikes) if sport_spikes else "Inga spikar"))
    if sport_fades:
        sport_share_lines.append("⚠️ Fällda favoriter: " + " | ".join(sport_fades))
    for r in plan:
        sport_share_lines.append(f"{r['nr']}. {r['match']} [{''.join(r['chosen'])}] – {r['comment']}")
    sport_share_text = "\n".join(sport_share_lines)

    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        st.download_button(label=f"📥 Ladda ner .txt-enkelradsfil ({actual_rows} rader)", data=txt_export, file_name=f"{game_type.lower()}_{actual_rows}rader.txt", mime="text/plain", use_container_width=True)
    with ex2:
        with st.popover("📋 Kopiera sammanfattning till andelsköpare", use_container_width=True):
            st.caption("Kopiera texten nedan till Svenska Spel Tillsammans-chatten:")
            st.code(sport_share_text, language="text")
    with ex3:
        if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_btn", use_container_width=True):
            st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{selected_round_name} ({selected_system})", "Typ": "Sport", "Rader": actual_rows, "Insats (kr)": float(actual_rows), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
            save_bets(st.session_state.submitted_bets)
            st.success("✅ Kupongen har sparats under Mina Spel & Resultat!")
with tabs[3]:
    st.subheader("🎯 Enskilda Spel · Direkt kopplade till din pågående analys")
    st.caption("Hämtar automatiskt hästar, odds och EV+ från vald travomgång samt de starkaste oddsspelen från vald sportkupong.")
    es_trav_col, es_sport_col = st.columns(2)

    with es_trav_col:
        st.markdown("### 🐎 Enskilda ATG-spel (Kopplade till Travfliken)")
        t_ctx = st.session_state.get("active_trav_analysis")
        if not t_ctx or not t_ctx.get("races"):
            st.info("Öppna fliken 'Trav & Kupongbyggare' först så laddas omgångens hästar in här automatiskt.")
        else:
            t_races = t_ctx["races"]
            st.caption(f"Aktiv omgång: **{t_ctx['pool']}** ({t_ctx['date']})")
            all_t_horses = [{"avd": r["avd"], "dist": r["dist"], "h": h} for r in t_races for h in r["horses"] if not h["scratched"]]
            ev_sorted = sorted(all_t_horses, key=lambda x: x["h"]["ev"], reverse=True)
            ai_sorted = sorted(all_t_horses, key=lambda x: x["h"]["ai_pct"], reverse=True)

            t_bet_type = st.selectbox("Välj ATG-spelform", ["Vinnare (EV+)", "Plats (EV+)", "Tvilling (A × A/B)", "Komb (1:a × 2:a)", "Trio (Högvärde)", "Dagens Dubbel / Lunch Dubbel (DD/LD)"], key="es_trav_type")
            t_stake = st.number_input("Total insats (kr)", min_value=5, max_value=5000, value=50, step=5, key="es_trav_stake")

            if ("Vinnare" in t_bet_type or "Plats" in t_bet_type) and ev_sorted:
                is_plats = "Plats" in t_bet_type
                for idx_v, item in enumerate(ev_sorted[:3], start=1):
                    h = item["h"]
                    mode_lbl = "Plats" if is_plats else "Vinnare"
                    lbl = f"{mode_lbl} · {t_ctx['pool']} Avd {item['avd']}: #{h['nr']} {h['namn']} @ {h['odds']:.2f}"
                    extra_info = f"Platschans: ~{min(88, round(h['ai_pct']*1.65))}%" if is_plats else f"Verklig chans: {h['odds_prob']:.0f}% · Streck: {h['streck']:.0f}%"
                    st.markdown(f"<div class='card'><strong>#{idx_v} Avd {item['avd']} · #{h['nr']} {h['namn']}</strong> ({h['kusk']})<br>Vinnarodds: <strong>{h['odds']:.2f}</strong> · {extra_info} · <span class='badge-green'>EV {h['ev']:+.1f}%</span></div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga {mode_lbl} #{h['nr']} {h['namn']} ({t_stake} kr)", key=f"log_vp_{mode_lbl}_{idx_v}"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": 1, "Insats (kr)": float(t_stake), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets)
                        st.success("Sparat i Mina Spel & Resultat!")
            elif "Tvilling" in t_bet_type or "Komb" in t_bet_type:
                avd_choice = st.selectbox("Välj avdelning", [f"Avd {r['avd']} · {r['dist']}" for r in t_races], key="es_tv_avd")
                sel_avd_idx = int(avd_choice.split()[1]) - 1
                act = [h for h in t_races[sel_avd_idx]["horses"] if not h["scratched"]]
                if len(act) >= 3:
                    title_sp = "Komb (1:a × 2:a)" if "Komb" in t_bet_type else "Tvilling (A × A/B)"
                    desc_sp = f"{title_sp} · {t_ctx['pool']} Avd {sel_avd_idx+1}: #{act[0]['nr']} {act[0]['namn']} × #{act[1]['nr']}, #{act[2]['nr']}"
                    st.markdown(f"<div class='card'><strong>{title_sp} · Avd {sel_avd_idx+1}</strong><br>Utgång (A): <strong>#{act[0]['nr']} {act[0]['namn']}</strong> ({act[0]['ai_pct']:.0f}%) × <strong>#{act[1]['nr']} {act[1]['namn']}</strong>, <strong>#{act[2]['nr']} {act[2]['namn']}</strong> (2 rader)</div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga {title_sp} ({t_stake} kr)", key="log_tv_komb"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": desc_sp, "Typ": "Enskilt Trav", "Rader": 2, "Insats (kr)": float(t_stake), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets)
                        st.success("Sparat i Mina Spel & Resultat!")
            elif "Trio" in t_bet_type and ai_sorted:
                top_avd = ai_sorted[0]["avd"]
                t_act = [h for h in t_races[top_avd - 1]["horses"] if not h["scratched"]]
                if len(t_act) >= 4:
                    desc_trio = f"Trio · {t_ctx['pool']} Avd {top_avd}: 1:a #{t_act[0]['nr']} / 2:a-3:e #{t_act[1]['nr']}, #{t_act[2]['nr']}, #{t_act[3]['nr']} (6 rader)"
                    st.markdown(f"<div class='card'><strong>🏆 Högvärdes-Trio · Avd {top_avd}</strong><br>1:a: <strong>#{t_act[0]['nr']} {t_act[0]['namn']}</strong> × 2:a–3:e: <strong>#{t_act[1]['nr']}, #{t_act[2]['nr']}, #{t_act[3]['nr']}</strong> (6 rader)</div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga Trio ({t_stake} kr)", key="log_trio_btn"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": desc_trio, "Typ": "Enskilt Trav", "Rader": 6, "Insats (kr)": float(t_stake), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets)
                        st.success("Sparat i Mina Spel & Resultat!")
            elif "DD/LD" in t_bet_type and len(t_races) >= 2:
                r1 = [h for h in t_races[-2]["horses"] if not h["scratched"]]
                r2 = [h for h in t_races[-1]["horses"] if not h["scratched"]]
                if len(r1) >= 2 and len(r2) >= 2:
                    desc_dd = f"DD/LD · {t_ctx['pool']}: #{r1[0]['nr']},#{r1[1]['nr']} × #{r2[0]['nr']},#{r2[1]['nr']} (4 rader)"
                    st.markdown(f"<div class='card'><strong>🔥 DD/LD</strong><br>Avd {len(t_races)-1}: <strong>#{r1[0]['nr']} {r1[0]['namn']}</strong>, <strong>#{r1[1]['nr']} {r1[1]['namn']}</strong> × Avd {len(t_races)}: <strong>#{r2[0]['nr']} {r2[0]['namn']}</strong>, <strong>#{r2[1]['nr']} {r2[1]['namn']}</strong> (4 rader)</div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga DD/LD ({t_stake} kr)", key="log_dd_btn"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": desc_dd, "Typ": "Enskilt Trav", "Rader": 4, "Insats (kr)": float(t_stake), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets)
                        st.success("Sparat i Mina Spel & Resultat!")

    with es_sport_col:
        st.markdown("### ⚽ Enskilda Sportspel · EV+ & 1/4 Kelly")
        s_ctx = st.session_state.get("active_sport_analysis")
        bankroll_es = st.number_input("Spelkassa för Kelly-beräkning (kr)", min_value=100, max_value=500000, value=5000, step=100, key="es_sport_bank")
        if not s_ctx or not s_ctx.get("plan"):
            st.info("Öppna fliken 'Stryktipset · Europatipset · Topptipset' först så hämtas kupongens EV+-drag in hit.")
        else:
            st.caption(f"Aktiv kupong: **{s_ctx['round']}**")
            top_ev_m = [m for m in sorted(s_ctx["plan"], key=lambda x: x["best_ev_val"], reverse=True) if m["best_ev_val"] >= 3][:4]
            if not top_ev_m:
                st.warning("Inga enskilda matcher på denna kupong når upp till minst +3 % EV.")
            else:
                for idx_s, m in enumerate(top_ev_m, start=1):
                    sign_pick = m["best_ev"].split()[0]
                    est_odds = round(max(1.65, m["min_odds"] * 1.15), 2)
                    true_p = min(0.85, (1.0 / est_odds) + (m["best_ev_val"] / 100.0))
                    kelly_kr = round(max(20.0, ((est_odds - 1.0) * true_p - (1.0 - true_p)) / (est_odds - 1.0) * 0.25 * bankroll_es), 0)
                    st.markdown(f"<div class='card'><strong>#{idx_s} {m['nr']}. {m['match']}</strong> → Spel: <strong>{sign_pick}</strong> <span class='badge-green'>EV {m['best_ev_val']:+d}%</span><br>Est. marknadsodds: <strong>{est_odds:.2f}</strong> · Rekommenderad insats (1/4 Kelly): <strong>{kelly_kr:.0f} kr</strong><div class='comment-txt'>💬 {m['comment']}</div></div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga Singel {m['match']} ({sign_pick}) · {kelly_kr:.0f} kr", key=f"log_sp_ev_{idx_s}"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"Singel EV+: {m['match']} ({sign_pick}) @ {est_odds:.2f}", "Typ": "Enskilt Sport", "Rader": 1, "Insats (kr)": float(kelly_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets)
                        st.success("Sparat i Mina Spel & Resultat!")
with tabs[4]:
    st.subheader("🏒 Daily 5 & Big 9 (Live ATG Sport-data + skärmdumpsstöd)")
    st.caption("Kopplar mållinjen (Ö/U 2,5 i fotboll · Ö/U 5,5 i hockey) strikt till marknadens mållinjeodds kombinerat med EV+ och Empty Net-skydd.")

    d_col1, d_col2 = st.columns([1.2, 1.0])
    with d_col1:
        pool_choice = st.radio("Välj spelform", ["Daily 5 Hockey", "Daily 5 Fotboll", "Big 9 Fotboll"], horizontal=True)
    with d_col2:
        d_budget = st.number_input("Max insats kr (radpris 1 kr)", min_value=10, max_value=5000, value=96, step=8)

    sport_k = "hockey" if "Hockey" in pool_choice else "football"
    m_cnt = 9 if "Big 9" in pool_choice else 5
    pool_matches, is_kambi_live = fetch_atg_sport_pool(sport_k, m_cnt)
    if is_kambi_live:
        st.markdown("<span class='live-pill'>🟢 Live-odds & mållinjer hämtade från ATG Sport / Kambi</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='fallback-pill'>🟡 Reservmall laddad (klistra in live-streck eller ladda upp skärmdump nedan)</span>", unsafe_allow_html=True)

    for idx, m in enumerate(pool_matches, start=1):
        ev1, ev2 = m["p1"] - m["s1"], m["p2"] - m["s2"]
        fav_side = "1" if m["s1"] >= m["s2"] else "2"
        fav_streck = max(m["s1"], m["s2"])
        fav_ev = ev1 if fav_side == "1" else ev2
        ou_line = "5,5" if sport_k == "hockey" else "2,5"
        ou_pick = "Ö" if m["po"] >= 53 else ("U" if m["pu"] >= 55 and sport_k == "football" else "Ö + U")

        if fav_streck >= 68 and fav_ev <= -8:
            badge = f"<span class='badge-red'>🔴 FÄLL FAVORIT ({fav_side} {fav_streck}% streck / {fav_ev:+d}% EV)</span>"
            rec_signs = f"{'2' if fav_side=='1' else '1'}Ö, {'2' if fav_side=='1' else '1'}U, XU"
            comm = f"Överstreckad favorit ({fav_side}). Vi fäller och tar värdesidan med målskydd (Ö/U {ou_line})."
        elif sport_k == "hockey":
            badge = "<span class='badge-blue'>🏒 EMPTY NET-SKYDD</span>"
            rec_signs = f"{fav_side}Ö, {fav_side}U" if abs(m["p1"] - m["p2"]) > 14 else "1Ö, 1U, 2Ö, 2U"
            comm = f"Mållinje {ou_line}: {m['po']}% Ö / {m['pu']}% U på oddsen. Låser aldrig hockey enbart på Under."
        else:
            badge = "<span class='badge-green'>🟢 EV+ MÅLLINJE</span>"
            rec_signs = f"{fav_side}{ou_pick}" if " + " not in ou_pick else f"{fav_side}Ö, {fav_side}U"
            comm = f"Marknadsodds ger {m['po']}% Ö / {m['pu']}% U {ou_line}. Kombinerar starkaste tecken med EV+."

        st.markdown(
            f"<div class='card'><div><strong>{idx}. {m['match']}</strong> ({m['comp']}) {badge}</div>"
            f"<div style='font-size:0.86rem;margin-top:4px;'>1X2 Odds: {m['o1']:.2f} / {m['ox']:.2f} / {m['o2']:.2f} · "
            f"Streck: {m['s1']}-{m['sx']}-{m['s2']}% · Ö/U {ou_line}: {m['ov']:.2f} / {m['un']:.2f} ({m['po']}%/{m['pu']}%) → "
            f"<strong>Rekommenderat tecken: [{rec_signs}]</strong></div>"
            f"<div class='comment-txt'>💬 {comm}</div></div>",
            unsafe_allow_html=True
        )

    with st.expander("📋 Läs av ATG-urklipp eller skärmdump", expanded=False):
        u_col1, u_col2 = st.columns(2)
        with u_col1:
            raw_paste = st.text_area("Klistra in rader från ATG (t.ex. 'NY Rangers - San Jose 74 14 12')", height=130)
            if st.button("Tolka inklistrad text", key="parse_d5_paste"):
                parsed_p = []
                for i, ln in enumerate([x.strip() for x in raw_paste.splitlines() if x.strip()], start=1):
                    nums = re.findall(r"\b\d{1,2}\b", ln)
                    if len(nums) >= 3:
                        p1, px, p2 = int(nums[-3]), int(nums[-2]), int(nums[-1])
                        name = re.sub(r"\b\d{1,2}%?\b", "", ln).strip(" -|:")
                        parsed_p.append({"Match": i, "Möte": name, "1-X-2": f"{p1}-{px}-{p2}%", "Varning": "⚠️ FÄLL" if max(p1, p2) >= 68 else "OK"})
                if parsed_p:
                    st.dataframe(pd.DataFrame(parsed_p), use_container_width=True, hide_index=True)
        with u_col2:
            up_img = st.file_uploader("Ladda upp skärmdump från ATG (PNG / JPG)", type=["png", "jpg", "jpeg"])
            if up_img is not None:
                st.image(up_img, caption="Uppladdad kupong (redo för manuell kontroll)", use_container_width=True)

with tabs[5]:
    st.subheader("📊 Mina Spel & Resultat (Endast markerade inlämningar loggas)")
    st.caption("Du kan omanalysera obegränsat i alla flikar utan att historiken fylls på. Endast kuponger där du klickar på 'Markera som inlämnad' sparas här.")
    if not st.session_state.submitted_bets:
        st.info("Inga inlämnade spel loggade ännu. Klicka på '✅ Markera som inlämnad' under Trav, Sport eller Enskilda Spel.")
    else:
        edited_df = st.data_editor(pd.DataFrame(st.session_state.submitted_bets), use_container_width=True, num_rows="dynamic", key="bets_editor_main")
        st.session_state.submitted_bets = edited_df.to_dict("records")
        save_bets(st.session_state.submitted_bets)

        tot_insats = float(edited_df["Insats (kr)"].sum())
        tot_vinst = float(edited_df["Vinst (kr)"].sum())
        summa_netto = tot_vinst - tot_insats

        bm1, bm2, bm3 = st.columns(3)
        bm1.metric("Total Insats", f"{tot_insats:,.2f} kr")
        bm2.metric("Total Vinst", f"{tot_vinst:,.2f} kr")
        bm3.metric("Summa (Netto)", f"{summa_netto:+,.2f} kr", delta=f"{summa_netto:+,.2f} kr")
