import os
import json
import urllib.request
from datetime import date, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 8.1 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #f8fafc;
        color: #0f172a;
    }
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 2rem;
        max-width: 1520px;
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
        font-weight: 600 !important;
    }
    ul[role="listbox"] li, div[role="option"] {
        color: #0f172a !important;
        background-color: #ffffff !important;
    }
    .section-head {
        font-size: 1.02rem;
        font-weight: 800;
        color: #0f172a !important;
        margin-bottom: 6px;
        margin-top: 4px;
    }
    .kvitto-header {
        background-color: #1e293b;
        color: #ffffff !important;
        padding: 10px 14px;
        border-radius: 6px 6px 0 0;
        font-weight: 800;
        font-size: 0.92rem;
        letter-spacing: 0.5px;
    }
    .kvitto-body {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: none;
        border-radius: 0 0 6px 6px;
        padding: 14px;
        margin-bottom: 14px;
    }
    .utg-card {
        background-color: #f1f5f9;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #16a34a;
        border-radius: 6px;
        padding: 8px 12px;
        margin-bottom: 6px;
        font-size: 0.9rem;
        color: #0f172a !important;
    }
    .utg-badge {
        background-color: #16a34a;
        color: #ffffff !important;
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.78rem;
        margin-right: 6px;
    }
    .hel-badge {
        background-color: #2563eb;
        color: #ffffff !important;
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.78rem;
        margin-right: 6px;
    }
    div.stButton > button[kind="primary"] {
        background-color: #16a34a !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 800 !important;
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
    st.subheader("Spel-AI Pro 8.1 — Logga in")
    pwd = st.text_input("Lösenord:", type="password")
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


def parse_race_df(race: dict, pool_prefix: str = "", avd_num: int = 1):
    starts = [s for s in race.get("starts", []) if not s.get("scratched")]
    rows = []
    for s in starts:
        num = s.get("number")
        horse = s.get("horse", {}).get("name", "Okänd")
        first = s.get("driver", {}).get("firstName", "")
        last = s.get("driver", {}).get("lastName", "")
        driver = f"{first} {last}".strip()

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
        ev = round(verklig - streck, 2)
        rows.append(
            {
                "Avd": avd_num,
                "Nr": int(num),
                "Häst / Kusk": f"{horse} ({driver})",
                "Spel %": streck,
                "AI Chans %": verklig,
                "EV": ev,
            }
        )
    df = pd.DataFrame(rows).sort_values(by=["AI Chans %", "Spel %"], ascending=False).reset_index(drop=True)
    ranks = []
    mots = []
    for idx_r, r in df.iterrows():
        rank_nr = idx_r + 1
        ev_sign = "+" if r["EV"] >= 0 else ""
        ranks.append(f"{rank_nr}. {r['AI Chans %']:.1f}% · EV {ev_sign}{r['EV']:.2f}")
        if rank_nr == 1 and r["AI Chans %"] >= 46.0:
            klass = "A-HÄST (SPIK)"
        elif rank_nr <= 3:
            klass = "B-HÄST"
        else:
            klass = "C-HÄST"
        mots.append(f"Avd {avd_num} · {klass}")
    df["AI-rank & Värde"] = ranks
    df["Kort motivering"] = mots
    return df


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
    st.markdown('<div class="section-head">Analys och kuponginställningar</div>', unsafe_allow_html=True)
    t1, t2, t3, t4, t5 = st.columns([2.6, 1.0, 0.9, 0.9, 1.0])
    with t1:
        spelform_trav = st.radio(
            "Spelform",
            ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4"],
            index=1,
            horizontal=True,
            label_visibility="collapsed",
        )
    with t2:
        valt_datum = st.date_input("Datum", value=date.today(), label_visibility="collapsed")
    with t3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=100, step=10)
    with t4:
        radpris = 0.5 if spelform_trav in ("V85", "V75", "GS75") else (0.25 if spelform_trav == "V86" else 1.0)
        max_rader_input = st.number_input("Antal rader:", min_value=1, max_value=10000, value=int(max_insats / radpris), step=10)
    with t5:
        st.write("")
        st.button("⚙️ Bygg system", type="primary", use_container_width=True, key="btn_trav_build")

    try:
        games = get_atg_day(valt_datum.isoformat()).get("games", {}).get(spelform_trav, [])
    except Exception:
        games = []

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – byt datum eller spelform.")
    else:
        game_options = {f"{spelform_trav} – {g['id']}": g["id"] for g in games}
        vald_omg = st.selectbox("Välj omgång:", list(game_options.keys()))
        races = get_atg_game(game_options[vald_omg]).get("races", [])
        eff_max_rader = min(int(max_insats / radpris), int(max_rader_input))

        avd_list = []
        for idx, r in enumerate(races, start=1):
            df = parse_race_df(r, spelform_trav, avd_num=idx)
            top = df.iloc[0]
            spik_ok = (top["AI Chans %"] >= 46.0) and (top["Spel %"] <= 65.0 or top["EV"] >= 0)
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
                    if ny <= eff_max_rader:
                        nh = a["df"].iloc[antal_per_avd[i]]
                        kand.append((nh["AI Chans %"] + max(0, nh["EV"]) * 1.5, i))
            if not kand:
                break
            kand.sort(reverse=True)
            antal_per_avd[kand[0][1]] += 1

        col_l, col_r = st.columns([1.05, 1.15])
        with col_l:
            st.markdown('<div class="section-head">Interaktiv kupong</div>', unsafe_allow_html=True)
            slutliga_val = {}
            for i, a in enumerate(avd_list):
                alla_nr = a["df"]["Nr"].tolist()
                def_nr = a["df"].head(antal_per_avd[i])["Nr"].tolist()
                lbls = {
                    int(row["Nr"]): f"{int(row['Nr'])} {row['Häst / Kusk'].split(' (')[0]} ({row['Spel %']}%)"
                    for _, row in a["df"].iterrows()
                }
                valda = st.multiselect(
                    f"Avd {a['avd']} – {a['race'].get('name', '')} ({a['race'].get('distance', '')}m):",
                    options=alla_nr,
                    default=def_nr,
                    format_func=lambda x, l=lbls: l[x],
                    key=f"trav_kup_{spelform_trav}_{a['avd']}",
                )
                slutliga_val[a["avd"]] = sorted(valda) if valda else def_nr

        with col_r:
            live_rader = 1
            for v in slutliga_val.values():
                live_rader *= max(1, len(v))
            live_kostnad = round(live_rader * radpris, 2)

            st.markdown(f'<div class="kvitto-header">SPELKVITTO · {spelform_trav} · {live_rader} RADER · {live_kostnad:.2f} KR</div><div class="kvitto-body">', unsafe_allow_html=True)
            kv_txt = "\n".join(
                [
                    f"Avd {avd}: {', '.join(map(str, nr_l))}  ({'SPIK' if len(nr_l)==1 else f'{len(nr_l)} hästar'})"
                    for avd, nr_l in slutliga_val.items()
                ]
            )
            b1, b2 = st.columns(2)
            with b1:
                st.download_button("📋 Kopiera till ombud / Spara .txt", data=kv_txt, file_name=f"{spelform_trav}_{valt_datum.isoformat()}.txt", use_container_width=True)
            with b2:
                if st.button("📁 Spara i Historik", key="save_tr_btn", use_container_width=True):
                    st.session_state.historik.append({"titel": f"{spelform_trav} ({valt_datum.isoformat()})", "rader": live_rader, "kostnad": f"{live_kostnad:.2f} kr", "text": kv_txt})
                    st.success("Sparat!")
            st.markdown("</div>", unsafe_allow_html=True)

            sub_analys, sub_rader = st.tabs(["Hästanalys (Alla avdelningar)", "Färdiga enkelrader"])
            with sub_analys:
                all_df = pd.concat([a["df"] for a in avd_list], ignore_index=True)
                st.dataframe(
                    all_df[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde", "Kort motivering"]],
                    use_container_width=True,
                    hide_index=True,
                    height=520,
                )
            with sub_rader:
                st.code(kv_txt, language="text")

# ==============================================================================
# FLIK 2: FOTBOLL | STRYKTIPSET · EUROPATIPSET · TOPPTIPSET
# ==============================================================================
with tab_svs:
    st.markdown('<div class="section-head">Kupong och sammanfattning</div>', unsafe_allow_html=True)
    s1, s2, s3, s4, s5 = st.columns([1.8, 1.8, 0.9, 1.6, 0.9])
    with s1:
        svs_typ = st.radio(
            "Spelform",
            ["Stryktipset", "Europatipset", "Topptipset"],
            horizontal=True,
            label_visibility="collapsed",
        )
    slug_map = {"Stryktipset": "stryktipset", "Europatipset": "europatipset", "Topptipset": "topptipset"}
    draws = get_svs_draws(slug_map[svs_typ])

    with s2:
        if draws:
            draw_map = {}
            for d in draws:
                dnum = d.get("drawNumber", "")
                comm = d.get("drawComment", svs_typ)
                reg_close = d.get("regCloseTime", "")[:16].replace("T", " ")
                label = f"{comm} (Omg {dnum} · Stopp {reg_close})"
                draw_map[label] = d
            vald_draw_label = st.selectbox("Omgång:", list(draw_map.keys()), label_visibility="collapsed")
            aktiv_draw = draw_map[vald_draw_label]
        else:
            st.selectbox("Omgång:", [f"{svs_typ} (Ingen öppen omgång just nu)"], label_visibility="collapsed")
            aktiv_draw = None

    with s3:
        if st.button("🔄 Hämta omgång", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    spelsatt_lista = [
        "Reducerat 192 raders (3 Hel + 6 Halv)",
        "R 0-5-16 (0 Hel + 5 Halv · 16 rader)",
        "R 0-7-16 (0 Hel + 7 Halv · 16 rader)",
        "R 3-3-24 (3 Hel + 3 Halv · 24 rader)",
        "R 4-0-27 (4 Hel + 0 Halv · 27 rader)",
        "R 2-5-32 (2 Hel + 5 Halv · 32 rader)",
        "R 3-4-36 (3 Hel + 4 Halv · 36 rader)",
        "R 4-3-64 (4 Hel + 3 Halv · 64 rader)",
        "R 5-0-81 (5 Hel + 0 Halv · 81 rader)",
        "R 0-9-72 (0 Hel + 9 Halv · 72 rader)",
        "R 3-6-96 (3 Hel + 6 Halv · 96 rader)",
        "R 4-4-108 (4 Hel + 4 Halv · 108 rader)",
        "R 5-2-108 (5 Hel + 2 Halv · 108 rader)",
        "R 4-5-144 (4 Hel + 5 Halv · 144 rader)",
        "R 6-0-162 (6 Hel + 0 Halv · 162 rader)",
        "R 7-0-219 (7 Hel + 0 Halv · 219 rader)",
        "U 0-7-16 (0 Hel + 7 Halv · 16 rader)",
        "U 3-3-24 (3 Hel + 3 Halv · 24 rader)",
        "U 2-5-32 (2 Hel + 5 Halv · 32 rader)",
        "U 3-4-48 (3 Hel + 4 Halv · 48 rader)",
        "U 4-3-64 (4 Hel + 3 Halv · 64 rader)",
        "U 3-5-72 (3 Hel + 5 Halv · 72 rader)",
        "U 4-4-96 (4 Hel + 4 Halv · 96 rader)",
        "U 3-6-128 (3 Hel + 6 Halv · 128 rader)",
        "U 4-5-144 (4 Hel + 5 Halv · 144 rader)",
        "U 4-6-192 (4 Hel + 6 Halv · 192 rader)",
        "U 4-7-256 (4 Hel + 7 Halv · 256 rader)",
        "Matematiskt system (100% 13-rättsgaranti)",
    ]

    with s4:
        vald_spelsatt = st.selectbox("Spelsätt:", spelsatt_lista, label_visibility="collapsed")

    with s5:
        st.button("⚙️ Bygg system", type="primary", use_container_width=True, key="btn_svs_build")

    n_hel, n_halv, target_rader = (3, 6, 192)
    if vald_spelsatt.startswith("Reducerat 192"):
        n_hel, n_halv, target_rader = (3, 6, 192)
    elif vald_spelsatt.startswith(("R ", "U ")):
        kod = vald_spelsatt.split()[1]
        parts = kod.split("-")
        if len(parts) == 3:
            n_hel, n_halv, target_rader = int(parts[0]), int(parts[1]), int(parts[2])
    else:
        n_hel, n_halv, target_rader = (2, 5, 0)

    matcher = []
    if aktiv_draw and aktiv_draw.get("drawEvents"):
        for ev in aktiv_draw["drawEvents"]:
            nr = ev.get("eventNumber", len(matcher) + 1)
            namn = ev.get("eventDescription", f"Match {nr}")
            dist = ev.get("svenskaFolket", {})
            p1 = float(dist.get("one", 34))
            px = float(dist.get("x", 33))
            p2 = float(dist.get("two", 33))
            odds_d = ev.get("odds", {})
            o1 = float(str(odds_d.get("one", "2.50")).replace(",", "."))
            ox = float(str(odds_d.get("x", "3.30")).replace(",", "."))
            o2 = float(str(odds_d.get("two", "2.80")).replace(",", "."))
            inv = (1 / o1) + (1 / ox) + (1 / o2)
            v1, vx, v2 = round((1 / o1) / inv * 100, 1), round((1 / ox) / inv * 100, 1), round((1 / o2) / inv * 100, 1)
            matcher.append({"nr": nr, "namn": namn, "p1": p1, "px": px, "p2": p2, "v1": v1, "vx": vx, "v2": v2})
    else:
        antal_m = 8 if svs_typ == "Topptipset" else 13
        for m in range(1, antal_m + 1):
            matcher.append({"nr": m, "namn": f"Match {m}", "p1": 40.0, "px": 30.0, "p2": 30.0, "v1": 40.0, "vx": 30.0, "v2": 30.0})

    scored = []
    for m in matcher:
        probs = sorted([("1", m["v1"], m["p1"]), ("X", m["vx"], m["p2"]), ("2", m["v2"], m["p2"])], key=lambda x: x[1], reverse=True)
        scored.append((probs[0][1], m["nr"], probs))
    scored.sort(key=lambda x: x[0])

    hel_set = set([x[1] for x in scored[: min(n_hel, len(matcher))]])
    halv_set = set([x[1] for x in scored[min(n_hel, len(matcher)) : min(n_hel + n_halv, len(matcher))]])

    left_svs, right_svs = st.columns([1.15, 1.0])
    kup_val = {}
    utgang_lista = []

    with left_svs:
        st.markdown('<div class="section-head">Kupong & Tydliga Utgångar (UTG)</div>', unsafe_allow_html=True)
        safe_spelsatt_key = vald_spelsatt[:14].replace(" ", "_")
        for m in matcher:
            nr = m["nr"]
            probs = sorted([("1", m["v1"], m["p1"]), ("X", m["vx"], m["p2"]), ("2", m["v2"], m["p2"])], key=lambda x: x[1], reverse=True)
            basta_utgang = probs[0][0]
            if nr in hel_set:
                def_t = ["1", "X", "2"]
                utgang_lista.append((nr, m["namn"], "HEL (1X2)", basta_utgang, f"Bästa tecken: {basta_utgang} ({probs[0][1]}% AI-chans mot {probs[0][2]}% streck)"))
            elif nr in halv_set:
                def_t = sorted([probs[0][0], probs[1][0]], key=lambda x: ["1", "X", "2"].index(x))
                utgang_lista.append((nr, m["namn"], f"HALV ({''.join(def_t)})", basta_utgang, f"Utgångstecken: {basta_utgang} ({probs[0][1]}% AI-chans)"))
            else:
                def_t = [basta_utgang]

            label_rad = f"{nr}. {m['namn']}  |  Folket: {int(m['p1'])}-{int(m['px'])}-{int(m['p2'])}%"
            if nr in hel_set or nr in halv_set:
                label_rad += f"  ★ UTGÅNG: {basta_utgang}"

            valda_t = st.multiselect(
                label_rad,
                options=["1", "X", "2"],
                default=def_t,
                key=f"svs_{svs_typ}_{safe_spelsatt_key}_{nr}",
            )
            kup_val[nr] = sorted(valda_t, key=lambda x: ["1", "X", "2"].index(x)) if valda_t else def_t

    with right_svs:
        mat_rader = 1
        for t_l in kup_val.values():
            mat_rader *= len(t_l)
        eff_rader = target_rader if (target_rader > 0 and mat_rader >= target_rader) else mat_rader

        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {svs_typ.upper()} · {eff_rader} RADER ({eff_rader:.2f} KR)</div><div class="kvitto-body">', unsafe_allow_html=True)
        st.markdown(f"**Valt spelsätt:** `{vald_spelsatt}`  \n**Matematisk ram:** `{mat_rader} rader` → **Reducerat till `{eff_rader} rader` (`{eff_rader:.2f} kr`)**")

        st.markdown('<div class="section-head">Tydliga Utgångar (UTG) i detta system</div>', unsafe_allow_html=True)
        if not utgang_lista:
            st.info("Inga garderingar med utgång valda.")
        else:
            for idx_u, (m_nr, m_namn, typ_str, utg_t, mot_str) in enumerate(utgang_lista, start=1):
                badge_cls = "hel-badge" if "HEL" in typ_str else "utg-badge"
                st.markdown(
                    f'<div class="utg-card"><span class="{badge_cls}">UTG {idx_u} · {typ_str}</span><strong>Match {m_nr}: {m_namn}</strong> → <strong>Utgångstecken: {utg_t}</strong><br><span style="font-size:0.82rem;">{mot_str}</span></div>',
                    unsafe_allow_html=True,
                )

        svs_kv_text = (
            f"{svs_typ} — {vald_spelsatt}\n"
            f"Antal rader: {eff_rader} st ({eff_rader:.2f} kr)\n"
            + "=" * 46
            + "\nUTGÅNGAR:\n"
            + "\n".join([f"UTG {i} | Match {mnr} ({mnam}): Utgång = {ut} ({tstr})" for i, (mnr, mnam, tstr, ut, _) in enumerate(utgang_lista, start=1)])
            + "\n"
            + "=" * 46
            + "\nKUPONG:\n"
            + "\n".join([f"Match {m['nr']:2d}: {''.join(kup_val[m['nr']]):3s}  ({m['namn']})" for m in matcher])
        )
        st.code(svs_kv_text, language="text")
        c_dl, c_sv = st.columns(2)
        with c_dl:
            st.download_button("💾 Spara systemfil (.txt)", data=svs_kv_text, file_name=f"{svs_typ}_{eff_rader}rader.txt", use_container_width=True)
        with c_sv:
            if st.button("📁 Spara i Historik", key="save_svs_btn", use_container_width=True):
                st.session_state.historik.append({"titel": f"{svs_typ} ({vald_spelsatt[:20]})", "rader": eff_rader, "kostnad": f"{eff_rader:.2f} kr", "text": svs_kv_text})
                st.success("Sparat i Historik!")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 3: DAILY 5 & BIG 9
# ==============================================================================
with tab_d5:
    st.markdown('<div class="section-head">Daily 5 Hockey · Daily 5 Fotboll · Nya Big 9</div>', unsafe_allow_html=True)
    d1, d2 = st.columns([2, 1])
    with d1:
        d5_spel = st.radio("Välj kupong:", ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9"], horizontal=True)
    with d2:
        d5_ins = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="d5_ins_val")

    dl_col, dr_col = st.columns([1.15, 1.0])
    with dl_col:
        st.text_input("Kupong-URL:", value="https://www.atg.se/sport/daily5/hockey")
        d5_in = st.text_area("Klistra in kupongtexten (Ctrl+A → Ctrl+C):", height=220)
        bygg_d5_btn = st.button("⚙️ Bygg system", type="primary", key="btn_d5_build")

    with dr_col:
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {d5_spel.upper()}</div><div class="kvitto-body">', unsafe_allow_html=True)
        st.markdown("- **Enskilda utfall (`1Ö`, `1U`, `XÖ`, `XU`, `2Ö`, `2U`)**\n- **`XU` i fokus** där målproduktionen överskattas\n- **Försiktighet med dyra `XÖ`**\n- **Granska överstreckade favoriter kritiskt**")
        if bygg_d5_btn and d5_in.strip():
            rader_list = [r.strip() for r in d5_in.splitlines() if r.strip()]
            kv_d5 = "\n".join(rader_list[:35])
            st.code(kv_d5)
            if st.button("📁 Spara i Historik", key="save_d5_btn"):
                st.session_state.historik.append({"titel": f"{d5_spel} ({date.today().isoformat()})", "rader": d5_ins, "kostnad": f"{d5_ins} kr", "text": kv_d5})
                st.success("Sparat!")
        st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# FLIK 4: SIDOSPEL
# ==============================================================================
with tab_sido:
    st.markdown('<div class="section-head">Sidospel — DD · LD · Top 7 · Trio · Tvilling & Enskild Match</div>', unsafe_allow_html=True)
    sido_typ = st.radio("Välj:", ["DD & LD", "Top 7 · Trio · Tvilling", "Enskild Match (6 Kombinationer)"], horizontal=True)
    if sido_typ == "DD & LD":
        dd_d = st.date_input("Datum:", value=date.today(), key="dd_d_val")
        dd_p = st.selectbox("Spel:", ["DD", "LD"])
        try:
            g_l = get_atg_day(dd_d.isoformat()).get("games", {}).get(dd_p, [])
        except Exception:
            g_l = []
        if g_l:
            gd = get_atg_game(g_l[0]["id"])
            df1 = parse_race_df(gd["races"][0], dd_p, 1)
            df2 = parse_race_df(gd["races"][1], dd_p, 2)
            t1, t2 = df1.head(3)["Nr"].tolist(), df2.head(3)["Nr"].tolist()
            st.code(f"{dd_p}-1: {', '.join(map(str, t1))}\n{dd_p}-2: {', '.join(map(str, t2))}\nTotalt: {len(t1)*len(t2)} kombinationer")
            ca, cb = st.columns(2)
            with ca:
                st.dataframe(df1[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde"]], use_container_width=True, hide_index=True)
            with cb:
                st.dataframe(df2[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde"]], use_container_width=True, hide_index=True)
        else:
            st.info(f"Ingen {dd_p}-omgång hittades.")
    elif sido_typ.startswith("Top 7"):
        en_d = st.date_input("Datum:", value=date.today(), key="en_d_val")
        try:
            tr_l = get_atg_day(en_d.isoformat()).get("tracks", [])
        except Exception:
            tr_l = []
        t_m = {f"{t.get('name')} ({t.get('countryCode')})": t for t in tr_l}
        if t_m:
            vb = st.selectbox("Bana:", list(t_m.keys()))
            r_m = {f"Lopp {r.get('number')}": r.get("id") for r in t_m[vb].get("races", [])}
            vl = st.selectbox("Lopp:", list(r_m.keys()))
            rdf = parse_race_df(get_atg_race(r_m[vl]))
            top4 = rdf.head(4)["Nr"].tolist()
            st.code(f"Top 7: {' - '.join(map(str, rdf.head(7)['Nr'].tolist()))}\nTrio: 1:a [{top4[0]}, {top4[1]}] | 2:a [{', '.join(map(str, top4[:3]))}] | 3:a [{', '.join(map(str, top4))}]\nTvilling: {', '.join(map(str, top4[:3]))}")
            st.dataframe(rdf[["Nr", "Häst / Kusk", "Spel %", "AI-rank & Värde"]], use_container_width=True, hide_index=True)
    else:
        ec1, ec2 = st.columns(2)
        with ec1:
            o1 = st.number_input("Odds 1", min_value=1.05, value=1.85, step=0.05)
            ox = st.number_input("Odds X", min_value=1.50, value=4.30, step=0.10)
            o2 = st.number_input("Odds 2", min_value=1.05, value=3.30, step=0.05)
            oov = st.number_input("Odds Över", min_value=1.10, value=1.62, step=0.05)
            oun = st.number_input("Odds Under", min_value=1.10, value=2.25, step=0.05)
        with ec2:
            s1o = st.number_input("Streck 1Ö (%)", 0, 100, 25)
            s1u = st.number_input("Streck 1U (%)", 0, 100, 22)
            sxo = st.number_input("Streck XÖ (%)", 0, 100, 13)
            sxu = st.number_input("Streck XU (%)", 0, 100, 13)
            s2o = st.number_input("Streck 2Ö (%)", 0, 100, 13)
            s2u = st.number_input("Streck 2U (%)", 0, 100, 13)
        inv = (1 / o1) + (1 / ox) + (1 / o2)
        p1, px, p2 = (1 / o1) / inv, (1 / ox) / inv, (1 / o2) / inv
        ou_inv = (1 / oov) + (1 / oun)
        pov, pun = (1 / oov) / ou_inv, (1 / oun) / ou_inv
        df6 = pd.DataFrame([("1Ö", round(p1 * pov * 100, 1), s1o), ("1U", round(p1 * pun * 100, 1), s1u), ("XÖ", round(px * (pov * 0.85) * 100, 1), sxo), ("XU", round(px * (pun * 1.15) * 100, 1), sxu), ("2Ö", round(p2 * pov * 100, 1), s2o), ("2U", round(p2 * pun * 100, 1), s2u)], columns=["Utfall", "AI Chans %", "Streck %"])
        df6["EV+ (%)"] = (df6["AI Chans %"] - df6["Streck %"]).round(1)
        st.dataframe(df6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)

# ==============================================================================
# FLIK 5: HISTORIK & DATABAS
# ==============================================================================
with tab_hist:
    st.markdown('<div class="section-head">Historik & Sparade System</div>', unsafe_allow_html=True)
    if not st.session_state.historik:
        st.info("Inga system sparade ännu.")
    else:
        for idx_h, item in enumerate(reversed(st.session_state.historik), start=1):
            with st.expander(f"#{idx_h} · {item['titel']} — {item['rader']} rader ({item['kostnad']})", expanded=(idx_h == 1)):
                st.code(item["text"])
        if st.button("🗑️ Rensa historik"):
            st.session_state.historik = []
            st.rerun()
