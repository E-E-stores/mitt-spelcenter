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
        border: 1px solid #e2e8f0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important;
        color: #ffffff !important;
        border-color: #166534 !important;
    }
    .card {
        background-color: #ffffff;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        margin-bottom: 14px;
    }
    .trap-badge {
        background-color: #fee2e2;
        color: #b91c1c;
        padding: 3px 8px;
        border-radius: 6px;
        font-weight: 700;
        border: 1px solid #fca5a5;
        font-size: 0.85em;
    }
    .chain-badge {
        background-color: #dcfce7;
        color: #166534;
        padding: 3px 8px;
        border-radius: 6px;
        font-weight: 700;
        border: 1px solid #86efac;
        font-size: 0.85em;
    }
    div.stButton > button[kind="primary"] {
        background-color: #166534;
        color: white;
        border: none;
        font-weight: 700;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #14532d;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. PERSISTENT LAGRING FÖR INLÄMNADE SPEL (mina_spel_resultat.json)
# ==============================================================================
RESULTS_FILE = "mina_spel_resultat.json"

def load_bets():
    if os.path.exists(RESULTS_FILE):
        try:
            with open(RESULTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bets(bets_list):
    try:
        with open(RESULTS_FILE, "w", encoding="utf-8") as f:
            json.dump(bets_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "submitted_bets" not in st.session_state:
    st.session_state.submitted_bets = load_bets()
if "trav_date" not in st.session_state:
    st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
if "built_sport_system" not in st.session_state:
    st.session_state.built_sport_system = None
if "built_trav_system" not in st.session_state:
    st.session_state.built_trav_system = None
if "trav_scratched" not in st.session_state:
    st.session_state.trav_scratched = set()

# ==============================================================================
# 3. DATA & ANALYSMOTOR (7-STEGS EV+ + GAMBLING CHAIN >70%-SPÄRR)
# ==============================================================================
OPEN_ROUNDS = {
    "Stryktipset · Lör 5 dec (Omg 4982 · 17 Mkr Jackpot)": {
        "game_type": "Stryktipset",
        "rows": 13,
        "matches": [
            {"nr": 1, "match": "Brentford – Man City", "s1": 32, "sx": 26, "s2": 42, "o1": 28, "ox": 24, "o2": 47},
            {"nr": 2, "match": "Man United – Coventry", "s1": 58, "sx": 23, "s2": 19, "o1": 63, "ox": 20, "o2": 17},
            {"nr": 3, "match": "Aston Villa – Crystal Palace", "s1": 67, "sx": 19, "s2": 14, "o1": 59, "ox": 22, "o2": 19},
            {"nr": 4, "match": "Leeds – Ipswich", "s1": 74, "sx": 15, "s2": 11, "o1": 66, "ox": 20, "o2": 14},
            {"nr": 5, "match": "Nottingham – Brighton", "s1": 34, "sx": 27, "s2": 39, "o1": 34, "ox": 27, "o2": 39},
            {"nr": 6, "match": "Bournemouth – Hull", "s1": 68, "sx": 18, "s2": 14, "o1": 69, "ox": 18, "o2": 12},
            {"nr": 7, "match": "Cardiff – Lincoln", "s1": 57, "sx": 25, "s2": 18, "o1": 55, "ox": 24, "o2": 21},
            {"nr": 8, "match": "Charlton – Birmingham", "s1": 25, "sx": 27, "s2": 48, "o1": 24, "ox": 27, "o2": 49},
            {"nr": 9, "match": "Norwich – Wrexham", "s1": 52, "sx": 27, "s2": 21, "o1": 51, "ox": 26, "o2": 23},
            {"nr": 10, "match": "Portsmouth – West Brom", "s1": 28, "sx": 28, "s2": 44, "o1": 31, "ox": 29, "o2": 41},
            {"nr": 11, "match": "Stoke – QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 38, "ox": 28, "o2": 35},
            {"nr": 12, "match": "Wolves – Southampton", "s1": 54, "sx": 26, "s2": 20, "o1": 53, "ox": 24, "o2": 23},
            {"nr": 13, "match": "Peterborough – Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38},
        ]
    },
    "Europatipset · Sön 6 dec (Omg 2419 · 4 Mkr Jackpot)": {
        "game_type": "Europatipset",
        "rows": 13,
        "matches": [
            {"nr": 1, "match": "Arsenal – Fulham", "s1": 76, "sx": 15, "s2": 9, "o1": 67, "ox": 19, "o2": 14},
            {"nr": 2, "match": "Liverpool – Everton", "s1": 72, "sx": 18, "s2": 10, "o1": 65, "ox": 21, "o2": 14},
            {"nr": 3, "match": "Tottenham – West Ham", "s1": 52, "sx": 25, "s2": 23, "o1": 57, "ox": 23, "o2": 20},
            {"nr": 4, "match": "Chelsea – Newcastle", "s1": 44, "sx": 27, "s2": 29, "o1": 42, "ox": 27, "o2": 31},
            {"nr": 5, "match": "Inter – Bologna", "s1": 68, "sx": 20, "s2": 12, "o1": 69, "ox": 19, "o2": 12},
            {"nr": 6, "match": "Juventus – Fiorentina", "s1": 56, "sx": 26, "s2": 18, "o1": 51, "ox": 28, "o2": 21},
            {"nr": 7, "match": "Atletico Madrid – Sevilla", "s1": 61, "sx": 23, "s2": 16, "o1": 63, "ox": 22, "o2": 15},
            {"nr": 8, "match": "Real Sociedad – Betis", "s1": 46, "sx": 29, "s2": 25, "o1": 43, "ox": 30, "o2": 27},
            {"nr": 9, "match": "Leverkusen – Frankfurt", "s1": 64, "sx": 20, "s2": 16, "o1": 58, "ox": 22, "o2": 20},
            {"nr": 10, "match": "Stuttgart – Freiburg", "s1": 51, "sx": 26, "s2": 23, "o1": 54, "ox": 25, "o2": 21},
            {"nr": 11, "match": "Marseille – Lille", "s1": 41, "sx": 28, "s2": 31, "o1": 39, "ox": 28, "o2": 33},
            {"nr": 12, "match": "Lyon – Nice", "s1": 45, "sx": 28, "s2": 27, "o1": 47, "ox": 27, "o2": 26},
            {"nr": 13, "match": "Feyenoord – Utrecht", "s1": 71, "sx": 18, "s2": 11, "o1": 63, "ox": 21, "o2": 16},
        ]
    },
    "Topptipset · Fre 4 dec (Kväll · 250 000 kr Extra)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": 1, "match": "Burnley – Middlesbrough", "s1": 48, "sx": 28, "s2": 24, "o1": 44, "ox": 29, "o2": 27},
            {"nr": 2, "match": "Derby – Sheffield Wed", "s1": 42, "sx": 29, "s2": 29, "o1": 46, "ox": 28, "o2": 26},
            {"nr": 3, "match": "Celta Vigo – Mallorca", "s1": 54, "sx": 27, "s2": 19, "o1": 49, "ox": 29, "o2": 22},
            {"nr": 4, "match": "Mainz – Hoffenheim", "s1": 46, "sx": 26, "s2": 28, "o1": 48, "ox": 26, "o2": 26},
            {"nr": 5, "match": "Atalanta – Parma", "s1": 73, "sx": 17, "s2": 10, "o1": 64, "ox": 21, "o2": 15},
            {"nr": 6, "match": "Auxerre – PSG", "s1": 12, "sx": 17, "s2": 71, "o1": 15, "ox": 20, "o2": 65},
            {"nr": 7, "match": "Braga – Estoril", "s1": 66, "sx": 21, "s2": 13, "o1": 67, "ox": 20, "o2": 13},
            {"nr": 8, "match": "Twente – Go Ahead Eagles", "s1": 59, "sx": 23, "s2": 18, "o1": 55, "ox": 25, "o2": 20},
        ]
    },
    "Topptipset · Lör 5 dec (Premier League & Championship)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": 1, "match": "Brentford – Man City", "s1": 32, "sx": 26, "s2": 42, "o1": 28, "ox": 24, "o2": 47},
            {"nr": 2, "match": "Man United – Coventry", "s1": 58, "sx": 23, "s2": 19, "o1": 63, "ox": 20, "o2": 17},
            {"nr": 3, "match": "Aston Villa – Crystal Palace", "s1": 67, "sx": 19, "s2": 14, "o1": 59, "ox": 22, "o2": 19},
            {"nr": 4, "match": "Leeds – Ipswich", "s1": 74, "sx": 15, "s2": 11, "o1": 66, "ox": 20, "o2": 14},
            {"nr": 5, "match": "Nottingham – Brighton", "s1": 34, "sx": 27, "s2": 39, "o1": 34, "ox": 27, "o2": 39},
            {"nr": 6, "match": "Bournemouth – Hull", "s1": 68, "sx": 18, "s2": 14, "o1": 69, "ox": 18, "o2": 12},
            {"nr": 7, "match": "Stoke – QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 38, "ox": 28, "o2": 35},
            {"nr": 8, "match": "Peterborough – Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38},
        ]
    }
}

SYSTEM_TYPES = [
    "Reducera Fritt (192 rader - Tillsammansmall)",
    "Reducera Fritt (Anpassat radantal)",
    "R-4-4-144 (12)",
    "R-3-3-96 (12)",
    "R-4-3-72 (12)",
    "R-3-2-48 (12)",
    "R-4-2-48 (12)",
    "R-3-0-24 (12)",
    "U-4-4-144 (12)",
    "U-3-3-96 (12)",
    "U-4-2-48 (12)",
    "U-3-0-24 (12)",
    "Matematiskt system"
]

def generate_sport_system(matches, system_mode, target_rows, min_utg, max_utg, game_type, chain_mode=True):
    """
    Bygger system enligt 7-stegs EV+ samt Gambling Chain (>70%-spärr).
    När chain_mode=True blockeras spikar på favoriter >70% utan oddsstöd och UTG flyttas till skräll/kryss.
    """
    plan = []
    all_sign_sets = []
    traps_found = 0

    for m in matches:
        streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
        odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
        evs = {s: odds[s] - streck[s] for s in ["1", "X", "2"]}

        sorted_signs = sorted(["1", "X", "2"], key=lambda s: (evs[s] * 1.45 + odds[s] * 0.55), reverse=True)
        best_ev_sign = max(["1", "X", "2"], key=lambda s: evs[s])
        top_streck_sign = max(["1", "X", "2"], key=lambda s: streck[s])

        # Kontrollera >70%-spärren (Gambling Chain)
        is_over70_trap = (streck[top_streck_sign] >= 70 and evs[top_streck_sign] < 0)
        if is_over70_trap:
            traps_found += 1

        if chain_mode and is_over70_trap:
            # Fäll-läge: Spika ALDRIG >70%-favoriten utan oddsstöd!
            status_tag = f"⚠️ >70% FÄLL ({top_streck_sign} {streck[top_streck_sign]}%)"
            others = [s for s in ["1", "X", "2"] if s != top_streck_sign]
            best_other = max(others, key=lambda s: evs[s])
            # Gardera favoriten med bästa skrälltecken och sätt skräll som UTG
            chosen = [s for s in ["1", "X", "2"] if s in [top_streck_sign, best_other]]
            utg = best_other
            rf = {top_streck_sign: 55, best_other: 45, [s for s in others if s != best_other][0]: 0}
        elif odds[sorted_signs[0]] >= 62 and evs[sorted_signs[0]] >= 0 and streck[sorted_signs[0]] < 70:
            # Kedjans ankare: Spelvärd spik i 35-69%-zonen
            chosen = [sorted_signs[0]]
            utg = sorted_signs[0]
            status_tag = f"⛓️ VÄRDESPIK ({evs[sorted_signs[0]]:+d}%)"
            rf = {sorted_signs[0]: 100, sorted_signs[1]: 0, sorted_signs[2]: 0}
        elif evs[sorted_signs[2]] <= -6:
            # Fäll hårt överstreckat tecken helt (t.ex. Stoke 50% mot 38% odds)
            chosen = [s for s in ["1", "X", "2"] if s != sorted_signs[2]]
            utg = best_ev_sign if best_ev_sign in chosen else chosen[0]
            status_tag = f"🔥 FÄLL {sorted_signs[2]} ({evs[sorted_signs[2]]:+d}%)"
            w0 = max(35, min(65, odds[chosen[0]] + evs[chosen[0]] * 2))
            rf = {chosen[0]: int(w0), chosen[1]: int(100 - w0), sorted_signs[2]: 0}
        else:
            # Helgardering med EV+-viktad Reducera Fritt-%
            chosen = ["1", "X", "2"]
            utg = best_ev_sign
            status_tag = "⚖️ HELGARDERING"
            raw1 = max(15, m["o1"] + evs["1"])
            rawx = max(15, m["ox"] + evs["X"])
            raw2 = max(15, m["o2"] + evs["2"])
            tot = raw1 + rawx + raw2
            p1 = int(round(raw1 / tot * 100))
            px = int(round(rawx / tot * 100))
            p2 = 100 - p1 - px
            rf = {"1": p1, "X": px, "2": p2}

        plan.append({
            "Match": m["nr"],
            "Lag": m["match"],
            "Streck": f"{m['s1']}-{m['sx']}-{m['s2']}%",
            "Odds": f"{m['o1']}-{m['ox']}-{m['o2']}%",
            "Bästa EV+": f"{best_ev_sign} ({evs[best_ev_sign]:+d}%)",
            "Kedjestatus": status_tag,
            "Tecken": "".join([s for s in ["1", "X", "2"] if s in chosen]),
            "UTG": utg,
            "RF 1 %": rf["1"],
            "RF X %": rf["X"],
            "RF 2 %": rf["2"],
        })
        all_sign_sets.append([s for s in ["1", "X", "2"] if s in chosen])

    all_combos = list(itertools.product(*all_sign_sets))
    utg_list = [row["UTG"] for row in plan]

    valid_rows = []
    for combo in all_combos:
        utg_hits = sum(1 for idx, sign in enumerate(combo) if sign == utg_list[idx])
        if min_utg <= utg_hits <= max_utg:
            valid_rows.append(combo)

    if not valid_rows:
        valid_rows = all_combos

    if len(valid_rows) > target_rows:
        step = len(valid_rows) / target_rows
        selected_rows = [valid_rows[int(i * step)] for i in range(target_rows)]
    else:
        selected_rows = valid_rows

    txt_lines = [game_type] + ["E," + ",".join(r) for r in selected_rows]
    txt_content = "\n".join(txt_lines)

    return pd.DataFrame(plan), txt_content, len(selected_rows), traps_found

# ==============================================================================
# 4. HUVUDRUBRIK & GLOBAL STRATEGIVÄXLARE
# ==============================================================================
top_col1, top_col2 = st.columns([2, 1])
with top_col1:
    st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
    st.caption("7-stegs EV+-modell förstärkt med >70 %-spärr & Gambling Chain-kedjeoptimering")
with top_col2:
    strategy_profile = st.selectbox(
        "Analysmotor / Riskprofil",
        [
            "⛓️ Gambling Chain (>70%-spärr + EV+)",
            "⚖️ Balanserad EV+ (Klassisk 7-stegs)"
        ],
        help="Gambling Chain blockerar spikar på överstreckade >70%-favoriter och flyttar UTG/rader till spelvärda rensare."
    )

use_chain = "Gambling Chain" in strategy_profile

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
        st.markdown(f"<div class='card'><h4>🔥 I dag ({today_str})</h4><p>V64 Xpress · Topptipset Kväll · Daily 5 Hockey</p></div>", unsafe_allow_html=True)
        if st.button("Välj I dag i Travbyggaren", key="btn_today"):
            st.session_state.trav_date = today_str
            st.success(f"Datum satt till {today_str} i Travbyggaren!")

    with c2:
        st.markdown(f"<div class='card'><h4>⭐ I morgon ({tomorrow_str})</h4><p>V75 Jackpot · Stryktipset 17 Mkr Jackpot · Big 9</p></div>", unsafe_allow_html=True)
        if st.button("Välj I morgon i Travbyggaren", key="btn_tomorrow"):
            st.session_state.trav_date = tomorrow_str
            st.success(f"Datum satt till {tomorrow_str} i Travbyggaren!")

# ------------------------------------------------------------------------------
# FLIK 2: TRAV & KUPONGBYGGARE (MED VISUELL KUPONG & >70%-SPÄRR)
# ------------------------------------------------------------------------------
with tabs[1]:
    st.subheader(f"🐎 Trav & Kupongbyggare ({st.session_state.trav_date})")
    col_t1, col_t2, col_t3 = st.columns([2, 1, 1])
    with col_t1:
        trav_pool = st.selectbox("Spelform", ["V75", "V86", "V64", "GS75", "V4", "V5"])
    with col_t2:
        max_insats = st.number_input("Max insats kr", min_value=24, max_value=25000, value=384, step=24)
    with col_t3:
        st.write("")
        st.write("")
        build_trav_clicked = st.button("⚙️ Bygg system", type="primary", key="build_trav_btn")

    num_avd = {"V75": 7, "GS75": 7, "V86": 8, "V64": 6, "V5": 5, "V4": 4}[trav_pool]
    radpris = 0.50 if trav_pool in ["V75", "GS75"] else (0.25 if trav_pool == "V86" else 1.00)
    max_rader = max(1, int(max_insats // radpris))

    # Exempel-data med >70%-favoriter och värdespikar för att demonstrera Gambling Chain i travet
    sample_trav_races = [
        {"avd": 1, "fav": "3 Mellby Jinx", "streck": 73, "odds_chans": 61, "drag": "5 Francesco Zet / 7 Borups Victory"},
        {"avd": 2, "fav": "2 Bedazzled Sox", "streck": 44, "odds_chans": 51, "drag": "VÄRDESPIK (+7% EV)"},
        {"avd": 3, "fav": "6 Barbro Kronos", "streck": 58, "odds_chans": 54, "drag": "1 Daim Brodda / 9 Kayla Westwood"},
        {"avd": 4, "fav": "4 Stens Rubin", "streck": 71, "odds_chans": 59, "drag": "2 Imperatur Am / 8 Maroon Day"},
        {"avd": 5, "fav": "1High On Pepper", "streck": 49, "odds_chans": 55, "drag": "VÄRDESPIK (+6% EV)"},
        {"avd": 6, "fav": "7 A Fair Day", "streck": 38, "odds_chans": 43, "drag": "4 Castor The Star / 10 Kilmister"},
        {"avd": 7, "fav": "5 Great Skills", "streck": 64, "odds_chans": 62, "drag": "2 Joviality / 6 Glamorous Rain"},
        {"avd": 8, "fav": "9 Xanthis Harvey", "streck": 33, "odds_chans": 37, "drag": "1 Global Dubhe / 4 Decision Maker"},
    ][:num_avd]

    # Skala systemfördelning automatiskt efter max_rader
    if build_trav_clicked or st.session_state.built_trav_system is not None:
        # Beräkna antal hästar per avdelning så produkten <= max_rader
        counts = [1] * num_avd
        # Prioritera garderingsavdelningar (särskilt >70%-fällor i Gambling Chain-läge)
        priority_order = sorted(
            range(num_avd),
            key=lambda i: (
                100 if (use_chain and sample_trav_races[i]["streck"] >= 70) else (sample_trav_races[i]["streck"] - sample_trav_races[i]["odds_chans"])
            ),
            reverse=True
        )
        idx = 0
        while True:
            avd_i = priority_order[idx % num_avd]
            # Lämna minst 2 spikar (värdespikar)
            if avd_i in priority_order[-2:]:
                idx += 1
                if idx > num_avd * 10:
                    break
                continue
            new_counts = counts.copy()
            new_counts[avd_i] += 1
            prod = int(np.prod(new_counts))
            if prod <= max_rader and new_counts[avd_i] <= 7:
                counts = new_counts
            else:
                # Testa nästa avdelning
                can_add = False
                for p in priority_order[:-2]:
                    tc = counts.copy()
                    tc[p] += 1
                    if int(np.prod(tc)) <= max_rader and tc[p] <= 7:
                        counts = tc
                        can_add = True
                        break
                if not can_add:
                    break
            idx += 1

        actual_rows = int(np.prod(counts))
        actual_cost = round(actual_rows * radpris, 2)

        st.session_state.built_trav_system = {
            "spel": f"{trav_pool} ({st.session_state.trav_date})",
            "rader": actual_rows,
            "kostnad": actual_cost,
            "counts": counts
        }

        sys_t = st.session_state.built_trav_system
        st.info(
            f"Aktivt travförslag ({strategy_profile}): **{sys_t['spel']}** · "
            f"**{sys_t['rader']} rader** · Kostnad: **{sys_t['kostnad']} kr** "
            f"(skalar om direkt vid ändrad Max insats kr — sparas INTE förrän du trycker på knappen nedan)."
        )

        # Visuell travkupong med gröna brickor och röda strykningar
        st.markdown("#### 🎫 Visuell kupongöversikt (klicka på hästnummer för att stryka/återställa)")
        for i, race in enumerate(sample_trav_races):
            ev_fav = race["odds_chans"] - race["streck"]
            is_trap = (race["streck"] >= 70 and ev_fav < 0)
            tag = "⚠️ >70% FÄLL-LÄGE (Lås bakom!)" if (use_chain and is_trap) else ("⛓️ VÄRDESPIK" if counts[i] == 1 else f"Gardering ({counts[i]} hästar)")

            r_col1, r_col2 = st.columns([2, 3])
            with r_col1:
                st.markdown(f"**Avd {race['avd']}** · Fav: {race['fav']} ({race['streck']}% / Odds {race['odds_chans']}%) · `{tag}`")
            with r_col2:
                horse_cols = st.columns(12)
                selected_horses = list(range(1, counts[i] + 1))
                for h in range(1, 13):
                    key_id = f"{trav_pool}_{i}_{h}"
                    is_scr = key_id in st.session_state.trav_scratched
                    if is_scr:
                        label = f"🟥{h}"
                    elif h in selected_horses:
                        label = f"🟩{h}"
                    else:
                        label = f"{h}"
                    if horse_cols[h - 1].button(label, key=f"btn_{key_id}"):
                        if is_scr:
                            st.session_state.trav_scratched.remove(key_id)
                        else:
                            st.session_state.trav_scratched.add(key_id)
                        st.rerun()

        st.write("")
        if st.button("✅ Markera som inlämnad", key="submit_trav_bet"):
            st.session_state.submitted_bets.append({
                "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Spelform": f"{sys_t['spel']} [{strategy_profile}]",
                "Typ": "Trav",
                "Rader": sys_t["rader"],
                "Insats (kr)": sys_t["kostnad"],
                "Vinst (kr)": 0.0,
                "Status": "Inlämnad"
            })
            save_bets(st.session_state.submitted_bets)
            st.success("✅ Travspelet är markerat som inlämnat och sparat under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET (MED >70%-SPÄRR & RF %)
# ------------------------------------------------------------------------------
with tabs[2]:
    st.subheader("⚽ Sportbyggare · EV+, Reducera Fritt & Gambling Chain")

    c_s1, c_s2, c_s3 = st.columns([2, 2, 1])
    with c_s1:
        selected_round_name = st.selectbox("Omgång (samtliga öppna omgångar)", list(OPEN_ROUNDS.keys()))
    with c_s2:
        selected_system = st.selectbox("Spelsätt / Reducering", SYSTEM_TYPES)
    with c_s3:
        if "192 rader" in selected_system:
            target_rows = 192
            st.number_input("Mål antal rader", value=192, disabled=True)
        else:
            target_rows = st.number_input("Mål antal rader", min_value=1, max_value=5000, value=192, step=16)

    round_data = OPEN_ROUNDS[selected_round_name]
    total_matches = round_data["rows"]

    c_u1, c_u2, c_u3 = st.columns([1, 1, 2])
    with c_u1:
        min_utg = st.number_input("Min antal UTG som måste sitta", min_value=0, max_value=total_matches, value=max(3, total_matches // 3))
    with c_u2:
        max_utg = st.number_input("Max antal UTG som får sitta", min_value=0, max_value=total_matches, value=total_matches - 2)
    with c_u3:
        st.write("")
        st.write("")
        build_sport_clicked = st.button("⚙️ Bygg system", type="primary", key="build_sport_btn")

    if build_sport_clicked:
        df_plan, txt_export, actual_rows, traps_found = generate_sport_system(
            round_data["matches"],
            selected_system,
            int(target_rows),
            int(min_utg),
            int(max_utg),
            round_data["game_type"],
            chain_mode=use_chain
        )
        st.session_state.built_sport_system = {
            "round_name": selected_round_name,
            "game_type": round_data["game_type"],
            "system_type": selected_system,
            "df": df_plan,
            "txt": txt_export,
            "rows": actual_rows,
            "cost": float(actual_rows),
            "traps": traps_found,
            "profile": strategy_profile
        }

    if st.session_state.built_sport_system is not None:
        sp = st.session_state.built_sport_system
        st.markdown(f"### 📋 Systemöversikt: {sp['round_name']}")
        st.caption(
            f"Strategi: **{sp['profile']}** · Spelsätt: **{sp['system_type']}** · "
            f"Antal rader: **{sp['rows']} st** · Kostnad: **{sp['cost']:.0f} kr** · "
            f"Fångade >70%-fällor: **{sp['traps']} st**"
        )

        st.dataframe(
            sp["df"],
            use_container_width=True,
            hide_index=True
        )

        col_ex1, col_ex2 = st.columns(2)
        with col_ex1:
            st.download_button(
                label=f"📥 Ladda ner .txt-fil för Jokersystemet / Ombud ({sp['rows']} rader)",
                data=sp["txt"],
                file_name=f"{sp['game_type'].lower()}_{sp['rows']}rader.txt",
                mime="text/plain"
            )
        with col_ex2:
            if st.button("✅ Markera som inlämnad", type="primary", key="submit_sport_bet"):
                st.session_state.submitted_bets.append({
                    "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Spelform": f"{sp['round_name']} ({sp['system_type']} · {sp['profile']})",
                    "Typ": "Sport",
                    "Rader": sp["rows"],
                    "Insats (kr)": sp["cost"],
                    "Vinst (kr)": 0.0,
                    "Status": "Inlämnad"
                })
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Kupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 4: DAILY 5 · BIG 9 · SINGEL EV+ (KELLY- & ODDSGOLVSKALKYLATOR + BILDUPPLADDARE)
# ------------------------------------------------------------------------------
with tabs[3]:
    st.subheader("🏒 Daily 5 · Big 9 · Enskilda Spel (Gambling Chain & Kelly EV+)")

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.markdown("#### 📸 Kuponganalys från skärmdump (Daily 5 / Big 9)")
        uploaded_img = st.file_uploader("Ladda upp skärmdump (PNG / JPG)", type=["png", "jpg", "jpeg"])
        if uploaded_img is not None:
            st.image(uploaded_img, caption="Uppladdad kupong för 6-kombinationers EV+ (1Ö, 1U, XÖ, XU, 2Ö, 2U)", width=420)
            st.info(
                "**Gambling Chain-regel för Daily 5 & Big 9:**
"
                "- Fäll favoriter streckade >70 % utan oddsstöd.
"
                "- Koppla skrälltecken till matchbild: **2U/XU** i toppmålvaktsdueller, **1Ö/2Ö** vid kontringsmatcher.
"
                "- Helgardera vinnartecken (**1Ö, 1U, 2Ö, 2U**) i helt öppna 50/50-matcher (18 357 kr-vinnarmallen)."
            )

    with col_d2:
        st.markdown("#### 🎯 Singel- & Dubbelspel · EV+ & Kelly-kalkylator")
        bankroll = st.number_input("Spelkassa (kr)", min_value=500, max_value=500000, value=10000, step=500)
        market_odds = st.number_input("Spelbolagets odds (t.ex. 2.15)", min_value=1.05, max_value=50.0, value=2.15, step=0.05)
        true_prob = st.slider("Din beräknade vinstchans (%)", min_value=5, max_value=95, value=52)

        implied_prob = round(100.0 / market_odds, 1)
        ev_pct = round((true_prob / 100.0 * market_odds - 1.0) * 100.0, 2)
        kelly_full = max(0.0, ((market_odds - 1) * (true_prob / 100.0) - (1 - true_prob / 100.0)) / (market_odds - 1))
        # Kvarts-Kelly för disciplinerad kassahantering
        rec_stake = round(bankroll * kelly_full * 0.25, 0)

        if market_odds < 1.65 and ev_pct < 4.0:
            st.error(f"⛔ **>70%- / Lågodds-spärr aktiverad:** Odds {market_odds:.2f} (kräver {implied_prob}% vinstchans) ger bara {ev_pct:+.1f}% EV. Spela EJ!")
        elif ev_pct > 0:
            st.success(f"✅ **SPELVÄRT (EV {ev_pct:+.1f}%):** Bolaget ger {implied_prob}% chans, din analys ger {true_prob}%. Rekommenderad insats (¼ Kelly): **{rec_stake:.0f} kr**.")
            if st.button("✅ Markera singelspel som inlämnat", key="submit_single_bet"):
                st.session_state.submitted_bets.append({
                    "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Spelform": f"Singelspel @ {market_odds:.2f} (EV {ev_pct:+.1f}%)",
                    "Typ": "Singel/Dubbel",
                    "Rader": 1,
                    "Insats (kr)": float(rec_stake),
                    "Vinst (kr)": 0.0,
                    "Status": "Inlämnad"
                })
                save_bets(st.session_state.submitted_bets)
                st.success("✅ Singelspelet har loggats under Mina Spel & Resultat!")
        else:
            st.warning(f"⚠️ **Negativt spelvärde (EV {ev_pct:+.1f}%):** Bolagets odds ({market_odds:.2f}) är för lågt mot {true_prob}% vinstchans. Avstå spel.")

# ------------------------------------------------------------------------------
# FLIK 5: MINA SPEL & RESULTAT (ENDAST FAKTISKT INLÄMNADE SPEL)
# ------------------------------------------------------------------------------
with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat")
    st.caption("Visar enbart kuponger där du aktivt klickat på ✅ Markera som inlämnad.")

    if len(st.session_state.submitted_bets) == 0:
        st.info("Inga inlämnade spel registrerade ännu. Testa hur många system du vill i Trav eller Sport — klicka först på ✅ Markera som inlämnad när kupongen är lagd.")
    else:
        df_bets = pd.DataFrame(st.session_state.submitted_bets)

        edited_df = st.data_editor(
            df_bets,
            use_container_width=True,
            num_rows="dynamic",
            key="bets_editor"
        )
        updated_records = edited_df.to_dict("records")
        if updated_records != st.session_state.submitted_bets:
            st.session_state.submitted_bets = updated_records
            save_bets(updated_records)

        tot_insats = float(edited_df["Insats (kr)"].sum())
        tot_vinst = float(edited_df["Vinst (kr)"].sum())
        netto = tot_vinst - tot_insats

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Insats", f"{tot_insats:,.0f} kr")
        m2.metric("Total Vinst", f"{tot_vinst:,.0f} kr")
        m3.metric("Summa (Netto)", f"{netto:+,.0f} kr", delta=f"{netto:+,.0f} kr")
