import streamlit as st
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import itertools
import json
import os
from PIL import Image

st.set_page_config(
    page_title="Spel-AI Pro 10.2 — Värde & Reducering",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CSS: Varm nordisk design, hög läsbarhet, gröna brickor & staplar ---
st.markdown("""
<style>
    .stApp {
        background-color: #f7f6f2;
        color: #111827;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1280px;
    }
    h1, h2, h3, h4, p, label, span, div {
        color: #111827;
    }
    /* Flikar */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #eceae2;
        padding: 6px;
        border-radius: 12px;
        border: 1px solid #dcd9ce;
    }
    .stTabs [data-baseweb="tab"] {
        height: 42px;
        background-color: transparent;
        border-radius: 8px;
        color: #374151;
        font-weight: 600;
        padding: 0 18px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important;
        color: #ffffff !important;
    }
    .stTabs [aria-selected="true"] p {
        color: #ffffff !important;
    }
    /* Kort */
    .nordic-card {
        background-color: #ffffff;
        border: 1px solid #e2dfd5;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    /* Spelformsmärken */
    .badge-v75 { background-color: #1d4ed8; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v86 { background-color: #6d28d9; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v64 { background-color: #0f766e; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v65 { background-color: #b45309; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v85 { background-color: #15803d; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-gs75 { background-color: #be123c; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-other { background-color: #4b5563; color: #fff !important; padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 12px; }

    /* Visuell Travkupong */
    .kupong-header {
        background-color: #1e3a8a;
        color: #ffffff !important;
        padding: 8px 14px;
        border-radius: 8px 8px 0 0;
        font-weight: 700;
        font-size: 14px;
    }
    .kupong-header span {
        color: #ffffff !important;
    }
    .kupong-row {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: none;
        padding: 8px 12px;
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
    }
    .horse-pill {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        border-radius: 50%;
        font-weight: 700;
        font-size: 13px;
        border: 1px solid #cbd5e1;
        background-color: #f8fafc;
        color: #334155 !important;
    }
    .horse-selected {
        background-color: #16a34a !important;
        color: #ffffff !important;
        border-color: #15803d !important;
    }
    .horse-scratched {
        background-color: #fee2e2 !important;
        color: #dc2626 !important;
        border-color: #fca5a5 !important;
        text-decoration: line-through;
    }

    /* UTG-kort */
    .utg-card {
        background-color: #ecfdf5;
        border: 1px solid #6ee7b7;
        border-left: 5px solid #059669;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 8px;
    }
    /* Staplar för Reducera Fritt */
    .rf-bar-wrap {
        display: flex;
        height: 24px;
        border-radius: 6px;
        overflow: hidden;
        font-size: 12px;
        font-weight: 700;
        margin-top: 4px;
    }
    .rf-1 { background-color: #16a34a; color: #fff !important; display:flex; align-items:center; justify-content:center; }
    .rf-x { background-color: #eab308; color: #111 !important; display:flex; align-items:center; justify-content:center; }
    .rf-2 { background-color: #2563eb; color: #fff !important; display:flex; align-items:center; justify-content:center; }

    /* Knappar */
    .stButton > button {
        background-color: #166534;
        color: #ffffff !important;
        border-radius: 8px;
        font-weight: 600;
        border: none;
        padding: 0.45rem 1.1rem;
    }
    .stButton > button:hover {
        background-color: #14532d;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

HISTORY_FILE = "spel_historik_pro10.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(items):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "history" not in st.session_state:
    st.session_state.history = load_history()

if "selected_trav_date" not in st.session_state:
    st.session_state.selected_trav_date = datetime.now().strftime("%Y-%m-%d")

if "selected_game_type" not in st.session_state:
    st.session_state.selected_game_type = "V75"

if "trav_built_data" not in st.session_state:
    st.session_state.trav_built_data = None

# --- Hjälpfunktioner ATG API ---
@st.cache_data(ttl=180)
def fetch_atg_calendar(date_str):
    url = f"https://www.atg.se/services/racinginfo/v1/api/calendar/day/{date_str}"
    try:
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

@st.cache_data(ttl=120)
def fetch_atg_game(game_id):
    url = f"https://www.atg.se/services/racinginfo/v1/api/games/{game_id}"
    try:
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

def extract_track_names(g):
    """Säker utläsning av bannamn oavsett om ATG returnerar dict eller sträng."""
    tracks_raw = g.get("tracks", [])
    names = []
    if isinstance(tracks_raw, list):
        for t in tracks_raw:
            if isinstance(t, dict):
                n = t.get("name") or t.get("trackName") or ""
                if n:
                    names.append(str(n))
            elif isinstance(t, str) and t.strip():
                names.append(t.strip())
    elif isinstance(tracks_raw, dict):
        n = tracks_raw.get("name") or tracks_raw.get("trackName") or ""
        if n:
            names.append(str(n))
    return ", ".join(names) if names else "Svensk/Nordisk bana"

def get_badge_html(gtype):
    gt = str(gtype).upper()
    cls = "badge-other"
    if "V75" in gt:
        cls = "badge-v75"
    elif "V86" in gt:
        cls = "badge-v86"
    elif "V64" in gt:
        cls = "badge-v64"
    elif "V65" in gt:
        cls = "badge-v65"
    elif "V85" in gt:
        cls = "badge-v85"
    elif "GS75" in gt:
        cls = "badge-gs75"
    return f'<span class="{cls}">{gt}</span>'

def build_trav_system(game_data, max_budget_kr, row_cost=0.5):
    races = game_data.get("races", [])
    if not races:
        return None

    avd_list = []
    for idx, race in enumerate(races, start=1):
        starts = race.get("starts", [])
        horses = []
        for s in starts:
            num = s.get("number", 0)
            scratched = bool(s.get("scratched", False))
            horse_info = s.get("horse", {}) if isinstance(s.get("horse"), dict) else {}
            driver_info = s.get("driver", {}) if isinstance(s.get("driver"), dict) else {}
            h_name = horse_info.get("name", f"Häst {num}")
            d_first = driver_info.get("firstName", "")
            d_last = driver_info.get("lastName", "")
            driver_name = f"{d_first} {d_last}".strip() or "Okänd kusk"

            pools = s.get("pools", {}) if isinstance(s.get("pools"), dict) else {}
            v75_pool = pools.get("V75") or pools.get("V86") or pools.get("V64") or pools.get("V65") or pools.get("GS75") or pools.get("V85") or pools.get("V5") or pools.get("V4") or {}
            bet_dist = v75_pool.get("betDistribution", 0) if isinstance(v75_pool, dict) else 0
            streck_pct = round(bet_dist / 100.0, 1) if bet_dist else 0.0

            vinnare_pool = pools.get("vinnare", {}) if isinstance(pools.get("vinnare"), dict) else {}
            odds_raw = vinnare_pool.get("odds", 0)
            odds = round(odds_raw / 100.0, 2) if odds_raw else 0.0

            if scratched:
                ev_score = -999.0
                true_prob = 0.0
            else:
                true_prob = round((100.0 / odds) * 0.82, 1) if odds > 1.0 else max(1.0, round(streck_pct * 0.95, 1))
                ev_score = round(true_prob - streck_pct, 1)

            horses.append({
                "nr": num,
                "namn": h_name,
                "kusk": driver_name,
                "struken": scratched,
                "streck_pct": streck_pct,
                "odds": odds,
                "verklig_pct": true_prob,
                "ev": ev_score,
                "vald": False,
                "rank": "C-HÄST"
            })
        horses.sort(key=lambda x: x["nr"])
        avd_list.append({
            "avd": idx,
            "lopp_namn": race.get("name", f"Avdelning {idx}"),
            "distans": race.get("distance", 2140),
            "startmetod": race.get("startMethod", "auto"),
            "hastar": horses
        })

    # Grundval: ta fram bästa spik/häst per avdelning först
    max_rows = max(1, int(max_budget_kr / row_cost))
    for avd in avd_list:
        active = [h for h in avd["hastar"] if not h["struken"]]
        if active:
            # Sortera på kombo av streck% och EV+
            best = sorted(active, key=lambda h: (h["verklig_pct"] + h["ev"] * 0.7), reverse=True)[0]
            best["vald"] = True
            best["rank"] = "A-HÄST (SPIK)"

    def calc_rows():
        total = 1
        for avd in avd_list:
            cnt = sum(1 for h in avd["hastar"] if h["vald"])
            total *= max(1, cnt)
        return total

    # Skala upp dynamiskt upp till max_rows baserat på EV+ och sannolikhet
    while True:
        current_rows = calc_rows()
        best_candidate = None
        best_avd = None
        best_gain = -999.0

        for avd in avd_list:
            cur_cnt = sum(1 for h in avd["hastar"] if h["vald"])
            new_rows = int(current_rows / max(1, cur_cnt)) * (cur_cnt + 1)
            if new_rows <= max_rows:
                unselected = [h for h in avd["hastar"] if not h["struken"] and not h["vald"]]
                for h in unselected:
                    gain = h["verklig_pct"] * 0.65 + h["ev"] * 1.15
                    if gain > best_gain:
                        best_gain = gain
                        best_candidate = h
                        best_avd = avd

        if best_candidate is not None:
            best_candidate["vald"] = True
            # Uppdatera rank i den avdelningen
            selected_in_avd = [h for h in best_avd["hastar"] if h["vald"]]
            selected_in_avd.sort(key=lambda x: x["verklig_pct"] + x["ev"], reverse=True)
            for i, sh in enumerate(selected_in_avd):
                if len(selected_in_avd) == 1:
                    sh["rank"] = "A-HÄST (SPIK)"
                elif i == 0:
                    sh["rank"] = "A-HÄST"
                elif i <= 2:
                    sh["rank"] = "B-HÄST"
                else:
                    sh["rank"] = "C-HÄST (RENSARE)"
        else:
            break

    total_rows = calc_rows()
    total_cost = round(total_rows * row_cost, 2)
    return {
        "avdelningar": avd_list,
        "rader": total_rows,
        "kostnad": total_cost,
        "radpris": row_cost
    }

# --- Hjälpfunktioner Svenska Spel API ---
@st.cache_data(ttl=180)
def fetch_svs_draws(product_slug):
    url = f"https://api.www.svenskaspel.se/external/1/draw/{product_slug}/draws"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code == 200:
            data = r.json()
            return data.get("draws", [])
    except Exception:
        pass
    return []

# --- HEADER ---
st.markdown("""
<div style="margin-bottom: 10px;">
    <h1 style="margin-bottom: 2px; font-size: 28px;">🏆 Spel-AI Pro 10.2 — Värde & Reducering</h1>
    <p style="color: #4b5563; font-size: 14px; margin-top: 0;">EV+-analys mot marknadsodds · Visuell Travkupong · Reducera Fritt (%) & Jokersystemet (.txt) · Automatisk Resultatbokföring</p>
</div>
""", unsafe_allow_html=True)

tab_cal, tab_trav, tab_fotboll, tab_d5, tab_hist = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "⚡ Daily 5 & Big 9 (Skärmdump)",
    "📊 Mina Spel & Resultat"
])

# ==============================================================================
# FLIK 1: TÄVLINGSKALENDER
# ==============================================================================
with tab_cal:
    st.subheader("🗓️ Dagens & Morgondagens Travomgångar")
    today_str = datetime.now().strftime("%Y-%m-%d")
    tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    c1, c2 = st.columns(2)
    for col, label_title, d_str in [
        (c1, f"I dag ({today_str})", today_str),
        (c2, f"I morgon ({tomorrow_str})", tomorrow_str)
    ]:
        with col:
            st.markdown(f'<div class="nordic-card"><h3 style="margin-top:0;">{label_title}</h3>', unsafe_allow_html=True)
            cal_data = fetch_atg_calendar(d_str)
            games_dict = cal_data.get("games", {}) if isinstance(cal_data, dict) else {}
            shown = 0
            for gtype in ["V75", "V85", "V86", "GS75", "V64", "V65", "V5", "V4"]:
                glist = games_dict.get(gtype, [])
                if isinstance(glist, list):
                    for g in glist:
                        if not isinstance(g, dict):
                            continue
                        gid = g.get("id", "")
                        tracks = extract_track_names(g)
                        start_time = str(g.get("startTime", ""))[11:16] or "—"
                        st.markdown(
                            f"{get_badge_html(gtype)} &nbsp; <b>{tracks}</b> &nbsp; <span style='color:#6b7280;'>Start {start_time}</span>",
                            unsafe_allow_html=True
                        )
                        if st.button(f"Öppna {gtype} ({tracks})", key=f"cal_{d_str}_{gid}"):
                            st.session_state.selected_trav_date = d_str
                            st.session_state.selected_game_type = gtype
                            st.success(f"Valt: {gtype} på {tracks} ({d_str}). Gå till fliken '🐎 Trav & Kupongbyggare'!")
                        st.markdown("<hr style='margin:8px 0; border-color:#f1f5f9;'>", unsafe_allow_html=True)
                        shown += 1
            if shown == 0:
                st.info("Inga huvudomgångar listade just nu för detta datum.")
            st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 2: TRAV & KUPONGBYGGARE
# ==============================================================================
with tab_trav:
    st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
    col_t1, col_t2, col_t3, col_t4 = st.columns([2.2, 1.3, 1.3, 1.4])
    with col_t1:
        game_types = ["V75", "V85", "V86", "GS75", "V64", "V65", "V5", "V4"]
        default_idx = game_types.index(st.session_state.selected_game_type) if st.session_state.selected_game_type in game_types else 0
        chosen_type = st.radio("Spelform", game_types, index=default_idx, horizontal=True)
        st.session_state.selected_game_type = chosen_type
    with col_t2:
        chosen_date = st.date_input("Datum", value=datetime.strptime(st.session_state.selected_trav_date, "%Y-%m-%d"))
        date_fmt = chosen_date.strftime("%Y-%m-%d")
        st.session_state.selected_trav_date = date_fmt
    with col_t3:
        max_budget = st.number_input("Max insats (kr)", min_value=10, max_value=10000, value=200, step=25)
    with col_t4:
        st.write("")
        st.write("")
        build_clicked = st.button("⚙️ Bygg / Analysera igen", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    cal_info = fetch_atg_calendar(date_fmt)
    avail_games = cal_info.get("games", {}).get(chosen_type, []) if isinstance(cal_info, dict) else []
    row_prices = {"V75": 0.5, "V85": 0.5, "V86": 0.25, "GS75": 1.0, "V64": 1.0, "V65": 1.0, "V5": 1.0, "V4": 2.0}
    r_cost = row_prices.get(chosen_type, 0.5)

    if not avail_games:
        st.warning(f"Ingen {chosen_type}-omgång hittades för {date_fmt}. Prova ett annat datum i tävlingskalendern.")
    else:
        game_options = {f"{extract_track_names(g)} ({g.get('id')})": g.get("id") for g in avail_games if isinstance(g, dict)}
        selected_label = st.selectbox("Välj omgång", list(game_options.keys()))
        selected_gid = game_options[selected_label]

        # Bygg eller uppdatera automatiskt när max_budget ändras eller knappen trycks
        cache_sig = f"{selected_gid}_{max_budget}"
        if build_clicked or st.session_state.trav_built_data is None or st.session_state.trav_built_data.get("sig") != cache_sig:
            raw_game = fetch_atg_game(selected_gid)
            built = build_trav_system(raw_game, max_budget, row_cost=r_cost)
            if built:
                built["sig"] = cache_sig
                built["title"] = f"{chosen_type} {selected_label} ({date_fmt})"
                st.session_state.trav_built_data = built

                # Spara automatiskt i historiken (om inte exakt samma redan ligger överst)
                entry_id = f"{selected_gid}_{built['rader']}"
                if not any(h.get("id") == entry_id for h in st.session_state.history):
                    st.session_state.history.insert(0, {
                        "id": entry_id,
                        "datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "spel": built["title"],
                        "rader": built["rader"],
                        "insats": built["kostnad"],
                        "vinst": 0.0
                    })
                    save_history(st.session_state.history)

        built = st.session_state.trav_built_data
        if built:
            col_left, col_right = st.columns([1.45, 1.0])
            with col_left:
                st.subheader("🟩 Visuell Travkupong (Grön = Vald · Röd = Struken)")
                for avd in built["avdelningar"]:
                    valda_nr = [str(h["nr"]) for h in avd["hastar"] if h["vald"]]
                    st.markdown(
                        f'<div class="kupong-header"><span>Avd {avd["avd"]} · {avd["lopp_namn"]} ({avd["distans"]}m)</span>'
                        f'<span style="float:right;">Valda: {len(valda_nr)} st ({", ".join(valda_nr)})</span></div>',
                        unsafe_allow_html=True
                    )
                    pills_html = '<div class="kupong-row">'
                    for h in avd["hastar"]:
                        cls = "horse-pill"
                        if h["struken"]:
                            cls += " horse-scratched"
                        elif h["vald"]:
                            cls += " horse-selected"
                        pills_html += f'<div class="{cls}" title="{h["nr"]}. {h["namn"]} ({h["streck_pct"]}%)">{h["nr"]}</div>'
                    pills_html += '</div><div style="margin-bottom:8px;"></div>'
                    st.markdown(pills_html, unsafe_allow_html=True)

            with col_right:
                st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
                st.subheader("🧾 SPELKVITTO")
                st.markdown(f"**Omgång:** {built['title']}")
                st.markdown(f"**Antal rader:** `{built['rader']} rader` × `{built['radpris']} kr`")
                st.markdown(f"**Total insats:** **`{built['kostnad']:.2f} kr`** *(Budget: {max_budget} kr)*")

                kvitto_lines = [f"{built['title']} — {built['rader']} rader ({built['kostnad']:.2f} kr)"]
                for avd in built["avdelningar"]:
                    nums = ", ".join(str(h["nr"]) for h in avd["hastar"] if h["vald"])
                    kvitto_lines.append(f"Avd {avd['avd']}: {nums}")
                kvitto_text = "\n".join(kvitto_lines)

                st.text_area("Kopiera kupongtext", value=kvitto_text, height=190)
                st.download_button(
                    "💾 Spara kupong (.txt)",
                    data=kvitto_text,
                    file_name=f"{chosen_type}_{date_fmt}_{built['rader']}rader.txt",
                    mime="text/plain"
                )
                st.markdown('</div>', unsafe_allow_html=True)

            # Detaljerad Hästanalys
            st.subheader("📋 Hästanalys & EV+ per avdelning")
            sub_tabs = st.tabs([f"Avd {a['avd']}" for a in built["avdelningar"]])
            for stab, avd in zip(sub_tabs, built["avdelningar"]):
                with stab:
                    df_rows = []
                    for h in avd["hastar"]:
                        status = "✅ VALD" if h["vald"] else ("❌ STRUKEN" if h["struken"] else "—")
                        df_rows.append({
                            "Status": status,
                            "Nr": h["nr"],
                            "Häst": h["namn"],
                            "Kusk": h["kusk"],
                            "Streck %": f"{h['streck_pct']}%",
                            "Odds": h["odds"] if h["odds"] > 0 else "—",
                            "EV+ Kant": f"{h['ev']:+.1f}%" if not h["struken"] else "—",
                            "AI-Rank": h["rank"] if h["vald"] else "—"
                        })
                    st.dataframe(pd.DataFrame(df_rows), use_container_width=True, hide_index=True)

# ==============================================================================
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ==============================================================================
with tab_fotboll:
    st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
    cf1, cf2, cf3 = st.columns([1.3, 2.0, 1.7])
    with cf1:
        svs_prod_map = {
            "Stryktipset": "stryktipset",
            "Europatipset": "europatipset",
            "Topptipset": "topptipset"
        }
        prod_name = st.selectbox("Spelform", list(svs_prod_map.keys()))
        prod_slug = svs_prod_map[prod_name]

    draws = fetch_svs_draws(prod_slug)
    draw_map = {}
    for d in draws:
        if isinstance(d, dict):
            dnum = d.get("drawNumber", "")
            dcomm = d.get("drawComment", prod_name)
            close_t = str(d.get("closeTime", ""))[:16].replace("T", " ")
            draw_map[f"Omgång {dnum} — {dcomm} (Stopp {close_t})"] = d

    with cf2:
        if draw_map:
            chosen_draw_label = st.selectbox("Välj spelomgång", list(draw_map.keys()))
            chosen_draw = draw_map[chosen_draw_label]
        else:
            chosen_draw_label = "Aktuell kupong (Offline/Demo)"
            chosen_draw = None
            st.info("Kunde inte nå Svenska Spels API just nu — visar mallkupong.")

    with cf3:
        sys_modes = [
            "Reducerat 192 raders (3 Hel + 6 Halv + UTG)",
            "Svenska Spel: Reducera Fritt (192 rader)",
            "U-system: U 3-5-192 (3 Hel + 5 Halv)",
            "U-system: U 4-4-144 (4 Hel + 4 Halv)",
            "R-system: R 4-4-144 (4 Hel + 4 Halv)",
            "R-system: R 0-7-16 (7 Halv)"
        ]
        chosen_sys = st.selectbox("Spelsätt / Reducering", sys_modes)
    st.markdown('</div>', unsafe_allow_html=True)

    events = chosen_draw.get("drawEvents", []) if isinstance(chosen_draw, dict) else []
    n_matches = 8 if prod_name == "Topptipset" else 13
    if not events:
        events = [
            {
                "eventNumber": i,
                "eventDescription": f"Match {i} (Hemmalag – Bortalag)",
                "svenskaFolket": {"one": 45, "x": 28, "two": 27},
                "odds": {"one": "2,10", "x": "3,40", "two": "3,50"}
            }
            for i in range(1, n_matches + 1)
        ]

    match_analysis = []
    for ev in events[:n_matches]:
        m_num = ev.get("eventNumber", 1)
        m_desc = ev.get("eventDescription", f"Match {m_num}")
        sf = ev.get("svenskaFolket", {}) if isinstance(ev.get("svenskaFolket"), dict) else {}
        s1 = float(sf.get("one", 34) or 34)
        sx = float(sf.get("x", 33) or 33)
        s2 = float(sf.get("two", 33) or 33)

        # Beräkna EV+ och rekommenderade Reducera Fritt-%
        odds_d = ev.get("odds", {}) if isinstance(ev.get("odds"), dict) else {}
        def parse_odd(val, fallback):
            try:
                return float(str(val).replace(",", "."))
            except Exception:
                return fallback

        o1 = parse_odd(odds_d.get("one"), 100.0 / max(5.0, s1))
        ox = parse_odd(odds_d.get("x"), 100.0 / max(5.0, sx))
        o2 = parse_odd(odds_d.get("two"), 100.0 / max(5.0, s2))

        inv_sum = (1.0 / o1) + (1.0 / ox) + (1.0 / o2)
        p1 = round(((1.0 / o1) / inv_sum) * 100.0, 1)
        px = round(((1.0 / ox) / inv_sum) * 100.0, 1)
        p2 = round(((1.0 / o2) / inv_sum) * 100.0, 1)

        ev1 = round(p1 - s1, 1)
        evx = round(px - sx, 1)
        ev2 = round(p2 - s2, 1)

        # Bestäm spik, halv eller helgardering utifrån sannolikhet & EV+
        probs = [("1", p1, ev1, s1), ("X", px, evx, sx), ("2", p2, ev2, s2)]
        probs_sorted = sorted(probs, key=lambda x: x[1] + x[2] * 0.6, reverse=True)

        top_sign, top_p, top_ev, _ = probs_sorted[0]
        sec_sign, sec_p, sec_ev, _ = probs_sorted[1]

        if top_p >= 60.0 and top_ev >= -4.0:
            gard = top_sign
            utg = top_sign
            rf_1, rf_x, rf_2 = (100, 0, 0) if top_sign == "1" else ((0, 100, 0) if top_sign == "X" else (0, 0, 100))
        elif (top_p + sec_p) >= 76.0:
            signs = sorted([top_sign, sec_sign], key=lambda s: ["1", "X", "2"].index(s))
            gard = "".join(signs)
            utg = top_sign
            rf_map = {"1": 0, "X": 0, "2": 0}
            w1 = max(25, min(75, int(round((top_p / (top_p + sec_p)) * 100))))
            rf_map[top_sign] = w1
            rf_map[sec_sign] = 100 - w1
            rf_1, rf_x, rf_2 = rf_map["1"], rf_map["X"], rf_map["2"]
        else:
            gard = "1X2"
            utg = top_sign
            w1 = max(20, min(60, int(round(p1 + ev1 * 0.5))))
            wx = max(15, min(45, int(round(px + evx * 0.5))))
            w2 = max(15, 100 - w1 - wx)
            diff = 100 - (w1 + wx + w2)
            w1 += diff
            rf_1, rf_x, rf_2 = w1, wx, w2

        match_analysis.append({
            "nr": m_num,
            "match": m_desc,
            "streck": f"{int(s1)}% / {int(sx)}% / {int(s2)}%",
            "gard": gard,
            "utg": utg,
            "rf_1": rf_1,
            "rf_x": rf_x,
            "rf_2": rf_2,
            "basta_ev": f"{probs_sorted[0][0]} ({probs_sorted[0][2]:+.1f}%)"
        })

    # Tydliga Utgångar (UTG)
    utg_matches = [m for m in match_analysis if len(m["gard"]) > 1]
    st.subheader("🎯 Tydliga Utgångar (UTG) & Reducera Fritt-reglage (%)")
    col_u1, col_u2 = st.columns([1.5, 1.0])

    with col_u1:
        for m in match_analysis:
            utg_badge = f" · <b>UTGÅNG: {m['utg']}</b>" if len(m["gard"]) > 1 else " · <b>SPIK</b>"
            st.markdown(
                f"""
                <div class="utg-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span><b>{m['nr']}. {m['match']}</b></span>
                        <span>Tecken: <b>{m['gard']}</b>{utg_badge}</span>
                    </div>
                    <div style="font-size:12px; color:#374151; margin-top:2px;">
                        Svenska folket: {m['streck']} · Reducera Fritt-reglage: <b>1: {m['rf_1']}%</b> | <b>X: {m['rf_x']}%</b> | <b>2: {m['rf_2']}%</b>
                    </div>
                    <div class="rf-bar-wrap">
                        <div class="rf-1" style="width:{m['rf_1']}%;">{f"1: {m['rf_1']}%" if m['rf_1'] >= 12 else ""}</div>
                        <div class="rf-x" style="width:{m['rf_x']}%;">{f"X: {m['rf_x']}%" if m['rf_x'] >= 12 else ""}</div>
                        <div class="rf-2" style="width:{m['rf_2']}%;">{f"2: {m['rf_2']}%" if m['rf_2'] >= 12 else ""}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    with col_u2:
        st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
        st.subheader("💾 Export till Jokersystemet / Ombud")
        st.write(f"Genererar färdiga enkelrader i Svenska Spels format (`{prod_name}` + `E,1,X,2...`) baserat på dina utgångar.")

        # Bygg upp till 192 reducerade enkelrader prioriterade efter utgångsträff
        pools_per_match = [list(m["gard"]) for m in match_analysis]
        all_combos = list(itertools.product(*pools_per_match))
        scored_combos = []
        for comb in all_combos:
            utg_hits = sum(1 for idx_m, sign in enumerate(comb) if sign == match_analysis[idx_m]["utg"])
            scored_combos.append((utg_hits, comb))
        scored_combos.sort(key=lambda x: x[0], reverse=True)
        selected_combos = [c[1] for c in scored_combos[:192]]

        svs_lines = [prod_name] + ["E," + ",".join(c) for c in selected_combos]
        svs_txt = "\n".join(svs_lines)

        st.metric("Genererade rader", f"{len(selected_combos)} rader")
        st.download_button(
            f"📥 Ladda ner {prod_name}-systemfil (.txt)",
            data=svs_txt,
            file_name=f"{prod_slug}_192_rader.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown('</div>', unsafe_allow_html=True)

# ==============================================================================
# FLIK 4: DAILY 5 & BIG 9 (SKÄRMDUMP)
# ==============================================================================
with tab_d5:
    st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
    st.subheader("⚡ Daily 5 & Big 9 — Ladda upp skärmdump av kupongen")
    st.write("Ladda upp en skärmdump (PNG/JPG) från ATG så kan du granska streckprocenten och bygga en 6-kombinationers `EV+`-uppställning (`1Ö, 1U, XÖ, XU, 2Ö, 2U`).")
    uploaded_img = st.file_uploader("Välj skärmdump på kupongen", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        img = Image.open(uploaded_img)
        st.image(img, caption="Uppladdad kupong", use_container_width=True)
        st.success("Bilden är inläst! Klistra in eller justera antal garderingar per match nedan för att räkna ut radantalet.")

    st.markdown("### Snabbkalkylator för Daily 5 / Big 9")
    n_legs = st.radio("Välj spelform", ["Daily 5 (5 matcher)", "Big 9 (9 matcher)"], horizontal=True)
    legs_count = 5 if "Daily 5" in n_legs else 9
    cols_legs = st.columns(legs_count)
    counts = []
    for i, c in enumerate(cols_legs, start=1):
        with c:
            val = st.number_input(f"M{i}", min_value=1, max_value=6, value=3 if i <= 3 else 2, key=f"leg_{legs_count}_{i}")
            counts.append(val)
    tot_r = 1
    for v in counts:
        tot_r *= v
    st.info(f"**Total kupongstorlek:** `{' × '.join(map(str, counts))}` = **`{tot_r} rader` (`{tot_r}.00 kr`)**")
    st.markdown('</div>', unsafe_allow_html=True)

# ==============================================================================
# FLIK 5: MINA SPEL & RESULTAT
# ==============================================================================
with tab_hist:
    st.subheader("📊 Mina Spel & Resultat (Automatisk bokföring)")
    tot_insats = sum(float(item.get("insats", 0)) for item in st.session_state.history)
    tot_vinst = sum(float(item.get("vinst", 0)) for item in st.session_state.history)
    netto = tot_vinst - tot_insats

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Insats", f"{tot_insats:.2f} kr")
    m2.metric("Total Vinst", f"{tot_vinst:.2f} kr")
    m3.metric("Resultat (Vinst − Insats)", f"{netto:+.2f} kr", delta=f"{netto:+.2f} kr")

    if not st.session_state.history:
        st.info("Inga sparade spel ännu. När du bygger ett system under '🐎 Trav & Kupongbyggare' sparas det här automatiskt.")
    else:
        for idx_h, item in enumerate(st.session_state.history):
            st.markdown('<div class="nordic-card">', unsafe_allow_html=True)
            ch1, ch2, ch3, ch4 = st.columns([2.5, 1.0, 1.2, 1.0])
            with ch1:
                st.markdown(f"**{item.get('spel', 'Spel')}**")
                st.caption(f"Sparat: {item.get('datum', '')} · {item.get('rader', 0)} rader")
            with ch2:
                st.write(f"Insats: **{float(item.get('insats', 0)):.2f} kr**")
            with ch3:
                new_win = st.number_input(
                    "Vinst (kr)",
                    min_value=0.0,
                    value=float(item.get("vinst", 0.0)),
                    step=10.0,
                    key=f"win_{idx_h}_{item.get('id', idx_h)}"
                )
                if new_win != float(item.get("vinst", 0.0)):
                    st.session_state.history[idx_h]["vinst"] = new_win
                    save_history(st.session_state.history)
                    st.rerun()
            with ch4:
                row_diff = float(item.get("vinst", 0.0)) - float(item.get("insats", 0.0))
                color = "#16a34a" if row_diff >= 0 else "#dc2626"
                st.markdown(f"<span style='color:{color}; font-weight:700;'>Netto: {row_diff:+.2f} kr</span>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
