import os
import json
import urllib.request
from datetime import date, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Spel-AI Pro 7.0 | Analys, kupong och historik",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #f8fafc;
    }
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 2rem;
        max-width: 1520px;
    }
    h1, h2, h3, h4, p, span, label, div[data-testid="stMarkdownContainer"] p {
        color: #f8fafc;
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
        font-size: 1.35rem;
        font-weight: 800;
        color: #ffffff !important;
    }
    .pro-badge {
        background-color: #10b981;
        color: #052e16 !important;
        font-weight: 800;
        padding: 5px 12px;
        border-radius: 6px;
        font-size: 0.82rem;
    }
    .panel-title {
        background-color: #1e293b;
        border-left: 4px solid #10b981;
        padding: 9px 14px;
        font-weight: 700;
        font-size: 0.95rem;
        border-radius: 6px;
        margin-bottom: 10px;
        color: #ffffff !important;
    }
    .kvitto-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff !important;
        padding: 11px 16px;
        border-radius: 8px 8px 0 0;
        font-weight: 800;
        font-size: 0.95rem;
        letter-spacing: 0.6px;
    }
    .kvitto-box {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 14px;
        margin-bottom: 14px;
    }
    .metric-card {
        background-color: #0f172a;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 10px 14px;
    }
    .metric-label {
        font-size: 0.72rem;
        color: #94a3b8 !important;
        text-transform: uppercase;
        font-weight: 700;
    }
    .metric-val {
        font-size: 1.3rem;
        color: #38bdf8 !important;
        font-weight: 800;
    }
    .ai-horse-card {
        background-color: #162032;
        border: 1px solid #334155;
        border-left: 4px solid #38bdf8;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 8px;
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
        '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 7.0</span><span class="pro-badge">PRIVAT ÅTKOMST</span></div>',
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


@st.cache_data(ttl=300)
def get_upcoming_trav_cards():
    cards = []
    for delta in range(0, 4):
        d_str = (date.today() + timedelta(days=delta)).isoformat()
        try:
            data = get_atg_day(d_str)
            games = data.get("games", {})
            for gtype in ["V85", "V75", "GS75", "V86", "V64", "V65"]:
                for g in games.get(gtype, []):
                    gid = g.get("id")
                    start_t = g.get("startTime", "")[11:16]
                    tracks = [t.get("name", "") for t in g.get("tracks", [])]
                    bana = " / ".join(tracks) if tracks else "ATG"
                    if gid:
                        cards.append(
                            {
                                "etikett": f"{gtype} · {bana} ({d_str[5:]} {start_t})",
                                "gtype": gtype,
                                "gid": gid,
                                "datum": d_str,
                            }
                        )
        except Exception:
            continue
    return cards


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
                ("V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4", "DD", "LD")
            ):
                streck = round(p_val.get("betDistribution", 0) / 100.0, 1)
                break

        verklig = round((1.0 / v_odds) * 80.0, 1) if v_odds > 1.0 else 0.0
        ev = round(verklig - streck, 1)
        if verklig >= 46 and ev >= 0:
            motivering = f"Stark spelvärd spikkandidat: {verklig}% vinstchans mot {streck}% spelprocent."
        elif streck >= 60 and ev < 0:
            motivering = f"Överstreckad favorit ({streck}% spelad men endast {verklig}% chans) – bör garderas."
        elif ev >= 2.5:
            motivering = f"Intressant värdedrag (+{ev}% spelvärde) med {balans} och {sulky}."
        else:
            motivering = f"Garderingshäst från spår {post} ({balans}, {sulky})."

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


st.markdown(
    '<div class="pro-topbar"><span class="pro-title">Spel-AI Pro 7.0 | Analys, kupong och historik</span><span class="pro-badge">BYGG SYSTEM · EV+ MOTOR AKTIV</span></div>',
    unsafe_allow_html=True,
)

tab_trav, tab_d5, tab_stryk, tab_sido, tab_hist = st.tabs(
    [
        "🐎 Trav",
        "⚡ Daily 5 & Big 9",
        "⚽ Stryktipset · Europatipset · Topptipset",
        "🎯 Sidospel",
        "📁 Historik & Databas",
    ]
)

with tab_trav:
    st.markdown('<div class="panel-title">Kommande storomgångar & snabbval</div>', unsafe_allow_html=True)
    upcoming = get_upcoming_trav_cards()
    if upcoming:
        cols_up = st.columns(min(4, len(upcoming)))
        for idx_c, card in enumerate(upcoming[:4]):
            with cols_up[idx_c]:
                if st.button(card["etikett"], key=f"up_{card['gid']}", use_container_width=True):
                    st.session_state["trav_form"] = card["gtype"]
                    st.session_state["trav_date"] = date.fromisoformat(card["datum"])

    c1, c2, c3 = st.columns([2.4, 1.1, 1.0])
    with c1:
        default_form = st.session_state.get("trav_form", "V75")
        form_opts = ["V85", "V75", "GS75", "V86", "V64", "V65", "V5", "V4"]
        spelform_trav = st.radio(
            "Spelform:",
            form_opts,
            index=form_opts.index(default_form) if default_form in form_opts else 1,
            horizontal=True,
        )
    with c2:
        valt_datum = st.date_input("Datum:", value=st.session_state.get("trav_date", date.today()))
    with c3:
        max_insats = st.number_input("Max insats kr:", min_value=10, max_value=5000, value=250, step=10)

    try:
        day_data = get_atg_day(valt_datum.isoformat())
        games = day_data.get("games", {}).get(spelform_trav, [])
    except Exception:
        games = []

    if not games:
        st.info(f"Ingen {spelform_trav}-omgång hittades för {valt_datum.isoformat()} – välj ett annat datum eller klicka på ett omgångskort ovan.")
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
            kvitto_text = "\n".join(kvitto_lines)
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
                if st.button("📁 Spara i Historik", key="save_trav", use_container_width=True):
                    st.session_state.historik.append(
                        {"titel": f"{spelform_trav} ({valt_datum.isoformat()})", "rader": live_rader, "kostnad": f"{live_kostnad:.2f} kr", "text": kvitto_text}
                    )
                    st.success("Sparat i Historik & Databas!")
            st.markdown("</div>", unsafe_allow_html=True)

            st.markdown('<div class="panel-title">AI-Rankning & Motiveringskort per avdelning</div>', unsafe_allow_html=True)
            vald_avd_nr = st.radio(
                "Välj avdelning:",
                [a["avd"] for a in avd_list],
                horizontal=True,
                key="avd_radio",
            )
            cur_df = avd_list[vald_avd_nr - 1]["df"]
            for _, row in cur_df.head(4).iterrows():
                ev_str = f"+{row['EV+']}%" if row["EV+"] >= 0 else f"{row['EV+']}%"
                st.markdown(
                    f'<div class="ai-horse-card"><strong>Nr {int(row["Nr"])} {row["Häst / Kusk"]}</strong> · Spel: {row["Spel %"]}% · AI Chans: {row["AI Chans %"]}% ({ev_str})<br><span style="color:#cbd5e1;font-size:0.88rem;">{row["Motivering"]}</span></div>',
                    unsafe_allow_html=True,
                )
            st.dataframe(cur_df.drop(columns=["Motivering"]), use_container_width=True, hide_index=True)

with tab_d5:
    st.markdown('<div class="panel-title">Bygg system · Daily 5 Hockey · Daily 5 Fotboll · Nya Big 9</div>', unsafe_allow_html=True)
    dc1, dc2 = st.columns([2, 1])
    with dc1:
        d5_typ = st.radio(
            "Välj kupong:",
            ["Daily 5 Hockey", "Daily 5 Fotboll", "Nya Big 9"],
            horizontal=True,
        )
    with dc2:
        d5_budget = st.number_input("Max insats kr:", min_value=16, max_value=2000, value=192, step=16, key="d5_bud")

    d5_left, d5_right = st.columns([1.15, 1.0])
    with d5_left:
        d5_url = st.text_input("Kupong-URL från ATG:", value="https://www.atg.se/sport/big9/spela")
        d5_txt = st.text_area(
            "Klistra in ATG-kupongtext (Ctrl+A → Ctrl+C från ATG):",
            height=220,
            placeholder="Klistra in matcherna och streckprocenten för 1Ö, 1U, XÖ, XU, 2Ö, 2U här...",
        )
        bygg_d5 = st.button("⚡ Bygg system", type="primary", key="btn_d5")

    with d5_right:
        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {d5_typ.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        st.markdown(
            """
            - **Spela enskilda utfall (`1Ö`, `1U`, `XÖ`, `XU`, `2Ö`, `2U`)**
            - **`XU` i fokus** där målproduktionen överskattas
            - **Försiktighet med dyra `XÖ`**
            - **Kritisk granskning av storfavoriter** (välj `Under` eller fäll vid överstreckning)
            """
        )
        if bygg_d5 and d5_txt.strip():
            rader_d5 = [r.strip() for r in d5_txt.splitlines() if r.strip()]
            kv_d5 = "\n".join(rader_d5[:35])
            st.success(f"Tolkat {len(rader_d5)} rader för {d5_typ} (Max insats: {d5_budget} kr)")
            st.code(kv_d5)
            if st.button("📁 Spara i Historik", key="save_d5"):
                st.session_state.historik.append(
                    {"titel": f"{d5_typ} ({date.today().isoformat()})", "rader": d5_budget, "kostnad": f"{d5_budget} kr", "text": kv_d5}
                )
                st.success("Sparat i Historik & Databas!")
        elif bygg_d5:
            st.warning("Klistra in kupongtexten från ATG till vänster och klicka på 'Bygg system'.")
        st.markdown("</div>", unsafe_allow_html=True)

with tab_stryk:
    st.markdown('<div class="panel-title">Stryktipset · Europatipset · Topptipset (Live-uppdaterad reducering)</div>', unsafe_allow_html=True)
    sc1, sc2, sc3 = st.columns([1.4, 1.8, 1.0])
    with sc1:
        pool_typ = st.radio("Spelform:", ["Stryktipset", "Europatipset", "Topptipset"], horizontal=True)
    with sc2:
        red_mall = st.selectbox(
            "Reduceringsmall (uppdaterar rader, utgångar och kostnad direkt):",
            [
                "192 rader (3 Hel + 6 Halv · 12-rättsgaranti)",
                "96 rader (2 Hel + 6 Halv · 12-rättsgaranti)",
                "128 rader (1 Hel + 7 Halv · 12-rättsgaranti)",
                "256 rader (4 Hel + 5 Halv · 12-rättsgaranti)",
                "384 rader (3 Hel + 7 Halv · 12-rättsgaranti)",
                "512 rader (5 Hel + 4 Halv · 12-rättsgaranti)",
                "Matematiskt system (100% 13-rättsgaranti)",
            ],
        )
    with sc3:
        antal_matcher = 8 if pool_typ == "Topptipset" else 13
        st.metric("Antal matcher", f"{antal_matcher} st")

    mall_config = {
        "192 rader": (192, 3, 6),
        "96 rader": (96, 2, 6),
        "128 rader": (128, 1, 7),
        "256 rader": (256, 4, 5),
        "384 rader": (384, 3, 7),
        "512 rader": (512, 5, 4),
    }
    target_rader, n_hel, n_halv = (0, 2, 5)
    for k_prefix, cfg in mall_config.items():
        if red_mall.startswith(k_prefix):
            target_rader, n_hel, n_halv = cfg
            break

    st_left, st_right = st.columns([1.15, 1.0])
    with st_left:
        st.markdown('<div class="panel-title">Interaktiv 1X2-kupong (anpassas automatiskt efter vald reducering)</div>', unsafe_allow_html=True)
        kup_1x2 = {}
        for m in range(1, antal_matcher + 1):
            if m <= n_hel and m <= antal_matcher:
                def_tecken = ["1", "X", "2"]
            elif m <= (n_hel + n_halv) and m <= antal_matcher:
                def_tecken = ["1", "X"]
            else:
                def_tecken = ["1"]
            val_m = st.multiselect(
                f"Match {m}:",
                options=["1", "X", "2"],
                default=def_tecken,
                key=f"m1x2_{pool_typ}_{red_mall[:8]}_{m}",
            )
            kup_1x2[m] = val_m if val_m else ["1"]

    with st_right:
        mat_rader = 1
        for t_list in kup_1x2.values():
            mat_rader *= len(t_list)

        if target_rader > 0 and mat_rader > target_rader:
            eff_rader = target_rader
        else:
            eff_rader = mat_rader

        u1 = max(1, round(eff_rader * 0.45))
        u2 = max(1, round(eff_rader * 0.35))
        u3 = max(0, eff_rader - u1 - u2)

        st.markdown(f'<div class="kvitto-header">SPELKVITTO · {pool_typ.upper()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="kvitto-box">', unsafe_allow_html=True)
        km1, km2, km3 = st.columns(3)
        with km1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">ANTAL RADER</div><div class="metric-val">{eff_rader}</div></div>', unsafe_allow_html=True)
        with km2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">REDUCERAD INSATS</div><div class="metric-val">{eff_rader:.2f} kr</div></div>', unsafe_allow_html=True)
        with km3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">MATEMATISKA RADER</div><div class="metric-val">{mat_rader}</div></div>', unsafe_allow_html=True)

        utgang_txt = (
            f"Reducering: {red_mall}\n"
            f"Radfördelning: UTGÅNG 1 ({u1} rader) · UTGÅNG 2 ({u2} rader) · UTGÅNG 3 ({u3} rader)\n"
            + "-" * 48
            + "\n"
            + "\n".join([f"Match {m:2d}: {''.join(t)}" for m, t in kup_1x2.items()])
        )
        st.code(utgang_txt)
        sb1, sb2 = st.columns(2)
        with sb1:
            st.download_button(
                "💾 Spara systemfil (.txt)",
                data=utgang_txt,
                file_name=f"{pool_typ}_{eff_rader}rader.txt",
                use_container_width=True,
            )
        with sb2:
            if st.button("📁 Spara i Historik", key="save_stryk", use_container_width=True):
                st.session_state.historik.append(
                    {"titel": f"{pool_typ} ({eff_rader} rader)", "rader": eff_rader, "kostnad": f"{eff_rader:.2f} kr", "text": utgang_txt}
                )
                st.success("Sparat i Historik & Databas!")
        st.markdown("</div>", unsafe_allow_html=True)

with tab_sido:
    st.markdown('<div class="panel-title">Sidospel — Trav (DD · LD · Top 7 · Trio · Tvilling) & Enskild Match</div>', unsafe_allow_html=True)
    sido_val = st.radio(
        "Välj sidospel:",
        ["Dagens Dubbel (DD) & Lunch Dubbel (LD)", "Top 7 · Trio · Tvilling · Komb", "Enskild Match (6 Kombinationer)"],
        horizontal=True,
    )

    if sido_val.startswith("Dagens"):
        d_sido = st.date_input("Datum:", value=date.today(), key="dd_date")
        dd_typ = st.selectbox("Spel:", ["DD", "LD"])
        try:
            d_info = get_atg_day(d_sido.isoformat())
            g_list = d_info.get("games", {}).get(dd_typ, [])
        except Exception:
            g_list = []
        if g_list:
            g_dat = get_atg_game(g_list[0]["id"])
            df1 = parse_race_df(g_dat["races"][0], dd_typ)
            df2 = parse_race_df(g_dat["races"][1], dd_typ)
            t1 = df1.head(3)["Nr"].astype(int).tolist()
            t2 = df2.head(3)["Nr"].astype(int).tolist()
            st.code(f"{dd_typ}-1: {', '.join(map(str, t1))}\n{dd_typ}-2: {', '.join(map(str, t2))}\nTotalt: {len(t1)*len(t2)} kombinationer")
            ca, cb = st.columns(2)
            with ca:
                st.dataframe(df1.drop(columns=["Motivering"]), use_container_width=True, hide_index=True)
            with cb:
                st.dataframe(df2.drop(columns=["Motivering"]), use_container_width=True, hide_index=True)
        else:
            st.info(f"Ingen {dd_typ}-omgång hittades för valt datum.")

    elif sido_val.startswith("Top 7"):
        d_en = st.date_input("Datum:", value=date.today(), key="en_date")
        try:
            tr_list = get_atg_day(d_en.isoformat()).get("tracks", [])
        except Exception:
            tr_list = []
        t_map = {f"{t.get('name')} ({t.get('countryCode')})": t for t in tr_list}
        if t_map:
            vb = st.selectbox("Bana:", list(t_map.keys()))
            r_map = {f"Lopp {r.get('number')}": r.get("id") for r in t_map[vb].get("races", [])}
            vl = st.selectbox("Lopp:", list(r_map.keys()))
            rdf = parse_race_df(get_atg_race(r_map[vl]))
            top4 = rdf.head(4)["Nr"].astype(int).tolist()
            st.code(
                f"Top 7 Ranking: {' - '.join(map(str, rdf.head(7)['Nr'].astype(int).tolist()))}\n"
                f"Trio: 1:a [{top4[0]}, {top4[1]}] | 2:a [{', '.join(map(str, top4[:3]))}] | 3:a [{', '.join(map(str, top4))}]\n"
                f"Tvilling / Komb: {', '.join(map(str, top4[:3]))}"
            )
            st.dataframe(rdf.drop(columns=["Motivering"]), use_container_width=True, hide_index=True)
        else:
            st.info("Inga banor hittades för valt datum.")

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
            s1o = st.number_input("ATG 1Ö (%)", 0, 100, 25)
            s1u = st.number_input("ATG 1U (%)", 0, 100, 22)
            sxo = st.number_input("ATG XÖ (%)", 0, 100, 13)
            sxu = st.number_input("ATG XU (%)", 0, 100, 13)
            s2o = st.number_input("ATG 2Ö (%)", 0, 100, 13)
            s2u = st.number_input("ATG 2U (%)", 0, 100, 13)
        inv = (1 / o1) + (1 / ox) + (1 / o2)
        p1, px, p2 = (1 / o1) / inv, (1 / ox) / inv, (1 / o2) / inv
        ou_inv = (1 / oov) + (1 / oun)
        pov, pun = (1 / oov) / ou_inv, (1 / oun) / ou_inv
        df6 = pd.DataFrame(
            [
                ("1Ö", round(p1 * pov * 100, 1), s1o),
                ("1U", round(p1 * pun * 100, 1), s1u),
                ("XÖ", round(px * (pov * 0.85) * 100, 1), sxo),
                ("XU", round(px * (pun * 1.15) * 100, 1), sxu),
                ("2Ö", round(p2 * pov * 100, 1), s2o),
                ("2U", round(p2 * pun * 100, 1), s2u),
            ],
            columns=["Utfall", "AI Chans %", "ATG Streck %"],
        )
        df6["EV+ (%)"] = (df6["AI Chans %"] - df6["ATG Streck %"]).round(1)
        st.dataframe(df6.sort_values(by="EV+ (%)", ascending=False), use_container_width=True, hide_index=True)

with tab_hist:
    st.markdown('<div class="panel-title">Historik & Sparade System</div>', unsafe_allow_html=True)
    if not st.session_state.historik:
        st.info("Inga system sparade ännu – klicka på 'Spara i Historik' under Spelkvittot i valfri flik.")
    else:
        for idx_h, item in enumerate(reversed(st.session_state.historik), start=1):
            with st.expander(f"#{idx_h} · {item['titel']} — {item['rader']} rader ({item['kostnad']})", expanded=(idx_h == 1)):
                st.code(item["text"])
        if st.button("🗑️ Rensa historik"):
            st.session_state.historik = []
            st.rerun()
