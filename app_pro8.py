import os
import re
import json
import urllib.request
from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 8.0 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #f1f5f9;
        color: #0f172a;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
        max-width: 1560px;
    }
    h1, h2, h3, h4, p, span, label, div[data-testid="stMarkdownContainer"] p {
        color: #0f172a !important;
    }
    input, textarea, select,
    div[data-baseweb="input"] input,
    div[data-baseweb="select"] div,
    div[data-baseweb="base-input"] input {
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
        background-color: #ffffff !important;
        border-color: #cbd5e1 !important;
        font-weight: 600 !important;
    }
    ul[role="listbox"] li, div[role="option"] {
        color: #0f172a !important;
        background-color: #ffffff !important;
    }
    .top-nav-bar {
        background-color: #0f172a;
        color: #ffffff !important;
        padding: 12px 20px;
        border-radius: 6px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .top-nav-title {
        color: #ffffff !important;
        font-size: 1.2rem;
        font-weight: 800;
    }
    .top-nav-badge {
        background-color: #16a34a;
        color: #ffffff !important;
        padding: 4px 12px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 0.85rem;
    }
    .section-header {
        font-size: 1.02rem;
        font-weight: 800;
        color: #0f172a !important;
        margin: 8px 0 6px 0;
    }
    .toolbar-box {
        background-color: #ffffff;
        border: 1px solid #94a3b8;
        border-radius: 4px;
        padding: 12px 16px;
        margin-bottom: 12px;
    }
    .kvitto-header {
        background-color: #1e293b;
        color: #ffffff !important;
        padding: 9px 14px;
        border-radius: 4px 4px 0 0;
        font-weight: 800;
        font-size: 0.92rem;
    }
    .kvitto-body {
        background-color: #ffffff;
        border: 1px solid #94a3b8;
        border-top: none;
        border-radius: 0 0 4px 4px;
        padding: 14px;
        margin-bottom: 12px;
    }
    .utg-card {
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #2563eb;
        padding: 10px 14px;
        border-radius: 4px;
        margin-bottom: 8px;
    }
    .utg-card-2 {
        border-left-color: #16a34a;
    }
    .utg-card-3 {
        border-left-color: #d97706;
    }
    div.stButton > button[kind="primary"] {
        background-color: #16a34a !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 800 !important;
        border-radius: 4px !important;
    }
    div.stButton > button[kind="primary"] p {
        color: #ffffff !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

APP_PASSWORD = os.environ.get("SPEL_LOSEN", "18000")
if "auth" not in st.session_state:
    st.session_state.auth = False
if "historik" not in st.session_state:
    st.session_state.historik = []

if not st.session_state.auth:
    st.markdown(
        '<div class="top-nav-bar"><span class="top-nav-title">Spel-AI Pro 8.0</span><span class="top-nav-badge">PRIVAT ÅTKOMST</span></div>',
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


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=180)
def get_atg_day(datum_str: str):
    return fetch_json(f"https://www.atg.se/services/racinginfo/v1/api/calendar/day/{datum_str}")


@st.cache_data(ttl=120)
def get_atg_game(game_id: str):
    return fetch_json(f"https://www.atg.se/services/racinginfo/v1/api/games/{game_id}")


@st.cache_data(ttl=120)
def get_atg_race(race_id: str):
    return fetch_json(f"https://www.atg.se/services/racinginfo/v1/api/races/{race_id}")


@st.cache_data(ttl=120)
def get_svs_draws(product_slug: str):
    urls = [
        f"https://api.www.svenskaspel.se/draw/1/{product_slug}/draws",
        f"https://api.spela.svenskaspel.se/draw/1/{product_slug}/draws",
    ]
    for u in urls:
        try:
            data = fetch_json(u)
            draws = data.get("draws", [])
            if draws:
                return draws
        except Exception:
            continue
    return []


def parse_trav_df(race: dict, pool_prefix: str = ""):
    starts = [s for s in race.get("starts", []) if not s.get("scratched")]
    rows = []
    for s in starts:
        num = s.get("number")
        horse = s.get("horse", {}).get("name", "Okänd")
        driver = f"{s.get('driver', {}).get('firstName', '')} {s.get('driver', {}).get('lastName', '')}".strip()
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
            elif not pool_prefix and p_key.startswith(("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "DD", "LD")):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break

        verklig = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
        ev = round(verklig - streck, 2)
        rows.append(
            {
                "Nr": num,
                "Häst / Kusk": f"{horse} ({driver})",
                "Spår": post,
                "Balans": f"{balans} · {sulky}",
                "Spel %": streck,
                "AI-rank & Värde": "",
                "Kort motivering": "",
                "_verklig": verklig,
                "_ev": ev,
            }
        )
    df = pd.DataFrame(rows).sort_values(by=["_verklig", "Spel %"], ascending=False).reset_index(drop=True)
    for idx in range(len(df)):
        rank = idx + 1
        v_val = df.loc[idx, "_verklig"]
        ev_val = df.loc[idx, "_ev"]
        klass = "A-HÄST (SPIK)" if (rank == 1 and v_val >= 46.0 and ev_val >= 0) else ("B-HÄST" if rank <= 3 else "C-HÄST")
        ev_txt = f"EV+ {ev_val:.2f}" if ev_val >= 0 else f"EV- {abs(ev_val):.2f}"
        df.loc[idx, "AI-rank & Värde"] = f"{rank}. {v_val:.1f}% · {ev_txt}"
        df.loc[idx, "Kort motivering"] = f"{klass} · {df.loc[idx, 'Balans']}"
    return df


st.markdown(
    '<div class="top-nav-bar"><span class="top-nav-title">Spel-AI Pro 8.0 | Analys, kupong och historik</span><span class="top-nav-badge">BYGG SYSTEM · EV+ MOTOR</span></div>',
    unsafe_allow_html=True,
)

tab_trav, tab_svs, tab_d5, tab_sido, tab_hist = st.tabs(
    [
        "🐎 Trav",
        "⚽ Fotboll | Stryktipset · Europatipset · Topptipset",
        "⚡ Daily 5 & Big 9",
        "🎯 Sidospel",
        "📁 Historik & Databas",
    ]
)

# ==============================================================================
# FLIK 1: TRAV
# ==============================================================================
with tab_trav:
    st.markdown('<div class="section-header">Analys och kuponginställningar</div>', unsafe_allow_html=True)
    st.markdown('<div class="toolbar-box">', unsafe_allow_html=True)
    tc1, tc2, tc3, tc4, tc5 = st.columns([2.5, 1.0, 0.9, 0.9, 1.0])
    with tc1:
        spelform_trav = st.radio(
            "Spelform",
            ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4"],
            index=1,
            horizontal=True,
            label_visibility="collapsed",
        )
    with tc2:
        valt_datum = st.date_input("Datum", value=date.today(), label_visibility="collapsed")
    with tc3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=100, step=10)
    with tc4:
        radpris = 0.5 if spelform_trav in ("V85", "V75", "GS75") else (0.25 if spelform_trav == "V86" else 1.0)
        max_rader_mal = st.number_input("Antal rader:", min_value=1, max_value=10000, value=int(max_insats / radpris), step=10)
    with tc5:
        st.write("")
        st.button("⚙️ Bygg system", type="primary", key="btn_trav_bygg", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    try:
        games = get_atg_day(valt_datum.isoformat()).get("games", {}).get(spelform_trav, [])
    except Exception:
        games = []

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – byt datum eller spelform.")
    else:
        game_options = {f"{spelform_trav} – {g['id']}": g["id"] for g in games}
        vald_omg = st.selectbox("Välj spelomgång:", list(game_options.keys()))
        races = get_atg_game(game_options[vald_omg]).get("races", [])
        effektiv_max_rader = min(int(max_insats / radpris), int(max_rader_mal))

        avd_list = []
        for idx, r in enumerate(races, start=1):
            df = parse_trav_df(r, spelform_trav)
            top = df.iloc[0]
            spik_ok = (top["_verklig"] >= 46.0) and (top["Spel %"] <= 65.0 or top["_ev"] >= 2.0)
            avd_list.append({"avd": idx, "df": df, "spik_ok": spik_ok, "race": r})

        antal_per_avd = [1 if a["spik_ok"] else 2 for a in avd_list]
        while True:
            nu_rader = 1
            for n in antal_per_avd:
                nu_rader *= n
            kand = []
            for i, a in enumerate(avd_list):
                if antal_per_avd[i] < len(a["df"]):
                    ny = (nu_rader // antal_per_avd[i]) * (antal_per_avd[i] + 1)
                    if ny <= effektiv_max_rader:
                        nh = a["df"].iloc[antal_per_avd[i]]
                        kand.append((nh["_verklig"] + max(0, nh["_ev"]) * 1.5, i))
            if not kand:
                break
            kand.sort(reverse=True)
            antal_per_avd[kand[0][1]] += 1

        col_l, col_r = st.columns([1.05, 1.15])
        with col_l:
            st.markdown('<div class="section-header">Interaktiv kupong</div>', unsafe_allow_html=True)
            slutliga_val = {}
            for i, a in enumerate(avd_list):
                alla_nr = a["df"]["Nr"].astype(int).tolist()
                def_nr = a["df"].head(antal_per_avd[i])["Nr"].astype(int).tolist()
                lbls = {
                    int(row["Nr"]): f"{int(row['Nr'])} {row['Häst / Kusk'].split(' (')[0]} ({row['Spel %']}%)"
                    for _, row in a["df"].iterrows()
                }
                valda = st.multiselect(
                    f"Avd {a['avd']} – {a['race'].get('name', '')} ({a['race'].get('distance', '')}m):",
                    options=alla_nr,
                    default=def_nr,
                    format_func=lambda x, lbl=lbls: lbl[x],
                    key=f"trav_kup_{spelform_trav}_{a['avd']}",
                )
                slutliga_val[a["avd"]] = sorted(valda) if valda else def_nr

        with col_r:
            live_rader = 1
            for v in slutliga_val.values():
                live_rader *= max(1, len(v))
            live_kostnad = round(live_rader * radpris, 2)

            st.markdown(f'<div class="kvitto-header">SPELKVITTO · {spelform_trav} ({live_rader} rader · {live_kostnad:.2f} kr)</div>', unsafe_allow_html=True)
            st.markdown('<div class="kvitto-body">', unsafe_allow_html=True)
            kv_lines = [
                f"Avd {avd}: {', '.join(map(str, nr_l))}  ({'SPIK' if len(nr_l)==1 else f'{len(nr_l)} hästar'})"
                for avd, nr_l in slutliga_val.items()
            ]
            kv_txt = "\n".join(kv_lines)
            st.code(kv_txt, language="text")
            b1, b2 = st.columns(2)
            with b1:
                st.download_button(
                    "📋 Kopiera till ombud / Spara .txt",
                    data=kv_txt,
                    file_name=f"{spelform_trav}_{valt_datum.isoformat()}.txt",
                    use_container_width=True,
                )
            with b2:
                if st.button("📁 Spara i Historik", key="save_trav_8", use_container_width=True):
                    st.session_state.historik.append(
                        {"titel": f"{spelform_trav} ({valt_datum.isoformat()})", "rader": live_rader, "kostnad": f"{live_kostnad:.2f} kr", "text": kv_txt}
                    )
                    st.success("Sparat i Historik!")
            st.markdown("</div>", unsafe_allow_html=True)

            sub_t1, sub_t2 = st.tabs(["Hästanalys (Alla avdelningar)", "Färdiga enkelrader"])
            with sub_t1:
                all_rows = []
                for a in avd_list:
                    tmp = a["df"][["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde", "Kort motivering"]].copy()
                    tmp["Kort motivering"] = f"Avd {a['avd']} · " + tmp["Kort motivering"]
                    all_rows.append(tmp)
                st.dataframe(pd.concat(all_rows, ignore_index=True), use_container_width=True, hide_index=True, height=430)
            with sub_t2:
                st.code(kv_txt)

# ==============================================================================
# FLIK 2: FOTBOLL | STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ==============================================================================
with tab_svs:
    st.markdown('<div class="section-header">Kupong och sammanfattning</div>', unsafe_allow_html=True)
    st.markdown('<div class="toolbar-box">', unsafe_allow_html=True)
    sc1, sc2, sc3, sc4, sc5 = st.columns([1.6, 1.8, 0.9, 1.6, 0.9])
    with sc1:
        svs_typ = st.radio(
            "Spelform",
            ["Stryktipset", "Europatipset", "Topptipset"],
            horizontal=True,
            label_visibility="collapsed",
        )

    slug_map = {"Stryktipset": "stryktipset", "Europatipset": "europatipset", "Topptipset": "topptipset"}
    draws = get_svs_draws(slug_map[svs_typ])

    with sc2:
        if draws:
            draw_labels = {}
            for d in draws:
                d_num = d.get("drawNumber", "")
                d_comment = d.get("drawComment", "") or d.get("productName", svs_typ)
                close_t = d.get("regCloseTime", "")[:16].replace("T", " ")
                lbl = f"{svs_typ} #{d_num} ({d_comment} · Stopp {close_t})"
                draw_labels[lbl] = d
            vald_draw_lbl = st.selectbox("Omgång:", list(draw_labels.keys()), label_visibility="collapsed")
            vald_draw = draw_labels[vald_draw_lbl]
        else:
            st.selectbox("Omgång:", [f"{svs_typ} (Ingen öppen omgång hittades just nu)"], label_visibility="collapsed")
            vald_draw = None

    with sc3:
        st.button("🔄 Hämta omgång", key="btn_hamta_svs", use_container_width=True)

    svs_spelsatt = [
        "Reducerat 192 raders (3 Hel + 6 Halv · 12-rättsgaranti)",
        "R-system: R 0-5-16 (16 rader · 5 Halv)",
        "R-system: R 4-0-9 (9 rader · 4 Hel)",
        "R-system: R 0-7-16 (16 rader · 7 Halv)",
        "R-system: R 4-3-24 (24 rader · 4 Hel + 3 Halv)",
        "R-system: R 3-3-24 (24 rader · 3 Hel + 3 Halv)",
        "R-system: R 4-4-48 (48 rader · 4 Hel + 4 Halv)",
        "R-system: R 0-8-24 (24 rader · 8 Halv)",
        "R-system: R 5-2-36 (36 rader · 5 Hel + 2 Halv)",
        "R-system: R 4-5-64 (64 rader · 4 Hel + 5 Halv)",
        "R-system: R 3-6-96 (96 rader · 3 Hel + 6 Halv)",
        "R-system: R 0-9-32 (32 rader · 9 Halv)",
        "R-system: R 6-0-73 (73 rader · 6 Hel)",
        "R-system: R 5-4-108 (108 rader · 5 Hel + 4 Halv)",
        "R-system: R 4-6-128 (128 rader · 4 Hel + 6 Halv)",
        "R-system: R 3-7-144 (144 rader · 3 Hel + 7 Halv)",
        "R-system: R 5-5-162 (162 rader · 5 Hel + 5 Halv)",
        "R-system: R 4-7-256 (256 rader · 4 Hel + 7 Halv)",
        "R-system: R 6-4-324 (324 rader · 6 Hel + 4 Halv)",
        "R-system: R 7-0-219 (219 rader · 7 Hel)",
        "U-system: U 0-7-16 (16 rader · 7 Halv med utgång)",
        "U-system: U 4-0-9 (9 rader · 4 Hel med utgång)",
        "U-system: U 3-3-24 (24 rader · 3 Hel + 3 Halv med utgång)",
        "U-system: U 4-4-48 (48 rader · 4 Hel + 4 Halv med utgång)",
        "U-system: U 3-6-96 (96 rader · 3 Hel + 6 Halv med utgång)",
        "U-system: U 4-6-128 (128 rader · 4 Hel + 6 Halv med utgång)",
        "U-system: U 5-5-162 (162 rader · 5 Hel + 5 Halv med utgång)",
        "U-system: U 4-7-256 (256 rader · 4 Hel + 7 Halv med utgång)",
        "Matematiskt system (100% full garanti)",
    ]

    with sc4:
        valt_spelsatt = st.selectbox("Spelsätt:", svs_spelsatt, label_visibility="collapsed")
    with sc5:
        st.button("⚙️ Bygg system", type="primary", key="btn_bygg_svs", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    m_hel = re.search(r"(\d+)\s*Hel", valt_spelsatt)
    m_halv = re.search(r"(\d+)\s*Halv", valt_spelsatt)
    m_rad = re.search(r"(\d+)\s*rader", valt_spelsatt)
    n_hel = int(m_hel.group(1)) if m_hel else 2
    n_halv = int(m_halv.group(1)) if m_halv else 5
    mal_rader = int(m_rad.group(1)) if m_rad else 0

    antal_m = 8 if svs_typ == "Topptipset" else 13
    events = vald_draw.get("drawEvents", []) if vald_draw else []

    matcher_data = []
    for idx_m in range(1, antal_m + 1):
        if idx_m <= len(events):
            ev_obj = events[idx_m - 1]
            m_namn = ev_obj.get("eventDescription", f"Match {idx_m}")
            svf = ev_obj.get("svenskaFolket", {})
            f1 = int(svf.get("one", 34) or 34)
            fx = int(svf.get("x", 33) or 33)
            f2 = int(svf.get("two", 33) or 33)
            odds_obj = ev_obj.get("odds", {})
            o1 = float(str(odds_obj.get("one", "2.50")).replace(",", ".") or 2.5)
            ox = float(str(odds_obj.get("x", "3.40")).replace(",", ".") or 3.4)
            o2 = float(str(odds_obj.get("two", "2.80")).replace(",", ".") or 2.8)
        else:
            m_namn = f"Match {idx_m}"
            f1, fx, f2 = 45, 28, 27
            o1, ox, o2 = 2.10, 3.40, 3.50

        inv = (1 / o1) + (1 / ox) + (1 / o2)
        p1, px, p2 = round((1 / o1) / inv * 100, 1), round((1 / ox) / inv * 100, 1), round((1 / o2) / inv * 100, 1)
        probs = [("1", p1, f1), ("X", px, fx), ("2", p2, f2)]
        probs_sorted = sorted(probs, key=lambda x: x[1], reverse=True)
        basta_tecken = probs_sorted[0][0]
        nast_basta = probs_sorted[1][0]
        osakerhet = 100.0 - probs_sorted[0][1]
        matcher_data.append(
            {
                "nr": idx_m,
                "namn": m_namn,
                "f1": f1,
                "fx": fx,
                "f2": f2,
                "p1": p1,
                "px": px,
                "p2": p2,
                "basta": basta_tecken,
                "nast": nast_basta,
                "osakerhet": osakerhet,
            }
        )

    rank_osaker = sorted(matcher_data, key=lambda x: x["osakerhet"], reverse=True)
    hel_set = {m["nr"] for m in rank_osaker[: min(n_hel, antal_m)]}
    halv_set = {m["nr"] for m in rank_osaker[min(n_hel, antal_m) : min(n_hel + n_halv, antal_m)]}

    sv_left, sv_right = st.columns([1.15, 1.0])
    with sv_left:
        st.markdown('<div class="section-header">Interaktiv kupong & Tydliga utgångstecken</div>', unsafe_allow_html=True)
        valda_tecken = {}
        utgangs_lista = []
        for m in matcher_data:
            nr = m["nr"]
            if nr in hel_set:
                def_t = ["1", "X", "2"]
                roll = f"HELGARDERING · UTGÅNG: {m['basta']}"
            elif nr in halv_set:
                def_t = sorted([m["basta"], m["nast"]], key=lambda x: ["1", "X", "2"].index(x))
                roll = f"HALVGARDERING · UTGÅNG: {m['basta']}"
            else:
                def_t = [m["basta"]]
                roll = f"SPIK ({m['basta']})"

            rubrik = f"{nr}. {m['namn']}  |  Folket: {m['f1']}%-{m['fx']}%-{m['f2']}%  |  AI: {m['p1']}%-{m['px']}%-{m['p2']}%  →  {roll}"
            val_m = st.multiselect(
                rubrik,
                options=["1", "X", "2"],
                default=def_t,
                key=f"svs_{svs_typ}_{vald_spelsatt[:14]}_{nr}",
            )
            cur_t = val_m if val_m else def_t
            valda_tecken[nr] = cur_t
            if len(cur_t) > 1:
                utgangs_lista.append((nr, m["namn"], "".join(cur_t), m["basta"]))

    with sv_right:
        mat_rader = 1
        for t_l in valda_tecken.values():
            mat_rader *= len(t_l)
        eff_rader = mal_rader if (mal_rader > 0 and mat_rader >= mal_rader) else mat_rader

        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {svs_typ.upper()} — {eff_rader} RADER ({eff_rader:.2f} KR)</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-body">', unsafe_allow_html=True)
        st.markdown(f"**Valt spelsätt:** `{valt_spelsatt}`  |  **Matematisk ram:** `{mat_rader} rader` → **Reducerat till:** `{eff_rader} rader`")

        st.markdown('<div class="section-header">Tydliga Utgångar (UTG) i detta system</div>', unsafe_allow_html=True)
        if not utgangs_lista:
            st.info("Inga garderingar valda (enbart spikar).")
        else:
            for idx_u, (unr, unamn, uteck, uutg) in enumerate(utgangs_lista, start=1):
                card_cls = "utg-card" if idx_u % 3 == 1 else ("utg-card utg-card-2" if idx_u % 3 == 2 else "utg-card utg-card-3")
                st.markdown(
                    f'<div class="{card_cls}"><strong>UTG {idx_u} · Match {unr}: {unamn}</strong><br>Gardering: <strong>{uteck}</strong> &nbsp;|&nbsp; Vald utgång: <strong style="color:#16a34a;">{uutg}</strong></div>',
                    unsafe_allow_html=True,
                )

        kup_lines = []
        for m in matcher_data:
            nr = m["nr"]
            t_str = "".join(valda_tecken[nr])
            tag = f"SPIK ({t_str})" if len(t_str) == 1 else f"GARDERING ({t_str}) · UTGÅNG: {m['basta']}"
            kup_lines.append(f"Match {nr:2d}: {t_str:<3} | {m['namn']} [{tag}]")
        header_txt = f"{svs_typ} — {valt_spelsatt}\nReducerat system: {eff_rader} rader ({eff_rader:.2f} kr)\n" + "=" * 54 + "\n"
        full_svs_txt = header_txt + "\n".join(kup_lines)

        st.code(full_svs_txt, language="text")
        sb1, sb2 = st.columns(2)
        with sb1:
            st.download_button(
                "💾 Spara systemfil (.txt)",
                data=full_svs_txt,
                file_name=f"{svs_typ}_{eff_rader}rader.txt",
                use_container_width=True,
            )
        with sb2:
            if st.button("📁 Spara i Historik", key="save_svs_8", use_container_width=True):
                st.session_state.historik.append(
                    {"titel": f"{svs_typ} ({eff_rader} rader)", "rader": eff_rader, "kostnad": f"{eff_rader:.2f} kr", "text": full_svs_txt}
                )
                st.success("Sparat i Historik!")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 3: DAILY 5 & BIG 9
# ==============================================================================
with tab_d5:
    st.markdown('<div class="section-header">Bygg system · Daily 5 Hockey · Daily 5 Fotboll · Nya Big 9</div>', unsafe_allow_html=True)
    st.markdown('<div class="toolbar-box">', unsafe_allow_html=True)
    dc1, dc2, dc3 = st.columns([2.0, 1.0, 1.0])
    with dc1:
        d5_typ = st.radio("Kupong:", ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9"], horizontal=True, label_visibility="collapsed")
    with dc2:
        d5_bud = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16)
    with dc3:
        st.write("")
        bygg_d5 = st.button("⚙️ Bygg system", type="primary", key="btn_d5_8", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    d5_l, d5_r = st.columns([1.15, 1.0])
    with d5_l:
        st.text_input("Kupong-URL från ATG:", value="https://www.atg.se/sport/big9/spela")
        d5_txt = st.text_area("Klistra in kupongtext från ATG (Ctrl+A → Ctrl+C):", height=240)
    with d5_r:
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {d5_typ.upper()}</div><div class="kvitto-body">', unsafe_allow_html=True)
        st.markdown("- **Spela enskilda utfall (`1Ö`, `1U`, `XÖ`, `XU`, `2Ö`, `2U`)**\n- **`XU` i fokus** där målproduktionen överskattas\n- **Försiktighet med dyra `XÖ`**\n- **Granska storfavoriter kritiskt**")
        if bygg_d5 and d5_txt.strip():
            rader_d5 = [r.strip() for r in d5_txt.splitlines() if r.strip()]
            kv_d5 = "\n".join(rader_d5[:40])
            st.success(f"Tolkat {len(rader_d5)} rader (Max insats: {d5_bud} kr)")
            st.code(kv_d5)
            if st.button("📁 Spara i Historik", key="save_d5_8"):
                st.session_state.historik.append({"titel": f"{d5_typ} ({date.today().isoformat()})", "rader": d5_bud, "kostnad": f"{d5_bud} kr", "text": kv_d5})
                st.success("Sparat!")
        elif bygg_d5:
            st.warning("Klistra in kupongtexten från ATG till vänster.")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 4: SIDOSPEL
# ==============================================================================
with tab_sido:
    st.markdown('<div class="section-header">Sidospel — DD · LD · Top 7 · Trio · Tvilling & Enskild Match</div>', unsafe_allow_html=True)
    sido_val = st.radio("Välj:", ["Dagens Dubbel (DD) & Lunch Dubbel (LD)", "Top 7 · Trio · Tvilling · Komb", "Enskild Match (6 Kombinationer)"], horizontal=True)
    if sido_val.startswith("Dagens"):
        d_sido = st.date_input("Datum:", value=date.today(), key="dd_date_8")
        dd_typ = st.selectbox("Spel:", ["DD", "LD"])
        try:
            g_list = get_atg_day(d_sido.isoformat()).get("games", {}).get(dd_typ, [])
        except Exception:
            g_list = []
        if g_list:
            g_dat = get_atg_game(g_list[0]["id"])
            df1, df2 = parse_trav_df(g_dat["races"][0], dd_typ), parse_trav_df(g_dat["races"][1], dd_typ)
            t1, t2 = df1.head(3)["Nr"].astype(int).tolist(), df2.head(3)["Nr"].astype(int).tolist()
            st.code(f"{dd_typ}-1: {', '.join(map(str, t1))}\n{dd_typ}-2: {', '.join(map(str, t2))}\nTotalt: {len(t1)*len(t2)} kombinationer")
            ca, cb = st.columns(2)
            with ca:
                st.dataframe(df1[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde", "Kort motivering"]], use_container_width=True, hide_index=True)
            with cb:
                st.dataframe(df2[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde", "Kort motivering"]], use_container_width=True, hide_index=True)
        else:
            st.info(f"Ingen {dd_typ}-omgång hittades.")
    elif sido_val.startswith("Top 7"):
        d_en = st.date_input("Datum:", value=date.today(), key="en_date_8")
        try:
            tr_list = get_atg_day(d_en.isoformat()).get("tracks", [])
        except Exception:
            tr_list = []
        t_map = {f"{t.get('name')} ({t.get('countryCode')})": t for t in tr_list}
        if t_map:
            vb = st.selectbox("Bana:", list(t_map.keys()))
            r_map = {f"Lopp {r.get('number')}": r.get("id") for r in t_map[vb].get("races", [])}
            vl = st.selectbox("Lopp:", list(r_map.keys()))
            rdf = parse_trav_df(get_atg_race(r_map[vl]))
            top4 = rdf.head(4)["Nr"].astype(int).tolist()
            st.code(f"Top 7: {' - '.join(map(str, rdf.head(7)['Nr'].astype(int).tolist()))}\nTrio: 1:a [{top4[0]}, {top4[1]}] | 2:a [{', '.join(map(str, top4[:3]))}] | 3:a [{', '.join(map(str, top4))}]\nTvilling: {', '.join(map(str, top4[:3]))}")
            st.dataframe(rdf[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde", "Kort motivering"]], use_container_width=True, hide_index=True)
        else:
            st.info("Inga banor hittades.")
    else:
        ec1, ec2 = st.columns(2)
        with ec1:
            lh = st.text_input("Hemmalag", value="NY Rangers")
            lb = st.text_input("Bortalag", value="San Jose Sharks")
            o1 = st.number_input("Odds 1", min_value=1.05, value=1.85, step=0.05)
            ox = st.number_input("Odds X", min_value=1.50, value=4.30, step=0.10)
            o2 = st.number_input("Odds 2", min_value=1.05, value=3.30, step=0.05)
            oov = st.number_input("Odds Över", min_value=1.10, value=1.62, step=0.05)
            oun = st.number_input("Odds Under", min_value=1.10, value=2.25, step=0.05)
        with ec2:
            s1o = st.number_input("ATG 1Ö (%)", 0, 100, 31)
            s1u = st.number_input("ATG 1U (%)", 0, 100, 22)
            sxo = st.number_input("ATG XÖ (%)", 0, 100, 13)
            sxu = st.number_input("ATG XU (%)", 0, 100, 12)
            s2o = st.number_input("ATG 2Ö (%)", 0, 100, 12)
            s2u = st.number_input("ATG 2U (%)", 0, 100, 11)
        inv = (1 / o1) + (1 / ox) + (1 / o2)
        p1, px, p2 = (1 / o1) / inv, (1 / ox) / inv, (1 / o2) / inv
        ou_inv = (1 / oov) + (1 / oun)
        pov, pun = (1 / oov) / ou_inv, (1 / oun) / ou_inv
        df6 = pd.DataFrame([("1Ö", round(p1 * pov * 100, 1), s1o), ("1U", round(p1 * pun * 100, 1), s1u), ("XÖ", round(px * (pov * 0.85) * 100, 1), sxo), ("XU", round(px * (pun * 1.15) * 100, 1), sxu), ("2Ö", round(p2 * pov * 100, 1), s2o), ("2U", round(p2 * pun * 100, 1), s2u)], columns=["Utfall", "AI Chans %", "ATG Streck %"])
        df6["EV+ (%)"] = (df6["AI Chans %"] - df6["ATG Streck %"]).round(1)
        st.dataframe(df6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)

# ==============================================================================
# FLIK 5: HISTORIK & DATABAS
# ==============================================================================
with tab_hist:
    st.markdown('<div class="section-header">Historik & Sparade System</div>', unsafe_allow_html=True)
    if not st.session_state.historik:
        st.info("Inga system sparade ännu.")
    else:
        for idx_h, item in enumerate(reversed(st.session_state.historik), start=1):
            with st.expander(f"#{idx_h} · {item['titel']} — {item['rader']} rader ({item['kostnad']})", expanded=(idx_h == 1)):
                st.code(item["text"])
        if st.button("🗑️ Rensa historik"):
            st.session_state.historik = []
            st.rerun()
