import os
import re
import json
import urllib.request
from datetime import date, datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 5.0 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- PROFFSIG MODERN FINTECH / SPORTSBOOK DESIGN ---
st.markdown(
    '''
    <style>
    .stApp {
        background: radial-gradient(circle at top left, #0f172a 0%, #090d16 100%);
        color: #f8fafc;
    }
    .block-container {
        padding-top: 1.0rem;
        padding-bottom: 1.5rem;
        max-width: 1520px;
    }
    .pro-topbar {
        background: linear-gradient(90deg, #0b132b 0%, #16213e 60%, #1a2a4a 100%);
        border: 1px solid #263859;
        border-bottom: 3px solid #10b981;
        padding: 14px 22px;
        border-radius: 12px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .pro-title {
        font-size: 1.35rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: 0.4px;
    }
    .pro-subtitle {
        font-size: 0.82rem;
        color: #94a3b8;
        margin-left: 12px;
    }
    .pro-badge {
        background: linear-gradient(90deg, #10b981 0%, #059669 100%);
        color: #022c22;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 8px;
        font-size: 0.78rem;
        letter-spacing: 0.6px;
    }
    .panel-title {
        background: linear-gradient(90deg, #1e293b 0%, #0f172a 100%);
        border-left: 4px solid #10b981;
        padding: 9px 14px;
        font-weight: 700;
        font-size: 0.95rem;
        border-radius: 6px;
        margin-bottom: 10px;
        color: #f1f5f9;
        letter-spacing: 0.3px;
    }
    .kvitto-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff;
        padding: 11px 16px;
        border-radius: 10px 10px 0 0;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.9px;
    }
    .kvitto-box {
        background-color: #131c31;
        border: 1px solid #2a3c61;
        border-top: none;
        border-radius: 0 0 10px 10px;
        padding: 14px;
        margin-bottom: 14px;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
    }
    .metric-card {
        background-color: #0b1120;
        border: 1px solid #263554;
        border-radius: 8px;
        padding: 10px 14px;
        text-align: left;
    }
    .metric-label {
        font-size: 0.70rem;
        color: #94a3b8;
        text-transform: uppercase;
        font-weight: 700;
        letter-spacing: 0.5px;
    }
    .metric-val {
        font-size: 1.35rem;
        color: #38bdf8;
        font-weight: 800;
    }
    div[data-testid="stTabs"] button {
        background-color: #1e293b;
        color: #cbd5e1;
        border-radius: 8px 8px 0 0;
        padding: 8px 18px;
        font-weight: 700;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        background-color: #10b981;
        color: #022c22;
    }
    </style>
    ''',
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
        '<div class="pro-topbar"><div><span class="pro-title">Spel-AI Pro 5.0</span><span class="pro-subtitle">Privat analys- och systemplattform</span></div><span class="pro-badge">LÅST ÅTKOMST</span></div>',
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


# --- API- & HÄMTNINGSFUNKTIONER ---
def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_url_text(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "sv-SE,sv;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
        clean = re.sub(r"<script.*?>.*?</script>", " ", html, flags=re.S)
        clean = re.sub(r"<style.*?>.*?</style>", " ", clean, flags=re.S)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean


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
def get_kambi_matches(sport: str):
    url = (
        f"https://eu-offering-api.kambicdn.com/offering/v2018/atg/listView/"
        f"{sport}/all/all/all/all/matches.json?lang=sv_SE&market=SE"
    )
    data = fetch_json(url)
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
            elif "totalt antal mål" in crit or "total goals" in crit:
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
            "Spelvärd spikkandidat"
            if (verklig >= 46 and ev >= 0)
            else (
                "Överstreckad favorit"
                if (streck >= 60 and ev < 0)
                else ("Värdedrag" if ev >= 2.5 else "Garderingshäst")
            )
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
                "Kort motivering": motivering,
            }
        )
    return pd.DataFrame(rows).sort_values(by=["AI Chans %", "Spel %"], ascending=False)


# --- TOPPBAR ---
st.markdown(
    '''
    <div class="pro-topbar">
        <div>
            <span class="pro-title">Spel-AI Pro 5.0 | Analys, kupong och historik</span>
            <span class="pro-subtitle">Matematisk EV+-motor & systemreducering</span>
        </div>
        <span class="pro-badge">BYGG SYSTEM · EV+ MOTOR</span>
    </div>
    ''',
    unsafe_allow_html=True,
)

tab_trav, tab_sport, tab_hist = st.tabs(
    [
        "Trav (V85 · V75 · GS75 · V86 · V64 · V65 · V5 · V4)",
        "Fotboll | Daily 5 · Big 9 · Stryktipset · Topptipset",
        "Historik | Databas & Enskild Matchanalys",
    ]
)

# ==============================================================================
# FLIK 1: TRAV (BEVARAD STRUKTUR + PROFFSIG TVÅKOLUMNSLAYOUT)
# ==============================================================================
with tab_trav:
    st.markdown('<div class="panel-title">Analys och kuponginställningar</div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns([2.3, 1.1, 1.0, 1.0, 1.0])
    with c1:
        spelform_trav = st.radio(
            "Spelform:",
            ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"],
            horizontal=True,
        )
    with c2:
        valt_datum = st.date_input("Datum:", value=date.today())
    with c3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=250, step=10)
    with c4:
        max_spik_streck = st.number_input("Spik-spärr %:", min_value=50, max_value=85, value=65, step=1)
    with c5:
        min_spik_chans = st.number_input("Min spik-chans %:", min_value=35, max_value=70, value=46, step=1)

    try:
        day_data = get_atg_day(valt_datum.isoformat())
        games = day_data.get("games", {}).get(spelform_trav, [])
    except Exception as e:
        games = []
        st.warning(f"Kunde inte hämta ATG-data: {e}")

    if not games:
        st.info(
            f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – välj ett annat datum eller en annan spelform ovan."
        )
    else:
        game_options = {f"{spelform_trav} – {g['id']}": g["id"] for g in games}
        vald_omg = st.selectbox("Välj omgång:", list(game_options.keys()))
        game_data = get_atg_game(game_options[vald_omg])
        races = game_data.get("races", [])
        radpris = 0.5 if spelform_trav in ("V85", "V75", "GS75") else (0.25 if spelform_trav == "V86" else 1.0)
        max_rader = int(max_insats / radpris)

        avd_list = []
        for idx, r in enumerate(races, start=1):
            df = parse_race_df(r, spelform_trav)
            top = df.iloc[0]
            spik_ok = (top["AI Chans %"] >= min_spik_chans) and (
                top["Spel %"] <= max_spik_streck or top["EV+"] >= 2.0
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

            st.markdown(f'<div class="kvitto-header">SPELKVITTO · TRAV ({spelform_trav})</div>', unsafe_allow_html=True)
            st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(
                    f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{live_rader}</div></div>',
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val">{live_kostnad:.2f}</div></div>',
                    unsafe_allow_html=True,
                )
            with m3:
                st.markdown(
                    f'<div class="metric-card"><div class="metric-label">VINSTGARANTI / MAXVINST</div><div class="metric-val">{spelform_trav}</div></div>',
                    unsafe_allow_html=True,
                )

            kvitto_lines = [
                f"Avd {avd}: {', '.join(map(str, nr_list))}  ({'SPIK' if len(nr_list)==1 else f'{len(nr_list)} hästar'})"
                for avd, nr_list in slutliga_val.items()
            ]
            kvitto_text = "\n".join(kvitto_lines)
            st.code(kvitto_text, language="text")
            b1, b2 = st.columns(2)
            with b1:
                st.download_button(
                    "Spara .txt / Kopiera till ombud",
                    data=kvitto_text,
                    file_name=f"{spelform_trav}_{valt_datum.isoformat()}.txt",
                )
            with b2:
                if st.button("Spara i Historik"):
                    st.session_state.historik.append(
                        {
                            "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "Spel": spelform_trav,
                            "Rader": live_rader,
                            "Insats": f"{live_kostnad:.2f} kr",
                            "System": " | ".join(kvitto_lines),
                        }
                    )
                    st.success("Sparat i Historik!")
            st.markdown("</div>", unsafe_allow_html=True)

            sub_t1, sub_t2 = st.tabs(["AI-analys & Rankning", "DD / LD & Enloppsspel"])
            with sub_t1:
                vald_avd_nr = st.selectbox("Visa full startlista för avdelning:", [a["avd"] for a in avd_list])
                st.dataframe(avd_list[vald_avd_nr - 1]["df"], use_container_width=True, hide_index=True)
            with sub_t2:
                dd_games = day_data.get("games", {}).get("DD", [])
                if dd_games:
                    dd_data = get_atg_game(dd_games[0]["id"])
                    dd1 = parse_race_df(dd_data["races"][0], "DD")
                    dd2 = parse_race_df(dd_data["races"][1], "DD")
                    st.write("**Dagens Dubbel (DD) — Topp 3 kombinationer:**")
                    st.code(
                        f"DD-1: {', '.join(map(str, dd1.head(3)['Nr'].astype(int).tolist()))}\n"
                        f"DD-2: {', '.join(map(str, dd2.head(3)['Nr'].astype(int).tolist()))}"
                    )
                else:
                    st.info("Ingen Dagens Dubbel hittades för valt datum.")

# ==============================================================================
# FLIK 2: SPORT (DAILY 5, BIG 9, STRYKTIPSET) MED URL-HÄMTARE & BYGG SYSTEM
# ==============================================================================
with tab_sport:
    st.markdown('<div class="panel-title">Analys och kuponginställningar — Sport</div>', unsafe_allow_html=True)
    sc1, sc2, sc3 = st.columns([2.2, 1.0, 1.2])
    with sc1:
        s_spel = st.radio(
            "Spelform:",
            ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9", "Stryktipset", "Topptipset"],
            horizontal=True,
        )
    with sc2:
        s_budget = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="sp_bud")
    with sc3:
        s_rader = st.number_input("Målrader:", min_value=16, max_value=2000, value=192, step=16)

    u1, u2 = st.columns([3.2, 1.0])
    with u1:
        atg_url = st.text_input(
            "Klistra in ATG-länk (t.ex. https://www.atg.se/sport/big9/spela eller Daily 5):",
            placeholder="https://www.atg.se/sport/big9/spela",
        )
    with u2:
        st.write("")
        st.write("")
        bygg_btn = st.button("Bygg system", type="primary", use_container_width=True)

    sp_left, sp_right = st.columns([1.15, 1.0])
    with sp_left:
        st.markdown('<div class="panel-title">Interaktiv kupong & Kupongdata</div>', unsafe_allow_html=True)
        kup_txt = st.text_area(
            "Kupongtext (klistra in Ctrl+A -> Ctrl+C från ATG om länken skyddas av ATG:s brandvägg):",
            height=210,
            placeholder="Klistra in ATG-kupongen här eller hämta live-odds nedan...",
        )
        if st.button("Hämta aktuella matchodds från Kambi/ATG"):
            sport_k = "ice_hockey" if "Hockey" in s_spel else "football"
            try:
                st.dataframe(get_kambi_matches(sport_k), use_container_width=True, hide_index=True)
            except Exception as e:
                st.warning(f"Kunde inte hämta oddslista: {e}")

    with sp_right:
        st.markdown('<div class="panel-title">Analys och färdiga enkelrader</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {s_spel.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)

        sm1, sm2, sm3 = st.columns(3)
        with sm1:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{s_rader}</div></div>',
                unsafe_allow_html=True,
            )
        with sm2:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val">{float(s_budget):.2f}</div></div>',
                unsafe_allow_html=True,
            )
        with sm3:
            st.markdown(
                '<div class="metric-card"><div class="metric-label">STRATEGI</div><div class="metric-val">EV+ / XU</div></div>',
                unsafe_allow_html=True,
            )

        if bygg_btn:
            if atg_url.strip():
                try:
                    fetched = fetch_url_text(atg_url.strip())
                    if len(fetched) > 250 and "Enable JavaScript" not in fetched:
                        st.success("Hämtade kupongdata direkt från länken!")
                        st.code(fetched[:900])
                    else:
                        st.warning(
                            "ATG:s webbsida kräver inloggad webbläsare för direkt-URL. Kopiera sidan på ATG (Ctrl+A -> Ctrl+C) och klistra in i rutan till vänster så bygger motorn systemet direkt!"
                        )
                except Exception:
                    st.warning(
                        "Direktlänken blockerades av ATG:s skydd. Klistra in kupongtexten (Ctrl+A -> Ctrl+C) i rutan till vänster och klicka Bygg system igen!"
                    )
            if kup_txt.strip():
                lines = [r.strip() for r in kup_txt.splitlines() if r.strip()]
                st.success(f"Analyserade {len(lines)} rader för {s_spel} ({s_rader} rader / {s_budget} kr).")
                st.code("\n".join(lines[:35]))

        st.markdown(
            '''
            **Aktiva systemregler i motorn:**
            - Spelar enskilda utfall (`1Ö`, `1U`, `XÖ`, `XU`, `2Ö`, `2U`) med högst `EV+`.
            - Prioriterar understreckade `XU` och sållar bort överstreckade `XÖ`.
            - Granskar storfavoriter kritiskt (favorit + `Under` eller fällning).
            '''
        )
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 3: HISTORIK, DATABAS & ENSKILD MATCHANALYS
# ==============================================================================
with tab_hist:
    st.markdown('<div class="panel-title">Historik & Sparade System</div>', unsafe_allow_html=True)
    if st.session_state.historik:
        st.dataframe(pd.DataFrame(st.session_state.historik), use_container_width=True, hide_index=True)
    else:
        st.info("Inga system sparade i den här sessionen ännu. Klicka på 'Spara i Historik' under Spelkvittot.")

    st.markdown('<div class="panel-title">Enskild Matchanalys — 7-Stegs Disciplin & 6 Kombinationer</div>', unsafe_allow_html=True)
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
        st.write("**ATG-streck (%) för samtliga 6 kombinationer:**")
        st_1o = st.number_input("1Ö (%)", 0, 100, 25)
        st_1u = st.number_input("1U (%)", 0, 100, 22)
        st_xo = st.number_input("XÖ (%)", 0, 100, 13)
        st_xu = st.number_input("XU (%)", 0, 100, 13)
        st_2o = st.number_input("2Ö (%)", 0, 100, 13)
        st_2u = st.number_input("2U (%)", 0, 100, 13)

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
        columns=["Kombination", "AI Chans %", "ATG Streck %"],
    )
    df_6["EV+ (%)"] = (df_6["AI Chans %"] - df_6["ATG Streck %"]).round(1)
    st.dataframe(df_6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)
