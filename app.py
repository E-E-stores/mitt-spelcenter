import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
import re
import io
import csv
import math
import unicodedata
import difflib
import requests
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Spel-AI Pro 4.0 | Analys, kupong och historik",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #F1F5F9; color: #0F172A; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; background-color: #0F172A; padding: 6px; border-radius: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: #1E293B; color: #E2E8F0; border-radius: 7px; padding: 8px 14px; font-weight: 600; border: none; }
    .stTabs [aria-selected="true"] { background-color: #10B981 !important; color: #0F172A !important; font-weight: 800 !important; }
    .atg-hdr { background-color: #005596; color: #ffffff; padding: 8px 12px; border-radius: 8px; font-weight: 700; display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
    .atg-card { background-color: #ffffff; border: 1px solid #D7E0EA; border-radius: 8px; margin-bottom: 8px; overflow: hidden; }
    .atg-card-top { background-color: #17365D; color: #ffffff; padding: 6px 12px; font-weight: 700; font-size: 0.92rem; display: flex; justify-content: space-between; align-items: center; }
    .tag-spik { background-color: #15803D; color: #fff; padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 800; }
    .tag-las { background-color: #2563EB; color: #fff; padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 800; }
    .tag-gard { background-color: #C2410C; color: #fff; padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 800; }
    .receipt-box { background-color: #ffffff; border: 1px solid #CBD5E1; border-radius: 8px; overflow: hidden; margin-bottom: 10px; }
    .receipt-hdr { background-color: #17365D; color: #ffffff; padding: 10px 14px; font-weight: 800; font-size: 0.95rem; }
    .kpi-card { background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 6px; padding: 8px 10px; text-align: left; }
    .kpi-lbl { color: #64748B; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; }
    .kpi-val { color: #0F172A; font-size: 1.25rem; font-weight: 800; }
    .svs-hdr { background-color: #17365D; color: #ffffff; padding: 8px 10px; border-radius: 6px; font-weight: 700; font-size: 0.85rem; margin-bottom: 4px; }
    .svs-row-even { background-color: #F3F6FA; border: 1px solid #DBE3EC; border-radius: 6px; padding: 7px 10px; margin-bottom: 4px; }
    .svs-row-odd { background-color: #FFFFFF; border: 1px solid #DBE3EC; border-radius: 6px; padding: 7px 10px; margin-bottom: 4px; }
    .sign-on { display: inline-block; background-color: #16A34A; color: #fff; font-weight: 800; padding: 4px 10px; border-radius: 5px; margin-right: 3px; min-width: 44px; text-align: center; font-size: 0.85rem; }
    .sign-u { display: inline-block; background-color: #FDE68A; color: #78350F; border: 1px solid #F59E0B; font-weight: 800; padding: 4px 8px; border-radius: 5px; margin-right: 3px; min-width: 48px; text-align: center; font-size: 0.82rem; }
    .sign-ev { display: inline-block; background-color: #D1FAE5; color: #065F46; border: 1px solid #10B981; font-weight: 700; padding: 4px 8px; border-radius: 5px; margin-right: 3px; min-width: 48px; text-align: center; font-size: 0.8rem; }
    .sign-off { display: inline-block; background-color: #FFFFFF; color: #17365D; border: 1px solid #CBD5E1; font-weight: 600; padding: 4px 10px; border-radius: 5px; margin-right: 3px; min-width: 44px; text-align: center; font-size: 0.85rem; }
    .badge-red { background-color: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; padding: 2px 7px; border-radius: 4px; font-size: 0.74rem; font-weight: 700; margin-left: 4px; }
    .badge-yellow { background-color: #FEFCE8; color: #A16207; border: 1px solid #FDE047; padding: 2px 7px; border-radius: 4px; font-size: 0.74rem; font-weight: 700; margin-left: 4px; }
    .badge-green { background-color: #DCFCE7; color: #166534; border: 1px solid #86EFAC; padding: 2px 7px; border-radius: 4px; font-size: 0.74rem; font-weight: 700; margin-left: 4px; }
    .badge-blue { background-color: #E0F2FE; color: #0369A1; border: 1px solid #BAE6FD; padding: 2px 7px; border-radius: 4px; font-size: 0.74rem; font-weight: 700; margin-left: 4px; }
    .live-pill { background-color: #DCFCE7; color: #166534; border: 1px solid #86EFAC; padding: 3px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700; display: inline-block; margin-bottom: 6px; }
    .rank-a { background-color: #166534; color: #ffffff; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.75rem; margin-right: 3px; }
    .rank-b { background-color: #0284C7; color: #ffffff; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.75rem; margin-right: 3px; }
    .rank-c { background-color: #64748B; color: #ffffff; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.75rem; margin-right: 3px; }
    .comment-txt { color: #334155; font-size: 0.82rem; margin-top: 4px; font-style: italic; }
    div.stButton > button[kind="primary"] { background-color: #16A34A !important; color: #ffffff !important; border: none !important; font-weight: 700 !important; border-radius: 999px !important; }
    div.stButton > button[kind="secondary"] { background-color: #ffffff !important; color: #005596 !important; border: 1.5px solid #B7C9D9 !important; font-weight: 700 !important; border-radius: 999px !important; }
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
PROXIES = {"http": f"http://{_P_USER}@{_P_HOST}/", "https": f"http://{_P_USER}@{_P_HOST}/"}

try:
    from curl_cffi import requests as cffi_requests
    _HTTP_SESSION = cffi_requests.Session(impersonate="chrome")
    _USE_CFFI = True
except Exception:
    _HTTP_SESSION = requests.Session()
    _USE_CFFI = False

def smart_get(url, referer=None, timeout=6, expect_json=True):
    timeout = min(timeout, 6)
    hdrs = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8",
        "Origin": "https://atg.se" if "atg.se" in url else "https://svenskaspel.se",
        "Referer": referer or ("https://atg.se" if "atg.se" in url else "https://svenskaspel.se"),
    }
    if not _USE_CFFI:
        hdrs["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    for prx in (None, PROXIES):
        try:
            r = _HTTP_SESSION.get(url, headers=hdrs, proxies=prx, timeout=timeout)
            if r.status_code == 200:
                if expect_json and not url.endswith(".csv"):
                    data = r.json()
                    if not isinstance(data, dict):
                        continue
                return r
        except Exception:
            pass
    return None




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

for k, v in [("submitted_bets", load_bets()), ("trav_date", datetime.now().strftime("%Y-%m-%d")), ("trav_selected", {}), ("trav_scratched", {}), ("trav_locked", {})]:
    if k not in st.session_state:
        st.session_state[k] = v

TRAV_RADPRISER = {"V85": 0.60, "V75": 0.60, "V86": 0.25, "V64": 1.00, "V65": 1.00, "GS75": 1.00, "V5": 1.00, "V4": 2.00, "V3": 10.00}
OPEN_STRETCH_BANOR = {"åby", "aby", "axevalla"}

def benter_log_blend(p_form, p_mkt, alpha=0.60, beta=0.40):
    eps = 1e-9
    pa = np.clip(np.asarray(p_form, dtype=float) / max(float(np.sum(p_form)), eps), eps, 1.0)
    pm = np.clip(np.asarray(p_mkt, dtype=float) / max(float(np.sum(p_mkt)), eps), eps, 1.0)
    logits = (alpha * np.log(pa) + beta * np.log(pm)) / (alpha + beta)
    logits -= np.max(logits)
    probs = np.exp(logits)
    return probs / np.sum(probs)
def trav_form_och_forutsattningar(hast, lopp):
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
                base_spur -= 0.020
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
            tags.append("Dold form")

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

    return max(0.84, min(1.22, 1.0 + score)), tags

def is_safe_trav_spike(horse, race_dist_txt=""):
    odds_p = float(horse.get("odds_prob", 0))
    ev = float(horse.get("ev", -99))
    spar = int(horse.get("spar", 99))
    vulnerable = ("1640m" in race_dist_txt and spar >= 10) or ("Sårbar spets" in " ".join(horse.get("tags", [])))
    return (odds_p >= 33.0) and (ev >= -1.0) and (not vulnerable)

def generate_trav_comment(race, selected_nrs):
    horses = [h for h in race["horses"] if not h["scratched"]]
    if not horses:
        return "Inga startande hästar."
    sel_horses = [h for h in horses if h["nr"] in selected_nrs]
    top_h = horses[0]
    if len(sel_horses) == 1:
        sp = sel_horses[0]
        tag_str = f" ({', '.join(sp['tags'][:2])})" if sp["tags"] else ""
        return f"Spik på #{sp['nr']} {sp['namn']} med {sp['odds_prob']:.0f}% vinstchans och {sp['ev']:+.1f}% EV{tag_str}."
    if top_h["streck"] >= 68 and top_h["ev"] <= -10 and top_h["nr"] not in selected_nrs:
        return f"Fäller överspelade #{top_h['nr']} {top_h['namn']} ({top_h['streck']:.0f}% streck, {top_h['ev']:+.0f}% EV) och låser på {', '.join('#'+str(h['nr'])+' '+h['namn'] for h in sel_horses)}."
    names = ", ".join(f"#{h['nr']} {h['namn']}" for h in sel_horses[:3])
    extra = f" samt {len(sel_horses)-3} drag" if len(sel_horses) > 3 else ""
    return f"Garderar med {names}{extra} där form och spelvärde väger tyngst."

def _detect_top7_avd(gjson, races):
    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if str(k).lower() == "top7" and v not in (None, False, [], {}):
                    return True
                if walk(v):
                    return True
        elif isinstance(obj, list):
            return any(walk(x) for x in obj)
        return False
    if walk(gjson.get("betTypes") or gjson.get("pools") or {}):
        for idx, r in enumerate(races, start=1):
            if walk(r.get("betTypes") or r.get("pools") or {}):
                return idx
    return 5 if len(races) >= 5 else 1

@st.cache_data(ttl=180)
def fetch_atg_games(date_str):
    available = {}
    veckodagar = ["Mån", "Tis", "Ons", "Tor", "Fre", "Lör", "Sön"]
    try:
        base_dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
    except Exception:
        base_dt = datetime.now()

    atg_bases = ("https://atg.se", "https://atg.se")

    found_ids = []
    seen_ids = set()

    for day_offset in range(3):
        cur_dt = base_dt + timedelta(days=day_offset)
        cur_str = cur_dt.strftime("%Y-%m-%d")
        dag_lbl = veckodagar[cur_dt.weekday()]
        for b in atg_bases:
            r = smart_get(f"{b}/calendar/day/{cur_str}", timeout=10, expect_json=True)
            if r is None:
                r = smart_get(f"{b}/calendar/{cur_str}", timeout=10, expect_json=True)

            if r is not None:
                cjson = r.json()
                for container in ("games", "results"):
                    gmap = cjson.get(container)
                    if not isinstance(gmap, dict):
                        continue
                    for gtype in ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"]:
                        entries = gmap.get(gtype) or []
                        if isinstance(entries, dict):
                            entries = [entries]
                        for g in entries:
                            gid = g.get("id")
                            if gid and gid not in seen_ids:
                                seen_ids.add(gid)
                                found_ids.append((gtype, gid, dag_lbl, cur_str))
                break

    if not found_ids:
        for gtype in ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"]:
            for b in atg_bases:
                r = smart_get(f"{b}/products/{gtype}", timeout=10)
                if r is not None:
                    pjson = r.json()
                    for g in (pjson.get("upcoming") or [])[:2]:
                        gid = g.get("id")
                        if gid and gid not in seen_ids:
                            seen_ids.add(gid)
                            d_txt = str(g.get("date") or datetime.now().strftime("%Y-%m-%d"))[:10]
                            found_ids.append((gtype, gid, "", d_txt))
                    break
    for gtype, gid, dag_lbl, cur_str in found_ids:
        gjson = None
        for b in atg_bases:
            gr = smart_get(f"{b}/games/{gid}", timeout=10)
            if gr is not None:
                gjson = gr.json()
                break
        if not gjson:
            continue

        raw_races = gjson.get("races") or []
        top7_avd = _detect_top7_avd(gjson, raw_races)
        races = []
        try:
            r_month = int(cur_str[5:7])
        except Exception:
            r_month = datetime.now().month

        for idx, race in enumerate(raw_races, start=1):
            track_name = (race.get("track") or {}).get("name") or (gjson.get("track") or {}).get("name") or "ATG"
            distance = int(race.get("distance") or 2140)
            start_method = "Auto" if race.get("startMethod") == "auto" else "Volt"
            lopp_info = {"track": track_name, "distance": distance, "auto": (start_method == "Auto")}
            country = str((race.get("track") or {}).get("countryCode") or "SE").upper()
            barfota_forbud = (country in ("SE", "SWE") and r_month in (12, 1, 2))

            raw_horses, scratched_nrs = [], []
            for s in race.get("starts", []):
                nr = int(s.get("number", 0))
                spar = int(s.get("postPosition", nr))
                hname = s.get("horse", {}).get("name", f"Häst {nr}")
                kusk = " ".join(str(s.get("driver", {}).get(k, "")) for k in ("firstName", "lastName")).strip()
                is_scr = bool(s.get("scratched", False))
                if is_scr:
                    scratched_nrs.append(nr)
                pools = s.get("pools", {})
                g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
                streck_pct = max(0.5, (g_pool.get("betDistribution", 0) or 0) / 100.0)
                v_odds = (pools.get("vinnare", {}).get("odds", 0) or pools.get("WIN", {}).get("odds", 0) or 0) / 100.0
                if v_odds <= 1.0:
                    v_odds = max(1.15, round(82.0 / streck_pct, 2))
                raw_inv_odds = (1.0 / v_odds) if not is_scr else 0.0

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

                raw_horses.append({"nr": nr, "spar": spar, "namn": hname, "kusk": kusk, "streck": round(streck_pct, 1), "raw_inv": raw_inv_odds, "mult": mult, "odds": round(v_odds, 2), "tags": tags, "scratched": is_scr})

            inv_sum = sum(h["raw_inv"] for h in raw_horses) or 1.0
            active_idx = [i for i, h in enumerate(raw_horses) if not h["scratched"]]
            if active_idx:
                p_mkt = np.array([raw_horses[i]["raw_inv"] / inv_sum for i in active_idx])
                p_frm = np.array([p_mkt[j] * raw_horses[i]["mult"] for j, i in enumerate(active_idx)])
                p_blended = benter_log_blend(p_frm, p_mkt, alpha=0.60, beta=0.40)
                for j, i in enumerate(active_idx):
                    h = raw_horses[i]
                    h["odds_prob"] = round(float(p_mkt[j]) * 100.0, 1)
                    h["ai_pct"] = round(float(p_blended[j]) * 100.0, 1)
                    h["ev"] = round(h["odds_prob"] - h["streck"], 1)
            for h in raw_horses:
                if h["scratched"]:
                    h["odds_prob"], h["ai_pct"], h["ev"] = 0.0, 0.0, 0.0

            raw_horses.sort(key=lambda x: (not x["scratched"], x["ai_pct"]), reverse=True)
            for rank_i, h in enumerate(raw_horses):
                h["rank"] = "STR" if h["scratched"] else ("A" if rank_i < 2 else ("B" if rank_i < 4 else "C"))
                h["pts"] = 1 if h["scratched"] else (3 if rank_i < 2 else (2 if rank_i < 4 else 1))
            if raw_horses:
                races.append({"avd": idx, "track": track_name, "dist": f"{track_name} · {distance}m {start_method}", "horses": raw_horses, "scratched": scratched_nrs})
        if races:
            prefix = f"{gtype} · {dag_lbl} {cur_str}".strip()
            available[f"{prefix} · {races[0]['track']} ({gid})"] = {"type": gtype, "races": races, "top7_avd": top7_avd}

    return available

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
_FD_ALIASES = {
    "man united": "manchester united", "man utd": "manchester united", "man city": "manchester city",
    "nottm forest": "nottingham forest", "sheffield utd": "sheffield united", "inter milan": "inter",
}

def _norm_team(name):
    s = unicodedata.normalize("NFKD", str(name or "").strip().lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return _FD_ALIASES.get(s, s)

@st.cache_data(ttl=3600)
def load_fd_form_map():
    now = datetime.now()
    sy = now.year if now.month >= 7 else now.year - 1
    season = f"{sy % 100:02d}{(sy + 1) % 100:02d}"
    team_games = {}
    for div in ("E0", "E1", "E2", "SP1", "SP2", "D1", "D2", "I1", "I2", "F1", "F2"):
        r = smart_get(f"https://football-data.co.uk{season}/{div}.csv", timeout=10)

        if r is None:
            continue
        try:
            text = r.content.decode("cp1252", errors="replace").lstrip("\ufeff")
            for row in csv.DictReader(io.StringIO(text)):
                h = _norm_team(row.get("HomeTeam") or row.get("Home"))
                a = _norm_team(row.get("AwayTeam") or row.get("Away"))
                hg, ag = row.get("FTHG") or row.get("HG"), row.get("FTAG") or row.get("AG")
                if not h or not a or hg in (None, "") or ag in (None, ""):
                    continue
                hg_i, ag_i = int(float(hg)), int(float(ag))
                team_games.setdefault(h, []).append((hg_i, ag_i, 3 if hg_i > ag_i else (1 if hg_i == ag_i else 0)))
                team_games.setdefault(a, []).append((ag_i, hg_i, 3 if ag_i > hg_i else (1 if ag_i == hg_i else 0)))
        except Exception:
            pass
    form_map = {}
    for t, gms in team_games.items():
        last5 = gms[-5:]
        if last5:
            form_map[t] = {
                "gf": sum(x[0] for x in last5) / len(last5),
                "ga": sum(x[1] for x in last5) / len(last5),
                "pts": sum(x[2] for x in last5),
            }
    return form_map

def dixon_coles_probs(h_stat, a_stat):
    if not h_stat or not a_stat:
        return None
    avg_g = 1.35
    hf = 0.85 + (h_stat["pts"] / 15.0) * 0.30
    af = 0.85 + (a_stat["pts"] / 15.0) * 0.30
    lh = max(0.15, avg_g * (h_stat["gf"] / avg_g) * (a_stat["ga"] / avg_g) * hf * 1.12)
    la = max(0.15, avg_g * (a_stat["gf"] / avg_g) * (h_stat["ga"] / avg_g) * af)
    rho = -0.06
    p1 = px = p2 = 0.0
    for hg in range(10):
        ph = math.exp(-lh) * (lh ** hg) / math.factorial(hg)
        for ag in range(10):
            pa = math.exp(-la) * (la ** ag) / math.factorial(ag)
            tau = (1 - lh * la * rho) if (hg == 0 and ag == 0) else ((1 + lh * rho) if (hg == 0 and ag == 1) else ((1 + la * rho) if (hg == 1 and ag == 0) else ((1 - rho) if (hg == 1 and ag == 1) else 1.0)))
            p = ph * pa * max(0.0, tau)
            if hg > ag: p1 += p
            elif hg == ag: px += p
            else: p2 += p
    tot = p1 + px + p2
    return (p1 / tot * 100.0, px / tot * 100.0, p2 / tot * 100.0) if tot > 0 else None

@st.cache_data(ttl=180)
def fetch_svs_rounds():
    rounds = {}
    fd_map = load_fd_form_map()
    fd_names = sorted(fd_map.keys())
    for prod, label in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset")]:
        urls = [
            f"https://svenskaspel.se{prod}/draws",
            f"https://svenskaspel.se{prod}/draws",
            f"https://svenskaspel.se{prod}/draws",
        ]
        if prod == "topptipset":
            urls.append("https://svenskaspel.se")
        for url in urls:
            r = smart_get(url, referer=f"https://svenskaspel.se{prod}/", timeout=10)

            try:
                payload = r.json()
                draws = payload.get("draws") if isinstance(payload, dict) else None
                if not isinstance(draws, list) and isinstance(payload, dict) and isinstance(payload.get("drawEvents"), list):
                    draws = [payload]
                if not isinstance(draws, list):
                    continue
                for d in draws:
                    dnum = d.get("drawNumber") or d.get("id") or d.get("drawId")
                    if not dnum:
                        continue
                    events = d.get("drawEvents") or []
                    if not events:
                        for du in (f"https://svenskaspel.se{prod}/draws/{dnum}", f"https://svenskaspel.se{prod}/draws/{dnum}"):

                            dr = smart_get(du, referer=f"https://svenskaspel.se{prod}/", timeout=10)
                            if dr is not None:
                                dj = dr.json()
                                events = dj.get("drawEvents") or (dj.get("draw") or {}).get("drawEvents") or []
                                if events:
                                    break
                    if not events:
                        continue
                    comment = str(d.get("drawComment") or d.get("productName") or "").strip()
                    close_time = str(d.get("regCloseTime") or d.get("closeTime") or d.get("stopTime") or "")[:16].replace("T", " ")
                    matches = []
                    for ev in events:
                        nr = int(ev.get("eventNumber") or len(matches) + 1)
                        desc = str(ev.get("eventDescription") or f"Match {nr}").strip()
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
                            p1, px, p2 = (1 / o1) / inv * 100.0, (1 / ox) / inv * 100.0, (1 / o2) / inv * 100.0
                        except Exception:
                            p1, px, p2 = float(s1), float(sx), float(s2)

                        form_src = "Marknadsodds"
                        if "-" in desc and fd_names:
                            ht, at = [_norm_team(x) for x in desc.split("-", 1)]
                            hm = difflib.get_close_matches(ht, fd_names, n=1, cutoff=0.80)
                            am = difflib.get_close_matches(at, fd_names, n=1, cutoff=0.80)
                            if hm and am:
                                dc = dixon_coles_probs(fd_map[hm[0]], fd_map[am[0]])
                                if dc:
                                    p1 = 0.65 * p1 + 0.35 * dc[0]
                                    px = 0.65 * px + 0.35 * dc[1]
                                    p2 = 0.65 * p2 + 0.35 * dc[2]
                                    form_src = "Odds + Dixon-Coles"
                        o1_i = max(1, int(round(p1)))
                        ox_i = max(1, int(round(px)))
                        o2_i = max(1, 100 - o1_i - ox_i)
                        matches.append({"nr": nr, "match": desc, "s1": s1, "sx": sx, "s2": s2, "o1": o1_i, "ox": ox_i, "o2": o2_i, "src": form_src})
                    if matches:
                        title = f"{label} · Omg {dnum} ({close_time}) {comment}".strip()
                        rounds[title] = {"game_type": label, "rows": len(matches), "matches": matches}
                if rounds:
                    break
            except Exception:
                pass
    return rounds
def generate_sport_system(matches, system_name, target_rows, u1_r, u2_r, u3_r, game_type):
    spec = SPORT_SYSTEM_SPECS[system_name]
    n_m = len(matches)
    mode = spec["mode"]

    if mode in ("joker", "rf") and n_m >= 13 and (spec["target"] == 192 or (target_rows is not None and target_rows >= 192)):
        n_hel, n_halv = 4, 6
    else:
        n_hel = min(spec["hel"], n_m)
        n_halv = min(spec["halv"], n_m - n_hel)

    analyses = []
    for m in matches:
        ev = {s: m[f"o{s.lower()}"] - m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        op = {s: m[f"o{s.lower()}"] for s in ["1", "X", "2"]}
        sp = {s: m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        score_3f = {s: max(0.01, 0.70 * (op[s] / 100.0) + 0.30 * max(0.01, (op[s] + ev[s] * 0.85) / 100.0)) for s in ["1", "X", "2"]}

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

    plan, sign_sets = [], []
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
            comment = f"Spikas på {chosen[0]} ({op[chosen[0]]}% chans, {ev[chosen[0]]:+d}% EV)."
        elif item["is_fall"]:
            comment = f"Grov överstreckning på {item['top_s']} ({sp[item['top_s']]}% mot {op[item['top_s']]}% chans). Garderas med {best_ev_s} ({ev[best_ev_s]:+d}% EV)."
        elif item["is_warn"]:
            comment = f"Varning på {item['top_s']} ({ev[item['top_s']]:+d}% EV). Tar höjd med {''.join(chosen)}."
        elif item["is_even"]:
            comment = f"Jämn matchbild ({op['1']}-{op['X']}-{op['2']}%) – krysskydd inkluderat."
        else:
            comment = f"Bästa spelvärde på {best_ev_s} ({ev[best_ev_s]:+d}% EV)."

        rf_pct = exact_percentages({s: max(10, s3f[s] * 100.0 + ev[s] * 1.4) for s in ["1", "X", "2"]}, chosen)
        plan.append({
            "nr": m["nr"], "match": m["match"], "streck_str": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "odds_str": f"{m['o1']}-{m['ox']}-{m['o2']}%", "chosen": chosen, "utg_group": grp,
            "utg": "".join(utg_list), "utg_list": utg_list, "rf": rf_pct, "ev_map": ev,
            "best_ev": f"{best_ev_s} ({ev[best_ev_s]:+d}%)", "best_ev_val": ev[best_ev_s],
            "min_odds": round(100.0 / max(1, max(op.values())), 2), "val_ratio": item["val_ratio"],
            "is_fall": item["is_fall"], "is_warn": item["is_warn"], "has_ev_plus": item["has_ev_plus"],
            "top_s": item["top_s"], "top_ev": ev[item["top_s"]], "comment": comment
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

KAMBI_URL = "https://kambicdn.com{sport}/all/all/all/matches.json?lang=sv_SE&market=SE&client_id=2&channel_id=1&includeParticipants=true&useCombined=true&useCombinedLive=true"

@st.cache_data(ttl=180)
def fetch_kambi_live_pool(sport_key="football", count=5):
    sport_path = "ice_hockey" if sport_key == "hockey" else "football"
    r = smart_get(KAMBI_URL.format(sport=sport_path), referer="https://atg.se", timeout=10)
    if r is None:
        return []
    try:
        events = r.json().get("events", [])
        parsed = []
        top_tags = ("premierleague", "laliga", "seriea", "bundesliga", "championsleague", "shl", "nhl", "allsvenskan")
        for item in events:
            ev = item.get("event", {})
            comp = str(ev.get("group") or ev.get("englishName") or "")
            comp_norm = re.sub(r"[^a-z0-9]", "", comp.lower())
            if any(x in comp_norm for x in ("esport", "virtual", "2x4min", "2x6min")):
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
                hot = 1 if any(t in comp_norm for t in top_tags) else 0
                parsed.append({
                    "hot": hot, "match": f"{home} – {away}", "comp": comp,
                    "p1": p1, "px": px, "p2": p2, "po": po, "pu": pu,
                    "s1": p1, "sx": px, "s2": p2
                })
        parsed.sort(key=lambda x: x["hot"], reverse=True)
        return parsed[:count] if len(parsed) >= count else []
    except Exception:
        return []
        
            return []

def parse_atg_game_json(gjson, fallback_date=None):
    if not isinstance(gjson, dict) or not gjson.get("races"):
        return None

    raw_races = gjson["races"]
    gid = str(gjson.get("id") or "ATG_MOBIL")
    gtype = next((gt for gt in ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"] if gt in gid.upper()), "V75")
    cur_str = str(fallback_date or datetime.now().strftime("%Y-%m-%d"))[:10]
    top7_avd = _detect_top7_avd(gjson, raw_races)
    races = []
    r_month = int(cur_str[5:7]) if len(cur_str) >= 7 else datetime.now().month

    for idx, race in enumerate(raw_races, start=1):
        track_name = (race.get("track") or {}).get("name") or (gjson.get("track") or {}).get("name") or "ATG"
        distance = int(race.get("distance") or 2140)
        start_method = "Auto" if race.get("startMethod") == "auto" else "Volt"
        lopp_info = {"track": track_name, "distance": distance, "auto": (start_method == "Auto")}
        country = str((race.get("track") or {}).get("countryCode") or "SE").upper()
        barfota_forbud = (country in ("SE", "SWE") and r_month in (12, 1, 2))
        raw_horses, scratched_nrs = [], []
        for s in race.get("starts", []):
            nr = int(s.get("number", 0))
            spar = int(s.get("postPosition", nr))
            hname = s.get("horse", {}).get("name", f"Häst {nr}")
            kusk = " ".join(str(s.get("driver", {}).get(k, "")) for k in ("firstName", "lastName")).strip()
            is_scr = bool(s.get("scratched", False))
            if is_scr:
                scratched_nrs.append(nr)
            pools = s.get("pools", {})
            g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
            streck_pct = max(0.5, (g_pool.get("betDistribution", 0) or 0) / 100.0)
            v_odds = (pools.get("vinnare", {}).get("odds", 0) or pools.get("WIN", {}).get("odds", 0) or 0) / 100.0
            if v_odds <= 1.0:
                v_odds = max(1.15, round(82.0 / streck_pct, 2))
            raw_inv_odds = (1.0 / v_odds) if not is_scr else 0.0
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
            raw_horses.append({"nr": nr, "spar": spar, "namn": hname, "kusk": kusk, "streck": round(streck_pct, 1), "raw_inv": raw_inv_odds, "mult": mult, "odds": round(v_odds, 2), "tags": tags, "scratched": is_scr})
        inv_sum = sum(h["raw_inv"] for h in raw_horses) or 1.0
        active_idx = [i for i, h in enumerate(raw_horses) if not h["scratched"]]
        if active_idx:
            p_mkt = np.array([raw_horses[i]["raw_inv"] / inv_sum for i in active_idx])
            p_frm = np.array([p_mkt[j] * raw_horses[i]["mult"] for j, i in enumerate(active_idx)])
            p_blended = benter_log_blend(p_frm, p_mkt, alpha=0.60, beta=0.40)
            for j, i in enumerate(active_idx):
                h = raw_horses[i]
                h["odds_prob"] = round(float(p_mkt[j]) * 100.0, 1)
                h["ai_pct"] = round(float(p_blended[j]) * 100.0, 1)
                h["ev"] = round(h["odds_prob"] - h["streck"], 1)
        for h in raw_horses:
            if h["scratched"]:
                h["odds_prob"], h["ai_pct"], h["ev"] = 0.0, 0.0, 0.0
        raw_horses.sort(key=lambda x: (not x["scratched"], x["ai_pct"]), reverse=True)
        for rank_i, h in enumerate(raw_horses):
            h["rank"] = "STR" if h["scratched"] else ("A" if rank_i < 2 else ("B" if rank_i < 4 else "C"))
            h["pts"] = 1 if h["scratched"] else (3 if rank_i < 2 else (2 if rank_i < 4 else 1))
        if raw_horses:
            races.append({"avd": idx, "track": track_name, "dist": f"{track_name} · {distance}m {start_method}", "horses": raw_horses, "scratched": scratched_nrs})
    return {f"{gtype} · {cur_str} · {races[0]['track']} ({gid})": {"type": gtype, "races": races, "top7_avd": top7_avd}} if races else None

def parse_svs_draw_json(payload, label="Stryktipset"):
    if not isinstance(payload, dict):
        return None
    draws = payload.get("draws") if isinstance(payload.get("draws"), list) else ([payload] if isinstance(payload.get("drawEvents"), list) else ([payload.get("draw")] if isinstance((payload.get("draw") or {}).get("drawEvents"), list) else []))
    rounds = {}
    for d in draws:
        events = d.get("drawEvents") or []
        if not events:
            continue
        dnum = d.get("drawNumber") or d.get("id") or "Live"
        matches = []
        for ev in events:
            nr = int(ev.get("eventNumber") or len(matches) + 1)
            desc = str(ev.get("eventDescription") or f"Match {nr}").strip()
            sf = ev.get("svenskaFolket") or ev.get("distribution") or {}
            s1, sx = int(sf.get("one", 34) or 34), int(sf.get("x", 33) or 33)
            s2 = max(1, 100 - s1 - sx)
            odds = ev.get("odds", {})
            try:
                o1, ox, o2 = float(str(odds.get("one", "2.80")).replace(",", ".")), float(str(odds.get("x", "3.30")).replace(",", ".")), float(str(odds.get("two", "2.60")).replace(",", "."))
                inv = (1 / o1) + (1 / ox) + (1 / o2)
                p1, px, p2 = (1 / o1) / inv * 100.0, (1 / ox) / inv * 100.0, (1 / o2) / inv * 100.0
            except Exception:
                p1, px, p2 = float(s1), float(sx), float(s2)
            o1_i, ox_i = max(1, int(round(p1))), max(1, int(round(px)))
            matches.append({"nr": nr, "match": desc, "s1": s1, "sx": sx, "s2": s2, "o1": o1_i, "ox": ox_i, "o2": max(1, 100 - o1_i - ox_i), "src": "Mobil Live"})
        if matches:
            g_lbl = "Topptipset" if len(matches) == 8 else label
            rounds[f"{g_lbl} · Omg {dnum} (Live Mobil)"] = {"game_type": g_lbl, "rows": len(matches), "matches": matches}
    return rounds or None

st.markdown("## 🏆 Spel-AI Pro 4.0 · Analys, kupong och historik")
st.caption("100 % Live ATG, Svenska Spel & Kambi · Benter-blend, Open Stretch & Jokersystemet (4-6-3)")

d5_hockey_live = fetch_kambi_live_pool("hockey", 5)
d5_foot_live = fetch_kambi_live_pool("football", 5)
big9_live = fetch_kambi_live_pool("football", 9)
has_live_kambi = bool(d5_hockey_live or d5_foot_live or big9_live)

tab_names = [
    "📅 Tävlingskalender",
    "🐎 Trav | V85 · V75 · V86 · GS75 · V64 · V5 · V4",
    "⚽ Fotboll | Stryktipset · Europatipset · Topptipset",
    "🎯 DD/LD & Enloppsspel (Trav & Sport EV+)",
]
if has_live_kambi:
    tab_names.append("🏒 Daily 5 & Big 9 (Live ATG Sport)")
tab_names.append("📊 Mina Spel & Resultat")
tabs = st.tabs(tab_names)

with tabs[0]:
    st.subheader("📅 Tävlingskalender · Snabbval till Travbyggaren")
    c1, c2, c3 = st.columns(3)
    d0 = datetime.now().strftime("%Y-%m-%d")
    d1 = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    d2 = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    for col_box, title_d, sub_d, dt_val, k_btn in [
        (c1, f"🔥 I dag ({d0})", "Hämtar dagens & kommande 7 dagars ATG-omgångar", d0, "cal_d0"),
        (c2, f"⭐ I morgon ({d1})", "V86 / V64 / V5 · Topptipset", d1, "cal_d1"),
        (c3, f"📆 Övermorgon ({d2})", "V75 / V85 / GS75 · Stryktipset", d2, "cal_d2"),
    ]:
        with col_box:
            st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>{title_d}</span></div><div style='padding:12px;'>{sub_d}</div></div>", unsafe_allow_html=True)
            if st.button(f"Ladda från {dt_val}", key=k_btn, use_container_width=True):
                st.session_state.trav_date = dt_val
                st.success(f"Startdatum satt till {dt_val}!")

with tabs[2]:
    rounds_dict = fetch_svs_rounds()
    if st.session_state.get("manual_svs_rounds"):
        rounds_dict = {**st.session_state["manual_svs_rounds"], **rounds_dict}
    if not rounds_dict:
        st.warning("Inga öppna fotbollsomgångar hittades automatiskt. Ladda in omgången på 5 sekunder via mobilen nedan:")
        if st.button("↻ Uppdatera live-data från Svenska Spel", key="retry_svs"):
            st.cache_data.clear()
            st.rerun()
        with st.expander("📱 Ladda Svenska Spel via mobilen (1-klicks länk + klistra in)", expanded=True):
            svs_p = st.selectbox("1. Välj spelform", ["stryktipset", "europatipset", "topptipset"], key="mob_svs_sp")
            st.markdown(f"👉 **[Steg 1: Öppna {svs_p.capitalize()} i webbläsaren](https://svenskaspel.se{svs_p}/draws)** → Markera allt → Kopiera")
            raw_svs_txt = st.text_area("Steg 2: Klistra in kopierad Svenska Spel-JSON här", height=90, key="mob_svs_paste")
            if st.button("🚀 Ladda in fotbollsomgång", type="primary", key="mob_svs_load") and raw_svs_txt.strip():
                parsed_s = parse_svs_draw_json(json.loads(raw_svs_txt), svs_p.capitalize())
                if parsed_s:
                    st.session_state["manual_svs_rounds"] = parsed_s
                    st.rerun()


    else:
        st.markdown("<span class='live-pill'>🟢 100 % Live-data hämtad från ATG (7-dagarskalender · odds, streck, spår, balans & strykningar)</span>", unsafe_allow_html=True)
        ct1, ct2, ct3 = st.columns([2.0, 1.0, 1.0])
        with ct1:
            trav_pool = st.selectbox("Omgång / Streckspel (7 dagar framåt)", list(games_dict.keys()), key="trav_pool_sel")
        game_data = games_dict[trav_pool]
        gtype, races, top7_avd = game_data["type"], game_data["races"], game_data.get("top7_avd", 5)
        radpris = TRAV_RADPRISER.get(gtype, 0.60)
        with ct2:
            max_insats = st.number_input(f"Max insats kr (radpris {radpris:.2f} kr)", min_value=12, max_value=25000, value=360, step=12, key="trav_budget")
        with ct3:
            st.write("")
            build_trav = st.button("⚙ Bygg system (Omanalysera)", type="primary", key="build_trav_btn", use_container_width=True)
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
        st.session_state["active_trav_analysis"] = {"pool": trav_pool, "gtype": gtype, "date": st.session_state.trav_date, "races": races, "top7_avd": top7_avd}

        col_t_left, col_t_right = st.columns([2.25, 1.05])
        spike_summary_lines, faded_summary_lines = [], []

        with col_t_left:
            counts_str = " · ".join(f"Avd {i+1}: {len(sel_map[i+1])}" for i in range(len(races)))
            st.markdown(f"<div class='atg-hdr'><span>{gtype} · {trav_pool}</span><span>INSATS: {final_trav_rows} × {radpris:.2f} = {total_trav_cost:.2f} KR</span></div>", unsafe_allow_html=True)
            st.caption(f"Hästar per avdelning: {counts_str}")

            for idx, r in enumerate(races):
                avd_nr = idx + 1
                horses = r["horses"]
                top_h = horses[0]
                n_sel = len(sel_map[avd_nr])
                tag_cls = "tag-spik" if n_sel == 1 else ("tag-las" if n_sel == 2 else "tag-gard")
                tag_lbl = "SPIK" if n_sel == 1 else ("LÅS" if n_sel == 2 else "GARDERING")
                if n_sel == 1:
                    sp_h = next((h for h in horses if h["nr"] == sel_map[avd_nr][0]), top_h)
                    spike_summary_lines.append(f"Avd {avd_nr}: #{sp_h['nr']} {sp_h['namn']} ({sp_h['odds_prob']:.0f}% chans, {sp_h['ev']:+.0f}% EV)")
                elif top_h["streck"] >= 68 and top_h["ev"] <= -10 and top_h["nr"] not in sel_map[avd_nr]:
                    faded_summary_lines.append(f"Avd {avd_nr}: #{top_h['nr']} {top_h['namn']} ({top_h['streck']:.0f}% streck)")

                st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>AVD {avd_nr} · {r['dist']} · Uttagna: {sel_map[avd_nr]}</span><span class='{tag_cls}'>{tag_lbl}</span></div><div style='padding:6px 12px;' class='comment-txt'>💬 {generate_trav_comment(r, sel_map[avd_nr])}</div></div>", unsafe_allow_html=True)
                btn_cols = st.columns(16)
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
                with btn_cols[15]:
                    if st.button("ALLA", key=f"alla_{pool_key}_{avd_nr}", type="secondary", use_container_width=True):
                        act_nrs = [h["nr"] for h in horses if not h["scratched"] and 1 <= h["nr"] <= 15]
                        sel_map[avd_nr] = [act_nrs[0]] if len(sel_map[avd_nr]) >= len(act_nrs) else act_nrs
                        st.rerun()

        with col_t_right:
            st.markdown(f"<div class='receipt-box'><div class='receipt-hdr'>SPELKVITTO · {gtype} · {trav_pool.split('·')[1].strip() if '·' in trav_pool else 'ATG'}</div><div style='padding:10px;display:grid;grid-template-columns:1fr 1fr;gap:8px;'><div class='kpi-card'><div class='kpi-lbl'>ANTAL RADER</div><div class='kpi-val'>{final_trav_rows}</div></div><div class='kpi-card'><div class='kpi-lbl'>TOTAL INSATS (KR)</div><div class='kpi-val'>{total_trav_cost:.2f}</div></div></div></div>", unsafe_allow_html=True)
            share_lines = [f"🐎 {trav_pool} ({st.session_state.trav_date}) – {final_trav_rows} rader ({total_trav_cost:.2f} kr)", "🔒 Spikar: " + (", ".join(spike_summary_lines) if spike_summary_lines else "Garderat system")]
            if faded_summary_lines:
                share_lines.append("⚠️ Fällda favoriter: " + " | ".join(faded_summary_lines))
            for idx, r in enumerate(races):
                share_lines.append(f"Avd {idx+1}: {sel_map[idx+1]} – {generate_trav_comment(r, sel_map[idx+1])}")
            with st.popover("▣ Kopiera till ombud / Tillsammans", use_container_width=True):
                st.code("\n".join(share_lines), language="text")
            if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_btn", use_container_width=True):
                st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{trav_pool} ({st.session_state.trav_date})", "Typ": "Trav", "Rader": final_trav_rows, "Insats (kr)": total_trav_cost, "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Kupongen har loggats i Mina Spel & Resultat!")
            with st.expander("📊 Hästanalys · A-B-C-rank & Poäng (1–3)", expanded=True):
                for idx, r in enumerate(races):
                    st.markdown(f"**Avd {idx+1} · {r['dist']}**")
                    for h in r["horses"][:5]:
                        if h["scratched"]:
                            st.markdown(f"<span style='color:#dc2626;text-decoration:line-through;font-size:0.8rem;'>#{h['nr']} {h['namn']} (Struken)</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<span style='font-size:0.8rem;'><span class='rank-{h['rank'].lower()}'>{h['rank']} · {h['pts']}p</span> #{h['nr']} {h['namn']} · Spel: {h['streck']:.0f}% · Chans: {h['odds_prob']:.0f}% ({h['ev']:+.0f}%)</span>", unsafe_allow_html=True)
with tabs[2]:
    rounds_dict = fetch_svs_rounds()
    if not rounds_dict:
        st.warning("Inga öppna fotbollsomgångar hittades just nu hos Svenska Spel. Klicka på 'Uppdatera live-data'.")
        if st.button("↻ Uppdatera live-data från Svenska Spel", key="retry_svs"):
            st.cache_data.clear()
            st.rerun()
    else:
        st.markdown("<span class='live-pill'>🟢 100 % Live-data hämtad från Svenska Spel (Svenska Folket, Marknadsodds & Football-Data lagform)</span>", unsafe_allow_html=True)
        cs1, cs2, cs3, cs4 = st.columns([2.1, 2.0, 1.0, 1.0])
        with cs1:
            selected_round_name = st.selectbox("Omgång", list(rounds_dict.keys()), key="sport_round_sel")
        round_data = rounds_dict[selected_round_name]
        game_type, n_matches = round_data["game_type"], round_data["rows"]
        avail_systems = ["Topptipset Reducerat (2 spikar + 2×[1 Hel + 2 Halv] = 16 rader)", "Matematiskt system"] if game_type == "Topptipset" else [s for s in SPORT_SYSTEM_SPECS.keys() if "Topptipset" not in s]
        with cs2:
            selected_system = st.selectbox("Spelsätt (Jokersystemet / Reducera Fritt / R- & U-system)", avail_systems, key="sport_sys_sel")
        spec = SPORT_SYSTEM_SPECS[selected_system]
        with cs3:
            budget_kr = st.number_input("Budget (kr)", min_value=1, max_value=10000, value=192 if game_type != "Topptipset" else 16, step=16, key="sport_budget_kr")
        with cs4:
            calc_target_rows = spec["target"] if spec["target"] is not None else int(budget_kr)
            st.write("")
            st.button("⚙ Bygg system", type="primary", key="build_sport_btn", use_container_width=True)

        if spec["mode"] in ("joker", "rf"):
            ug1, ug2, ug3 = st.columns(3)
            with ug1: u1_range = st.slider("Utgång 1 (1 Hel + 2 Halv) · Min–Max", 0, 3, (2, 2), key="u1_sl")
            with ug2: u2_range = st.slider("Utgång 2 (1 Hel + 2 Halv) · Min–Max", 0, 3, (2, 2), key="u2_sl")
            with ug3: u3_range = st.slider("Utgång 3 (1 Hel + 2 Halv) · Min–Max", 0, 3, (2, 2), key="u3_sl")
        else:
            u1_range = u2_range = u3_range = (0, 3)

        plan, txt_export, base_rows, actual_rows = generate_sport_system(round_data["matches"], selected_system, calc_target_rows, u1_range, u2_range, u3_range, game_type)
        st.session_state["active_sport_analysis"] = {"round": selected_round_name, "plan": plan}

        col_s_left, col_s_right = st.columns([2.25, 1.05])
        sport_spikes, sport_fades = [], []
        with col_s_left:
            st.markdown("<div class='svs-hdr'>Nr &nbsp;|&nbsp; Match &nbsp;|&nbsp; AI 1-X-2 &nbsp;|&nbsp; STRECK 1-X-2 &nbsp;|&nbsp; Utgång &nbsp;|&nbsp; Tecken</div>", unsafe_allow_html=True)
            for idx_r, row in enumerate(plan):
                row_cls = "svs-row-even" if idx_r % 2 == 0 else "svs-row-odd"
                badges = ""
                if row["is_fall"]:
                    badges += f"<span class='badge-red'>🔴 FÄLL ({row['top_s']} {row['top_ev']:+d}%)</span>"
                    sport_fades.append(f"Match {row['nr']} {row['match']} ({row['top_s']} {row['top_ev']:+d}% EV)")
                elif row["is_warn"]:
                    badges += f"<span class='badge-yellow'>🟡 VARNING ({row['top_s']} {row['top_ev']:+d}%)</span>"
                if row["has_ev_plus"]:
                    badges += f"<span class='badge-green'>🟢 EV+ ({row['best_ev']})</span>"
                if len(row["chosen"]) == 1:
                    sport_spikes.append(f"Match {row['nr']} {row['match']} ({row['chosen'][0]})")

                pills_html = ""
                for s in ["1", "X", "2"]:
                    is_u = (spec["mode"] in ("joker", "rf", "topp") and row["utg_group"] not in ("–", "Fri hel") and s in row["utg_list"])
                    is_ev_alt = (s not in row["chosen"] and row["ev_map"][s] >= 4)
                    if is_u:
                        pills_html += f"<span class='sign-u'>{s} (U)</span>"
                    elif s in row["chosen"]:
                        lbl = f"{s} {row['rf'][s]}%" if spec["mode"] == "rf" else s
                        pills_html += f"<span class='sign-on'>{lbl}</span>"
                    elif is_ev_alt:
                        pills_html += f"<span class='sign-ev'>{s} EV+</span>"
                    else:
                        pills_html += f"<span class='sign-off'>{s}</span>"

                utg_disp = "Fri hel (1X2)" if row["utg_group"] == "Fri hel" else (f"{row['utg_group']} (min 2, max 2)" if row["utg_group"] != "–" else "Spik")
                st.markdown(f"<div class='{row_cls}'><div style='display:flex;justify-content:space-between;align-items:center;'><div><strong>{row['nr']}. {row['match']}</strong> {badges}<br><span style='font-size:0.8rem;color:#475569;'>AI: {row['odds_str']} · Streck: {row['streck_str']} · <strong>{utg_disp}</strong></span></div><div>{pills_html}</div></div><div class='comment-txt'>💬 {row['comment']}</div></div>", unsafe_allow_html=True)

        with col_s_right:
            garanti_txt = "12 rätt" if ("12 rätt" in selected_system or spec["mode"] in ("joker", "rf")) else ("8 rätt" if game_type == "Topptipset" else "Matematisk")
            st.markdown(f"<div class='receipt-box'><div class='receipt-hdr'>SVENSKA SPEL · {selected_system.upper()}</div><div style='padding:10px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;'><div class='kpi-card'><div class='kpi-lbl'>ANTAL RADER</div><div class='kpi-val'>{actual_rows}</div></div><div class='kpi-card'><div class='kpi-lbl'>TOTAL INSATS</div><div class='kpi-val'>{actual_rows} kr</div></div><div class='kpi-card'><div class='kpi-lbl'>VINSTGARANTI</div><div class='kpi-val' style='font-size:1.0rem;'>{garanti_txt}</div></div></div></div>", unsafe_allow_html=True)

            grund_str = " | ".join(f"{r['nr']}: {''.join(r['chosen'])}" for r in plan)
            u_str = " | ".join(f"{r['nr']}: {r['utg']}" for r in plan if r["utg_group"] not in ("–", "Fri hel"))
            ombud_txt = f"System: {selected_system}\nGrundrader: {base_rows} → Enkelrader: {actual_rows} ({actual_rows} kr)\nVinstgaranti: {garanti_txt}\nGrundram: {grund_str}\nU-tecken: {u_str or 'Inga U-tecken'}"
            st.markdown(f"<div class='receipt-box'><div class='receipt-hdr'>SYSTEMKUPONG FÖR OMBUD / JOKER</div><div style='padding:10px;font-size:0.82rem;white-space:pre-line;'>{ombud_txt}</div></div>", unsafe_allow_html=True)

            if spec["mode"] == "rf":
                rf_lines = [f"{r['nr']}. {r['match']} [{''.join(r['chosen'])}]: 1={r['rf']['1']}% | X={r['rf']['X']}% | 2={r['rf']['2']}%" for r in plan]
                with st.expander("📊 Reducera Fritt · 1 / X / 2 % per match", expanded=True):
                    st.code("\n".join(rf_lines), language="text")

            sport_share_lines = [f"⚽ {selected_round_name} · {selected_system} ({actual_rows} rader / {actual_rows} kr)", "🔒 Spikar: " + (", ".join(sport_spikes) if sport_spikes else "Inga spikar")]
            if sport_fades:
                sport_share_lines.append("⚠️ Fällda favoriter: " + " | ".join(sport_fades))
            for r in plan:
                sport_share_lines.append(f"{r['nr']}. {r['match']} [{''.join(r['chosen'])}] – {r['comment']}")

            with st.popover("▣ Kopiera till ombud / Tillsammans", use_container_width=True):
                st.code("\n".join(sport_share_lines), language="text")
            st.download_button(f"↓ Spara .txt ({actual_rows} rader)", data=txt_export, file_name=f"{game_type.lower()}_{actual_rows}rader.txt", mime="text/plain", use_container_width=True)
            if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_btn", use_container_width=True):
                st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{selected_round_name} ({selected_system})", "Typ": "Sport", "Rader": actual_rows, "Insats (kr)": float(actual_rows), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Kupongen har loggats i Mina Spel & Resultat!")
with tabs[3]:
    st.subheader("🎯 DD/LD & Enloppsspel · Direkt kopplade till din pågående analys")
    es_t, es_s = st.columns(2)
    with es_t:
        st.markdown("### 🐎 ATG Enloppsspel (DD/LD · Top7 · Trio · Tvilling/Komb · V&P)")
        t_ctx = st.session_state.get("active_trav_analysis")
        if not t_ctx or not t_ctx.get("races"):
            st.info("Öppna Travfliken först så laddas omgångens hästar in här automatiskt.")
        else:
            t_races = t_ctx["races"]
            top7_avd = int(t_ctx.get("top7_avd", 5))
            all_th = [{"avd": r["avd"], "dist": r["dist"], "h": h} for r in t_races for h in r["horses"] if not h["scratched"]]
            ev_s = sorted(all_th, key=lambda x: x["h"]["ev"], reverse=True)
            ai_s = sorted(all_th, key=lambda x: x["h"]["ai_pct"], reverse=True)
            t_mode = st.selectbox("Spelform", ["DD / LD (Dagens/Lunch Dubbel)", "Top7 (ATG:s Top7-avdelning)", "Trio (Högvärde)", "Tvilling / Komb", "Vinnare & Plats (EV+)"], key="es_t_mode")
            t_kr = st.number_input("Insats (kr)", min_value=5, max_value=5000, value=50, step=5, key="es_t_kr")

            if "DD" in t_mode and len(t_races) >= 2:
                r1 = [h for h in t_races[-2]["horses"] if not h["scratched"]][:2]
                r2 = [h for h in t_races[-1]["horses"] if not h["scratched"]][:3]
                lbl = f"DD/LD · {t_ctx['pool']}: {[h['nr'] for h in r1]} × {[h['nr'] for h in r2]} ({len(r1)*len(r2)} rader)"
                st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>DD-1 / LD-1 & DD-2 / LD-2</span><span>{len(r1)*len(r2)} rader</span></div><div style='padding:10px;'>Avd {len(t_races)-1}: <strong>{', '.join('#'+str(h['nr'])+' '+h['namn'] for h in r1)}</strong><br>Avd {len(t_races)}: <strong>{', '.join('#'+str(h['nr'])+' '+h['namn'] for h in r2)}</strong></div></div>", unsafe_allow_html=True)
                if st.button("✅ Logga DD/LD", key="btn_es_dd"):
                    st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": len(r1)*len(r2), "Insats (kr)": float(t_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                    save_bets(st.session_state.submitted_bets); st.success("Sparat!")
            elif "Top7" in t_mode and len(t_races) >= top7_avd:
                act7 = [h for h in t_races[top7_avd - 1]["horses"] if not h["scratched"]][:7]
                lbl = f"Top7 · {t_ctx['pool']} Avd {top7_avd} ({t_races[top7_avd - 1]['dist']}): {[h['nr'] for h in act7]}"
                st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>TOP7 · Avd {top7_avd} ({t_races[top7_avd - 1]['dist']})</span></div><div style='padding:10px;'>1:a (Spik): <strong>#{act7[0]['nr']} {act7[0]['namn']}</strong> · 2:a–3:e: <strong>#{act7[1]['nr']}, #{act7[2]['nr']}</strong> · 4:e–7:e: <strong>{', '.join('#'+str(h['nr']) for h in act7[3:7])}</strong></div></div>", unsafe_allow_html=True)
                if st.button("✅ Logga Top7", key="btn_es_t7"):
                    st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": 1, "Insats (kr)": float(t_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                    save_bets(st.session_state.submitted_bets); st.success("Sparat!")
            elif "Trio" in t_mode and ai_s:
                top_avd = ai_s[0]["avd"]
                act = [h for h in t_races[top_avd - 1]["horses"] if not h["scratched"]][:4]
                if len(act) >= 4:
                    lbl = f"Trio · {t_ctx['pool']} Avd {top_avd}: 1:a #{act[0]['nr']} / 2:a–3:e {[h['nr'] for h in act[1:4]]} (6 rader)"
                    st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>TRIO · Avd {top_avd}</span><span>6 rader</span></div><div style='padding:10px;'>1:a: <strong>#{act[0]['nr']} {act[0]['namn']}</strong> · 2:a–3:e: <strong>{', '.join('#'+str(h['nr'])+' '+h['namn'] for h in act[1:4])}</strong></div></div>", unsafe_allow_html=True)
                    if st.button("✅ Logga Trio", key="btn_es_trio"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": 6, "Insats (kr)": float(t_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets); st.success("Sparat!")
            elif "Tvilling" in t_mode:
                avd_c = st.selectbox("Avdelning", [f"Avd {r['avd']} · {r['dist']}" for r in t_races], key="es_tv_avd")
                idx_a = int(avd_c.split()[1]) - 1
                act = [h for h in t_races[idx_a]["horses"] if not h["scratched"]][:3]
                if len(act) >= 3:
                    lbl = f"Tvilling/Komb · {t_ctx['pool']} Avd {idx_a+1}: #{act[0]['nr']} × #{act[1]['nr']}, #{act[2]['nr']} (2 rader)"
                    st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>TVILLING / KOMB · Avd {idx_a+1}</span><span>2 rader</span></div><div style='padding:10px;'>Utgång (A): <strong>#{act[0]['nr']} {act[0]['namn']}</strong> × <strong>#{act[1]['nr']} {act[1]['namn']}</strong>, <strong>#{act[2]['nr']} {act[2]['namn']}</strong></div></div>", unsafe_allow_html=True)
                    if st.button("✅ Logga Tvilling/Komb", key="btn_es_tv"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": 2, "Insats (kr)": float(t_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets); st.success("Sparat!")
            elif ev_s:
                for idx_v, it in enumerate(ev_s[:3], start=1):
                    h = it["h"]
                    lbl = f"Vinnare/Plats · {t_ctx['pool']} Avd {it['avd']}: #{h['nr']} {h['namn']} @ {h['odds']:.2f}"
                    st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>VINNARE & PLATS · #{idx_v}</span><span>EV {h['ev']:+.1f}%</span></div><div style='padding:10px;'>Avd {it['avd']} <strong>#{h['nr']} {h['namn']}</strong> · Odds {h['odds']:.2f} · Chans {h['odds_prob']:.0f}%</div></div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga #{h['nr']} {h['namn']}", key=f"btn_es_vp_{idx_v}"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": lbl, "Typ": "Enskilt Trav", "Rader": 1, "Insats (kr)": float(t_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets); st.success("Sparat!")

    with es_s:
        st.markdown("### ⚽ Enskilda Sportspel · EV+ & 1/4 Kelly")
        s_ctx = st.session_state.get("active_sport_analysis")
        bankroll_es = st.number_input("Spelkassa för 1/4 Kelly (kr)", min_value=100, max_value=500000, value=5000, step=100, key="es_sport_bank")
        if not s_ctx or not s_ctx.get("plan"):
            st.info("Öppna Fotbollsfliken först så hämtas kupongens EV+-drag in hit automatiskt.")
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
                    st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>#{idx_s} {m['nr']}. {m['match']} → Spel: {sign_pick}</span><span>EV {m['best_ev_val']:+d}%</span></div><div style='padding:10px;'>Est. odds: <strong>{est_odds:.2f}</strong> · Rekommenderad insats (1/4 Kelly): <strong>{kelly_kr:.0f} kr</strong><div class='comment-txt'>💬 {m['comment']}</div></div></div>", unsafe_allow_html=True)
                    if st.button(f"✅ Logga Singel {m['match']} ({sign_pick}) · {kelly_kr:.0f} kr", key=f"log_sp_ev_{idx_s}"):
                        st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"Singel EV+: {m['match']} ({sign_pick}) @ {est_odds:.2f}", "Typ": "Enskilt Sport", "Rader": 1, "Insats (kr)": float(kelly_kr), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
                        save_bets(st.session_state.submitted_bets); st.success("Sparat!")

if has_live_kambi:
    with tabs[4]:
        st.subheader("🏒 Daily 5 & Big 9 (100 % Live ATG Sport / Kambi)")
        st.caption("Riktiga live-matcher med mållinje Ö/U 2,5 (fotboll) och Ö/U 5,5 (hockey) samt Empty Net-skydd.")
        avail_pools = []
        if d5_hockey_live: avail_pools.append("Daily 5 Hockey")
        if d5_foot_live: avail_pools.append("Daily 5 Fotboll")
        if big9_live: avail_pools.append("Big 9 Fotboll")
        pool_choice = st.radio("Välj spelform", avail_pools, horizontal=True)
        pool_matches = d5_hockey_live if "Hockey" in pool_choice else (big9_live if "Big 9" in pool_choice else d5_foot_live)
        sport_k = "hockey" if "Hockey" in pool_choice else "football"
        ou_line = "5,5" if sport_k == "hockey" else "2,5"
        for idx, m in enumerate(pool_matches, start=1):
            fav_side = "1" if m["p1"] >= m["p2"] else "2"
            ou_pick = "Ö" if m["po"] >= 53 else ("U" if m["pu"] >= 55 and sport_k == "football" else "Ö + U")
            if sport_k == "hockey":
                rec_signs = f"{fav_side}Ö, {fav_side}U" if abs(m["p1"] - m["p2"]) > 14 else "1Ö, 1U, 2Ö, 2U"
                comm = f"Mållinje {ou_line}: {m['po']}% Ö / {m['pu']}% U på oddsen. Empty Net-skydd aktiverat."
            else:
                rec_signs = f"{fav_side}{ou_pick}" if " + " not in ou_pick else f"{fav_side}Ö, {fav_side}U"
                comm = f"Marknadsodds ger {m['po']}% Ö / {m['pu']}% U {ou_line}."
            st.markdown(f"<div class='atg-card'><div class='atg-card-top'><span>{idx}. {m['match']} ({m['comp']})</span><span>[{rec_signs}]</span></div><div style='padding:10px;font-size:0.86rem;'>1X2 Odds: {m['o1']:.2f} / {m['ox']:.2f} / {m['o2']:.2f} · Ö/U {ou_line}: {m['ov']:.2f} / {m['un']:.2f} ({m['po']}%/{m['pu']}%)<div class='comment-txt'>💬 {comm}</div></div></div>", unsafe_allow_html=True)

with tabs[-1]:
    st.subheader("📊 Mina Spel & Resultat (Endast markerade inlämningar loggas)")
    if not st.session_state.submitted_bets:
        st.info("Inga inlämnade spel loggade ännu. Klicka på '✅ Markera som inlämnad' under Trav, Fotboll eller DD/LD & Enloppsspel.")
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
