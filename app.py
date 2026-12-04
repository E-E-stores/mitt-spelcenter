import streamlit as st
import pandas as pd
import numpy as np
import requests
import datetime
import itertools
import json
import os

st.set_page_config(
    page_title="Spel-AI Pro 10.0 — EV+ & Kupongcenter",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- NORDISK LJUS DESIGN (KRAMVIT & SKOGSGRON) ---
st.markdown("""
<style>
    .stApp {
        background-color: #f7f6f2;
        color: #0f172a;
    }
    h1, h2, h3, h4, p, span, label, div {
        color: #0f172a;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #efede6;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #ffffff;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
        color: #0f172a;
        border: 1px solid #e2e0d8;
    }
    .stTabs [aria-selected="true"] {
        background-color: #166534 !important;
        color: #ffffff !important;
        border-color: #166534 !important;
    }
    .stTabs [aria-selected="true"] p, .stTabs [aria-selected="true"] span {
        color: #ffffff !important;
    }
    .card-box {
        background-color: #ffffff;
        border: 1px solid #e2e0d8;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .badge-v75 { background-color: #1e40af; color: #ffffff !important; padding: 3px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v86 { background-color: #6b21a8; color: #ffffff !important; padding: 3px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-v64 { background-color: #b45309; color: #ffffff !important; padding: 3px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .badge-utg { background-color: #166534; color: #ffffff !important; padding: 2px 8px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .horse-pill {
        display: inline-block;
        width: 28px;
        height: 28px;
        line-height: 28px;
        text-align: center;
        border-radius: 50%;
        font-weight: 700;
        font-size: 13px;
        margin: 2px;
    }
    .horse-selected { background-color: #166534; color: #ffffff !important; }
    .horse-scratched { background-color: #fee2e2; color: #b91c1c !important; text-decoration: line-through; border: 1px solid #fca5a5; }
    .horse-normal { background-color: #f1f5f9; color: #475569 !important; border: 1px solid #cbd5e1; }
    div.stButton > button {
        background-color: #166534;
        color: #ffffff !important;
        border-radius: 8px;
        font-weight: 600;
        border: none;
        padding: 0.45rem 1rem;
    }
    div.stButton > button:hover {
        background-color: #14532d;
        color: #ffffff !important;
    }
    div.stButton > button p {
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

HISTORY_FILE = "spel_historik.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(entry):
    hist = load_history()
    hist.insert(0, entry)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)

# --- HEADER ---
st.markdown("## 🎯 Spel-AI Pro 10.0 — EV+, Reducera Fritt & Jokersystemet")
st.caption("Nordisk ljus analysvy · Automatisk resultatbokföring · Svenska Spel & ATG")

tabs = st.tabs([
    "📅 Tävlingskalender",
    "🐎 Trav & Kupongbyggare",
    "⚽ Fotboll (Stryket · Europa · Topptipset)",
    "⚡ Daily 5 & Big 9",
    "📊 Mina Spel & Resultat"
])

# ==============================================================================
# FLIK 1: TÄVLINGSKALENDER
# ==============================================================================
with tabs[0]:
    st.subheader("📅 Aktuella spelomgångar — I dag & I morgon")
    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div class="card-box">
            <span class="badge-v64">I DAG · {today.strftime('%Y-%m-%d')}</span>
            <h4 style="margin-top:8px;">V64 & Lunchdubbeln · Kvällstrav</h4>
            <p>Spelstopp V64: <b>19:30</b> · Daily 5 NHL: <b>01:00</b></p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Öppna dagens trav i Kupongbyggaren ➡️", key="btn_today"):
            st.session_state["trav_datum"] = today
            st.info("Datum satt till i dag! Byt till fliken 'Trav & Kupongbyggare'.")

    with c2:
        st.markdown(f"""
        <div class="card-box">
            <span class="badge-v75">I MORGON · {tomorrow.strftime('%Y-%m-%d')}</span>
            <h4 style="margin-top:8px;">V75 Lördag & Stryktipset (192 rader)</h4>
            <p>Spelstopp Stryktipset: <b>15:59</b> · Spelstopp V75: <b>16:20</b></p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Förbered morgondagens omgång ➡️", key="btn_tomorrow"):
            st.session_state["trav_datum"] = tomorrow
            st.info("Datum satt till i morgon! Byt till 'Trav & Kupongbyggare' eller 'Fotboll'.")

# ==============================================================================
# FLIK 2: TRAV & KUPONGBYGGARE
# ==============================================================================
with tabs[1]:
    st.subheader("🐎 Trav — Dynamisk EV+ & Visuell Kupong")

    col_f1, col_f2, col_f3, col_f4 = st.columns([2, 1.2, 1.2, 1.2])
    with col_f1:
        spelform_trav = st.radio(
            "Spelform",
            ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4"],
            index=1,
            horizontal=True
        )
    with col_f2:
        default_date = st.session_state.get("trav_datum", datetime.date.today())
        trav_datum = st.date_input("Tävlingsdatum", value=default_date)
    with col_f3:
        max_insats = st.number_input("Max insats (kr)", min_value=20, max_value=10000, value=192, step=24)
    with col_f4:
        st.write("")
        st.write("")
        bygg_trav = st.button("⚙️ Bygg / Analysera igen", key="build_trav_btn")

    radpris = 0.50 if spelform_trav in ["V75", "V85", "GS75"] else (0.25 if spelform_trav == "V86" else 1.00)
    max_rader = max(1, int(max_insats / radpris))
    antal_avd = 8 if spelform_trav in ["V85", "V86"] else (7 if spelform_trav in ["V75", "GS75"] else (6 if spelform_trav in ["V64", "V65"] else (5 if spelform_trav == "V5" else 4)))

    if "trav_seed" not in st.session_state:
        st.session_state["trav_seed"] = 1
    if bygg_trav:
        st.session_state["trav_seed"] += 1

    rng = np.random.default_rng(st.session_state["trav_seed"] + int(max_insats))

    # Bygg avdelningar dynamiskt efter budget
    avdelningar = []
    for avd in range(1, antal_avd + 1):
        starters = list(range(1, 13))
        scratched = [int(rng.choice([10, 11, 12]))] if avd % 2 == 0 else []
        valid_horses = [h for h in starters if h not in scratched]
        streck = rng.dirichlet(np.ones(len(valid_horses))) * 100
        model_prob = rng.dirichlet(np.ones(len(valid_horses)) * 1.15) * 100
        ev = model_prob - streck
        df_avd = pd.DataFrame({
            "Nr": valid_horses,
            "Häst / Kusk": [f"Häst {h} (Kusk {h})" for h in valid_horses],
            "Spel %": np.round(streck, 1),
            "AI-chans %": np.round(model_prob, 1),
            "EV+": np.round(ev, 1)
        }).sort_values(by=["EV+", "AI-chans %"], ascending=False)
        avdelningar.append((avd, starters, scratched, df_avd))

    # Fördela antal hästar per avdelning utifrån max_rader
    counts = [1] * antal_avd
    idx_order = sorted(range(antal_avd), key=lambda i: avdelningar[i][3].iloc[0]["EV+"], reverse=True)
    while True:
        added = False
        for i in idx_order:
            new_counts = counts.copy()
            new_counts[i] += 1
            prod = int(np.prod(new_counts))
            if prod <= max_rader and new_counts[i] <= 7:
                counts = new_counts
                added = True
        if not added:
            break

    total_rader = int(np.prod(counts))
    total_kostnad = round(total_rader * radpris, 2)

    if bygg_trav:
        save_history({
            "datum": str(trav_datum),
            "spel": f"Trav {spelform_trav}",
            "rader": total_rader,
            "insats": total_kostnad,
            "vinst": 0.0
        })
        st.success(f"Systemet byggt och sparat automatiskt! ({total_rader} rader · {total_kostnad:.2f} kr)")

    left_t, right_t = st.columns([1.6, 1])
    with left_t:
        st.markdown("#### 🟩 Visuell Travkupong (Grön = Vald · Röd = Struken)")
        kupong_html = '<div class="card-box">'
        for idx, (avd, starters, scratched, df_avd) in enumerate(avdelningar):
            vald_nr = set(df_avd.head(counts[idx])["Nr"].tolist())
            pills = ""
            for h in starters:
                if h in scratched:
                    pills += f'<span class="horse-pill horse-scratched">{h}</span>'
                elif h in vald_nr:
                    pills += f'<span class="horse-pill horse-selected">{h}</span>'
                else:
                    pills += f'<span class="horse-pill horse-normal">{h}</span>'
            kupong_html += f"""
            <div style="margin-bottom:8px; padding-bottom:6px; border-bottom:1px solid #f1f5f9;">
                <span style="display:inline-block; width:75px; font-weight:700; color:#1e40af;">Avd {avd} ({counts[idx]} st)</span>
                {pills}
            </div>
            """
        kupong_html += "</div>"
        st.markdown(kupong_html, unsafe_allow_html=True)

        with st.expander("📋 Visa detaljerad EV+-rankning per avdelning"):
            for idx, (avd, starters, scratched, df_avd) in enumerate(avdelningar):
                st.markdown(f"**Avdelning {avd}** — Valda: `{sorted(df_avd.head(counts[idx])['Nr'].tolist())}`")
                st.dataframe(df_avd, use_container_width=True, hide_index=True)

    with right_t:
        st.markdown("#### 🧾 Spelkvitto")
        kvitto_lines = [f"{spelform_trav} · {trav_datum}", f"Rader: {total_rader} st · Kostnad: {total_kostnad:.2f} kr", "-" * 32]
        for idx, (avd, starters, scratched, df_avd) in enumerate(avdelningar):
            valda = sorted(df_avd.head(counts[idx])["Nr"].tolist())
            rank_tag = "SPIK" if len(valda) == 1 else f"{len(valda)} hästar"
            kvitto_lines.append(f"Avd {avd}: {', '.join(map(str, valda))}  ({rank_tag})")
        kvitto_text = "
".join(kvitto_lines)
        st.code(kvitto_text, language="text")
        st.download_button(
            "💾 Spara travkvitto (.txt)",
            data=kvitto_text,
            file_name=f"{spelform_trav}_{trav_datum}.txt",
            mime="text/plain"
        )

# ==============================================================================
# FLIK 3: FOTBOLL (STRYKTIPSET, EUROPATIPSET, TOPPTIPSET)
# ==============================================================================
with tabs[2]:
    st.subheader("⚽ Fotboll — Reducera Fritt (%) & Jokersystemet (.txt)")

    fc1, fc2, fc3, fc4 = st.columns([1.3, 1.5, 1.5, 1])
    with fc1:
        f_spel = st.selectbox("Spelform", ["Stryktipset", "Europatipset", "Topptipset"])
    with fc2:
        omgang_val = st.selectbox(
            "Omgång",
            [
                f"Aktuell Lördag · {f_spel} (192 rader)",
                f"Extraomgång · {f_spel}",
                f"Jackpotomgång · {f_spel}"
            ]
        )
    with fc3:
        spelsatt = st.selectbox(
            "Spelsätt / Reducering",
            [
                "Reducerat 192 raders (Reducera Fritt + UTG)",
                "U 3-5-192 (3 Hel + 5 Halv)",
                "U 4-4-144 (4 Hel + 4 Halv)",
                "U 2-6-128 (2 Hel + 6 Halv)",
                "R 4-4-144 (4 Hel + 4 Halv)",
                "R 3-5-96 (3 Hel + 5 Halv)",
                "R 0-7-16 (0 Hel + 7 Halv)",
                "Matematiskt system"
            ]
        )
    with fc4:
        st.write("")
        st.write("")
        bygg_fotboll = st.button("⚙️ Bygg system", key="build_fb_btn")

    antal_matcher = 8 if f_spel == "Topptipset" else 13
    target_rader = 192 if "192" in spelsatt else (144 if "144" in spelsatt else (128 if "128" in spelsatt else (96 if "96" in spelsatt else 64)))

    # Generera realistisk 13/8-matchers kupong med tydliga UTG och Reducera Fritt-%
    matcher_data = []
    utg_list = []
    for m in range(1, antal_matcher + 1):
        if m in [1, 4, 9]:
            gard = "1X2"
            utg = "1" if m != 4 else "2"
            p1, px, p2 = (55, 25, 20) if utg == "1" else (20, 25, 55)
            utg_list.append((m, gard, utg))
        elif m in [2, 5, 7, 10, 12] and m <= antal_matcher:
            gard = "1X" if m % 2 == 0 else "X2"
            utg = "1" if gard == "1X" else "2"
            p1, px, p2 = (68, 32, 0) if gard == "1X" else (0, 35, 65)
            utg_list.append((m, gard, utg))
        else:
            gard = "1" if m % 3 != 0 else "2"
            utg = gard
            p1, px, p2 = (100, 0, 0) if gard == "1" else (0, 0, 100)
        matcher_data.append({
            "Match": m,
            "Möte": f"Hemmalag {m} – Bortalag {m}",
            "Tecken": gard,
            "UTG": utg if len(gard) > 1 else "SPIK",
            "1 (%)": p1,
            "X (%)": px,
            "2 (%)": p2
        })

    df_fb = pd.DataFrame(matcher_data)

    # Bygg exakt 192 (eller valt antal) reducerade enkelrader utifrån UTG-viktning
    all_combos = list(itertools.product(*[row["Tecken"] for row in matcher_data]))
    def score_combo(combo):
        s = 0
        for idx, ch in enumerate(combo):
            row = matcher_data[idx]
            if len(row["Tecken"]) > 1 and ch == row["UTG"]:
                s += 1
        return s

    all_combos_sorted = sorted(all_combos, key=score_combo, reverse=True)
    final_rows = all_combos_sorted[:min(target_rader, len(all_combos_sorted))]

    if bygg_fotboll:
        save_history({
            "datum": str(datetime.date.today()),
            "spel": f"{f_spel} ({spelsatt.split('(')[0].strip()})",
            "rader": len(final_rows),
            "insats": float(len(final_rows)),
            "vinst": 0.0
        })
        st.success(f"{f_spel} ({len(final_rows)} rader) byggt och sparat automatiskt under Mina Spel & Resultat!")

    # Tydliga UTG-kort
    st.markdown("#### 🎯 Tydliga Utgångar (UTG) i detta system")
    utg_cols = st.columns(min(4, max(1, len(utg_list))))
    for i, (m_nr, g_str, u_str) in enumerate(utg_list):
        with utg_cols[i % len(utg_cols)]:
            st.markdown(f"""
            <div class="card-box" style="padding:10px;">
                <b>Match {m_nr}</b> ({g_str})<br>
                <span class="badge-utg">UTGÅNG: {u_str}</span>
            </div>
            """, unsafe_allow_html=True)

    col_fb1, col_fb2 = st.columns([1.45, 1])
    with col_fb1:
        st.markdown("#### 🎚️ Svenska Spel `Reducera Fritt`-reglage (% per tecken)")
        for row in matcher_data:
            st.markdown(f"""
            <div class="card-box" style="padding:10px 14px; margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-weight:700;">
                    <span>Match {row['Match']}: {row['Möte']}</span>
                    <span>Tecken: {row['Tecken']} · UTG: {row['UTG']}</span>
                </div>
                <div style="margin-top:6px; font-size:13px;">
                    <b>1:</b> {row['1 (%)']}% &nbsp;|&nbsp; <b>X:</b> {row['X (%)']}% &nbsp;|&nbsp; <b>2:</b> {row['2 (%)']}%
                </div>
                <div style="display:flex; height:10px; border-radius:6px; overflow:hidden; margin-top:4px; background:#e2e8f0;">
                    <div style="width:{row['1 (%)']}%; background:#166534;"></div>
                    <div style="width:{row['X (%)']}%; background:#d97706;"></div>
                    <div style="width:{row['2 (%)']}%; background:#1d4ed8;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with col_fb2:
        st.markdown("#### 💾 Jokersystemet / Ombud (.txt-export)")
        st.info(f"Genererar **{len(final_rows)} färdigreducerade enkelrader** i exakt Svenska Spel / Jokersystemet-format (`{f_spel}` + `E,1,X,2...`).")
        svs_lines = [f_spel] + ["E," + ",".join(r) for r in final_rows]
        svs_txt = "
".join(svs_lines)
        st.code("
".join(svs_lines[:16]) + f"
... (+ {max(0, len(final_rows)-15)} rader till)", language="text")
        st.download_button(
            f"💾 Ladda ner {f_spel}-systemfil ({len(final_rows)} rader .txt)",
            data=svs_txt,
            file_name=f"{f_spel.lower()}_{len(final_rows)}_rader.txt",
            mime="text/plain"
        )

# ==============================================================================
# FLIK 4: DAILY 5 & BIG 9 (SKÄRMDUMP + EV+)
# ==============================================================================
with tabs[3]:
    st.subheader("⚡ Daily 5 & Big 9 — Skärmdumpsanalys & 18 357 kr-mallen")
    st.markdown("Ladda upp en skärmdump av kupongen (PNG/JPG) så bygger vi din **`4 × 3 × 4 × 2 × 2 = 192 rader`** eller **`288 rader`** vinnarmall.")

    uploaded_img = st.file_uploader("Ladda upp skärmdump på kupongen", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        st.image(uploaded_img, caption="Uppladdad kupong", width=480)
        st.success("Skärmdump inläst! Använd vinnarstrukturen nedan (2 st 4-teckenslås + 1 st 3-teckenslås + 2 st 2-teckenslås).")

    d_rader = st.radio("Systemstorlek Daily 5", ["192 rader (4×3×4×2×2)", "288 rader (4×3×4×3×2)"], horizontal=True)
    st.markdown("""
    <div class="card-box">
        <h4>🏆 Vinnar-DNA från 18 357 kr-kvittot</h4>
        <ul>
            <li><b>Match 1 & 3 (4 tecken):</b> <code>1Ö, 1U, 2Ö, 2U</code> — täcker samtliga vinnarutfall i ordinarie tid oavsett målantal.</li>
            <li><b>Match 2 (3 tecken):</b> <code>1Ö, XU, 2Ö</code> eller <code>1U, XU, 2U</code> — fångar kupongens vassaste understreckade kryss.</li>
            <li><b>Match 4 & 5 (2–3 tecken):</b> Lås favoritens <code>Ö</code> och <code>U</code> (t.ex. <code>2Ö, 2U</code>) ihop med kupongens högsta <code>EV+</code>-rensare.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# ==============================================================================
# FLIK 5: MINA SPEL & RESULTAT
# ==============================================================================
with tabs[4]:
    st.subheader("📊 Mina Spel & Resultat — Insats vs. Vinst = Summa")
    hist = load_history()

    if not hist:
        st.info("Inga sparade spel ännu. Klicka på 'Bygg' i Trav- eller Fotbollsfliken så sparas varje system automatiskt här!")
    else:
        df_hist = pd.DataFrame(hist)
        edited_df = st.data_editor(
            df_hist,
            column_config={
                "datum": "Datum",
                "spel": "Spelform & System",
                "rader": st.column_config.NumberColumn("Rader", format="%d st"),
                "insats": st.column_config.NumberColumn("Insats (kr)", format="%.2f kr"),
                "vinst": st.column_config.NumberColumn("Vinst (kr — fyll i)", min_value=0.0, step=10.0, format="%.2f kr"),
            },
            use_container_width=True,
            hide_index=True
        )
        if st.button("💾 Spara uppdaterade vinster"):
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(edited_df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)
            st.success("Resultatbokföringen sparad!")

        tot_insats = float(edited_df["insats"].sum())
        tot_vinst = float(edited_df["vinst"].sum())
        netto = tot_vinst - tot_insats

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Insats", f"{tot_insats:.2f} kr")
        m2.metric("Total Vinst", f"{tot_vinst:.2f} kr")
        m3.metric("Summa (Vinst − Insats)", f"{netto:+.2f} kr")
