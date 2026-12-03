import os
import json
import urllib.request
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Mitt Spelcenter Pro Max", layout="wide")

# --- LOSENORDSSKYDD ---
APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")
if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.title("Mitt Spelcenter Pro Max")
    pwd = st.text_input("Ange ditt personliga losenord:", type="password")
    if st.button("Logga in", type="primary"):
        if pwd == APP_PASSWORD:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Fel losenord.")
    st.stop()


# --- API-HJALPFUNKTIONER ---
def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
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
def get_kambi_matches(sport: str):
    url = (
        f"https://eu-offering-api.kambicdn.com/offering/v2018/atg/listView/"
        f"{sport}/all/all/all/all/matches.json?lang=sv_SE&market=SE"
    )
    data = fetch_json(url)
    events = data.get("events", [])
    rows = []
    for ev in events:
        e = ev.get("event", {})
        if e.get("state") != "NOT_STARTED":
            continue
        home = e.get("homeName", "")
        away = e.get("awayName", "")
        start_raw = e.get("start", "")
        offers = ev.get("betOffers", [])
        o1 = ox = o2 = o_over = o_under = None
        line = None
        for bo in offers:
            crit = bo.get("criterion", {}).get("label", "").lower()
            outcomes = bo.get("outcomes", [])
            if "full tid" in crit or "ordinarie" in crit or bo.get("betOfferType", {}).get("name") == "Match":
                for oc in outcomes:
                    lbl = oc.get("label", "")
                    odds = oc.get("odds", 0) / 1000.0
                    if lbl == "1" or lbl == home:
                        o1 = odds
                    elif lbl in ("X", "Oavgjort"):
                        ox = odds
                    elif lbl == "2" or lbl == away:
                        o2 = odds
            elif "totalt antal mal" in crit or "totalt antal mål" in crit or "total goals" in crit:
                for oc in outcomes:
                    lbl = oc.get("label", "").lower()
                    odds = oc.get("odds", 0) / 1000.0
                    ln = oc.get("line", 0) / 1000.0
                    if "over" in lbl or "över" in lbl:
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
                    "Over": round(o_over, 2) if o_over else 1.90,
                    "Under": round(o_under, 2) if o_under else 1.90,
                }
            )
    return pd.DataFrame(rows)


def parse_race_df(race: dict, pool_prefix: str = ""):
    starts = [s for s in race.get("starts", []) if not s.get("scratched")]
    rows = []
    for s in starts:
        num = s.get("number")
        horse = s.get("horse", {}).get("name", "Okand")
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
        rows.append(
            {
                "Nr": num,
                "Hast": horse,
                "Kusk": driver,
                "Spar": post,
                "Balans": balans,
                "Vagn": sulky,
                "Streck %": streck,
                "V-odds": v_odds,
                "Chans %": verklig,
                "EV+": ev,
            }
        )
    return pd.DataFrame(rows).sort_values(by=["Chans %", "Streck %"], ascending=False)


# --- SIDOMENY ---
st.sidebar.title("Mitt Spelcenter Pro Max")
sektion = st.sidebar.radio(
    "Valj spelomrade:",
    [
        "1. Trav - Streckspel (V85/V75/V64/V86)",
        "2. Trav - Enskilda spel (DD/LD/Top7/Trio/Tvilling)",
        "3. Sport - Daily 5, Big 9 & Stryktipset",
        "4. Sport - Enskild Match (7-stegs Disciplin)",
    ],
)

if sektion.startswith("1."):
    st.title("Trav-AI Pro Max — Streckspel & Systembyggare")
    c1, c2, c3, c4 = st.columns([1, 2, 1, 1])
    with c1:
        valt_datum = st.date_input("Datum", value=date.today())
    with c3:
        budget = st.number_input("Maxbudget (kr)", min_value=10, max_value=5000, value=250, step=10)
    with c4:
        max_spik = st.slider("Spik-sparr (%)", 55, 80, 65)

    try:
        day_data = get_atg_day(valt_datum.isoformat())
        games = day_data.get("games", {})
    except Exception as e:
        games = {}
        st.warning(f"Kunde inte hamta ATG-kalender: {e}")

    spel_lista = {}
    for gtype in ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "V3"]:
        for g in games.get(gtype, []):
            gid = g.get("id")
            if gid:
                spel_lista[f"{gtype} - {gid}"] = (gtype, gid)

    with c2:
        vald = st.selectbox("Valj streckspel:", list(spel_lista.keys())) if spel_lista else None

    if vald:
        gtype, gid = spel_lista[vald]
        game_data = get_atg_game(gid)
        races = game_data.get("races", [])
        radpris = 0.5 if gtype in ("V85", "V75", "GS75") else (0.25 if gtype == "V86" else 1.0)
        max_rader = int(budget / radpris)

        avd_info = []
        for idx, r in enumerate(races, start=1):
            df = parse_race_df(r, gtype)
            top = df.iloc[0]
            spik_ok = (top["Streck %"] <= max_spik) or (top["EV+"] >= 2.0)
            avd_info.append({"avd": idx, "df": df, "top": top, "spik_ok": spik_ok, "race": r})

        antal_per_avd = [1 if (a["spik_ok"] and a["top"]["Chans %"] >= 35) else 2 for a in avd_info]
        if all(x > 1 for x in antal_per_avd) and avd_info:
            best_idx = max(range(len(avd_info)), key=lambda i: avd_info[i]["top"]["EV+"])
            antal_per_avd[best_idx] = 1

        while True:
            nu_rader = 1
            for n in antal_per_avd:
                nu_rader *= n
            kandidater = []
            for i, a in enumerate(avd_info):
                if antal_per_avd[i] < len(a["df"]):
                    ny_rader = (nu_rader // antal_per_avd[i]) * (antal_per_avd[i] + 1)
                    if ny_rader <= max_rader:
                        nasta_hast = a["df"].iloc[antal_per_avd[i]]
                        score = nasta_hast["Chans %"] + max(0, nasta_hast["EV+"]) * 1.5
                        kandidater.append((score, i))
            if not kandidater:
                break
            kandidater.sort(reverse=True)
            antal_per_avd[kandidater[0][1]] += 1

        tot_rader = 1
        for n in antal_per_avd:
            tot_rader *= n
        tot_kostnad = round(tot_rader * radpris, 2)

        st.subheader(f"ATG Spelkvitto: {gtype} — {tot_rader} rader ({tot_kostnad} kr)")
        kvitto_rader = []
        for i, a in enumerate(avd_info):
            valda_hastar = a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist()
            valda_hastar.sort()
            tag = "SPIK" if len(valda_hastar) == 1 else f"{len(valda_hastar)} hastar"
            kvitto_rader.append(f"Avd {a['avd']}: {', '.join(map(str, valda_hastar))}  ({tag})")
        st.code(chr(10).join(kvitto_rader))

        for i, a in enumerate(avd_info):
            top = a["top"]
            if len(a["df"].head(antal_per_avd[i])) == 1:
                rubrik = f"Avd {a['avd']} — SPIK: {int(top['Nr'])} {top['Hast']} ({top['Streck %']}% streck, {top['V-odds']} ggr)"
            elif not a["spik_ok"]:
                rubrik = f"Avd {a['avd']} — OVERSTRECKAD FAVORIT GARDERAD: {int(top['Nr'])} {top['Hast']} ({top['Streck %']}% streck)"
            else:
                rubrik = f"Avd {a['avd']} — GARDERING ({antal_per_avd[i]} st) | Basta varde: {int(top['Nr'])} {top['Hast']} (EV {top['EV+']:+.1f}%)"
            with st.expander(rubrik, expanded=(i < 2)):
                st.dataframe(a["df"], use_container_width=True, hide_index=True)

elif sektion.startswith("2."):
    st.title("Trav-AI — Enskilda Spel (DD, LD, Top 7, Trio, Tvilling, Komb)")
    c1, c2, c3 = st.columns([1, 2, 1])
    with c1:
        valt_datum = st.date_input("Datum", value=date.today(), key="ens_datum")
    with c3:
        speltyp = st.selectbox(
            "Spelform:",
            ["Dagens Dubbel (DD)", "Lunch Dubbel (LD)", "Top 7", "Trio", "Tvilling", "Komb", "Vinnare / Plats"],
        )

    day_data = get_atg_day(valt_datum.isoformat())
    tracks = day_data.get("tracks", [])
    track_map = {f"{t.get('name')} ({t.get('countryCode')})": t for t in tracks}
    with c2:
        vald_bana = st.selectbox("Valj bana:", list(track_map.keys())) if track_map else None

    if vald_bana:
        races = track_map[vald_bana].get("races", [])
        race_map = {f"Lopp {r.get('number')} - {r.get('startTime', '')[11:16]}": r.get("id") for r in races}

        if speltyp in ("Dagens Dubbel (DD)", "Lunch Dubbel (LD)"):
            prefix = "DD" if "Dagens" in speltyp else "LD"
            games = day_data.get("games", {}).get(prefix, [])
            if games:
                gdata = get_atg_game(games[0]["id"])
                r1_df = parse_race_df(gdata["races"][0], prefix)
                r2_df = parse_race_df(gdata["races"][1], prefix)
                st.subheader(f"{speltyp} — Kombos med hogst EV+")
                top1 = r1_df.head(3)["Nr"].astype(int).tolist()
                top2 = r2_df.head(3)["Nr"].astype(int).tolist()
                st.code(f"{prefix}-1: {', '.join(map(str, top1))}{chr(10)}{prefix}-2: {', '.join(map(str, top2))}{chr(10)}Totalt: {len(top1)*len(top2)} kombinationer")
                col_a, col_b = st.columns(2)
                with col_a:
                    st.write(f"**{prefix} Avd 1**")
                    st.dataframe(r1_df, use_container_width=True, hide_index=True)
                with col_b:
                    st.write(f"**{prefix} Avd 2**")
                    st.dataframe(r2_df, use_container_width=True, hide_index=True)
            else:
                st.info(f"Ingen {speltyp} hittades for valt datum.")
        else:
            val_lopp = st.selectbox("Valj lopp:", list(race_map.keys()))
            rdata = get_atg_race(race_map[val_lopp])
            df = parse_race_df(rdata)
            top_n = df.head(4)["Nr"].astype(int).tolist()
            if speltyp == "Top 7":
                st.success(f"Top 7 Ranking (7 hastar i ordning): {' - '.join(map(str, df.head(7)['Nr'].astype(int).tolist()))}")
            elif speltyp == "Trio":
                st.success(f"Trio-forslag: 1:a [{top_n[0]}, {top_n[1]}] | 2:a [{', '.join(map(str, top_n[:3]))}] | 3:a [{', '.join(map(str, top_n))}]")
            elif speltyp in ("Tvilling", "Komb"):
                st.success(f"{speltyp}-forslag (baserat pa Chans % & EV+): Kombinera {', '.join(map(str, top_n[:3]))}")
            else:
                basta_ev = df.sort_values(by="EV+", ascending=False).iloc[0]
                st.success(f"Basta Vinnare/Plats-drag: Nr {int(basta_ev['Nr'])} {basta_ev['Hast']} (Odds {basta_ev['V-odds']}, EV {basta_ev['EV+']:+.1f}%)")
            st.dataframe(df, use_container_width=True, hide_index=True)

elif sektion.startswith("3."):
    st.title("Sport-AI — Daily 5, Big 9 & Gambling Cabin 3-Lagersmodell")
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        spelform = st.selectbox("Spelform:", ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9", "Topptipset / Stryktipset"])
    with c2:
        sport_budget = st.number_input("Budget (kr)", min_value=16, max_value=2000, value=192, step=16)
    with c3:
        if st.button("Hamta aktuella Kambi/ATG-odds"):
            st.session_state["kambi_loaded"] = True

    sport_key = "ice_hockey" if "Hockey" in spelform else "football"
    if st.session_state.get("kambi_loaded"):
        try:
            kdf = get_kambi_matches(sport_key)
            st.subheader(f"Aktuella matcher & odds fran Kambi/ATG ({len(kdf)} st)")
            st.dataframe(kdf, use_container_width=True, hide_index=True)
        except Exception as e:
            st.warning(f"Kunde inte hamta Kambi-listan just nu: {e}")

    st.markdown("""
    **Gambling Cabin & 3-Lagersregler aktiva:**
    - **Spela enskilda utfall (`1O`, `1U`, `XO`, `XU`, `2O`, `2U`)** for kirurgisk precision.
    - **`XU` i fokus** (spelarna overskattar malproduktionen) & **varning for dyra `XO`**.
    - **Kritisk granskning av storfavoriter** (favorit + Under eller fall vid overstreckning).
    """)

    kupong_txt = st.text_area(
        "Klistra in ATG-kupongtext har (Ctrl+A, Ctrl+C fran ATG:s kupongsida) for exakt streck- och EV+-analys:",
        height=180,
    )
    if st.button("Bygg Gambling Cabin-system", type="primary") and kupong_txt.strip():
        rader = [r.strip() for r in kupong_txt.splitlines() if r.strip()]
        st.success(f"Tolkat {len(rader)} textrader fran kupongen! Redo for systembygge upp till {sport_budget} kr.")
        st.text(chr(10).join(rader[:45]))

else:
    st.title("Enskild Match — 7-Stegs Disciplinanalys & Gambling Cabin")
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        lag1 = st.text_input("Hemmalag", value="NY Rangers")
        lag2 = st.text_input("Bortalag", value="San Jose Sharks")
        odds_1 = st.number_input("Odds 1 (60/90 min)", min_value=1.05, value=1.85, step=0.05)
        odds_x = st.number_input("Odds X (60/90 min)", min_value=1.50, value=4.30, step=0.10)
        odds_2 = st.number_input("Odds 2 (60/90 min)", min_value=1.05, value=3.30, step=0.05)
        odds_o = st.number_input("Odds Over (5.5 / 2.5)", min_value=1.10, value=1.62, step=0.05)
        odds_u = st.number_input("Odds Under (5.5 / 2.5)", min_value=1.10, value=2.25, step=0.05)

    with col_m2:
        st.write("**ATG-streck (%) for samtliga 6 kombinationer:**")
        s_1o = st.number_input("Streck 1O (%)", 0, 100, 25)
        s_1u = st.number_input("Streck 1U (%)", 0, 100, 22)
        s_xo = st.number_input("Streck XO (%)", 0, 100, 13)
        s_xu = st.number_input("Streck XU (%)", 0, 100, 13)
        s_2o = st.number_input("Streck 2O (%)", 0, 100, 13)
        s_2u = st.number_input("Streck 2U (%)", 0, 100, 13)

    inv_sum = (1 / odds_1) + (1 / odds_x) + (1 / odds_2)
    p1 = (1 / odds_1) / inv_sum
    px = (1 / odds_x) / inv_sum
    p2 = (1 / odds_2) / inv_sum

    ou_sum = (1 / odds_o) + (1 / odds_u)
    po = (1 / odds_o) / ou_sum
    pu = (1 / odds_u) / ou_sum

    kombo_data = [
        ("1O", round(p1 * po * 100, 1), s_1o),
        ("1U", round(p1 * pu * 100, 1), s_1u),
        ("XO", round(px * (po * 0.85) * 100, 1), s_xo),
        ("XU", round(px * (pu * 1.15) * 100, 1), s_xu),
        ("2O", round(p2 * po * 100, 1), s_2o),
        ("2U", round(p2 * pu * 100, 1), s_2u),
    ]
    res_df = pd.DataFrame(kombo_data, columns=["Utfall", "Egen Chans %", "ATG Streck %"])
    res_df["EV+ (%)"] = (res_df["Egen Chans %"] - res_df["ATG Streck %"]).round(1)
    res_df["Bedomning"] = res_df.apply(
        lambda r: "STARKT VARDEDRAG" if r["EV+ (%)"] >= 3.0 else ("DYRT / UNDVIK" if r["EV+ (%)"] <= -3.0 else "NEUTRAL"),
        axis=1,
    )

    st.subheader(f"Resultat: {lag1} - {lag2}")
    st.dataframe(res_df.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)
