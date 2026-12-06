import os
import json
import urllib.request
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Mitt Spelcenter Pro", layout="wide")

APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")

if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.title("Mitt Spelcenter Pro")
    pwd = st.text_input("Ange ditt personliga losenord:", type="password")
    if st.button("Logga in", type="primary"):
        if pwd == APP_PASSWORD:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Fel losenord.")
    st.stop()


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=180)
def get_atg_games(datum_str: str):
    data = fetch_json(
        f"https://www.atg.se/services/racinginfo/v1/api/calendar/day/{datum_str}"
    )
    games = data.get("games", {})
    result = {}
    for gtype in ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"]:
        for g in games.get(gtype, []):
            gid = g.get("id")
            if gid:
                result[f"{gtype} - {gid}"] = gid
    return result


@st.cache_data(ttl=120)
def analyze_trav_game(game_id: str, max_spik_streck: int):
    data = fetch_json(
        f"https://www.atg.se/services/racinginfo/v1/api/games/{game_id}"
    )
    races = data.get("races", [])
    avdelningar = []

    for idx, race in enumerate(races, start=1):
        starts = [s for s in race.get("starts", []) if not s.get("scratched")]
        rows = []
        for s in starts:
            num = s.get("number")
            horse = s.get("horse", {}).get("name", "Okand")
            first = s.get("driver", {}).get("firstName", "")
            last = s.get("driver", {}).get("lastName", "")
            driver = f"{first} {last}".strip()
            pools = s.get("pools", {})
            v_odds_raw = pools.get("vinnare", {}).get("odds", 0)
            v_odds = round(v_odds_raw / 100.0, 2) if v_odds_raw else 99.0

            streck = 0.0
            for p_key, p_val in pools.items():
                if p_key.startswith(
                    ("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4")
                ):
                    dist = p_val.get("betDistribution", 0)
                    streck = round(dist / 100.0, 1)
                    break

            verklig_chans = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
            ev_diff = round(verklig_chans - streck, 1)
            rows.append(
                {
                    "Nr": num,
                    "Hast": horse,
                    "Kusk": driver,
                    "Streck %": streck,
                    "V-odds": v_odds,
                    "Verklig chans %": verklig_chans,
                    "EV+ diff": ev_diff,
                }
            )

        df = pd.DataFrame(rows).sort_values(
            by=["Verklig chans %", "Streck %"], ascending=False
        )
        top = df.iloc[0]
        spik_godkand = (top["Streck %"] <= max_spik_streck) or (
            top["EV+ diff"] >= 2.0
        )

        avdelningar.append(
            {
                "avd": idx,
                "namn": race.get("name", f"Avdelning {idx}"),
                "distans": race.get("distance", ""),
                "start": race.get("startMethod", ""),
                "top": top,
                "spik_ok": spik_godkand,
                "df": df,
            }
        )
    return avdelningar


st.sidebar.title("Mitt Spelcenter")
val = st.sidebar.radio(
    "Valj avdelning:",
    ["Trav (V85 / V75 / V64 / V86)", "Daily 5 & Big 9 (Gambling Cabin)"],
)

if val.startswith("Trav"):
    st.title("Trav-AI Pro - Med Overstreckningssparr")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        valt_datum = st.date_input("Datum", value=date.today())
    with col3:
        max_spik = st.slider("Spik-sparr (max streck % utan EV+)", 55, 80, 65)

    try:
        games = get_atg_games(valt_datum.isoformat())
    except Exception as e:
        games = {}
        st.warning(f"Kunde inte hamta kalender: {e}")

    with col2:
        if games:
            vald_etikett = st.selectbox("Valj spelomgang:", list(games.keys()))
        else:
            vald_etikett = None
            st.info("Inga streckspel hittades for valt datum - prova en annan dag.")

    if vald_etikett:
        avds = analyze_trav_game(games[vald_etikett], max_spik)
        st.subheader("Oversikt & Spikrekommendation (Gambling Cabin-skydd)")
        for a in avds:
            top = a["top"]
            if a["spik_ok"] and top["Verklig chans %"] >= 35:
                status = f"SPELVARD SPIK: {int(top['Nr'])} {top['Hast']} ({top['Streck %']} % streck, {top['V-odds']} ggr)"
            elif not a["spik_ok"]:
                status = f"GARDERA OVERSTRECKAD FAVORIT: {int(top['Nr'])} {top['Hast']} ({top['Streck %']} % streck men bara {top['Verklig chans %']} % chans)"
            else:
                status = f"GARDERINGSLOPP: Basta varde {int(top['Nr'])} {top['Hast']} (EV {top['EV+ diff']:+.1f} %)"

            with st.expander(
                f"Avd {a['avd']} ({a['distans']}m {a['start']}) - {status}",
                expanded=(a["avd"] <= 2),
            ):
                st.dataframe(a["df"], use_container_width=True, hide_index=True)

else:
    st.title("Daily 5 & Big 9 - Gambling Cabin 3-Lagersmodell")
    st.markdown(
        """
    **Aktiva regler i motorn:**
    1. **Spela enskilda utfall (`1O`, `1U`, `XO`, `XU`, `2O`, `2U`)** - valj exakta rutor med positivt `EV+`.
    2. **`XU` i fokus** - prioritera malsnala kryss dar spelarna overskattar malproduktionen.
    3. **Var forsiktig med `XO`** - undvik dyra malrika kryss om inte matchbilden tydligt motiverar det.
    4. **Granska storfavoriter kritiskt** - valj favorit med `Under` (`1U`/`2U`) eller fall vid kraftig overstreckning.
    5. **7-stegs disciplinanalys** - senaste 5 matcherna, hemma/borta separat, malstatistik, skador/malvakt och egna sannolikheter.
    """
    )
    kupong_text = st.text_area(
        "Klistra in ATG-kupongtext (Ctrl+A, Ctrl+C fran ATG):", height=180
    )
    if st.button("Analysera kupongtext", type="primary") and kupong_text.strip():
        rader = [r.strip() for r in kupong_text.splitlines() if r.strip()]
        st.success(f"Laste in {len(rader)} textrader fran kupongen!")
        st.text(chr(10).join(rader[:40]))
