import streamlit as st
import requests
import pandas as pd
import itertools
from datetime import datetime, timedelta

st.set_page_config(page_title="Spel-AI Pro 10.1", page_icon="🏆", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #f7f6f2; color: #0f172a; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px; }
    h1, h2, h3, h4, p, span, label, div { color: #0f172a; }
    .header-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px 22px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #ffffff;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
        color: #334155;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important;
        color: #ffffff !important;
    }
    .stTabs [aria-selected="true"] p, .stTabs [aria-selected="true"] span {
        color: #ffffff !important;
    }
    .card-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
    .utg-pill {
        display: inline-block;
        background: #dcfce7;
        border: 1px solid #16a34a;
        color: #14532d !important;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 8px;
        margin: 3px 6px 3px 0;
        font-size: 13px;
    }
    .stButton > button {
        background-color: #166534;
        color: #ffffff !important;
        border-radius: 8px;
        font-weight: 600;
        border: none;
        padding: 0.45rem 1rem;
    }
    .stButton > button:hover {
        background-color: #14532d;
        color: #ffffff !important;
    }
    .stButton > button p { color: #ffffff !important; }
    .stDownloadButton > button {
        background-color: #0f172a;
        color: #ffffff !important;
        border-radius: 8px;
        font-weight: 600;
    }
    .stDownloadButton > button p { color: #ffffff !important; }
</style>
""", unsafe_allow_html=True)

if "historik" not in st.session_state:
    st.session_state.historik = []
if "vald_trav_datum" not in st.session_state:
    st.session_state.vald_trav_datum = datetime.now().strftime("%Y-%m-%d")
if "vald_trav_spel" not in st.session_state:
    st.session_state.vald_trav_spel = "V75"
if "trav_resultat" not in st.session_state:
    st.session_state.trav_resultat = None
if "fotboll_resultat" not in st.session_state:
    st.session_state.fotboll_resultat = None

st.markdown("""
<div class="header-box">
    <h2 style="margin:0; color:#14532d;">🏆 Spel-AI Pro 10.1 — Värde & Reducering</h2>
    <p style="margin:4px 0 0 0; color:#475569; font-size:14px;">
        EV+-analys mot marknadsodds • Visuell Travkupong • Reducera Fritt (%) & Jokersystemet (.txt) • Automatisk Resultatbokföring
    </p>
</div>
""", unsafe_allow_html=True)

@st.cache_data(ttl=120)
def hamta_atg_kalender(datum_str):
    try:
        url = f"https://www.atg.se/services/racinginfo/v1/api/calendar/day/{datum_str}"
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

@st.cache_data(ttl=120)
def hamta_atg_spel(game_id):
    try:
        url = f"https://www.atg.se/services/racinginfo/v1/api/games/{game_id}"
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

def bygg_trav_system(game_data, max_insats, radpris):
    races = game_data.get("races", [])
    if not races:
        return None
    avdelningar = []
    for idx, race in enumerate(races, 1):
        starts = race.get("starts", [])
        hastar = []
        for s in starts:
            nr = s.get("number", 0)
            scratched = s.get("scratched", False)
            horse_obj = s.get("horse", {})
            namn = horse_obj.get("name", f"Häst {nr}")
            driver_obj = s.get("driver", {})
            kusk = f"{driver_obj.get('firstName', '')} {driver_obj.get('lastName', '')}".strip()
            pools = s.get("pools", {})
            v_pool = pools.get("V75", pools.get("V86", pools.get("V64", pools.get("V65", pools.get("V5", pools.get("V4", pools.get("GS75", {})))))))
            bet_dist = v_pool.get("betDistribution", 0)
            spel_pct = round(bet_dist / 100.0, 1) if bet_dist else 1.0
            v_odds = pools.get("vinnare", {}).get("odds", 0)
            odds = round(v_odds / 100.0, 2) if v_odds else 15.0
            if scratched:
                ev = -999.0
                ai_chans = 0.0
            else:
                ai_chans = min(85.0, max(1.0, round((100.0 / max(odds, 1.15)) * 0.85, 1)))
                ev = round(ai_chans - spel_pct, 1)
            hastar.append({
                "nr": nr,
                "namn": namn,
                "kusk": kusk,
                "struken": scratched,
                "spel_pct": spel_pct,
                "odds": odds,
                "ai_chans": ai_chans,
                "ev": ev
            })
        aktiva = [h for h in hastar if not h["struken"]]
        aktiva.sort(key=lambda x: (x["ev"] * 1.4 + x["ai_chans"]), reverse=True)
        for rank_i, h in enumerate(aktiva):
            if rank_i == 0:
                h["rank"] = "A-HÄST (SPIK)"
            elif rank_i <= 2:
                h["rank"] = "B-HÄST"
            else:
                h["rank"] = "C-HÄST"
        for h in hastar:
            if h["struken"]:
                h["rank"] = "STRUKEN"
        avdelningar.append({
            "avd": idx,
            "lopp_namn": race.get("name", f"Avdelning {idx}"),
            "distans": race.get("distance", 2140),
            "hastar": sorted(hastar, key=lambda x: x["nr"]),
            "rankade": aktiva,
            "valda": [aktiva[0]["nr"]] if aktiva else []
        })

    max_rader = max(1, int(max_insats // radpris))

    def antal_rader(avds):
        tot = 1
        for a in avds:
            tot *= max(1, len(a["valda"]))
        return tot

    while True:
        kandidater = []
        nu_rader = antal_rader(avdelningar)
        for a in avdelningar:
            n_valda = len(a["valda"])
            if n_valda < len(a["rankade"]):
                nasta_hast = a["rankade"][n_valda]
                nytt_antal = (nu_rader // n_valda) * (n_valda + 1)
                if nytt_antal <= max_rader:
                    score = nasta_hast["ev"] * 1.5 + nasta_hast["ai_chans"] - (n_valda * 4.0)
                    kandidater.append((score, a, nasta_hast["nr"]))
        if not kandidater:
            break
        kandidater.sort(key=lambda x: x[0], reverse=True)
        _, vald_avd, nytt_nr = kandidater[0]
        vald_avd["valda"].append(nytt_nr)
        vald_avd["valda"].sort()

    tot_rader = antal_rader(avdelningar)
    tot_kostnad = round(tot_rader * radpris, 2)
    return {
        "avdelningar": avdelningar,
        "rader": tot_rader,
        "kostnad": tot_kostnad
    }

def rita_visuell_travkupong(avdelningar, spelform):
    html_parts = [
        '<div style="background:#ffffff; border:2px solid #1e3a8a; border-radius:10px; padding:12px; overflow-x:auto;">',
        f'<div style="background:#1e3a8a; color:#ffffff; padding:8px 12px; border-radius:6px; font-weight:700; margin-bottom:10px; display:flex; justify-content:space-between;">'
        f'<span>KUPONGFÖRHANDSTITT — {spelform}</span><span>Grön = Uttagen • Röd = Struken</span></div>',
        '<table style="width:100%; border-collapse:collapse; font-size:13px;">'
    ]
    for avd in avdelningar:
        valda_set = set(avd["valda"])
        cirklar = []
        for h in avd["hastar"]:
            nr = h["nr"]
            if h["struken"]:
                cirklar.append(
                    f'<span style="display:inline-block; width:26px; height:26px; line-height:26px; text-align:center; '
                    f'border-radius:50%; background:#fee2e2; color:#b91c1c; text-decoration:line-through; font-weight:700; margin:2px; border:1px solid #ef4444;">{nr}</span>'
                )
            elif nr in valda_set:
                cirklar.append(
                    f'<span style="display:inline-block; width:26px; height:26px; line-height:26px; text-align:center; '
                    f'border-radius:50%; background:#16a34a; color:#ffffff; font-weight:700; margin:2px; box-shadow:0 1px 2px rgba(0,0,0,0.2);">{nr}</span>'
                )
            else:
                cirklar.append(
                    f'<span style="display:inline-block; width:26px; height:26px; line-height:26px; text-align:center; '
                    f'border-radius:50%; background:#f1f5f9; color:#64748b; font-weight:600; margin:2px; border:1px solid #cbd5e1;">{nr}</span>'
                )
        row_html = (
            f'<tr style="border-bottom:1px solid #e2e8f0;">'
            f'<td style="padding:6px 8px; font-weight:700; color:#1e3a8a; white-space:nowrap;">AVD {avd["avd"]}</td>'
            f'<td style="padding:6px 8px; white-space:nowrap;"><span style="background:#dbeafe; color:#1e40af; padding:2px 7px; border-radius:6px; font-weight:700;">{len(valda_set)} st</span></td>'
            f'<td style="padding:6px 4px;">{"".join(cirklar)}</td>'
            f'</tr>'
        )
        html_parts.append(row_html)
    html_parts.append("</table></div>")
    return "".join(html_parts)

@st.cache_data(ttl=120)
def hamta_svs_omgangar(produkt):
    url_map = {
        "Stryktipset": "https://api.spela.svenskaspel.se/draw/1/stryktipset/draws",
        "Europatipset": "https://api.spela.svenskaspel.se/draw/1/europatipset/draws",
        "Topptipset": "https://api.spela.svenskaspel.se/draw/1/topptipset/draws"
    }
    try:
        r = requests.get(url_map[produkt], timeout=8)
        if r.status_code == 200:
            return r.json().get("draws", [])
    except Exception:
        pass
    return []

def bygg_fotboll_system(draw_obj, spelsatt, produkt):
    events = draw_obj.get("drawEvents", [])
    if not events:
        return None
    matcher = []
    for idx, ev in enumerate(events, 1):
        event_desc = ev.get("eventDescription", f"Match {idx}")
        svs_dist = ev.get("svenskaFolket", {})
        s1 = int(svs_dist.get("one", 34) or 34)
        sx = int(svs_dist.get("x", 33) or 33)
        s2 = int(svs_dist.get("two", 33) or 33)

        odds_obj = ev.get("odds", {})
        try:
            o1 = float(str(odds_obj.get("one", "2.50")).replace(",", "."))
            ox = float(str(odds_obj.get("x", "3.40")).replace(",", "."))
            o2 = float(str(odds_obj.get("two", "2.80")).replace(",", "."))
        except Exception:
            o1, ox, o2 = 2.50, 3.40, 2.80

        inv_sum = (1.0 / max(o1, 1.05)) + (1.0 / max(ox, 1.05)) + (1.0 / max(o2, 1.05))
        p1 = round(((1.0 / max(o1, 1.05)) / inv_sum) * 100.0, 1)
        px = round(((1.0 / max(ox, 1.05)) / inv_sum) * 100.0, 1)
        p2 = round(((1.0 / max(o2, 1.05)) / inv_sum) * 100.0, 1)

        ev1 = round(p1 - s1, 1)
        evx = round(px - sx, 1)
        ev2 = round(p2 - s2, 1)

        tecken_lista = [
            ("1", p1, s1, ev1),
            ("X", px, sx, evx),
            ("2", p2, s2, ev2)
        ]
        tecken_lista.sort(key=lambda t: (t[3] * 1.3 + t[1]), reverse=True)
        matcher.append({
            "nr": idx,
            "match": event_desc,
            "s1": s1, "sx": sx, "s2": s2,
            "p1": p1, "px": px, "p2": p2,
            "ev1": ev1, "evx": evx, "ev2": ev2,
            "rankade_tecken": tecken_lista,
            "gardering": tecken_lista[0][0],
            "utgang": tecken_lista[0][0],
            "har_utg": False,
            "rf_1": 0, "rf_x": 0, "rf_2": 0
        })

    n_matcher = len(matcher)
    if n_matcher == 8:
        n_hel, n_halv, mal_rader = 2, 4, 144
    else:
        n_hel, n_halv, mal_rader = 3, 6, 192
        if "96" in spelsatt:
            n_hel, n_halv, mal_rader = 2, 5, 96
        elif "144" in spelsatt:
            n_hel, n_halv, mal_rader = 4, 4, 144
        elif "256" in spelsatt:
            n_hel, n_halv, mal_rader = 4, 7, 256
        elif "64" in spelsatt:
            n_hel, n_halv, mal_rader = 0, 6, 64

    n_hel = min(n_hel, n_matcher)
    n_halv = min(n_halv, max(0, n_matcher - n_hel))

    jamnhet = sorted(
        matcher,
        key=lambda m: (m["rankade_tecken"][0][1] - m["rankade_tecken"][1][3] * 0.8)
    )

    for i, m in enumerate(jamnhet):
        t1 = m["rankade_tecken"][0][0]
        t2 = m["rankade_tecken"][1][0]
        if i < n_hel:
            m["gardering"] = "1X2"
            m["utgang"] = t1
            m["har_utg"] = True
            w1 = max(15, min(65, int(round(m["p1"] + m["ev1"] * 0.6))))
            wx = max(15, min(60, int(round(m["px"] + m["evx"] * 0.6))))
            w2 = max(15, 100 - w1 - wx)
            if w1 + wx + w2 != 100:
                w1 += (100 - (w1 + wx + w2))
            m["rf_1"], m["rf_x"], m["rf_2"] = w1, wx, w2
        elif i < n_hel + n_halv:
            par = "".join(sorted([t1, t2], key=lambda x: {"1": 0, "X": 1, "2": 2}[x]))
            m["gardering"] = par
            m["utgang"] = t1
            m["har_utg"] = True
            p_first = m["rankade_tecken"][0][1] + m["rankade_tecken"][0][3] * 0.5
            p_sec = m["rankade_tecken"][1][1] + m["rankade_tecken"][1][3] * 0.5
            tot_p = max(1.0, p_first + p_sec)
            share1 = max(25, min(75, int(round((p_first / tot_p) * 100))))
            share2 = 100 - share1
            m["rf_1"] = share1 if t1 == "1" else (share2 if t2 == "1" else 0)
            m["rf_x"] = share1 if t1 == "X" else (share2 if t2 == "X" else 0)
            m["rf_2"] = share1 if t1 == "2" else (share2 if t2 == "2" else 0)
        else:
            m["gardering"] = t1
            m["utgang"] = t1
            m["har_utg"] = False
            m["rf_1"] = 100 if t1 == "1" else 0
            m["rf_x"] = 100 if t1 == "X" else 0
            m["rf_2"] = 100 if t1 == "2" else 0

    alla_komb = list(itertools.product(*[list(m["gardering"]) for m in matcher]))
    utg_indices = [idx for idx, m in enumerate(matcher) if m["har_utg"]]
    if utg_indices:
        min_utg = max(1, len(utg_indices) // 3)
        max_utg = max(min_utg, (len(utg_indices) * 2) // 3 + 1)
        filtrerade = []
        for rad in alla_komb:
            traff = sum(1 for u_i in utg_indices if rad[u_i] == matcher[u_i]["utgang"])
            if min_utg <= traff <= max_utg:
                filtrerade.append(rad)
        if not filtrerade:
            filtrerade = alla_komb
    else:
        filtrerade = alla_komb

    if len(filtrerade) > mal_rader:
        steg = len(filtrerade) / float(mal_rader)
        valda_rader = [filtrerade[int(i * steg)] for i in range(mal_rader)]
    else:
        valda_rader = filtrerade

    svs_lines = [produkt]
    for rad in valda_rader:
        svs_lines.append("E," + ",".join(rad))
    svs_txt = "\n".join(svs_lines)

    return {
        "matcher": matcher,
        "rader": len(valda_rader),
        "kostnad": len(valda_rader),
        "svs_txt": svs_txt
    }

tab_kal, tab_trav, tab_fotboll, tab_d5, tab_hist = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Stryktipset · Europatipset · Topptipset",
    "⚡ Daily 5 & Big 9 (Skärmdump)",
    "📊 Mina Spel & Resultat"
])

with tab_kal:
    st.subheader("📅 Dagens & Morgondagens Travomgångar")
    idag_str = datetime.now().strftime("%Y-%m-%d")
    imorgon_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    col_dag1, col_dag2 = st.columns(2)
    for col_box, rubrik, d_str in [(col_dag1, "I dag", idag_str), (col_dag2, "I morgon", imorgon_str)]:
        with col_box:
            st.markdown(f'<div class="card-box"><h4 style="margin:0 0 8px 0;">{rubrik} ({d_str})</h4>', unsafe_allow_html=True)
            kal_data = hamta_atg_kalender(d_str)
            games_dict = kal_data.get("games", {})
            hittade = False
            for gtype in ["V75", "V86", "GS75", "V64", "V65", "V5", "V4", "ld"]:
                glist = games_dict.get(gtype, [])
                for g in glist:
                    hittade = True
                    gid = g.get("id", "")
                    tracks = ", ".join([t.get("name", "") for t in g.get("tracks", [])]) or "Svensk/Nordisk bana"
                    label_g = gtype.upper()
                    if st.button(f"🎯 {label_g} — {tracks} ({d_str})", key=f"kal_{d_str}_{gid}"):
                        st.session_state.vald_trav_datum = d_str
                        st.session_state.vald_trav_spel = label_g if label_g != "LD" else "V64"
                        st.success(f"Valt {label_g} den {d_str}! Byt till fliken '🐎 Trav & Kupongbyggare' för att bygga systemet.")
            if not hittade:
                st.info("Kunde inte hämta spelschema just nu eller inga stora streckspel listade.")
            st.markdown("</div>", unsafe_allow_html=True)

with tab_trav:
    st.markdown('<div class="card-box">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.2, 1.3])
    with c1:
        spelformer = ["V75", "V86", "GS75", "V64", "V65", "V5", "V4"]
        def_idx = spelformer.index(st.session_state.vald_trav_spel) if st.session_state.vald_trav_spel in spelformer else 0
        vald_sf = st.radio("Spelform", spelformer, index=def_idx, horizontal=True)
    with c2:
        vald_dat = st.date_input("Datum", value=datetime.strptime(st.session_state.vald_trav_datum, "%Y-%m-%d")).strftime("%Y-%m-%d")
    with c3:
        max_insats = st.number_input("Max insats (kr)", min_value=10, max_value=10000, value=250, step=25)
    with c4:
        st.write("")
        st.write("")
        kor_trav = st.button("⚙️ Bygg / Analysera igen", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    radpris_map = {"V75": 0.5, "V86": 0.25, "GS75": 1.0, "V64": 1.0, "V65": 1.0, "V5": 1.0, "V4": 2.0}
    radpris = radpris_map.get(vald_sf, 1.0)

    if kor_trav:
        kal = hamta_atg_kalender(vald_dat)
        g_list = kal.get("games", {}).get(vald_sf, [])
        if not g_list:
            st.warning(f"Ingen {vald_sf}-omgång hittades på ATG för datumet {vald_dat}. Prova ett annat datum eller välj från Tävlingskalendern.")
        else:
            gid = g_list[0].get("id")
            gdata = hamta_atg_spel(gid)
            res = bygg_trav_system(gdata, max_insats, radpris)
            if res:
                st.session_state.trav_resultat = {
                    "spelform": vald_sf,
                    "datum": vald_dat,
                    "max_insats": max_insats,
                    "data": res
                }
                st.session_state.historik.append({
                    "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Spel": f"{vald_sf} ({vald_dat})",
                    "Rader": res["rader"],
                    "Insats": res["kostnad"],
                    "Vinst": 0.0
                })

    if st.session_state.trav_resultat:
        tr = st.session_state.trav_resultat
        res = tr["data"]
        if tr["max_insats"] != max_insats and tr["spelform"] == vald_sf and tr["datum"] == vald_dat:
            kal = hamta_atg_kalender(vald_dat)
            g_list = kal.get("games", {}).get(vald_sf, [])
            if g_list:
                gdata = hamta_atg_spel(g_list[0].get("id"))
                ny_res = bygg_trav_system(gdata, max_insats, radpris)
                if ny_res:
                    res = ny_res
                    st.session_state.trav_resultat["max_insats"] = max_insats
                    st.session_state.trav_resultat["data"] = ny_res

        col_left, col_right = st.columns([2.2, 1.1])
        with col_left:
            st.markdown(rita_visuell_travkupong(res["avdelningar"], tr["spelform"]), unsafe_allow_html=True)
            st.write("")
            for avd in res["avdelningar"]:
                with st.expander(f"Avdelning {avd['avd']}: {avd['lopp_namn']} ({avd['distans']} m) — Valda: {avd['valda']}", expanded=(avd["avd"] == 1)):
                    df_avd = pd.DataFrame(avd["hastar"])[["nr", "namn", "kusk", "spel_pct", "ai_chans", "ev", "rank"]]
                    df_avd.columns = ["Nr", "Häst", "Kusk", "Spel %", "AI-chans %", "EV+", "AI-rank"]
                    st.dataframe(df_avd, use_container_width=True, hide_index=True)

        with col_right:
            st.markdown('<div class="card-box">', unsafe_allow_html=True)
            st.subheader("🧾 Spelkvitto")
            st.metric("Antal rader", f"{res['rader']} rader")
            st.metric("Total kostnad", f"{res['kostnad']:.2f} kr")
            kvitto_rader = [f"{tr['spelform']} {tr['datum']} — {res['rader']} rader ({res['kostnad']} kr)", "-" * 38]
            for avd in res["avdelningar"]:
                kvitto_rader.append(f"Avd {avd['avd']}: {', '.join(map(str, avd['valda']))}")
            kvitto_text = "\n".join(kvitto_rader)
            st.code(kvitto_text, language="text")
            st.download_button(
                "💾 Spara kupong (.txt)",
                data=kvitto_text,
                file_name=f"{tr['spelform']}_{tr['datum']}.txt",
                mime="text/plain",
                use_container_width=True
            )
            st.markdown("</div>", unsafe_allow_html=True)

with tab_fotboll:
    st.markdown('<div class="card-box">', unsafe_allow_html=True)
    fc1, fc2, fc3, fc4 = st.columns([1.4, 2.0, 2.0, 1.2])
    with fc1:
        f_prod = st.selectbox("Spelform", ["Stryktipset", "Europatipset", "Topptipset"])
    with fc2:
        draws = hamta_svs_omgangar(f_prod)
        if draws:
            draw_labels = [f"Omgång {d.get('drawNumber')} (Stopp: {d.get('regCloseTime', '')[:16].replace('T', ' ')})" for d in draws]
            vald_draw_idx = st.selectbox("Omgång", range(len(draw_labels)), format_func=lambda i: draw_labels[i])
            vald_draw = draws[vald_draw_idx]
        else:
            st.warning("Inga öppna omgångar hittades.")
            vald_draw = None
    with fc3:
        spelsatt_lista = [
            "Reducerat 192 raders (3 Hel + 6 Halv)",
            "Reducerat 96 raders (2 Hel + 5 Halv)",
            "Reducerat 144 raders (4 Hel + 4 Halv)",
            "U-system U 3-5-192",
            "U-system U 4-4-144",
            "U-system U 2-6-128",
            "R-system R 0-6-64",
            "R-system R 3-5-192",
            "R-system R 4-4-144",
            "Matematiskt system"
        ]
        vald_spelsatt = st.selectbox("Spelsätt", spelsatt_lista)
    with fc4:
        st.write("")
        st.write("")
        kor_fotboll = st.button("⚙️ Bygg system", key="btn_fotboll", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if kor_fotboll and vald_draw:
        f_res = bygg_fotboll_system(vald_draw, vald_spelsatt, f_prod)
        if f_res:
            st.session_state.fotboll_resultat = {
                "produkt": f_prod,
                "omgang": vald_draw.get("drawNumber"),
                "spelsatt": vald_spelsatt,
                "data": f_res
            }
            st.session_state.historik.append({
                "Datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Spel": f"{f_prod} Omg {vald_draw.get('drawNumber')}",
                "Rader": f_res["rader"],
                "Insats": float(f_res["kostnad"]),
                "Vinst": 0.0
            })

    if st.session_state.fotboll_resultat:
        fr = st.session_state.fotboll_resultat
        f_res = fr["data"]

        utg_matcher = [m for m in f_res["matcher"] if m["har_utg"]]
        st.markdown('<div class="card-box">', unsafe_allow_html=True)
        st.markdown(f"<h4 style='margin:0 0 8px 0;'>🎯 Tydliga Utgångar (UTG) — {fr['produkt']} Omgång {fr['omgang']} ({f_res['rader']} rader / {f_res['kostnad']} kr)</h4>", unsafe_allow_html=True)
        if utg_matcher:
            pills_html = "".join([
                f'<span class="utg-pill">Match {m["nr"]}: {m["gardering"]} → UTG: {m["utgang"]}</span>'
                for m in utg_matcher
            ])
            st.markdown(pills_html, unsafe_allow_html=True)
        else:
            st.info("Inga utgångar satta i detta system.")
        st.markdown("</div>", unsafe_allow_html=True)

        col_m, col_s = st.columns([2.3, 1.1])
        with col_m:
            st.markdown("### 📊 Kupong, UTG & Svenska Spel `Reducera Fritt`-procentsatser (%)")
            rows_df = []
            for m in f_res["matcher"]:
                utg_str = f"UTG: {m['utgang']}" if m["har_utg"] else "SPIK"
                rf_str = f"1: {m['rf_1']}%  |  X: {m['rf_x']}%  |  2: {m['rf_2']}%"
                svs_str = f"{m['s1']}% / {m['sx']}% / {m['s2']}%"
                rows_df.append({
                    "Nr": m["nr"],
                    "Match": m["match"],
                    "Tecken": m["gardering"],
                    "Utgång": utg_str,
                    "Reducera Fritt (%)": rf_str,
                    "SvS Streck %": svs_str
                })
            st.dataframe(pd.DataFrame(rows_df), use_container_width=True, hide_index=True)

        with col_s:
            st.markdown('<div class="card-box">', unsafe_allow_html=True)
            st.subheader("💾 Export & Reducering")
            st.write(f"**Antal rader:** {f_res['rader']} st")
            st.write(f"**Kostnad:** {f_res['kostnad']} kr")
            st.info("På Spela Tillsammans: Välj Systemspel -> Reducera Fritt -> skriv in antalet rader och dra reglagen enligt kolumnen 'Reducera Fritt (%)'.")
            st.download_button(
                "📥 Ladda ner Jokersystemet / Ombud (.txt)",
                data=f_res["svs_txt"],
                file_name=f"{fr['produkt']}_omg{fr['omgang']}_{f_res['rader']}rader.txt",
                mime="text/plain",
                use_container_width=True
            )
            st.markdown("</div>", unsafe_allow_html=True)

with tab_d5:
    st.markdown('<div class="card-box">', unsafe_allow_html=True)
    st.subheader("⚡ Daily 5 & Big 9 — Ladda upp skärmdump av kupongen")
    st.write("Ladda upp en skärmdump (PNG/JPG) på kupongen med streckprocent för snabb genomgång och strukturering enligt 18 357 kr-mallen (`4 × 3 × 4 × 2 × 2 = 192 rader`).")
    uppladdad_bild = st.file_uploader("Välj skärmdump på kupongen", type=["png", "jpg", "jpeg"])
    if uppladdad_bild is not None:
        st.image(uppladdad_bild, caption="Uppladdad kupongbild", use_container_width=True)
        st.success("Bilden är inläst! Klistra in eller ladda upp bilden i chatten så räknar AI ut samtliga 6 kombinationer (1Ö, 1U, XÖ, XU, 2Ö, 2U) med EV+.")
    st.markdown("</div>", unsafe_allow_html=True)

with tab_hist:
    st.subheader("📊 Mina Spel & Resultat (Automatisk bokföring)")
    if not st.session_state.historik:
        st.info("Inga byggda spel sparade ännu. Så fort du klickar på 'Bygg system' sparas spelet automatiskt här!")
    else:
        df_hist = pd.DataFrame(st.session_state.historik)
        edited_df = st.data_editor(
            df_hist,
            column_config={
                "Vinst": st.column_config.NumberColumn("Vinst (kr)", min_value=0.0, step=10.0, format="%.2f kr"),
                "Insats": st.column_config.NumberColumn("Insats (kr)", format="%.2f kr")
            },
            disabled=["Datum", "Spel", "Rader", "Insats"],
            use_container_width=True,
            hide_index=True
        )
        st.session_state.historik = edited_df.to_dict("records")

        tot_insats = edited_df["Insats"].sum()
        tot_vinst = edited_df["Vinst"].sum()
        netto = tot_vinst - tot_insats

        k1, k2, k3 = st.columns(3)
        k1.metric("Total Insats", f"{tot_insats:.2f} kr")
        k2.metric("Total Vinst", f"{tot_vinst:.2f} kr")
        k3.metric("Netto (Vinst - Insats)", f"{netto:+.2f} kr")
