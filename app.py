import streamlit as st
import pandas as pd
import numpy as np
import itertools, json, os, re, requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Spel-AI Pro 4.0", page_icon="🏆", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
.stApp{background:#F1F5F9;color:#0F172A}
.stTabs [data-baseweb="tab-list"]{gap:6px;background:#0F172A;padding:6px;border-radius:10px}
.stTabs [data-baseweb="tab"]{background:#1E293B;color:#E2E8F0;border-radius:7px;padding:8px 14px;font-weight:600;border:none}
.stTabs [aria-selected="true"]{background:#10B981!important;color:#0F172A!important;font-weight:800!important}
.atg-hdr{background:#005596;color:#fff;padding:8px 12px;border-radius:8px;font-weight:700;display:flex;justify-content:space-between;margin-bottom:6px}
.atg-card{background:#fff;border:1px solid #D7E0EA;border-radius:8px;margin-bottom:8px;overflow:hidden}
.atg-top{background:#17365D;color:#fff;padding:6px 12px;font-weight:700;font-size:.92rem;display:flex;justify-content:space-between;align-items:center}
.tag-spik{background:#15803D;color:#fff;padding:2px 8px;border-radius:4px;font-size:.78rem;font-weight:800}
.tag-las{background:#2563EB;color:#fff;padding:2px 8px;border-radius:4px;font-size:.78rem;font-weight:800}
.tag-gard{background:#C2410C;color:#fff;padding:2px 8px;border-radius:4px;font-size:.78rem;font-weight:800}
.rcp{background:#fff;border:1px solid #CBD5E1;border-radius:8px;overflow:hidden;margin-bottom:10px}
.rcp-h{background:#17365D;color:#fff;padding:9px 14px;font-weight:800;font-size:.95rem}
.kpi{background:#F8FAFC;border:1px solid #CBD5E1;border-radius:6px;padding:8px 10px}
.svs-r{background:#fff;border:1px solid #DBE3EC;border-radius:6px;padding:7px 10px;margin-bottom:4px}
.s-on{display:inline-block;background:#16A34A;color:#fff;font-weight:800;padding:4px 10px;border-radius:5px;margin-right:3px;min-width:42px;text-align:center}
.s-u{display:inline-block;background:#FDE68A;color:#78350F;border:1px solid #F59E0B;font-weight:800;padding:4px 8px;border-radius:5px;margin-right:3px;min-width:46px;text-align:center}
.s-off{display:inline-block;background:#fff;color:#17365D;border:1px solid #CBD5E1;font-weight:600;padding:4px 10px;border-radius:5px;margin-right:3px;min-width:42px;text-align:center}
.b-red{background:#FEF2F2;color:#B91C1C;border:1px solid #FECACA;padding:2px 6px;border-radius:4px;font-size:.74rem;font-weight:700;margin-left:4px}
.b-grn{background:#DCFCE7;color:#166534;border:1px solid #86EFAC;padding:2px 6px;border-radius:4px;font-size:.74rem;font-weight:700;margin-left:4px}
.live-p{background:#DCFCE7;color:#166534;border:1px solid #86EFAC;padding:3px 10px;border-radius:6px;font-size:.82rem;font-weight:700;display:inline-block;margin-bottom:6px}
.fb-p{background:#FEF9C3;color:#854D0E;border:1px solid #FDE047;padding:3px 10px;border-radius:6px;font-size:.82rem;font-weight:700;display:inline-block;margin-bottom:6px}
div.stButton>button[kind="primary"]{background:#16A34A!important;color:#fff!important;border:none!important;font-weight:700!important;border-radius:999px!important}
div.stButton>button[kind="secondary"]{background:#fff!important;color:#005596!important;border:1.5px solid #B7C9D9!important;font-weight:700!important;border-radius:999px!important}
</style>""", unsafe_allow_html=True)

SAVE_FILE = "mina_spel_resultat.json"
HEADERS = {"User-Agent": "Mozilla/5.0 Chrome/131.0.0.0 Safari/537.36", "Accept": "application/json", "Referer": "https://www." + "atg.se/"}
PROXIES = {"http": "http://" + "juvdbdx-rotate:j6fd2894upmq" + "@" + "p.webshare.io:80/", "https": "http://" + "juvdbdx-rotate:j6fd2894upmq" + "@" + "p.webshare.io:80/"}
RADPRISER = {"V85": 0.60, "V75": 0.60, "V86": 0.25, "V64": 1.0, "V65": 1.0, "GS75": 1.0, "V5": 1.0, "V4": 2.0, "V3": 10.0}

def smart_get(url, timeout=15):
    for prx in (PROXIES, None):
        try:
            r = requests.get(url, headers=HEADERS, proxies=prx, timeout=timeout)
            if r.status_code == 200:
                return r
        except Exception:
            pass
    return None

def load_bets():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except Exception: return []
    return []

def save_bets(b):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f: json.dump(b, f, ensure_ascii=False, indent=2)
    except Exception: pass

for k, v in [("submitted_bets", load_bets()), ("trav_date", datetime.now().strftime("%Y-%m-%d")), ("trav_selected", {}), ("trav_scratched", {})]:
    if k not in st.session_state: st.session_state[k] = v

def score_3f(po, pf, ps):
    po, pf, ps = max(0.005, float(po)), max(0.005, float(pf)), max(0.005, float(ps))
    ev_c = max(0.005, min(0.95, po + (po - ps) * 0.85))
    return max(0.005, 0.45 * po + 0.30 * pf + 0.25 * ev_c)

def trav_mult(h, track, dist, auto):
    sc, tags = 0.0, []
    os_track = any(b in track.lower() for b in ("åby", "aby", "axevalla"))
    sp = int(h.get("spar", h.get("nr", 99)))
    if auto:
        sc += {4: 0.016, 5: 0.026, 6: 0.020}.get(sp, 0.0) - (0.024 if sp == 9 else 0.0) - (0.032 if dist <= 1640 and sp >= 10 else 0.0)
        if dist <= 1640 and sp == 1 and os_track:
            sc += -0.020 if h.get("win_pct", 0) < 22 else 0.016
            tags.append("Sårbar spets Åby/Axevalla" if h.get("win_pct", 0) < 22 else "Spets + Open Stretch")
    else:
        sc += {1: 0.016, 3: 0.016, 6: 0.012, 7: 0.012}.get(sp, 0.0) - (0.014 if sp in (2, 4, 5) else 0.0)
    if os_track and dist >= 2140 and sp in (1, 8, 9, 10, 14, 15):
        sc += 0.024; tags.append("Open Stretch")
    if h.get("win_pct", 10) >= 25: sc += 0.026; tags.append("Segervan")
    if h.get("kusk_pct", 10) >= 16: sc += 0.015; tags.append("Toppkusk")
    if h.get("barfota", 0) == 2: sc += 0.020; tags.append("Barfota r.o.")
    return max(0.82, min(1.24, 1.0 + sc)), tags

@st.cache_data(ttl=240)
def fetch_atg_games(date_str):
    avail, days_sv = {}, ["Mån", "Tis", "Ons", "Tor", "Fre", "Lör", "Sön"]
    base = "https://www." + "atg.se/services/racinginfo/v1/api"
    try: base_dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
    except Exception: base_dt = datetime.now()
    gids = []
    for off in range(7):
        cdt = base_dt + timedelta(days=off)
        cal = smart_get(f"{base}/calendar/day/{cdt.strftime('%Y-%m-%d')}", 15)
        if not cal: continue
        games = cal.json().get("games", {})
        for gt in ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"]:
            for g in games.get(gt, []):
                if g.get("id") and g["id"] not in [x[1] for x in gids]:
                    gids.append((gt, g["id"], cdt, g))
    for gt, gid, cdt, gm in gids[:14]:
        gr = smart_get(f"{base}/games/{gid}", 15)
        if not gr: continue
        races = []
        for idx, rc in enumerate(gr.json().get("races", []), 1):
            trk = (rc.get("track") or {}).get("name") or (gm.get("track") or {}).get("name") or "ATG"
            dist, auto = int(rc.get("distance") or 2140), (rc.get("startMethod") == "auto")
            bf_forbud = str((rc.get("track") or {}).get("countryCode") or "SE").upper() in ("SE", "SWE") and cdt.month in (12, 1, 2)
            raw_h, scr_nrs = [], []
            for s in rc.get("starts", []):
                nr, sp = int(s.get("number", 0)), int(s.get("postPosition", s.get("number", 0)))
                is_scr = bool(s.get("scratched", False))
                if is_scr: scr_nrs.append(nr)
                pools = s.get("pools", {})
                gp = pools.get(gt, {}) or next(iter(pools.values()), {})
                str_p = max(0.5, (gp.get("betDistribution", 0) or 0) / 100.0)
                vo = (pools.get("vinnare", {}).get("odds", 0) or pools.get("WIN", {}).get("odds", 0) or 0) / 100.0
                if vo <= 1.0: vo = max(1.15, round(82.0 / str_p, 2))
                hs = s.get("horse", {}).get("statistics", {}).get("life", {})
                st_c, w_c = int(hs.get("starts", 0) or 0), int((hs.get("placings") or {}).get("first", 0) or 0)
                dy = s.get("driver", {}).get("statistics", {}).get("years", {})
                ly = sorted(dy.keys())[-1] if dy else None
                kp = float(dy[ly].get("winPercentage", 1000)) / 100.0 if ly else 10.0
                sh = s.get("horse", {}).get("shoes", {})
                bf = 0 if bf_forbud else ((0 if (sh.get("front") or {}).get("hasShoe", True) else 1) + (0 if (sh.get("back") or {}).get("hasShoe", True) else 1))
                m, tags = trav_mult({"nr": nr, "spar": sp, "win_pct": (w_c/st_c*100 if st_c else 10), "kusk_pct": kp, "barfota": bf}, trk, dist, auto)
                kusk = " ".join(str(s.get("driver", {}).get(k, "")) for k in ("firstName", "lastName")).strip()
                raw_h.append({"nr": nr, "spar": sp, "namn": s.get("horse", {}).get("name", f"Häst {nr}"), "kusk": kusk, "streck": round(str_p, 1), "inv": (1.0/vo if not is_scr else 0.0), "mult": m, "odds": round(vo, 2), "tags": tags, "scratched": is_scr})
            inv_s = sum(h["inv"] for h in raw_h) or 1.0
            for h in raw_h:
                op = (h["inv"] / inv_s) if not h["scratched"] else 0.0
                h["odds_prob"] = round(op * 100, 1)
                h["s3f"] = score_3f(op, op * h["mult"], h["streck"] / 100.0) if not h["scratched"] else 0.0
            s3_s = sum(h["s3f"] for h in raw_h) or 1.0
            for h in raw_h:
                h["ai_pct"] = round((h["s3f"] / s3_s) * 100, 1) if not h["scratched"] else 0.0
                h["ev"] = round(h["odds_prob"] - h["streck"], 1) if not h["scratched"] else 0.0
            raw_h.sort(key=lambda x: (not x["scratched"], x["ai_pct"]), reverse=True)
            for ri, h in enumerate(raw_h):
                h["rank"] = "STR" if h["scratched"] else ("A" if ri < 2 else ("B" if ri < 4 else "C"))
                h["pts"] = 1 if h["scratched"] else (3 if ri < 2 else (2 if ri < 4 else 1))
            if raw_h:
            if raw_h:
                races.append({"avd": idx, "track": trk, "dist": f"{trk} · {dist}m {'Auto' if auto else 'Volt'}", "horses": raw_h, "scratched": scr_nrs})
        if races:
            avail[f"{gt} · {days_sv[cdt.weekday()]} {cdt.strftime('%Y-%m-%d')} · {races[0]['track']} ({gid})"] = {"type": gt, "races": races}
    if avail: return avail, True
    fb = [{"avd": i+1, "track": "Åby", "dist": f"Åby · 2140m Auto · Lopp {i+1}", "scratched": [], "horses": [
        {"nr": 1, "spar": 1, "namn": "Global Dubhe", "kusk": "J. Untersteiner", "streck": 41.0, "odds_prob": 46.0, "ai_pct": 47.0, "odds": 1.80, "ev": 5.0, "rank": "A", "pts": 3, "tags": ["Open Stretch"], "scratched": False},
        {"nr": 4, "spar": 4, "namn": "Castor The Star", "kusk": "M.A. Djuse", "streck": 28.0, "odds_prob": 26.0, "ai_pct": 25.0, "odds": 3.20, "ev": -2.0, "rank": "A", "pts": 3, "tags": ["Toppkusk"], "scratched": False},
        {"nr": 8, "spar": 8, "namn": "Mellby Jinx", "kusk": "E. Adielsson", "streck": 16.0, "odds_prob": 18.0, "ai_pct": 19.0, "odds": 4.90, "ev": 2.0, "rank": "B", "pts": 2, "tags": ["Open Stretch"], "scratched": False},
        {"nr": 2, "spar": 2, "namn": "Click Bait", "kusk": "P. Lennartsson", "streck": 15.0, "odds_prob": 10.0, "ai_pct": 9.0, "odds": 9.50, "ev": -5.0, "rank": "C", "pts": 1, "tags": [], "scratched": False},
    ]} for i in range(7)]
    return {f"V75 · Åby ({date_str} · Reservmall)": {"type": "V75", "races": fb}}, False
@st.cache_data(ttl=240)
def fetch_svs_rounds():
    rounds, ok = {}, False
    for prod, lbl in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset")]:
        for sub in ("api.spela.", "api.www."):
            r = smart_get("https://" + sub + f"svenskaspel.se/draw/1/{prod}/draws", 12)
            if not r: continue
            for d in r.json().get("draws", []):
                matches = []
                for ev in d.get("drawEvents", []):
                    sf = ev.get("svenskaFolket") or ev.get("distribution") or {}
                    s1, sx = int(sf.get("one", 34) or 34), int(sf.get("x", 33) or 33)
                    s2 = max(1, 100 - s1 - sx)
                    od = ev.get("odds", {})
                    try:
                        o1, ox, o2 = [float(str(od.get(k, "2.8")).replace(",", ".")) for k in ("one", "x", "two")]
                        inv = (1/o1) + (1/ox) + (1/o2)
                        p1, px = round((1/o1)/inv*100), round((1/ox)/inv*100)
                        p2 = 100 - p1 - px
                    except Exception: p1, px, p2 = s1, sx, s2
                    matches.append({"nr": ev.get("eventNumber"), "match": ev.get("eventDescription", ""), "s1": s1, "sx": sx, "s2": s2, "o1": p1, "ox": px, "o2": p2})
                if matches:
                    rounds[f"{lbl} · Omg {d.get('drawNumber')} ({str(d.get('regCloseTime',''))[:10]})"] = {"game_type": lbl, "rows": len(matches), "matches": matches}
                    ok = True
            if ok: break
    if rounds: return rounds, True
    fb_m = [{"nr": i, "match": f"Match {i} (Reservmall)", "s1": 52 if i in (2,4,6) else 45, "sx": 25, "s2": 23 if i in (2,4,6) else 30, "o1": 56 if i in (2,4,6) else 44, "ox": 24, "o2": 20 if i in (2,4,6) else 32} for i in range(1, 14)]
    return {"Stryktipset · Reservmall": {"game_type": "Stryktipset", "rows": 13, "matches": fb_m}}, False

def build_sport_463(matches, mode, u1_r, u2_r, u3_r, gtype):
    n_m = len(matches)
    n_hel, n_halv = (4, 6) if n_m >= 13 else (2, 4)
    scored = []
    for i, m in enumerate(matches):
        ev = {s: m[f"o{s.lower()}"] - m[f"s{s.lower()}"] for s in ["1", "X", "2"]}
        op = {s: m[f"o{s.lower()}"] for s in ["1", "X", "2"]}
        s3 = {s: score_3f(op[s]/100, op[s]/100, m[f"s{s.lower()}"]/100) for s in ["1", "X", "2"]}
        bs = max(["1", "X", "2"], key=lambda s: s3[s])
        top_s = max(["1", "X", "2"], key=lambda s: m[f"s{s.lower()}"])
        fall = ev[top_s] <= -13
        sp_sc = -999 if (fall or ev[top_s] <= -7) else (s3[bs]*100 + (4 if bs == "1" else 0))
        scored.append((sp_sc, i, m, ev, op, s3, bs, top_s, fall))
    rk = [x[1] for x in sorted(scored, reverse=True)]
    n_sp = max(0, n_m - n_hel - n_halv)
    sp_idx, hv_idx, hl_idx = set(rk[:n_sp]), set(rk[n_sp:n_sp+n_halv]), set(rk[n_sp+n_halv:])
    hl_s, hv_s = sorted(list(hl_idx)), sorted(list(hv_idx))
    u_map = {}
    for g in range(1, 4):
        if g-1 < len(hl_s): u_map[hl_s[g-1]] = f"Utgång {g}"
        for hi in hv_s[(g-1)*2:g*2]: u_map[hi] = f"Utgång {g}"
    for eh in hl_s[3:]: u_map[eh] = "Fri hel"
    plan, sets = [], []
    for _, i, m, ev, op, s3, bs, top_s, fall in sorted(scored, key=lambda x: x[1]):
        if i in sp_idx: ch = [bs]
        elif i in hv_idx:
            t2 = sorted(["1", "X", "2"], key=lambda s: s3[s], reverse=True)[:2]
            ch = [s for s in ["1", "X", "2"] if s in t2]
        else: ch = ["1", "X", "2"]
        grp = u_map.get(i, "–")
        bev = max(["1", "X", "2"], key=lambda s: ev[s])
        ul = ch if len(ch) == 1 else ([bev] if bev in ch else [ch[0]])
        plan.append({"nr": m["nr"], "match": m["match"], "chosen": ch, "grp": grp, "ul": ul, "ev": ev, "op": op, "sp": {s: m[f"s{s.lower()}"] for s in ["1","X","2"]}, "bev": bev, "fall": fall, "top_s": top_s})
        sets.append(ch)
    base = list(itertools.product(*sets))
    filt = [c for c in base if (u1_r[0] <= sum(1 for i,s in enumerate(c) if plan[i]["grp"]=="Utgång 1" and s in plan[i]["ul"]) <= u1_r[1]) and (u2_r[0] <= sum(1 for i,s in enumerate(c) if plan[i]["grp"]=="Utgång 2" and s in plan[i]["ul"]) <= u2_r[1]) and (u3_r[0] <= sum(1 for i,s in enumerate(c) if plan[i]["grp"]=="Utgång 3" and s in plan[i]["ul"]) <= u3_r[1])] if n_m >= 13 else base
    if not filt: filt = base
    if len(filt) > 192 and n_m >= 13:
        step = len(filt) / 192
        filt = [filt[int(i * step)] for i in range(192)]
    txt = "\n".join([gtype] + ["E," + ",".join(r) for r in filt])
    return plan, txt, len(base), len(filt)

st.markdown("## 🏆 Spel-AI Pro 4.0 · Analys, kupong och historik")
tabs = st.tabs(["🐎 Trav (Live ATG)", "⚽ Fotboll (Jokersystemet 4-6-3)", "🎯 DD/LD & Enloppsspel", "📊 Mina Spel & Resultat"])

with tabs[0]:
    g_dict, t_live = fetch_atg_games(st.session_state.trav_date)
    st.markdown(f"<span class='{'live-p' if t_live else 'fb-p'}'>{'🟢 Live ATG (7-dagarskalender)' if t_live else '🟡 Reservläge'}</span>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([2, 1, 1])
    pool = c1.selectbox("Omgång", list(g_dict.keys()))
    gd = g_dict[pool]
    gt, races = gd["type"], gd["races"]
    rp = RADPRISER.get(gt, 0.60)
    b_kr = c2.number_input("Max insats (kr)", 12, 20000, 360, 12)
    reb = c3.button("⚙ Bygg system", type="primary", use_container_width=True)
    pk = f"{pool}_{st.session_state.trav_date}"
    if pk not in st.session_state.trav_selected or reb:
        sm = {}
        cands = sorted([(r["horses"][0]["ai_pct"] + r["horses"][0]["ev"], i) for i, r in enumerate(races) if r["horses"] and r["horses"][0]["odds_prob"] >= 33 and r["horses"][0]["ev"] >= -2], reverse=True)
        sp_avds = {i for _, i in cands[:(2 if len(races) >= 7 else 1)]}
        for i, r in enumerate(races):
            act = [h for h in r["horses"] if not h["scratched"]]
            sm[i+1] = [act[0]["nr"]] if i in sp_avds else sorted([h["nr"] for h in act[:3]])
        while np.prod([len(v) for v in sm.values()]) > max(1, int(b_kr // rp)):
            lg = max([k for k, v in sm.items() if len(v) > 1], key=lambda k: len(sm[k]), default=None)
            if not lg: break
            sm[lg] = sm[lg][:-1]
        st.session_state.trav_selected[pk] = sm
    sm = st.session_state.trav_selected[pk]
    rows_t = int(np.prod([len(sm[i+1]) for i in range(len(races))]))
    cost_t = round(rows_t * rp, 2)
    st.session_state["active_trav"] = {"pool": pool, "races": races}
    cl, cr = st.columns([2.2, 1])
    with cl:
        st.markdown(f"<div class='atg-hdr'><span>{gt} · {pool}</span><span>{rows_t} rader × {rp:.2f} = {cost_t:.2f} kr</span></div>", unsafe_allow_html=True)
        for i, r in enumerate(races):
            an = i + 1
            ns = len(sm[an])
            st.markdown(f"<div class='atg-card'><div class='atg-top'><span>AVD {an} · {r['dist']} · Uttagna: {sm[an]}</span><span class='{'tag-spik' if ns==1 else ('tag-las' if ns==2 else 'tag-gard')}'>{'SPIK' if ns==1 else ('LÅS' if ns==2 else 'GARDERING')}</span></div></div>", unsafe_allow_html=True)
            cols = st.columns(16)
            for hn in range(1, 16):
                with cols[hn-1]:
                    if st.button(str(hn), key=f"t_{pk}_{an}_{hn}", type="primary" if hn in sm[an] else "secondary", use_container_width=True):
                        if hn in sm[an] and len(sm[an]) > 1: sm[an].remove(hn)
                        elif hn not in sm[an] and len(sm[an]) < 5: sm[an] = sorted(sm[an] + [hn])
                        st.rerun()
            with cols[15]:
                if st.button("ALLA", key=f"a_{pk}_{an}", use_container_width=True):
                    anrs = [h["nr"] for h in r["horses"] if not h["scratched"] and h["nr"] <= 15]
                    sm[an] = [anrs[0]] if len(sm[an]) >= len(anrs) else anrs
                    st.rerun()
    with cr:
        st.markdown(f"<div class='rcp'><div class='rcp-h'>SPELKVITTO · {gt}</div><div style='padding:10px;display:grid;grid-template-columns:1fr 1fr;gap:8px;'><div class='kpi'><b>RADER</b><br>{rows_t}</div><div class='kpi'><b>INSATS</b><br>{cost_t:.2f} kr</div></div></div>", unsafe_allow_html=True)
        if st.button("✅ Markera som inlämnad", type="primary", key="sub_t", use_container_width=True):
            st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": pool, "Typ": "Trav", "Rader": rows_t, "Insats (kr)": cost_t, "Vinst (kr)": 0.0, "Status": "Inlämnad"})
            save_bets(st.session_state.submitted_bets); st.success("Sparat!")
        with st.expander("📊 A-B-C-rank", expanded=True):
            for i, r in enumerate(races):
                st.markdown(f"**Avd {i+1}** · " + ", ".join(f"[{h['rank']}] #{h['nr']} {h['namn']} ({h['odds_prob']:.0f}%)" for h in r["horses"][:4]))

with tabs[1]:
    r_dict, s_live = fetch_svs_rounds()
    st.markdown(f"<span class='{'live-p' if s_live else 'fb-p'}'>{'🟢 Live Svenska Spel' if s_live else '🟡 Reservläge'}</span>", unsafe_allow_html=True)
    r_name = st.selectbox("Omgång", list(r_dict.keys()))
    rd = r_dict[r_name]
    u1, u2, u3 = st.columns(3)
    u1r = u1.slider("Utgång 1 (1 Hel+2 Halv)", 0, 3, (2, 2))
    u2r = u2.slider("Utgång 2 (1 Hel+2 Halv)", 0, 3, (2, 2))
    u3r = u3.slider("Utgång 3 (1 Hel+2 Halv)", 0, 3, (2, 2))
    plan, txt_out, b_rows, a_rows = build_sport_463(rd["matches"], "joker", u1r, u2r, u3r, rd["game_type"])
    st.session_state["active_sport"] = {"round": r_name, "plan": plan}
    sl, sr = st.columns([2.2, 1])
    with sl:
        for row in plan:
            bg = f"<span class='b-red'>FÄLL {row['top_s']}</span>" if row["fall"] else (f"<span class='b-grn'>EV+ {row['bev']}</span>" if row["ev"][row["bev"]] >= 4 else "")
                        pills = "".join(f"<span class='{'s-u' if (row['grp'] not in ('–','Fri hel') and s in row['ul']) else ('s-on' if s in row['chosen'] else 's-off')}'>{s}{'(U)' if (row['grp'] not in ('–','Fri hel') and s in row['ul']) else ''}</span>" for s in ["1", "X", "2"])
            st.markdown(f"<div class='svs-r' style='display:flex;justify-content:space-between;align-items:center;'><div><b>{row['nr']}. {row['match']}</b> {bg}<br><small>AI {row['op']['1']}-{row['op']['X']}-{row['op']['2']}% · Streck {row['sp']['1']}-{row['sp']['X']}-{row['sp']['2']}% · <b>{row['grp']}</b></small></div><div>{pills}</div></div>", unsafe_allow_html=True)
    with sr:
        st.markdown(f"<div class='rcp'><div class='rcp-h'>SVENSKA SPEL · JOKERSYSTEMET 4-6-3</div><div style='padding:10px;'>Grundrader: <b>{b_rows}</b><br>Enkelrader: <b>{a_rows} ({a_rows} kr)</b></div></div>", unsafe_allow_html=True)
        st.download_button(f"↓ Spara .txt ({a_rows} rader)", txt_out, f"{rd['game_type'].lower()}_{a_rows}.txt", "text/plain", use_container_width=True)
        if st.button("✅ Markera som inlämnad", type="primary", key="sub_s", use_container_width=True):
            st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": r_name, "Typ": "Sport", "Rader": a_rows, "Insats (kr)": float(a_rows), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
            save_bets(st.session_state.submitted_bets); st.success("Sparat!")

with tabs[2]:
    st.subheader("🎯 DD/LD & Enloppsspel (Kopplade till analysen)")
    c_t, c_s = st.columns(2)
    with c_t:
        tc = st.session_state.get("active_trav")
        if tc and len(tc["races"]) >= 2:
            r1, r2 = [h for h in tc["races"][-2]["horses"] if not h["scratched"]][:2], [h for h in tc["races"][-1]["horses"] if not h["scratched"]][:3]
            st.info(f"**DD/LD ({tc['pool']})**: {[h['nr'] for h in r1]} × {[h['nr'] for h in r2]} (6 rader)")
    with c_s:
        sc = st.session_state.get("active_sport")
        if sc:
            for m in [x for x in sc["plan"] if x["ev"][x["bev"]] >= 4][:3]:
                st.success(f"**Singel EV+**: {m['match']} → **{m['bev']}** ({m['ev'][m['bev']]:+d}% EV)")

with tabs[3]:
    st.subheader("📊 Mina Spel & Resultat")
    if not st.session_state.submitted_bets:
        st.info("Inga inlämnade spel ännu.")
    else:
        df = st.data_editor(pd.DataFrame(st.session_state.submitted_bets), use_container_width=True, num_rows="dynamic")
        st.session_state.submitted_bets = df.to_dict("records")
        save_bets(st.session_state.submitted_bets)
        ti, tv = float(df["Insats (kr)"].sum()), float(df["Vinst (kr)"].sum())
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Insats", f"{ti:,.2f} kr"); m2.metric("Total Vinst", f"{tv:,.2f} kr"); m3.metric("Summa (Netto)", f"{tv-ti:+,.2f} kr")
