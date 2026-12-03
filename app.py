import os
import re
import json
import urllib.request
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 5.0 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- PROFFSIG MODERN FINTECH/SPORTSBOOK-DESIGN (BEVARAR SPEL-AI PRO 4.0 STRUKTUREN) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    .stApp {
        background: radial-gradient(circle at top right, #162238 0%, #0b1120 55%, #070b14 100%);
        color: #f1f5f9;
    }
    .block-container {
        padding-top: 0.9rem;
        padding-bottom: 1.5rem;
        max-width: 1560px;
    }
    /* Topp-header */
    .pro-topbar {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
        border: 1px solid #334155;
        border-bottom: 2px solid #10b981;
        padding: 12px 22px;
        border-radius: 10px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .pro-title {
        font-size: 1.28rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: 0.3px;
    }
    .pro-sub {
        font-size: 0.82rem;
        color: #94a3b8;
        margin-left: 10px;
        font-weight: 500;
    }
    .pro-badge {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: #022c22;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 6px;
        font-size: 0.78rem;
        letter-spacing: 0.5px;
    }
    /* Sektionspaneler */
    .panel-title {
        background: linear-gradient(90deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-left: 4px solid #10b981;
        padding: 8px 14px;
        font-weight: 700;
        font-size: 0.92rem;
        border-radius: 6px;
        margin-bottom: 10px;
        color: #f8fafc;
    }
    /* Blått Spelkvitto-kort (som Spel-AI Pro 4.0) */
    .kvitto-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff;
        padding: 10px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 800;
        font-size: 0.92rem;
        letter-spacing: 0.8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .kvitto-box {
        background-color: #131c31;
        border: 1px solid #2b3b5c;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 14px;
        margin-bottom: 14px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3);
    }
    .metric-card {
        background-color: #0b1120;
        border: 1px solid #2b3b5c;
        border-radius: 8px;
        padding: 10px 14px;
    }
    .metric-label {
        font-size: 0.70rem;
        color: #94a3b8;
        text-transform: uppercase;
        font-weight: 700;
        letter-spacing: 0.4px;
    }
    .metric-val {
        font-size: 1.32rem;
        color: #38bdf8;
        font-weight: 800;
        margin-top: 2px;
    }
    .metric-val-green {
        font-size: 1.32rem;
        color: #10b981;
        font-weight: 800;
        margin-top: 2px;
    }
    /* Kupongkort */
    .kupong-rad {
        background-color: #131c31;
        border: 1px solid #263554;
        border-radius: 8px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .spik-tag {
        background-color: #10b981;
        color: #022c22;
        font-weight: 800;
        padding: 2px 7px;
        border-radius: 4px;
        font-size: 0.72rem;
    }
    .varning-tag {
        background-color: #f59e0b;
        color: #451a03;
        font-weight: 800;
        padding: 2px 7px;
        border-radius: 4px;
        font-size: 0.72rem;
    }
    /* Knapp-styling */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: #022c22;
        font-weight: 800;
        border: none;
        border-radius: 6px;
    }
    div.stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #34d399 0%, #10b981 100%);
        color: #022c22;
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
        '<div class="pro-topbar"><div><span class="pro-title">Spel-AI Pro 5.0</span><span class="pro-sub">Analys, kupong och historik</span></div><span class="pro-badge">PRIVAT ÅTKOMST</span></div>',
        unsafe_allow_html=True,
    )
    col_l1, col_l2, col_l3 = st.columns([1, 1.2, 1])
    with col_l2:
        pwd = st.text_input("Ange ditt personliga lösenord:", type="password")
        if st.button("Logga in", type="primary", use_container_width=True):
            if pwd == APP_PASSWORD:
                st.session_state.auth = True
                st.rerun()
            else:
                st.error("Fel lösenord.")
    st.stop()


# --- API- & URL-HÄMTNING ---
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


def fetch_html_text(url: str) -> str:
    clean_url = url.split("#")[0].strip()
    req = urllib.request.Request(
        clean_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
    text = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "
", text)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines() if ln.strip()]
    return "
".join(lines)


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
        if verklig >= 46 and ev >= 0:
            motivering = "Spelvärd spik"
        elif streck >= 60 and ev < 0:
            motivering = "Överstreckad favorit"
        elif ev >= 2.5:
            motivering = "Värdedrag (EV+)"
        else:
            motivering = "Garderingshäst"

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


def parse_sport_kupong_text(raw_text: str):
    """Tolkar matchnamn och 6 streckprocent (1Ö, 1U, XÖ, XU, 2Ö, 2U) ur ATG-text eller URL-sida."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    matches = []
    pct_pattern = re.compile(r"(\d{1,2})\s*%")

    i = 0
    while i < len(lines):
        ln = lines[i]
        # Leta efter matchrader med "-" eller "–"
        if (" - " in ln or " – " in ln) and not any(x in ln.lower() for x in ["omsättning", "spelstopp", "jackpot"]):
            match_name = ln.replace("–", "-")
            pcts = []
            for j in range(i + 1, min(i + 16, len(lines))):
                found = pct_pattern.findall(lines[j])
                for p in found:
                    pcts.append(int(p))
                if len(pcts) >= 6:
                    break
            if len(pcts) >= 6:
                matches.append(
                    {
                        "Match": match_name,
                        "1Ö": pcts[0],
                        "1U": pcts[1],
                        "XÖ": pcts[2],
                        "XU": pcts[3],
                        "2Ö": pcts[4],
                        "2U": pcts[5],
                    }
                )
                i += 6
                continue
        i += 1
    return matches


def build_sport_system_from_matches(matches: list, budget: int, radpris: float = 1.0):
    """Bygger matematiskt system med enskilda utfall, XU-fokus, XÖ-varning och favoritgranskning."""
    max_rader = max(1, int(budget / radpris))
    scored_matches = []

    for m in matches:
        # Enkel värdescoring för de 6 kombinerade utfallen utifrån streckfördelning & poolstrategi
        s = {
            "1Ö": m["1Ö"],
            "1U": m["1U"],
            "XÖ": m["XÖ"],
            "XU": m["XU"],
            "2Ö": m["2Ö"],
            "2U": m["2U"],
        }
        # Uppskatta underliggande sannolikhet + strategiviktning (XU upp, dyr XÖ ner, överstreckad favorit-Över ner)
        est = {}
        for k, v in s.items():
            base = max(4.0, float(v))
            if k == "XU":
                base *= 1.18  # XU ofta understreckat
            elif k == "XÖ" and v >= 13:
                base *= 0.80  # Dyr XÖ nedviktas
            elif k in ("1Ö", "2Ö") and v >= 45:
                base *= 0.88  # Kritisk granskning av storfavorit + Över
            elif k in ("1U", "2U") and (s["1Ö"] >= 45 or s["2Ö"] >= 45):
                base *= 1.14  # Favorit + Under uppvärderas
            est[k] = base

        tot_est = sum(est.values())
        for k in est:
            est[k] = round((est[k] / tot_est) * 100.0, 1)

        ranked = sorted(
            [(k, est[k], s[k], round(est[k] - s[k], 1)) for k in s],
            key=lambda x: (x[3] * 1.4 + x[1]),
            reverse=True,
        )
        scored_matches.append({"match": m["Match"], "ranked": ranked, "raw": s})

    # Starta med topp-2 per match och justera inom max_rader
    picks = [2 if len(sm["ranked"]) >= 2 else 1 for sm in scored_matches]
    while True:
        prod = 1
        for p in picks:
            prod *= p
        if prod <= max_rader:
            break
        # Minska i den match där 2:a valet har lägst värde
        cand = [(scored_matches[idx]["ranked"][picks[idx] - 1][3], idx) for idx in range(len(picks)) if picks[idx] > 1]
        if not cand:
            break
        cand.sort()
        picks[cand[0][1]] -= 1

    # Öka om det finns budget kvar
    while True:
        prod = 1
        for p in picks:
            prod *= p
        cand = []
        for idx, sm in enumerate(scored_matches):
            if picks[idx] < 4:
                ny = (prod // picks[idx]) * (picks[idx] + 1)
                if ny <= max_rader:
                    nxt = sm["ranked"][picks[idx]]
                    cand.append((nxt[3] * 1.4 + nxt[1], idx))
        if not cand:
            break
        cand.sort(reverse=True)
        picks[cand[0][1]] += 1

    return scored_matches, picks


# --- TOPP-HEADER & NAVIGERING (EXAKT STRUKTUR FRÅN SPEL-AI PRO 4.0) ---
st.markdown(
    '<div class="pro-topbar"><div><span class="pro-title">Spel-AI Pro 5.0</span><span class="pro-sub">Analys, kupong och historik</span></div><span class="pro-badge">BYGG SYSTEM · EV+ MOTOR</span></div>',
    unsafe_allow_html=True,
)

tab_trav, tab_sport, tab_historik = st.tabs(
    [
        "🐎 Trav (V85 · V75 · GS75 · V86 · V64 · V65 · V5 · V4)",
        "🏒⚽ Fotboll / Hockey (Daily 5 · Big 9 · Stryktipset · Topptipset)",
        "🗄️ Historik & Databas (Sparade system & 7-stegs Matchanalys)",
    ]
)

# ==============================================================================
# FLIK 1: TRAV (BEVARAD SPEL-AI PRO 4.0 STRUKTUR + MODERN FINISH)
# ==============================================================================
with tab_trav:
    st.markdown('<div class="panel-title">Analys och kuponginställningar</div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns([2.4, 1.0, 0.9, 0.9, 0.9])
    with c1:
        spelform_trav = st.radio(
            "Välj travspel:",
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
        st.warning(f"Kunde inte hämta ATG-kalender: {e}")

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – välj ett annat datum eller spelform i verktygsraden.")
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
            st.markdown('<div class="panel-title">Interaktiv kupong (vänsterpanel)</div>', unsafe_allow_html=True)
            slutliga_val = {}
            for i, a in enumerate(avd_list):
                alla_nr = a["df"]["Nr"].astype(int).tolist()
                default_nr = a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist()
                labels = {
                    int(row["Nr"]): f"{int(row['Nr'])} {row['Häst / Kusk'].split(' (')[0]} ({row['Spel %']}%)"
                    for _, row in a["df"].iterrows()
                }
                badge_html = (
                    '<span class="spik-tag">SPIK-LÄGE</span>'
                    if len(default_nr) == 1
                    else (
                        '<span class="varning-tag">ÖVERSTRECKAD FAVORIT GARDERAD</span>'
                        if not a["spik_ok"]
                        else f"<span>{len(default_nr)} hästar</span>"
                    )
                )
                st.markdown(
                    f'<div class="kupong-rad"><b>Avd {a["avd"]}</b> · {a["race"].get("name", "")} ({a["race"].get("distance", "")}m) &nbsp; {badge_html}</div>',
                    unsafe_allow_html=True,
                )
                valda = st.multiselect(
                    f"Hästar Avd {a['avd']}:",
                    options=alla_nr,
                    default=default_nr,
                    format_func=lambda x, lbl=labels: lbl[x],
                    key=f"kup_{spelform_trav}_{a['avd']}",
                    label_visibility="collapsed",
                )
                slutliga_val[a["avd"]] = sorted(valda) if valda else default_nr

        with col_right:
            st.markdown('<div class="panel-title">Analys och färdiga enkelrader (högerpanel)</div>', unsafe_allow_html=True)
            live_rader = 1
            for v in slutliga_val.values():
                live_rader *= max(1, len(v))
            live_kostnad = round(live_rader * radpris, 2)

            st.markdown(
                f'<div class="kvitto-header"><span>SPELKVITTO · {spelform_trav}</span><span>{valt_datum.isoformat()}</span></div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{live_rader}</div></div>', unsafe_allow_html=True)
            with m2:
                st.markdown(f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val-green">{live_kostnad:.2f}</div></div>', unsafe_allow_html=True)
            with m3:
                st.markdown(f'<div class="metric-card"><div class="metric-label">SPELFORM</div><div class="metric-val">{spelform_trav}</div></div>', unsafe_allow_html=True)

            kvitto_lines = [
                f"Avd {avd}: {', '.join(map(str, nr_list))}  ({'SPIK' if len(nr_list)==1 else f'{len(nr_list)} hästar'})"
                for avd, nr_list in slutliga_val.items()
            ]
            kvitto_text = "
".join(kvitto_lines)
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
                        {
                            "Datum": str(date.today()),
                            "Spel": spelform_trav,
                            "Rader": live_rader,
                            "Insats": f"{live_kostnad:.2f} kr",
                            "Kupong": " | ".join(kvitto_lines),
                        }
                    )
                    st.success("Sparat i Historik & Databas!")
            st.markdown("</div>", unsafe_allow_html=True)

            sub_t1, sub_t2, sub_t3 = st.tabs(["📊 AI-Rankning & Värde", "📋 Färdiga enkelrader", "🐎 DD / LD & Enloppsspel"])
            with sub_t1:
                vald_avd_nr = st.selectbox("Visa full startlista för avdelning:", [a["avd"] for a in avd_list])
                st.dataframe(avd_list[vald_avd_nr - 1]["df"], use_container_width=True, hide_index=True)
            with sub_t2:
                st.text_area("Enkelradsöversikt:", value=kvitto_text, height=160)
            with sub_t3:
                dd_games = day_data.get("games", {}).get("DD", [])
                if dd_games:
                    dd_data = get_atg_game(dd_games[0]["id"])
                    dd1 = parse_race_df(dd_data["races"][0], "DD")
                    dd2 = parse_race_df(dd_data["races"][1], "DD")
                    st.write("**Dagens Dubbel (DD) — Topp 3 kombinationer:**")
                    st.code(
                        f"DD-1: {', '.join(map(str, dd1.head(3)['Nr'].astype(int).tolist()))}
"
                        f"DD-2: {', '.join(map(str, dd2.head(3)['Nr'].astype(int).tolist()))}"
                    )
                else:
                    st.info("Ingen Dagens Dubbel hittades för valt datum.")

# ==============================================================================
# FLIK 2: SPORT (URL-HÄMTNING + KUPONGIMPORT + BYGG SYSTEM)
# ==============================================================================
with tab_sport:
    st.markdown('<div class="panel-title">Analys och kuponginställningar — Big 9 · Daily 5 · Stryktipset · Topptipset</div>', unsafe_allow_html=True)
    sc1, sc2, sc3 = st.columns([2.2, 1.0, 1.0])
    with sc1:
        s_spel = st.radio(
            "Välj sportspel:",
            ["Nya Big 9", "Daily 5 Hockey", "Daily 5 Fotboll", "Stryktipset", "Topptipset"],
            horizontal=True,
        )
    with sc2:
        s_budget = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="sp_bud")
    with sc3:
        radpris_sport = 0.5 if s_spel == "Nya Big 9" else 1.0
        st.metric("Radpris", f"{radpris_sport:.2f} kr")

    url_col1, url_col2 = st.columns([3.2, 1.0])
    with url_col1:
        atg_url = st.text_input(
            "Klistra in ATG-länk (t.ex. https://www.atg.se/sport/big9/spela eller https://www.atg.se/sport/daily5/hockey):",
            value="https://www.atg.se/sport/big9/spela",
        )
    with url_col2:
        st.write("")
        st.write("")
        bygg_btn = st.button("⚙️ Bygg system", type="primary", use_container_width=True)

    sp_left, sp_right = st.columns([1.15, 1.0])

    with sp_left:
        st.markdown('<div class="panel-title">Interaktiv kupong & Kambi-odds</div>', unsafe_allow_html=True)
        kup_fallback = st.text_area(
            "Kupongtext (fylls automatiskt från URL om ATG släpper igenom sidan, annars klistra in Ctrl+A → Ctrl+C från ATG här):",
            height=170,
            placeholder="Klistra in ATG-kupongen här om URL-hämtningen blockeras av ATG...",
        )

        if st.button("🔄 Hämta live-odds från Kambi/ATG-flödet"):
            sport_k = "ice_hockey" if "Hockey" in s_spel else "football"
            try:
                kdf = get_kambi_matches(sport_k)
                st.dataframe(kdf, use_container_width=True, hide_index=True)
            except Exception as e:
                st.warning(f"Kunde inte hämta Kambi-listan: {e}")

    with sp_right:
        st.markdown(
            f'<div class="kvitto-header"><span>SPELKVITTO · {s_spel.upper()}</span><span>ENSKILDA UTFALL PÅ</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)

        source_text = ""
        if bygg_btn:
            if kup_fallback.strip():
                source_text = kup_fallback
            elif atg_url.strip():
                try:
                    fetched = fetch_html_text(atg_url)
                    if len(fetched) > 200:
                        source_text = fetched
                    else:
                        st.warning("ATG:s webbsida krävde webbläsar-rendering. Klistra in sidtexten (Ctrl+A → Ctrl+C) i rutan till vänster och tryck 'Bygg system'!")
                except Exception as e:
                    st.warning(f"Kunde inte läsa URL direkt ({e}). Klistra in sidtexten (Ctrl+A → Ctrl+C) i rutan till vänster och tryck 'Bygg system'!")

        if source_text:
            parsed_matches = parse_sport_kupong_text(source_text)
            if parsed_matches:
                scored, picks = build_sport_system_from_matches(parsed_matches, s_budget, radpris_sport)
                tot_r = 1
                for p in picks:
                    tot_r *= p
                tot_k = round(tot_r * radpris_sport, 2)

                sm1, sm2, sm3 = st.columns(3)
                with sm1:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{tot_r}</div></div>', unsafe_allow_html=True)
                with sm2:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">TOTAL INSATS (KR)</div><div class="metric-val-green">{tot_k:.2f}</div></div>', unsafe_allow_html=True)
                with sm3:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">MATCHER TOLKADE</div><div class="metric-val">{len(scored)}</div></div>', unsafe_allow_html=True)

                sport_kvitto = []
                for idx, sm in enumerate(scored):
                    valda_utfall = [x[0] for x in sm["ranked"][: picks[idx]]]
                    sport_kvitto.append(f"Match {idx+1} ({sm['match']}): {', '.join(valda_utfall)}")
                kvitto_str = "
".join(sport_kvitto)
                st.code(kvitto_str, language="text")

                sb1, sb2 = st.columns(2)
                with sb1:
                    st.download_button(
                        "💾 Spara .txt / Kopiera till ombud",
                        data=kvitto_str,
                        file_name=f"{s_spel.replace(' ', '_')}_{date.today().isoformat()}.txt",
                        use_container_width=True,
                    )
                with sb2:
                    if st.button("📌 Spara i Historik", key="save_sport", use_container_width=True):
                        st.session_state.historik.append(
                            {
                                "Datum": str(date.today()),
                                "Spel": s_spel,
                                "Rader": tot_r,
                                "Insats": f"{tot_k:.2f} kr",
                                "Kupong": " | ".join(sport_kvitto),
                            }
                        )
                        st.success("Sparat i Historik & Databas!")
            else:
                st.info("Text hämtad, men inga matchrader med 6 streckprocent hittades. Klistra in hela kupongtexten från ATG i rutan till vänster så tolkar motorn alla matcher!")
        else:
            st.info("Klistra in ATG-länken eller kupongtexten och klicka på 'Bygg system' för att generera färdiga enskilda utfall (1Ö, 1U, XÖ, XU, 2Ö, 2U).")

        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 3: HISTORIK & DATABAS + ENSKILD 7-STEGS MATCHANALYS
# ==============================================================================
with tab_historik:
    h_left, h_right = st.columns([1.0, 1.1])
    with h_left:
        st.markdown('<div class="panel-title">🗄️ Sparade kuponger & Historik</div>', unsafe_allow_html=True)
        if st.session_state.historik:
            st.dataframe(pd.DataFrame(st.session_state.historik), use_container_width=True, hide_index=True)
        else:
            st.info("Inga sparade system i denna session ännu – klicka på 'Spara i Historik' i spelkvittot så samlas de här.")

    with h_right:
        st.markdown('<div class="panel-title">🎯 Enskild Matchanalys (7-Stegs Disciplin & 6 Kombinationer)</div>', unsafe_allow_html=True)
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
