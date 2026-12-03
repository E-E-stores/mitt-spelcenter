import os
import json
import urllib.request
from datetime import date, datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 5.1 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- TYDLIG MÖRK PRO-DESIGN (HÖG KONTRAST, REN 2-KOLUMNSLAYOUT) ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #f8fafc;
    }
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 1.5rem;
        max-width: 1520px;
    }
    label, .stRadio label, .stSelectbox label, .stNumberInput label, .stDateInput label, .stTextInput label, .stTextArea label, .stMultiSelect label {
        color: #f1f5f9 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }
    div[data-baseweb="radio"] label p, div[data-baseweb="tab-list"] button p {
        color: #f8fafc !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
    }
    .pro-topbar {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-bottom: 3px solid #10b981;
        padding: 14px 20px;
        border-radius: 10px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .pro-title {
        font-size: 1.3rem;
        font-weight: 800;
        color: #ffffff;
    }
    .pro-badge {
        background-color: #10b981;
        color: #06281e;
        font-weight: 800;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 0.8rem;
    }
    .panel-title {
        background-color: #1e293b;
        border-left: 4px solid #10b981;
        padding: 9px 14px;
        font-weight: 700;
        font-size: 0.95rem;
        border-radius: 5px;
        margin-bottom: 10px;
        color: #ffffff;
    }
    .kvitto-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff;
        padding: 11px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.6px;
    }
    .kvitto-box {
        background-color: #162032;
        border: 1px solid #334155;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 14px;
        margin-bottom: 14px;
    }
    .metric-card {
        background-color: #0b1120;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 10px 12px;
        margin-bottom: 10px;
    }
    .metric-label {
        font-size: 0.72rem;
        color: #94a3b8;
        text-transform: uppercase;
        font-weight: 700;
    }
    .metric-val {
        font-size: 1.3rem;
        color: #38bdf8;
        font-weight: 800;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- LÖSENORDSSKYDD ---
APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")
if "auth" not in st.session_state:
    st.session_state.auth = False
if "historik" not in st.session_state:
    st.session_state.historik = []

if not st.session_state.auth:
    st.markdown(
        '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 5.1</span><span class="pro-badge">PRIVAT ÅTKOMST</span></div>',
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

# --- DOLD INTERN SYSTEMKONFIGURATION (VISAS ALDRIG PÅ SKÄRMEN) ---
INTERNAL_MAX_SPIK_STRECK = 65.0
INTERNAL_MIN_SPIK_CHANS = 46.0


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


@st.cache_data(ttl=120)
def get_atg_race(race_id: str):
    return fetch_json(
        f"https://www.atg.se/services/racinginfo/v1/api/races/{race_id}"
    )


@st.cache_data(ttl=180)
def get_svenska_spel_draw(product: str):
    url = f"https://api.spela.svenskaspel.se/draw/1/{product}/draws"
    return fetch_json(url)


@st.cache_data(ttl=180)
def get_kambi_matches(sport: str):
    endpoints = [
        f"https://eu-offering-api.kambicdn.com/offering/v2018/atg/listView/{sport}/all/all/all/all/matches.json?lang=sv_SE&market=SE",
        f"https://eu-offering-api.kambicdn.com/offering/v2018/ubse/listView/{sport}/all/all/all/all/matches.json?lang=sv_SE&market=SE",
    ]
    data = None
    for url in endpoints:
        try:
            data = fetch_json(url)
            if data and data.get("events"):
                break
        except Exception:
            continue
    if not data:
        return pd.DataFrame()

    rows = []
    for ev in data.get("events", []):
        e = ev.get("event", {})
        if e.get("state") != "NOT_STARTED":
            continue
        home = e.get("homeName", "")
        away = e.get("awayName", "")
        start_raw = e.get("start", "")
        o1 = ox = o2 = o_over = o_under = None
        line = None
        for bo in ev.get("betOffers", []):
            crit = bo.get("criterion", {}).get("label", "").lower()
            outcomes = bo.get("outcomes", [])
            if (
                "full tid" in crit
                or "ordinarie" in crit
                or bo.get("betOfferType", {}).get("name") == "Match"
            ):
                for oc in outcomes:
                    lbl = oc.get("label", "")
                    odds = oc.get("odds", 0) / 1000.0
                    if lbl == "1" or lbl == home:
                        o1 = odds
                    elif lbl in ("X", "Oavgjort"):
                        ox = odds
                    elif lbl == "2" or lbl == away:
                        o2 = odds
            elif "totalt antal" in crit or "total goals" in crit:
                for oc in outcomes:
                    lbl = oc.get("label", "").lower()
                    odds = oc.get("odds", 0) / 1000.0
                    ln = oc.get("line", 0) / 1000.0
                    if "över" in lbl or "over" in lbl:
                        o_over = odds
                        line = ln
                    elif "under" in lbl:
                        o_under = odds
        if o1 and ox and o2:
            rows.append(
                {
                    "Start": start_raw[:16].replace("T", " "),
                    "Match": f"{home} - {away}",
                    "1": round(o1, 2),
                    "X": round(ox, 2),
                    "2": round(o2, 2),
                    "Lina": line if line else (5.5 if sport == "ice_hockey" else 2.5),
                    "Över": round(o_over, 2) if o_over else 1.90,
                    "Under": round(o_under, 2) if o_under else 1.90,
                }
            )
    return pd.DataFrame(rows)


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
        balans = f"{front}/{back}"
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
                ("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "V3", "DD", "LD")
            ):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break

        verklig = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
        ev = round(verklig - streck, 1)
        motivering = (
            "Spelvärd spik"
            if (verklig >= INTERNAL_MIN_SPIK_CHANS and streck <= INTERNAL_MAX_SPIK_STRECK)
            else ("Överstreckad favorit" if (streck >= 60 and ev < 0) else ("Värdedrag" if ev >= 2.5 else "Gardering"))
        )
        rows.append(
            {
                "Nr": num,
                "Häst / Kusk": f"{horse} ({driver})",
                "Spår": post,
                "Balans / Vagn": f"{balans} | {sulky}",
                "Spel %": streck,
                "V-odds": v_odds,
                "AI Chans %": verklig,
                "EV+": ev,
                "Motivering": motivering,
            }
        )
    return pd.DataFrame(rows).sort_values(by=["AI Chans %", "Spel %"], ascending=False)


# --- TOPPBAR ---
st.markdown(
    '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 5.1 | Analys, kupong och historik</span><span class="pro-badge">SYSTEMMOTOR AKTIV</span></div>',
    unsafe_allow_html=True,
)

# --- SEPARATA FLIKAR FÖR VARJE KATEGORI ---
tab_trav, tab_atg_sport, tab_svs_sport, tab_sidospel, tab_hist = st.tabs(
    [
        "🐎 Trav (V85 · V75 · GS75 · V86 · V64 · V65 · V5 · V4)",
        "🏒⚽ Daily 5 & Big 9 (ATG)",
        "⚽ Stryktipset · Europatipset · Topptipset",
        "🎯 Sidospel (DD · LD · Top 7 · Trio · Tvilling · Enskild Match)",
        "📂 Historik & Sparade System",
    ]
)

# ==============================================================================
# 1. TRAV (V85, V75, GS75, V86, V64, V65, V5, V4) — REN 2-KOLUMNSLAYOUT
# ==============================================================================
with tab_trav:
    st.markdown('<div class="panel-title">Analys och kuponginställningar — Trav</div>', unsafe_allow_html=True)
    tc1, tc2, tc3 = st.columns([2.6, 1.2, 1.2])
    with tc1:
        spelform_trav = st.radio(
            "Spelform:",
            ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"],
            horizontal=True,
        )
    with tc2:
        valt_datum = st.date_input("Datum:", value=date.today())
    with tc3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=250, step=10)

    try:
        day_data = get_atg_day(valt_datum.isoformat())
        games = day_data.get("games", {}).get(spelform_trav, [])
    except Exception as e:
        games = []
        st.warning(f"Kunde inte hämta ATG-kalender: {e}")

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – välj en annan dag (t.ex. lördag för V85/V75) eller en annan spelform ovan.")
    else:
        game_options = {f"{spelform_trav} – {g['id']}": g["id"] for g in games}
        vald_omg = st.selectbox("Välj spelomgång:", list(game_options.keys()))
        game_data = get_atg_game(game_options[vald_omg])
        races = game_data.get("races", [])
        radpris = 0.5 if spelform_trav in ("V85", "V75", "GS75") else (0.25 if spelform_trav == "V86" else 1.0)
        max_rader = int(max_insats / radpris)

        avd_list = []
        for idx, r in enumerate(races, start=1):
            df = parse_race_df(r, spelform_trav)
            top = df.iloc[0]
            spik_ok = (top["AI Chans %"] >= INTERNAL_MIN_SPIK_CHANS) and (
                top["Spel %"] <= INTERNAL_MAX_SPIK_STRECK or top["EV+"] >= 2.0
            )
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

        col_left, col_right = st.columns([1.15, 1.0])
        with col_left:
            st.markdown('<div class="panel-title">Interaktiv kupong</div>', unsafe_allow_html=True)
            slutliga_val = {}
            for i, a in enumerate(avd_list):
                alla_nr = a["df"]["Nr"].astype(int).tolist()
                default_nr = a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist()
                labels = {
                    int(row["Nr"]): f"{int(row['Nr'])} {row['Häst / Kusk'].split(' (')[0]} ({row['Spel %']}%)"
                    for _, row in a["df"].iterrows()
                }
                valda = st.multiselect(
                    f"Avd {a['avd']} – {a['race'].get('name', '')} ({a['race'].get('distance', '')}m):",
                    options=alla_nr,
                    default=default_nr,
                    format_func=lambda x, lbl=labels: lbl[x],
                    key=f"kup_{spelform_trav}_{a['avd']}",
                )
                slutliga_val[a["avd"]] = sorted(valda) if valda else default_nr

        with col_right:
            st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
            live_rader = 1
            for v in slutliga_val.values():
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
                for avd, nr_list in slutliga_val.items()
            ]
            kvitto_text = chr(10).join(kvitto_lines)
            st.code(kvitto_text, language="text")

            b1, b2 = st.columns(2)
            with b1:
                st.download_button(
                    "💾 Spara .txt / Kopiera till ombud",
                    data=kvitto_text,
                    file_name=f"{spelform_trav}_{valt_datum.isoformat()}.txt",
                )
            with b2:
                if st.button("📌 Spara i Historik", key="save_trav"):
                    st.session_state.historik.append(
                        {"Tid": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spel": spelform_trav, "Insats": f"{live_kostnad} kr", "Kvitto": kvitto_text}
                    )
                    st.success("Sparad i Historik!")
            st.markdown("</div>", unsafe_allow_html=True)

            vald_avd_nr = st.selectbox("Visa AI-rankning & värde för avdelning:", [a["avd"] for a in avd_list])
            st.dataframe(avd_list[vald_avd_nr - 1]["df"], use_container_width=True, hide_index=True)

# ==============================================================================
# 2. DAILY 5 & BIG 9 (ATG) — HELT EGEN AVDELNING
# ==============================================================================
with tab_atg_sport:
    st.markdown('<div class="panel-title">Daily 5 (Hockey & Fotboll) och Nya Big 9 — Enskilda utfall (1Ö, 1U, XÖ, XU, 2Ö, 2U)</div>', unsafe_allow_html=True)
    ac1, ac2, ac3 = st.columns([2.2, 1.0, 1.2])
    with ac1:
        atg_spel = st.radio("Välj kupongspel:", ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9"], horizontal=True)
    with ac2:
        atg_budget = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="atg_b")
    with ac3:
        st.write("")
        hamta_odds = st.button("🔄 Hämta aktuella odds", type="primary")

    left_a, right_a = st.columns([1.15, 1.0])
    with left_a:
        st.markdown('<div class="panel-title">Interaktiv kuponginmatning (URL eller ATG-kupongtext)</div>', unsafe_allow_html=True)
        atg_url = st.text_input("ATG-länk (valfritt):", value="https://www.atg.se/sport/big9/spela")
        atg_txt = st.text_area(
            "Klistra in ATG-kupongtext här (Ctrl+A → Ctrl+C från ATG-sidan):",
            height=190,
            placeholder="Klistra in matcherna och streckprocenten från ATG här...",
        )
        bygg_atg = st.button("⚙️ Bygg system", type="primary", key="btn_atg")

        if hamta_odds:
            sport_code = "ice_hockey" if "Hockey" in atg_spel else "football"
            kdf = get_kambi_matches(sport_code)
            if not kdf.empty:
                st.dataframe(kdf, use_container_width=True, hide_index=True)
            else:
                st.info("Inga kommande matcher hittades i oddsflödet just nu – klistra in kupongtexten ovan.")

    with right_a:
        st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {atg_spel.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        if bygg_atg and atg_txt.strip():
            rader = [r.strip() for r in atg_txt.splitlines() if r.strip()]
            st.success(f"Kupong inläst ({len(rader)} rader) för {atg_spel} | Maxinsats: {atg_budget} kr")
            st.code(chr(10).join(rader[:40]))
        else:
            st.info(f"Klistra in ATG-kupongen till vänster och klicka på 'Bygg system' för att räkna fram bästa rutorna (1Ö, 1U, XÖ, XU, 2Ö, 2U) inom {atg_budget} kr.")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# 3. STRYKTIPSET · EUROPATIPSET · TOPPTIPSET (SVENSKA SPEL 1X2) — EGEN AVDELNING
# ==============================================================================
with tab_svs_sport:
    st.markdown('<div class="panel-title">Stryktipset · Europatipset · Topptipset (1X2-Systembyggare)</div>', unsafe_allow_html=True)
    sc1, sc2, sc3 = st.columns([2.2, 1.0, 1.2])
    with sc1:
        svs_spel = st.radio("Välj poolspel:", ["Stryktipset", "Europatipset", "Topptipset"], horizontal=True)
    with sc2:
        svs_budget = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="svs_b")
    with sc3:
        st.write("")
        hamta_svs = st.button("🔄 Hämta aktuell kupong", type="primary")

    prod_map = {"Stryktipset": "stryktipset", "Europatipset": "europatipset", "Topptipset": "topptipset"}
    svs_left, svs_right = st.columns([1.15, 1.0])

    with svs_left:
        st.markdown('<div class="panel-title">Interaktiv 1X2-kupong</div>', unsafe_allow_html=True)
        svs_rows = []
        if hamta_svs or f"svs_data_{svs_spel}" in st.session_state:
            try:
                if hamta_svs:
                    st.session_state[f"svs_data_{svs_spel}"] = get_svenska_spel_draw(prod_map[svs_spel])
                draw_data = st.session_state[f"svs_data_{svs_spel}"]
                draws = draw_data.get("draws", [])
                if draws:
                    events = draws[0].get("drawEvents", [])
                    for ev in events:
                        num = ev.get("eventNumber")
                        desc = ev.get("eventDescription", "")
                        dist = ev.get("svenskaFolket", {})
                        s1 = float(dist.get("one", 33))
                        sx = float(dist.get("x", 33))
                        s2 = float(dist.get("two", 34))
                        odds = ev.get("odds", {})
                        o1 = float(str(odds.get("one", "2.50")).replace(",", "."))
                        ox = float(str(odds.get("x", "3.30")).replace(",", "."))
                        o2 = float(str(odds.get("two", "2.80")).replace(",", "."))
                        inv = (1 / o1) + (1 / ox) + (1 / o2)
                        p1, px, p2 = round((1 / o1) / inv * 100, 1), round((1 / ox) / inv * 100, 1), round((1 / o2) / inv * 100, 1)
                        svs_rows.append(
                            {
                                "Nr": num,
                                "Match": desc,
                                "1 %": s1,
                                "X %": sx,
                                "2 %": s2,
                                "AI 1 %": p1,
                                "AI X %": px,
                                "AI 2 %": p2,
                                "EV 1": round(p1 - s1, 1),
                                "EV X": round(px - sx, 1),
                                "EV 2": round(p2 - s2, 1),
                            }
                        )
            except Exception as e:
                st.warning(f"Kunde inte hämta Svenska Spel-omgång direkt: {e}")

        if svs_rows:
            svs_df = pd.DataFrame(svs_rows)
            st.dataframe(svs_df, use_container_width=True, hide_index=True)
        else:
            st.info(f"Klicka på 'Hämta aktuell kupong' ovan för att ladda in {svs_spel} med Svenska Folket och odds.")

    with svs_right:
        st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {svs_spel.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        if svs_rows:
            kvitto_1x2 = []
            tot_r = 1
            for r in svs_rows:
                evs = [("1", r["EV 1"], r["AI 1 %"]), ("X", r["EV X"], r["AI X %"]), ("2", r["EV 2"], r["AI 2 %"])]
                evs.sort(key=lambda x: x[1] + x[2] * 0.4, reverse=True)
                if evs[0][2] >= 52 and evs[0][1] >= -2:
                    valda = [evs[0][0]]
                elif tot_r * 2 <= svs_budget:
                    valda = [evs[0][0], evs[1][0]]
                else:
                    valda = [evs[0][0]]
                tot_r *= len(valda)
                kvitto_1x2.append(f"Match {r['Nr']} ({r['Match']}): {''.join(valda)}")
            st.write(f"**Antal rader:** {tot_r} st ({tot_r} kr)")
            st.code(chr(10).join(kvitto_1x2))
        else:
            st.info("När kupongen är hämtad till vänster byggs ditt 1X2-system automatiskt här.")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# 4. SIDOSPEL (DD, LD, TOP 7, TRIO, TVILLING, ENSKILD MATCH) — EGEN AVDELNING
# ==============================================================================
with tab_sidospel:
    st.markdown('<div class="panel-title">Sidospel — Trav (DD · LD · Top 7 · Trio · Tvilling) & Enskild Match</div>', unsafe_allow_html=True)
    sido_val = st.radio(
        "Välj sidospel:",
        ["Dagens Dubbel (DD)", "Lunch Dubbel (LD)", "Top 7 / Trio / Tvilling", "Enskild Match (6 Kombinationer)"],
        horizontal=True,
    )

    if sido_val in ("Dagens Dubbel (DD)", "Lunch Dubbel (LD)"):
        prefix = "DD" if "Dagens" in sido_val else "LD"
        d_sido = st.date_input("Datum:", value=date.today(), key="sido_d")
        d_info = get_atg_day(d_sido.isoformat())
        g_list = d_info.get("games", {}).get(prefix, [])
        if g_list:
            gd = get_atg_game(g_list[0]["id"])
            df1 = parse_race_df(gd["races"][0], prefix)
            df2 = parse_race_df(gd["races"][1], prefix)
            dd_str = (
                f"{prefix}-1: {', '.join(map(str, df1.head(3)['Nr'].astype(int).tolist()))}"
                + chr(10)
                + f"{prefix}-2: {', '.join(map(str, df2.head(3)['Nr'].astype(int).tolist()))}"
            )
            st.code(dd_str)
            c_a, c_b = st.columns(2)
            with c_a:
                st.dataframe(df1, use_container_width=True, hide_index=True)
            with c_b:
                st.dataframe(df2, use_container_width=True, hide_index=True)
        else:
            st.info(f"Ingen {sido_val} hittades för valt datum.")

    elif sido_val == "Top 7 / Trio / Tvilling":
        d_sido2 = st.date_input("Datum:", value=date.today(), key="sido_d2")
        d_info2 = get_atg_day(d_sido2.isoformat())
        tracks = d_info2.get("tracks", [])
        t_map = {f"{t.get('name')} ({t.get('countryCode')})": t for t in tracks}
        if t_map:
            vb = st.selectbox("Välj bana:", list(t_map.keys()))
            r_list = t_map[vb].get("races", [])
            r_map = {f"Lopp {r.get('number')} ({r.get('startTime', '')[11:16]})": r.get("id") for r in r_list}
            vl = st.selectbox("Välj lopp:", list(r_map.keys()))
            rd = get_atg_race(r_map[vl])
            rdf = parse_race_df(rd)
            top4 = rdf.head(4)["Nr"].astype(int).tolist()
            st.success(f"Top 7-ordning: {' - '.join(map(str, rdf.head(7)['Nr'].astype(int).tolist()))}  |  Trio/Tvilling-kärna: {', '.join(map(str, top4))}")
            st.dataframe(rdf, use_container_width=True, hide_index=True)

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
            st_1o = st.number_input("Streck 1Ö (%)", 0, 100, 25)
            st_1u = st.number_input("Streck 1U (%)", 0, 100, 22)
            st_xo = st.number_input("Streck XÖ (%)", 0, 100, 13)
            st_xu = st.number_input("Streck XU (%)", 0, 100, 13)
            st_2o = st.number_input("Streck 2Ö (%)", 0, 100, 13)
            st_2u = st.number_input("Streck 2U (%)", 0, 100, 13)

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
        st.dataframe(df_6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)

# ==============================================================================
# 5. HISTORIK & SPARADE SYSTEM
# ==============================================================================
with tab_hist:
    st.markdown('<div class="panel-title">Historik & Sparade System</div>', unsafe_allow_html=True)
    if st.session_state.historik:
        for item in reversed(st.session_state.historik):
            with st.expander(f"{item['Tid']} — {item['Spel']} ({item['Insats']})", expanded=True):
                st.code(item["Kvitto"])
    else:
        st.info("Inga system sparade i historiken än under denna session.")
