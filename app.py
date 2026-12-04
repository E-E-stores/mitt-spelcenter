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
    page_title="Spel-AI Pro | Gambling Chain & EV+",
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
    .horse-pill {
        display: inline-block;
        background-color: #166534;
        color: #ffffff;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 700;
        margin: 2px;
        font-size: 0.9rem;
    }
    .scratched-pill {
        display: inline-block;
        background-color: #fee2e2;
        color: #991b1b;
        text-decoration: line-through;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        margin: 2px;
        font-size: 0.9rem;
        border: 1px solid #fca5a5;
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
# 2. PERSISTENT LAGRING & SESSION STATE
# ==============================================================================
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
    st.session_state.trav_date = datetime.now().strftime("%Y-%m-%d")
if "scratched_horses" not in st.session_state:
    st.session_state.scratched_horses = {1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: []}
if "built_sport_system" not in st.session_state:
    st.session_state.built_sport_system = None
if "trav_analysis_active" not in st.session_state:
    st.session_state.trav_analysis_active = True

# ==============================================================================
# 3. DATA & ANALYSMOTOR (7-STEGS EV+ & GAMBLING CHAIN >70%-SPÄRR)
# ==============================================================================
TRAV_SAMPLE = {
    1: [
        {"nr": 1, "häst": "Global Dubhe", "streck": 44, "odds_chans": 49},
        {"nr": 4, "häst": "Castor The Star", "streck": 28, "odds_chans": 26},
        {"nr": 7, "häst": "Mellby Jinx", "streck": 16, "odds_chans": 15},
        {"nr": 9, "häst": "Bengan", "streck": 12, "odds_chans": 10},
    ],
    2: [
        {"nr": 3, "häst": "Stens Rubin", "streck": 73, "odds_chans": 58},
        {"nr": 5, "häst": "Eldorado B.", "streck": 12, "odds_chans": 18},
        {"nr": 8, "häst": "Underground Artist", "streck": 9, "odds_chans": 14},
        {"nr": 11, "häst": "Dajanov", "streck": 6, "odds_chans": 10},
    ],
    3: [
        {"nr": 2, "häst": "Hightrack", "streck": 36, "odds_chans": 42},
        {"nr": 6, "häst": "Decision Maker", "streck": 34, "odds_chans": 31},
        {"nr": 10, "häst": "Great Skills", "streck": 20, "odds_chans": 18},
        {"nr": 12, "häst": "Felicia Zet", "streck": 10, "odds_chans": 9},
    ],
    4: [
        {"nr": 4, "häst": "Månlykke A.M.", "streck": 52, "odds_chans": 57},
        {"nr": 2, "häst": "Stjärnblomster", "streck": 24, "odds_chans": 22},
        {"nr": 7, "häst": "Bäcklös Uriel", "streck": 15, "odds_chans": 13},
        {"nr": 9, "häst": "Tangen Bork", "streck": 9, "odds_chans": 8},
    ],
    5: [
        {"nr": 1, "häst": "Phoenix Photo", "streck": 31, "odds_chans": 35},
        {"nr": 5, "häst": "Chapuy", "streck": 29, "odds_chans": 28},
        {"nr": 8, "häst": "Souvenir d'Inverne", "streck": 22, "odds_chans": 21},
        {"nr": 11, "häst": "Click Bait", "streck": 18, "odds_chans": 16},
    ],
    6: [
        {"nr": 6, "häst": "Francesco Zet", "streck": 76, "odds_chans": 63},
        {"nr": 2, "häst": "Borups Victory", "streck": 14, "odds_chans": 21},
        {"nr": 4, "häst": "San Moteur", "streck": 7, "odds_chans": 11},
        {"nr": 9, "häst": "Hail Mary", "streck": 3, "odds_chans": 5},
    ],
    7: [
        {"nr": 3, "häst": "Bedazzled Sox", "streck": 41, "odds_chans": 46},
        {"nr": 7, "häst": "Barack Face", "streck": 33, "odds_chans": 31},
        {"nr": 10, "häst": "Joviality", "streck": 16, "odds_chans": 15},
        {"nr": 12, "häst": "A Fair Day", "streck": 10, "odds_chans": 8},
    ],
}

OPEN_ROUNDS = {
    "Stryktipset · Lördag (17 Mkr Jackpot · 13 matcher)": {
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
    "Europatipset · Söndag (4 Mkr Jackpot · 13 matcher)": {
        "game_type": "Europatipset",
        "rows": 13,
        "matches": [
            {"nr": i, "match": f"Europamatch {i}", "s1": 45, "sx": 28, "s2": 27, "o1": 44, "ox": 29, "o2": 27}
            for i in range(1, 14)
        ]
    },
    "Topptipset · Fredag Kväll (250 000 kr Extra · 8 matcher)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": i, "match": f"Toppmatch Fredag {i}", "s1": 42, "sx": 28, "s2": 30, "o1": 46, "ox": 27, "o2": 27}
            for i in range(1, 9)
        ]
    },
    "Topptipset · Lördag (Premier League & Championship · 8 matcher)": {
        "game_type": "Topptipset",
        "rows": 8,
        "matches": [
            {"nr": i, "match": f"Toppmatch Lördag {i}", "s1": 50, "sx": 25, "s2": 25, "o1": 48, "ox": 26, "o2": 26}
            for i in range(1, 9)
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

def build_trav_coupon(trav_data, scratched_map, max_budget, radpris, gambling_chain=True):
    """Bygger travsystem som skalar automatiskt efter max_budget och tillämpar >70%-spärr."""
    max_rows = max(1, int(max_budget // radpris))
    avd_list = sorted(trav_data.keys())
    scored_avds = {}

    for avd in avd_list:
        active = [h for h in trav_data[avd] if h["nr"] not in scratched_map.get(avd, [])]
        if not active:
            active = trav_data[avd]

        ranked = []
        for h in active:
            ev = h["odds_chans"] - h["streck"]
            is_over70_trap = (h["streck"] > 70 and ev < 0)
            if gambling_chain:
                if is_over70_trap:
                    score = h["odds_chans"] * 0.4 + ev * 2.0
                else:
                    score = h["odds_chans"] * 0.7 + ev * 1.8
            else:
                score = h["odds_chans"] * 0.85 + ev * 1.0

            ranked.append({
                **h,
                "ev": ev,
                "trap": is_over70_trap,
                "score": score
            })
        ranked.sort(key=lambda x: x["score"], reverse=True)
        scored_avds[avd] = ranked

    picks = {avd: [scored_avds[avd][0]] for avd in avd_list}

    if gambling_chain:
        for avd in avd_list:
            if scored_avds[avd][0]["trap"] and len(scored_avds[avd]) > 1:
                picks[avd] = scored_avds[avd][:min(3, len(scored_avds[avd]))]

    def current_rows(p):
        r = 1
        for k in p:
            r *= len(p[k])
        return r

    while current_rows(picks) > max_rows:
        candidates = [a for a in avd_list if len(picks[a]) > 1]
        if not candidates:
            break
        worst_avd = max(candidates, key=lambda a: picks[a][-1]["streck"] - picks[a][-1]["odds_chans"])
        picks[worst_avd].pop()

    while True:
        best_next_avd = None
        best_next_score = -9999
        cur_r = current_rows(picks)
        for avd in avd_list:
            if len(picks[avd]) < len(scored_avds[avd]):
                new_r = (cur_r // len(picks[avd])) * (len(picks[avd]) + 1)
                if new_r <= max_rows:
                    cand = scored_avds[avd][len(picks[avd])]
                    if cand["score"] > best_next_score:
                        best_next_score = cand["score"]
                        best_next_avd = avd
        if best_next_avd is None:
            break
        picks[best_next_avd].append(scored_avds[best_next_avd][len(picks[best_next_avd])])

    total_rows = current_rows(picks)
    total_cost = round(total_rows * radpris, 2)
    return picks, scored_avds, total_rows, total_cost


def generate_sport_system(matches, system_mode, target_rows, min_utg, max_utg, game_type, gambling_chain=True):
    """Bygger sportkupong med >70%-spärr, Gambling Chain, UTG, RF % och .txt-export."""
    plan = []
    all_sign_sets = []

    for m in matches:
        ev1 = m["o1"] - m["s1"]
        evx = m["ox"] - m["sx"]
        ev2 = m["o2"] - m["s2"]
        evs = {"1": ev1, "X": evx, "2": ev2}
        streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
        odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}

        sorted_signs = sorted(["1", "X", "2"], key=lambda s: (evs[s] * 1.4 + odds[s] * 0.6), reverse=True)
        best_ev_sign = max(["1", "X", "2"], key=lambda s: evs[s])
        top_streck_sign = max(["1", "X", "2"], key=lambda s: streck[s])

        is_over70_trap = (streck[top_streck_sign] > 70 and evs[top_streck_sign] < 0)
        trap_label = f"⚠️ >70% FÄLL-LÄGE ({top_streck_sign}: {streck[top_streck_sign]}%)" if is_over70_trap else "OK"

        if gambling_chain and is_over70_trap:
            chosen = ["1", "X"] if top_streck_sign == "1" else (["X", "2"] if top_streck_sign == "2" else ["1", "X", "2"])
            utg = best_ev_sign if best_ev_sign in chosen else chosen[-1]
            rf = {"1": 55, "X": 45, "2": 0} if chosen == ["1", "X"] else ({"1": 0, "X": 45, "2": 55} if chosen == ["X", "2"] else {"1": 35, "X": 35, "2": 30})
        elif odds[sorted_signs[0]] >= 62 and evs[sorted_signs[0]] >= 0 and streck[sorted_signs[0]] <= 70:
            chosen = [sorted_signs[0]]
            utg = sorted_signs[0]
            rf = {sorted_signs[0]: 100, sorted_signs[1]: 0, sorted_signs[2]: 0}
        elif evs[sorted_signs[2]] <= -6:
            chosen = sorted_signs[:2]
            utg = best_ev_sign if best_ev_sign in chosen else chosen[0]
            w0 = max(35, min(65, odds[chosen[0]] + evs[chosen[0]] * 2))
            rf = {chosen[0]: int(w0), chosen[1]: int(100 - w0), sorted_signs[2]: 0}
        else:
            chosen = ["1", "X", "2"]
            utg = best_ev_sign
            raw1 = max(15, m["o1"] + ev1)
            rawx = max(15, m["ox"] + evx)
            raw2 = max(15, m["o2"] + ev2)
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
            "Status": trap_label,
            "Tecken": "".join([s for s in ["1", "X", "2"] if s in chosen]),
            "UTG": utg,
            "RF 1 %": rf["1"],
            "RF X %": rf["X"],
            "RF 2 %": rf["2"],
        })
        all_sign_sets.append([s for s in ["1", "X", "2"] if s in chosen])

    all_combos = list(itertools.product(*all_sign_sets))
    utg_list = [row["UTG"] for row in plan]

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

    return pd.DataFrame(plan), txt_content, len(selected_rows)


# ==============================================================================
# 4. TOPPHEADER & STRATEGIVÄXLARE
# ==============================================================================
col_h1, col_h2 = st.columns([2, 1])
with col_h1:
    st.markdown("## 🏆 Spel-AI Pro · EV+ & Gambling Chain")
    st.caption("7-stegs disciplin- och EV+-modell med >70 %-spärr mot överstreckade favoriter")
with col_h2:
    strategy_mode = st.selectbox(
        "Analysmodell",
        ["⛓️ Gambling Chain (>70%-spärr + EV+)", "⚖️ Balanserad EV+ (7-stegs)"],
        index=0
    )
is_gambling_chain = "Gambling Chain" in strategy_mode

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
# FLIK 2: TRAV & KUPONGBYGGARE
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
        if st.button("⚙️ Bygg system", type="primary", key="build_trav_btn"):
            st.session_state.trav_analysis_active = True

    radpris = 0.50 if trav_pool in ["V75", "GS75"] else (0.25 if trav_pool == "V86" else 1.00)

    with st.expander("🚫 Hantera strykningar per avdelning"):
        sc_cols = st.columns(7)
        for idx, avd in enumerate(range(1, 8)):
            with sc_cols[idx]:
                opts = [h["nr"] for h in TRAV_SAMPLE[avd]]
                st.session_state.scratched_horses[avd] = st.multiselect(
                    f"Avd {avd}",
                    options=opts,
                    default=st.session_state.scratched_horses.get(avd, []),
                    key=f"scratch_avd_{avd}"
                )

    if st.session_state.trav_analysis_active:
        picks, scored_avds, total_rows, total_cost = build_trav_coupon(
            TRAV_SAMPLE,
            st.session_state.scratched_horses,
            max_insats,
            radpris,
            gambling_chain=is_gambling_chain
        )

        st.info(f"Kupongförslag ({trav_pool} · {st.session_state.trav_date}): **{total_rows} rader** · Kostnad: **{total_cost:.2f} kr** (Maxbudget: {max_insats} kr)")

        for avd in range(1, 8):
            chosen_nrs = {h["nr"] for h in picks[avd]}
            scratched_nrs = set(st.session_state.scratched_horses.get(avd, []))
            pills_html = ""
            trap_note = ""

            for h in TRAV_SAMPLE[avd]:
                if h["nr"] in scratched_nrs:
                    pills_html += f"<span class='scratched-pill'>{h['nr']} {h['häst']} (STRUKEN)</span>"
                elif h["nr"] in chosen_nrs:
                    ev = h["odds_chans"] - h["streck"]
                    pills_html += f"<span class='horse-pill'>{h['nr']} {h['häst']} ({h['streck']}% | EV {ev:+d}%)</span>"
                if h["streck"] > 70 and (h["odds_chans"] - h["streck"]) < 0 and h["nr"] not in scratched_nrs:
                    trap_note = f" ⚠️ <b>>70% FÄLL-LÄGE:</b> {h['nr']} {h['häst']} ({h['streck']}% streck vs {h['odds_chans']}% oddschans)"

            st.markdown(f"<div class='card'><b>Avd {avd}</b> ({len(chosen_nrs)} streck){trap_note}<br>{pills_html}</div>", unsafe_allow_html=True)

        if st.button("✅ Markera som inlämnad", type="primary", key="submit_trav_bet"):
            st.session_state.submitted_bets.append({
                "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Spelform": f"{trav_pool} ({st.session_state.trav_date})",
                "Typ": "Trav",
                "Rader": total_rows,
                "Insats (kr)": total_cost,
                "Vinst (kr)": 0.0,
                "Status": "Inlämnad"
            })
            save_bets_to_disk(st.session_state.submitted_bets)
            st.success("✅ Travspelet är markerat som inlämnad och sparat i Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ------------------------------------------------------------------------------
with tabs[2]:
    st.subheader("⚽ Sportbyggare · EV+ & Reducera Fritt")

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
        df_plan, txt_export, actual_rows = generate_sport_system(
            round_data["matches"],
            selected_system,
            int(target_rows),
            int(min_utg),
            int(max_utg),
            round_data["game_type"],
            gambling_chain=is_gambling_chain
        )
        st.session_state.built_sport_system = {
            "round_name": selected_round_name,
            "game_type": round_data["game_type"],
            "system_type": selected_system,
            "df": df_plan,
            "txt": txt_export,
            "rows": actual_rows,
            "cost": float(actual_rows)
        }

    if st.session_state.built_sport_system is not None:
        sp = st.session_state.built_sport_system
        st.markdown(f"### 📋 Systemöversikt: {sp['round_name']}")
        st.caption(f"Valt spelsätt: **{sp['system_type']}** · Antal rader: **{sp['rows']} st** · Total kostnad: **{sp['cost']:.0f} kr**")

        st.dataframe(sp["df"], use_container_width=True, hide_index=True)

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
                    "Spelform": f"{sp['round_name']} ({sp['system_type']})",
                    "Typ": "Sport",
                    "Rader": sp["rows"],
                    "Insats (kr)": sp["cost"],
                    "Vinst (kr)": 0.0,
                    "Status": "Inlämnad"
                })
                save_bets_to_disk(st.session_state.submitted_bets)
                st.success("✅ Kupongen är markerad som inlämnad och sparad under Mina Spel & Resultat!")

# ------------------------------------------------------------------------------
# FLIK 4: DAILY 5 · BIG 9 · SINGEL EV+
# ------------------------------------------------------------------------------
with tabs[3]:
    st.subheader("🏒 Daily 5 · Big 9 · Singel & Dubbel EV+")

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.markdown("#### 📸 Bildanalys av kupong (Daily 5 & Big 9)")
        uploaded_img = st.file_uploader("Ladda upp skärmdump (PNG / JPG)", type=["png", "jpg", "jpeg"])
        if uploaded_img is not None:
            st.image(uploaded_img, caption="Uppladdad kupong för 6-kombinationers EV+-analys", use_container_width=True)
        st.info(
            "**Gambling Chain-regel för Daily 5 & Big 9:** Para ihop skrälltecken (1 eller 2) "
            "med rätt Över/Under-lina (1U, 2U, 2Ö) när en >70%-favorit möter tätt försvar eller toppmålvakt."
        )

    with col_d2:
        st.markdown("#### 🎯 Singel / Dubbel EV+ & Kelly-kalkylator")
        bankroll = st.number_input("Total spelkassa (kr)", min_value=500, max_value=500000, value=10000, step=500)
        offered_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.15, step=0.05)
        true_prob_pct = st.number_input("Din bedömda vinstchans (%)", min_value=5, max_value=95, value=52, step=1)

        implied_prob = (1.0 / offered_odds) * 100.0
        ev_edge = true_prob_pct - implied_prob
        b = offered_odds - 1.0
        p = true_prob_pct / 100.0
        q = 1.0 - p
        kelly_full = max(0.0, ((b * p) - q) / b)
        kelly_quarter = kelly_full * 0.25
        stake_kr = round(bankroll * kelly_quarter, 0)

        if is_gambling_chain and offered_odds < 1.65 and ev_edge < 4.0:
            st.error(f"⛔ BLOCKERAD AV ODDSGOLVET (<1.65): Odds {offered_odds:.2f} ger bara {ev_edge:+.1f}% EV. Spela ej!")
        elif ev_edge > 0:
            st.success(f"✅ SPELVÄRDE (EV {ev_edge:+.1f}%): Rekommenderad insats (kvarts-Kelly): **{stake_kr:.0f} kr**")
        else:
            st.warning(f"⚠️ NEGATIVT SPELVÄRDE (EV {ev_edge:+.1f}%): Avstå spel.")

# ------------------------------------------------------------------------------
# FLIK 5: MINA SPEL & RESULTAT
# ------------------------------------------------------------------------------
with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat")
    st.caption("Här visas endast spel där du klickat på ✅ Markera som inlämnad.")

    if len(st.session_state.submitted_bets) == 0:
        st.info("Inga inlämnade spel registrerade ännu. Bygg ditt system under Trav eller Sport och klicka på ✅ Markera som inlämnad när du lämnat in kupongen.")
    else:
        df_bets = pd.DataFrame(st.session_state.submitted_bets)
        edited_df = st.data_editor(
            df_bets,
            use_container_width=True,
            num_rows="dynamic",
            key="bets_editor"
        )
        st.session_state.submitted_bets = edited_df.to_dict("records")
        save_bets_to_disk(st.session_state.submitted_bets)

        tot_insats = edited_df["Insats (kr)"].sum()
        tot_vinst = edited_df["Vinst (kr)"].sum()
        netto = tot_vinst - tot_insats

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Insats", f"{tot_insats:,.0f} kr")
        m2.metric("Total Vinst", f"{tot_vinst:,.0f} kr")
        m3.metric("Summa (Netto)", f"{netto:+,.0f} kr", delta=f"{netto:+,.0f} kr")
