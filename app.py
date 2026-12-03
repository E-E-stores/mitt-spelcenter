import os
import re
import json
import itertools
import urllib.request
from datetime import date, datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 5.2 | Analys, Kupong & Reducering",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- PROFFSIG MODERN DESIGN (TRAVLAPP & SVS-KUPONG) ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #ffffff;
    }
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 2rem;
        max-width: 1550px;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    label, .stMarkdown p, .stRadio label, .stSelectbox label, .stNumberInput label, .stDateInput label, .stTextInput label, .stTextArea label, .stCheckbox label {
        color: #f8fafc !important;
        font-weight: 600 !important;
    }
    .pro-topbar {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-left: 5px solid #10b981;
        padding: 14px 22px;
        border-radius: 10px;
        margin-bottom: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .pro-title {
        font-size: 1.4rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: 0.4px;
    }
    .pro-badge {
        background-color: #10b981;
        color: #052e16;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 6px;
        font-size: 0.82rem;
    }
    .panel-title {
        background-color: #1e293b;
        border-left: 4px solid #10b981;
        padding: 9px 14px;
        font-weight: 800;
        font-size: 0.98rem;
        border-radius: 6px;
        margin-bottom: 12px;
        color: #ffffff;
    }
    .kvitto-header {
        background: linear-gradient(90deg, #1d4ed8 0%, #1e40af 100%);
        color: #ffffff;
        padding: 11px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.8px;
    }
    .kvitto-box {
        background-color: #162033;
        border: 1px solid #334155;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 16px;
        margin-bottom: 14px;
    }
    .metric-card {
        background-color: #0b1120;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 10px 14px;
    }
    .metric-label {
        font-size: 0.72rem;
        color: #cbd5e1;
        text-transform: uppercase;
        font-weight: 700;
    }
    .metric-val {
        font-size: 1.35rem;
        color: #38bdf8;
        font-weight: 800;
    }
    .kupong-row-header {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 6px 10px;
        margin-bottom: 4px;
        font-size: 0.88rem;
        color: #f8fafc;
    }
    div[data-testid="stButton"] > button {
        border-radius: 6px;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- LÖSENORDSSKYDD ---
APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")
if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.markdown(
        '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 5.2</span><span class="pro-badge">PRIVAT ÅTKOMST</span></div>',
        unsafe_allow_html=True,
    )
    pwd = st.text_input("Ange ditt personliga lösenord:", type="password")
    if st.button("Logga in", type="primary"):
        if pwd == APP_PASSWORD:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Fel lösenord.")
    st.stop()

if "historik" not in st.session_state:
    st.session_state.historik = []


# --- API-FUNKTIONER ---
def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=180)
def get_atg_day(datum_str: str):
    return fetch_json(
        f"https://www.atg.se/services/racinginfo/v1/api/calendar/day/{datum_str}"
    )


@st.cache_data(ttl=120)
def get_atg_game(game_id: str):
    return fetch_json(
        f"https://www.atg.se/services/racinginfo/v1/api/games/{game_id}"
    )


@st.cache_data(ttl=180)
def get_svs_draws(product: str):
    urls = [
        f"https://api.www.svenskaspel.se/draw/1/{product}/draws",
        f"https://api.spela.svenskaspel.se/draw/1/{product}/draws",
        f"https://api.www.svenskaspel.se/external/1/draw/{product}/draws",
    ]
    last_err = None
    for u in urls:
        try:
            data = fetch_json(u)
            draws = data.get("draws", [])
            if draws:
                return draws
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Kunde inte hämta {product} från Svenska Spel ({last_err})")


def parse_race_df(race: dict, pool_prefix: str = ""):
    starts = [s for s in race.get("starts", []) if not s.get("scratched")]
    rows = []
    for s in starts:
        num = s.get("number")
        horse = s.get("horse", {}).get("name", "Okänd")
        first = s.get("driver", {}).get("firstName", "")
        last = s.get("driver", {}).get("lastName", "")
        driver = f"{first} {last}".strip()
        post = s.get("postPosition", num)
        shoes = s.get("horse", {}).get("shoes", {})
        front = "Barfota" if shoes.get("front", {}).get("hasShoe") is False else "Skor"
        back = "Barfota" if shoes.get("back", {}).get("hasShoe") is False else "Skor"
        sulky = s.get("horse", {}).get("sulky", {}).get("type", {}).get("text", "Vanlig")

        pools = s.get("pools", {})
        v_odds_raw = pools.get("vinnare", {}).get("odds", 0)
        v_odds = round(v_odds_raw / 100.0, 2) if v_odds_raw else 99.0

        streck = 0.0
        for p_key, p_val in pools.items():
            if pool_prefix and p_key.startswith(pool_prefix):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break
            elif not pool_prefix and p_key.startswith(
                ("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "DD", "LD")
            ):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break

        verklig = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
        ev = round(verklig - streck, 1)
        motivering = (
            "Spelvärd spik"
            if (verklig >= 46 and ev >= 0)
            else ("Överstreckad favorit" if (streck >= 60 and ev < 0) else ("Värdedrag" if ev >= 2.5 else "Gardering"))
        )
        rows.append(
            {
                "Nr": int(num),
                "Häst / Kusk": f"{horse} ({driver})",
                "Spår": post,
                "Balans / Vagn": f"{front}/{back} | {sulky}",
                "Spel %": streck,
                "V-odds": v_odds,
                "AI Chans %": verklig,
                "EV+": ev,
                "Motivering": motivering,
            }
        )
    return pd.DataFrame(rows).sort_values(by=["AI Chans %", "Spel %"], ascending=False)


def reduce_svs_lines(tecken_per_match: list, utg_per_match: list, target_rader: int):
    """Genererar enkelrader och reducerar smart utifrån UTG och radbudget."""
    all_combos = list(itertools.product(*tecken_per_match))
    total_math = len(all_combos)
    if total_math <= target_rader:
        return all_combos, total_math

    scored = []
    has_utg = any(u in ("1", "X", "2") for u in utg_per_match)
    for idx, combo in enumerate(all_combos):
        utg_hits = 0
        for m_i, sign in enumerate(combo):
            if utg_per_match[m_i] == sign:
                utg_hits += 1
        scored.append((utg_hits, idx, combo))

    if has_utg:
        scored.sort(key=lambda x: (-x[0], x[1]))
    pool = [x[2] for x in scored]

    step = len(pool) / float(target_rader)
    reduced = [pool[int(i * step)] for i in range(target_rader)]
    return reduced, total_math


# --- TOPPBAR ---
st.markdown(
    '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 5.2 | Analys, kupong och historik</span><span class="pro-badge">BYGG SYSTEM · EV+ MOTOR</span></div>',
    unsafe_allow_html=True,
)

# --- 5 SEPARATA FLIKAR ---
tab_trav, tab_d5_big9, tab_svs, tab_sidospel, tab_historik = st.tabs(
    [
        "🐎 Trav (V85 · V75 · GS75 · V86 · V64 · V65 · V5 · V4)",
        "🏒⚽ Daily 5 & Nya Big 9",
        "🇸🇪 Stryktipset · Europatipset · Topptipset",
        "🎯 Sidospel (DD · LD · Enskild Match)",
        "📁 Historik & Databas",
    ]
)

# ==============================================================================
# FLIK 1: TRAV (INTERAKTIV TRAVLAPP MED KLICKBARA NUMMERRUTOR 1-15)
# ==============================================================================
with tab_trav:
    st.markdown('<div class="panel-title">Analys och kuponginställningar · Trav</div>', unsafe_allow_html=True)
    tc1, tc2, tc3 = st.columns([2.5, 1.0, 1.0])
    with tc1:
        spelform_trav = st.radio(
            "Välj travspel:",
            ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"],
            horizontal=True,
        )
    with tc2:
        valt_datum = st.date_input("Datum:", value=date.today(), key="trav_dat")
    with tc3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=250, step=10, key="trav_ins")

    try:
        day_data = get_atg_day(valt_datum.isoformat())
        games = day_data.get("games", {}).get(spelform_trav, [])
    except Exception as e:
        games = []
        st.warning(f"Kunde inte hämta ATG-data: {e}")

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – välj ett annat datum eller spelform.")
    else:
        game_options = {f"{spelform_trav} – {g['id']}": g["id"] for g in games}
        vald_omg = st.radio("Välj omgång:", list(game_options.keys()), horizontal=True)
        gid = game_options[vald_omg]
        game_data = get_atg_game(gid)
        races = game_data.get("races", [])
        radpris = 0.5 if spelform_trav in ("V85", "V75", "GS75") else (0.25 if spelform_trav == "V86" else 1.0)
        max_rader = int(max_insats / radpris)

        avd_list = []
        for idx, r in enumerate(races, start=1):
            df = parse_race_df(r, spelform_trav)
            top = df.iloc[0]
            spik_ok = (top["AI Chans %"] >= 46.0) and (top["Spel %"] <= 65.0 or top["EV+"] >= 2.0)
            avd_list.append({"avd": idx, "df": df, "top": top, "spik_ok": spik_ok, "race": r})

        antal_per_avd = [1 if a["spik_ok"] else 2 for a in avd_list]
        while True:
            nu_rader = 1
            for n in antal_per_avd:
                nu_rader *= n
            kand = []
            for i, a in enumerate(avd_list):
                if antal_per_avd[i] < len(a["df"]):
                    ny = (nu_rader // antal_per_avd[i]) * (antal_per_avd[i] + 1)
                    if ny <= max_rader:
                        nh = a["df"].iloc[antal_per_avd[i]]
                        score = nh["AI Chans %"] + max(0, nh["EV+"]) * 1.5
                        kand.append((score, i))
            if not kand:
                break
            kand.sort(reverse=True)
            antal_per_avd[kand[0][1]] += 1

        kup_state_key = f"travlapp_{gid}"
        if kup_state_key not in st.session_state:
            st.session_state[kup_state_key] = {
                a["avd"]: set(a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist())
                for i, a in enumerate(avd_list)
            }

        col_lapp, col_kvitto = st.columns([1.25, 1.0])

        with col_lapp:
            st.markdown('<div class="panel-title">Interaktiv Travlapp (klicka på hästnummer precis som hos ATG)</div>', unsafe_allow_html=True)
            if st.button("🔄 Återställ till AI-förslag", key=f"reset_{gid}"):
                st.session_state[kup_state_key] = {
                    a["avd"]: set(a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist())
                    for i, a in enumerate(avd_list)
                }
                st.rerun()

            for a in avd_list:
                avd_nr = a["avd"]
                active_set = st.session_state[kup_state_key][avd_nr]
                start_nums = sorted(a["df"]["Nr"].astype(int).tolist())
                st.markdown(
                    f'<div class="kupong-row-header"><b>Avd {avd_nr}</b> · {a["race"].get("name", "")} ({a["race"].get("distance", "")}m) — <i>Valda: {", ".join(map(str, sorted(active_set)))}</i></div>',
                    unsafe_allow_html=True,
                )
                cols = st.columns(15)
                for h_num in range(1, 16):
                    with cols[h_num - 1]:
                        if h_num in start_nums:
                            is_sel = h_num in active_set
                            btn_type = "primary" if is_sel else "secondary"
                            if st.button(f"{h_num}", key=f"btn_{gid}_{avd_nr}_{h_num}", type=btn_type, use_container_width=True):
                                if is_sel and len(active_set) > 1:
                                    active_set.remove(h_num)
                                elif not is_sel:
                                    active_set.add(h_num)
                                st.rerun()
                        else:
                            st.markdown("<div style='text-align:center;color:#334155;padding-top:6px;'>–</div>", unsafe_allow_html=True)

        with col_kvitto:
            st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
            slutliga = {avd: sorted(list(s)) for avd, s in st.session_state[kup_state_key].items()}
            live_rader = 1
            for v in slutliga.values():
                live_rader *= max(1, len(v))
            live_kostnad = round(live_rader * radpris, 2)

            st.markdown(f'<div class="kvitto-header">SPELKVITTO · {spelform_trav}</div>', unsafe_allow_html=True)
            st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{live_rader}</div></div>', unsafe_allow_html=True)
            with m2:
                st.markdown(f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val">{live_kostnad:.2f}</div></div>', unsafe_allow_html=True)
            with m3:
                st.markdown(f'<div class="metric-card"><div class="metric-label">SPELFORM</div><div class="metric-val">{spelform_trav}</div></div>', unsafe_allow_html=True)

            kvitto_lines = [
                f"Avd {avd}: {', '.join(map(str, nr_list))}  ({'SPIK' if len(nr_list)==1 else f'{len(nr_list)} hästar'})"
                for avd, nr_list in slutliga.items()
            ]
            kvitto_text = chr(10).join(kvitto_lines)
            st.code(kvitto_text, language="text")

            b1, b2 = st.columns(2)
            with b1:
                st.download_button(
                    "💾 Spara .txt / Kopiera till ombud",
                    data=kvitto_text,
                    file_name=f"{spelform_trav}_{valt_datum.isoformat()}.txt",
                    use_container_width=True,
                )
            with b2:
                if st.button("📌 Spara i Historik", key="save_trav", use_container_width=True):
                    st.session_state.historik.append(
                        {"tid": datetime.now().strftime("%Y-%m-%d %H:%M"), "spel": spelform_trav, "rader": live_rader, "insats": f"{live_kostnad:.2f} kr", "kvitto": kvitto_text}
                    )
                    st.success("Sparat!")
            st.markdown("</div>", unsafe_allow_html=True)

            vald_avd_nr = st.radio("AI-rankning för avdelning:", [a["avd"] for a in avd_list], horizontal=True)
            st.dataframe(avd_list[vald_avd_nr - 1]["df"], use_container_width=True, hide_index=True)

# ==============================================================================
# FLIK 2: DAILY 5 & NYA BIG 9 (MED INTERAKTIV 6-KOMBINATIONSKUPONG)
# ==============================================================================
with tab_d5_big9:
    st.markdown('<div class="panel-title">Daily 5 (Hockey / Fotboll) · Nya Big 9</div>', unsafe_allow_html=True)
    d1, d2 = st.columns([2.2, 1.0])
    with d1:
        d5_spel = st.radio(
            "Välj kupong:",
            ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9"],
            horizontal=True,
        )
    with d2:
        d5_insats = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="d5_ins")

    antal_matcher = 9 if "Big 9" in d5_spel else 5
    if f"d5_grid_{d5_spel}" not in st.session_state:
        st.session_state[f"d5_grid_{d5_spel}"] = {
            m: {"1Ö", "1U"} if m in (2, 5) else ({"1Ö", "1U", "XU"} if m == 1 else {"XU", "2Ö", "2U"})
            for m in range(1, antal_matcher + 1)
        }

    dl_left, dl_right = st.columns([1.25, 1.0])
    with dl_left:
        st.markdown('<div class="panel-title">Interaktiv Kupong (1Ö · 1U · XÖ · XU · 2Ö · 2U)</div>', unsafe_allow_html=True)
        kup_paste = st.text_area(
            "Klistra in kupongtext från ATG (Ctrl+A → Ctrl+C) eller klicka direkt i rutorna nedan:",
            height=90,
            key="d5_paste",
        )
        grid_state = st.session_state[f"d5_grid_{d5_spel}"]
        for m in range(1, antal_matcher + 1):
            st.markdown(f'<div class="kupong-row-header"><b>Match {m}</b> — <i>Valda rutor: {", ".join(sorted(grid_state[m]))}</i></div>', unsafe_allow_html=True)
            r_cols = st.columns(6)
            for idx_k, komb in enumerate(["1Ö", "1U", "XÖ", "XU", "2Ö", "2U"]):
                with r_cols[idx_k]:
                    active = komb in grid_state[m]
                    if st.button(komb, key=f"d5_{d5_spel}_{m}_{komb}", type="primary" if active else "secondary", use_container_width=True):
                        if active and len(grid_state[m]) > 1:
                            grid_state[m].remove(komb)
                        elif not active:
                            grid_state[m].add(komb)
                        st.rerun()

    with dl_right:
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {d5_spel.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        d5_rader = 1
        for m in range(1, antal_matcher + 1):
            d5_rader *= max(1, len(grid_state[m]))
        radpris_d5 = 0.5 if "Big 9" in d5_spel else 1.0
        d5_kostnad = round(d5_rader * radpris_d5, 2)

        dm1, dm2, dm3 = st.columns(3)
        with dm1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{d5_rader}</div></div>', unsafe_allow_html=True)
        with dm2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val">{d5_kostnad:.2f}</div></div>', unsafe_allow_html=True)
        with dm3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">SPELFORM</div><div class="metric-val">{d5_spel}</div></div>', unsafe_allow_html=True)

        d5_lines = [f"Match {m}: {', '.join(sorted(grid_state[m]))}" for m in range(1, antal_matcher + 1)]
        d5_kvitto = chr(10).join(d5_lines)
        st.code(d5_kvitto, language="text")
        st.download_button(
            "💾 Spara .txt / Kopiera till ombud",
            data=d5_kvitto,
            file_name=f"{d5_spel.replace(' ', '_')}_{date.today().isoformat()}.txt",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 3: STRYKTIPSET · EUROPATIPSET · TOPPTIPSET (SVS-KUPONG + REDUCERING 192 & UTG)
# ==============================================================================
with tab_svs:
    st.markdown('<div class="panel-title">Stryktipset · Europatipset · Topptipset (Direkt från Svenska Spel + Reducering & UTG)</div>', unsafe_allow_html=True)

    sc1, sc2, sc3 = st.columns([1.6, 2.2, 1.0])
    with sc1:
        svs_spel = st.radio(
            "Spelform:",
            ["Stryktipset", "Europatipset", "Topptipset"],
            horizontal=True,
        )
    with sc2:
        red_typ = st.radio(
            "Reducering / Systemtyp:",
            [
                "Matematiskt",
                "Reducerat 192 rader (UTG)",
                "Reducerat 144 rader (UTG)",
                "Reducerat 96 rader (UTG)",
                "Reducerat 64 rader (UTG)",
            ],
            horizontal=True,
        )
    with sc3:
        custom_rader = st.number_input("Eget radtak:", min_value=8, max_value=2000, value=192, step=8)

    prod_map = {"Stryktipset": "stryktipset", "Europatipset": "europatipset", "Topptipset": "topptipset"}
    prod_key = prod_map[svs_spel]

    svs_events = []
    draw_title = svs_spel
    try:
        draws = get_svs_draws(prod_key)
        current_draw = draws[0]
        draw_num = current_draw.get("drawNumber", "")
        draw_title = f"{svs_spel} Omgång {draw_num}"
        for ev in current_draw.get("drawEvents", []):
            ev_num = ev.get("eventNumber")
            desc = ev.get("eventDescription", f"Match {ev_num}")
            sf = ev.get("svenskaFolket", {})
            p1 = int(sf.get("one", 34))
            px = int(sf.get("x", 33))
            p2 = int(sf.get("two", 33))
            odds = ev.get("odds", {})
            o1 = odds.get("one", "-")
            ox = odds.get("x", "-")
            o2 = odds.get("two", "-")
            svs_events.append(
                {"nr": ev_num, "match": desc, "p1": p1, "px": px, "p2": p2, "o1": o1, "ox": ox, "o2": o2}
            )
    except Exception as e:
        st.warning(f"Kunde inte nå Svenska Spels API direkt just nu ({e}) – visar mallkupong som du kan klicka i direkt.")
        antal_m = 8 if svs_spel == "Topptipset" else 13
        for i in range(1, antal_m + 1):
            svs_events.append(
                {"nr": i, "match": f"Match {i} (Hemmalag - Bortalag)", "p1": 45, "px": 28, "p2": 27, "o1": "2.10", "ox": "3.40", "o2": "3.50"}
            )

    svs_state_key = f"svs_kupong_{prod_key}_{len(svs_events)}"
    if svs_state_key not in st.session_state:
        init_dict = {}
        for ev in svs_events:
            if ev["p1"] >= 62:
                init_dict[ev["nr"]] = {"signs": {"1"}, "utg": "1"}
            elif ev["p2"] >= 58:
                init_dict[ev["nr"]] = {"signs": {"2"}, "utg": "2"}
            elif ev["p1"] >= 45:
                init_dict[ev["nr"]] = {"signs": {"1", "X"}, "utg": "1"}
            else:
                init_dict[ev["nr"]] = {"signs": {"1", "X", "2"}, "utg": "X"}
        st.session_state[svs_state_key] = init_dict

    svs_left, svs_right = st.columns([1.35, 1.0])

    with svs_left:
        st.markdown(f'<div class="panel-title">Svenska Spel Kupong · {draw_title} (1 · X · 2 & UTG)</div>', unsafe_allow_html=True)
        kup_state = st.session_state[svs_state_key]

        for ev in svs_events:
            m_nr = ev["nr"]
            st_row = kup_state[m_nr]
            c_info, c_1, c_x, c_2, c_utg = st.columns([2.8, 0.55, 0.55, 0.55, 1.1])
            with c_info:
                st.markdown(
                    f"<div style='padding-top:5px;'><b>{m_nr}. {ev['match']}</b><br><span style='font-size:0.78rem;color:#cbd5e1;'>Folket: {ev['p1']}% - {ev['px']}% - {ev['p2']}% | Odds: {ev['o1']} / {ev['ox']} / {ev['o2']}</span></div>",
                    unsafe_allow_html=True,
                )
            for sign_lbl, col_obj in [("1", c_1), ("X", c_x), ("2", c_2)]:
                with col_obj:
                    is_on = sign_lbl in st_row["signs"]
                    if st.button(
                        sign_lbl,
                        key=f"svs_{prod_key}_{m_nr}_{sign_lbl}",
                        type="primary" if is_on else "secondary",
                        use_container_width=True,
                    ):
                        if is_on and len(st_row["signs"]) > 1:
                            st_row["signs"].remove(sign_lbl)
                        elif not is_on:
                            st_row["signs"].add(sign_lbl)
                        st.rerun()
            with c_utg:
                utg_val = st.radio(
                    f"UTG {m_nr}",
                    ["–", "1", "X", "2"],
                    index=["–", "1", "X", "2"].index(st_row["utg"] if st_row["utg"] in ("1", "X", "2") else "–"),
                    horizontal=True,
                    label_visibility="collapsed",
                    key=f"utg_{prod_key}_{m_nr}",
                )
                st_row["utg"] = utg_val

    with svs_right:
        st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
        tecken_lista = [sorted(list(kup_state[ev["nr"]]["signs"]), key=lambda s: ["1", "X", "2"].index(s)) for ev in svs_events]
        utg_lista = [kup_state[ev["nr"]]["utg"] for ev in svs_events]

        if "192" in red_typ:
            target_r = 192
        elif "144" in red_typ:
            target_r = 144
        elif "96" in red_typ:
            target_r = 96
        elif "64" in red_typ:
            target_r = 64
        else:
            target_r = custom_rader

        if red_typ == "Matematiskt":
            final_lines = list(itertools.product(*tecken_lista))
            math_total = len(final_lines)
        else:
            final_lines, math_total = reduce_svs_lines(tecken_lista, utg_lista, target_r)

        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {svs_spel.upper()} ({red_typ})</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        sm1, sm2, sm3 = st.columns(3)
        with sm1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{len(final_lines)}</div></div>', unsafe_allow_html=True)
        with sm2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val">{len(final_lines):.2f}</div></div>', unsafe_allow_html=True)
        with sm3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">MATEMATISKT</div><div class="metric-val">{math_total}</div></div>', unsafe_allow_html=True)

        ram_lines = []
        for idx_m, ev in enumerate(svs_events):
            t_str = "".join(tecken_lista[idx_m])
            u_str = f" [UTG: {utg_lista[idx_m]}]" if utg_lista[idx_m] in ("1", "X", "2") else ""
            ram_lines.append(f"{ev['nr']:>2}. {ev['match']}: {t_str}{u_str}")
        st.code(chr(10).join(ram_lines), language="text")

        svs_file_lines = [f"{svs_spel}"] + [f"E,{','.join(line)}" for line in final_lines]
        svs_file_content = chr(10).join(svs_file_lines)

        sb1, sb2 = st.columns(2)
        with sb1:
            st.download_button(
                "💾 Ladda ner Svenska Spel-fil (.txt)",
                data=svs_file_content,
                file_name=f"{prod_key}_{len(final_lines)}rader.txt",
                use_container_width=True,
            )
        with sb2:
            if st.button("📌 Spara i Historik", key="save_svs", use_container_width=True):
                st.session_state.historik.append(
                    {"tid": datetime.now().strftime("%Y-%m-%d %H:%M"), "spel": f"{svs_spel} ({red_typ})", "rader": len(final_lines), "insats": f"{len(final_lines):.2f} kr", "kvitto": chr(10).join(ram_lines)}
                )
                st.success("Sparat!")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 4: SIDOSPEL (DD · LD · ENSKILD MATCH 6 KOMBINATIONER)
# ==============================================================================
with tab_sidospel:
    st.markdown('<div class="panel-title">Sidospel · Dagens Dubbel (DD) · Lunch Dubbel (LD) · Enskild Match</div>', unsafe_allow_html=True)
    sido_val = st.radio("Välj sidospel:", ["Dagens Dubbel (DD)", "Lunch Dubbel (LD)", "Enskild Match (6 Kombinationer)"], horizontal=True)

    if "Dubbel" in sido_val:
        prefix = "DD" if "Dagens" in sido_val else "LD"
        s_dat = st.date_input("Datum:", value=date.today(), key="dd_dat")
        try:
            d_data = get_atg_day(s_dat.isoformat())
            d_games = d_data.get("games", {}).get(prefix, [])
        except Exception:
            d_games = []
        if d_games:
            gdata = get_atg_game(d_games[0]["id"])
            df1 = parse_race_df(gdata["races"][0], prefix)
            df2 = parse_race_df(gdata["races"][1], prefix)
            c_dd1, c_dd2 = st.columns(2)
            with c_dd1:
                st.subheader(f"{prefix}-1")
                st.dataframe(df1, use_container_width=True, hide_index=True)
            with c_dd2:
                st.subheader(f"{prefix}-2")
                st.dataframe(df2, use_container_width=True, hide_index=True)
        else:
            st.info(f"Ingen {sido_val} hittades för {s_dat.isoformat()}.")
    else:
        em1, em2 = st.columns(2)
        with em1:
            lag_h = st.text_input("Hemmalag", value="NY Rangers")
            lag_b = st.text_input("Bortalag", value="San Jose Sharks")
            o_1 = st.number_input("Odds 1", min_value=1.05, value=1.85, step=0.05)
            o_x = st.number_input("Odds X", min_value=1.50, value=4.30, step=0.10)
            o_2 = st.number_input("Odds 2", min_value=1.05, value=3.30, step=0.05)
            o_ov = st.number_input("Odds Över", min_value=1.10, value=1.62, step=0.05)
            o_un = st.number_input("Odds Under", min_value=1.10, value=2.25, step=0.05)
        with em2:
            st_1o = st.number_input("ATG-streck 1Ö (%)", 0, 100, 25)
            st_1u = st.number_input("ATG-streck 1U (%)", 0, 100, 22)
            st_xo = st.number_input("ATG-streck XÖ (%)", 0, 100, 13)
            st_xu = st.number_input("ATG-streck XU (%)", 0, 100, 13)
            st_2o = st.number_input("ATG-streck 2Ö (%)", 0, 100, 13)
            st_2u = st.number_input("ATG-streck 2U (%)", 0, 100, 13)

        inv = (1 / o_1) + (1 / o_x) + (1 / o_2)
        p_1, p_x, p_2 = (1 / o_1) / inv, (1 / o_x) / inv, (1 / o_2) / inv
        ou_inv = (1 / o_ov) + (1 / o_un)
        p_ov, p_un = (1 / o_ov) / ou_inv, (1 / o_un) / ou_inv

        df_6 = pd.DataFrame(
            [
                ("1Ö", round(p_1 * p_ov * 100, 1), st_1o),
                ("1U", round(p_1 * p_un * 100, 1), st_1u),
                ("XÖ", round(p_x * (p_ov * 0.85) * 100, 1), st_xo),
                ("XU", round(p_x * (p_un * 1.15) * 100, 1), st_xu),
                ("2Ö", round(p_2 * p_ov * 100, 1), st_2o),
                ("2U", round(p_2 * p_un * 100, 1), st_2u),
            ],
            columns=["Utfall", "AI Chans %", "ATG Streck %"],
        )
        df_6["EV+ (%)"] = (df_6["AI Chans %"] - df_6["ATG Streck %"]).round(1)
        st.subheader(f"Resultat: {lag_h} – {lag_b}")
        st.dataframe(df_6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)

# ==============================================================================
# FLIK 5: HISTORIK & DATABAS
# ==============================================================================
with tab_historik:
    st.markdown('<div class="panel-title">Historik & Sparade System</div>', unsafe_allow_html=True)
    if not st.session_state.historik:
        st.info("Inga sparade system i denna session ännu – klicka på 'Spara i Historik' under Spelkvittot för att logga dina system.")
    else:
        for h in reversed(st.session_state.historik):
            with st.expander(f"{h['tid']} — {h['spel']} ({h['rader']} rader · {h['insats']})", expanded=True):
                st.code(h["kvitto"], language="text")
