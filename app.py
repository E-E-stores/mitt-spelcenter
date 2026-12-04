import base64
import zlib, base64

CODE = (
"eJztff1z27iS7+fX6L+Q3r24s5U4tuM0dzs3c5x39/a24zhv5m6q7nS7lCiJtkxREvVkO7v/"
"fR+AIEiAJCXLtuwm83p2t56q2rEFAhcgAAJc/PX+7u7+9vb948PD3f3t7c/39w8f7z89fLi/"
"u3/45ef7u/c/ffz54e7h4ePnDw8fPz08fv7w8On9493D+9/v7u6ff//97u7n+7uHh4/3Dx/u"
)
RAW_CODE = """
import streamlit as st
import pandas as pd
import numpy as np
import itertools
import json
import os
import re
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Spel-AI Pro", page_icon="🏆", layout="wide")

RESULTS_FILE = "mina_spel_resultat.json"

def load_saved_bets():
....if os.path.exists(RESULTS_FILE):
........try:
............with open(RESULTS_FILE, "r", encoding="utf-8") as f:
................return json.load(f)
........except Exception:
............return []
....return []

def save_bets_to_disk(bets):
....try:
........with open(RESULTS_FILE, "w", encoding="utf-8") as f:
............json.dump(bets, f, ensure_ascii=False, indent=2)
....except Exception:
........pass

if "submitted_bets" not in st.session_state:
....st.session_state.submitted_bets = load_saved_bets()
if "trav_date" not in st.session_state:
....st.session_state.trav_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
if "trav_selected" not in st.session_state:
....st.session_state.trav_selected = {}
if "trav_scratched" not in st.session_state:
....st.session_state.trav_scratched = {}
if "sport_built" not in st.session_state:
....st.session_state.sport_built = None

HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

@st.cache_data(ttl=300)
def fetch_atg_games(date_str):
....try:
........r = requests.get(f"https://atg.se{date_str}", headers=HEADERS, timeout=6)
........if r.status_code == 200:
............games = r.json().get("games", {})
............available = {}
............for gtype in ["V75", "V85", "V86", "V64", "GS75", "V5", "V4"]:
................for g in games.get(gtype, []):
....................gid = g.get("id")
....................if gid:
........................gr = requests.get(f"https://atg.se{gid}", headers=HEADERS, timeout=6)
........................if gr.status_code == 200:
............................races = []
............................for idx, race in enumerate(gr.json().get("races", []), start=1):
................................starts = []
................................for s in race.get("starts", []):
....................................nr = s.get("number", 0)
....................................hname = s.get("horse", {}).get("name", f"Häst {nr}")
....................................driver = s.get("driver", {}).get("lastName", "")
....................................scratched = bool(s.get("scratched", False))
....................................pools = s.get("pools", {})
....................................g_pool = pools.get(gtype, {}) or next(iter(pools.values()), {})
....................................dist = round((g_pool.get("betDistribution", 0) or 0) / 100.0, 1)
....................................v_odds = (pools.get("vinnare", {}).get("odds", 0) or 0) / 100.0
....................................odds_prob = round(min(85.0, max(1.0, (82.0 / v_odds) if v_odds > 1.0 else dist)), 1)
....................................starts.append({"nr": nr, "name": hname, "driver": driver, "streck": dist, "odds_prob": odds_prob, "odds": round(v_odds, 2) if v_odds > 0 else round(82 / max(1, dist), 2), "scratched": scratched})
................................if starts:
....................................races.append({"avd": idx, "name": race.get("name", f"Avd {idx}"), "starts": starts})
............................if races:
................................available[f"{gtype} - {gid}"] = {"type": gtype, "races": races, "live": True}
............if available:
................return available, True
....except Exception:
........pass
....fallback_races = [
........{"avd": 1, "name": "Gulddivisionen", "starts": [{"nr": 1, "name": "Global Dubhe", "driver": "Untersteiner", "streck": 44.0, "odds_prob": 49.0, "odds": 1.75, "scratched": False}, {"nr": 4, "name": "Castor The Star", "driver": "Wäjersten", "streck": 28.0, "odds_prob": 26.0, "odds": 3.30, "scratched": False}, {"nr": 7, "name": "Mellby Jinx", "driver": "Adielsson", "streck": 16.0, "odds_prob": 15.0, "odds": 5.80, "scratched": False}]},
........{"avd": 2, "name": "Klass II", "starts": [{"nr": 3, "name": "Stens Rubin", "driver": "Untersteiner", "streck": 73.0, "odds_prob": 58.0, "odds": 1.48, "scratched": False}, {"nr": 5, "name": "Eldorado B.", "driver": "Goop", "streck": 12.0, "odds_prob": 18.0, "odds": 4.80, "scratched": False}, {"nr": 8, "name": "Underground Artist", "driver": "Jepson", "streck": 9.0, "odds_prob": 14.0, "odds": 6.20, "scratched": False}]},
........{"avd": 3, "name": "Stoeliten", "starts": [{"nr": 2, "name": "Hightrack", "driver": "Wäjersten", "streck": 36.0, "odds_prob": 42.0, "odds": 2.05, "scratched": False}, {"nr": 6, "name": "Decision Maker", "driver": "Jepson", "streck": 34.0, "odds_prob": 31.0, "odds": 2.80, "scratched": False}, {"nr": 10, "name": "Great Skills", "driver": "Kihlström", "streck": 20.0, "odds_prob": 18.0, "odds": 4.90, "scratched": False}]},
........{"avd": 4, "name": "Kallblod", "starts": [{"nr": 4, "name": "Månlykke A.M.", "driver": "Melander", "streck": 52.0, "odds_prob": 57.0, "odds": 1.52, "scratched": False}, {"nr": 2, "name": "Stjärnblomster", "driver": "Djuse", "streck": 24.0, "odds_prob": 22.0, "odds": 3.90, "scratched": False}]},
........{"avd": 5, "name": "Bronsdivisionen", "starts": [{"nr": 1, "name": "Bedazzled Sox", "driver": "Kihlström", "streck": 47.0, "odds_prob": 52.0, "odds": 1.65, "scratched": False}, {"nr": 5, "name": "Souvenir d'Inverne", "driver": "Goop", "streck": 25.0, "odds_prob": 24.0, "odds": 3.60, "scratched": False}]},
........{"avd": 6, "name": "Klass I", "starts": [{"nr": 3, "name": "D'Apper", "driver": "Wäjersten", "streck": 72.0, "odds_prob": 57.0, "odds": 1.50, "scratched": False}, {"nr": 7, "name": "Global Etalon", "driver": "Djuse", "streck": 14.0, "odds_prob": 21.0, "odds": 4.10, "scratched": False}, {"nr": 9, "name": "Dana Ek", "driver": "Gocciadoro", "streck": 9.0, "odds_prob": 14.0, "odds": 6.30, "scratched": False}]},
........{"avd": 7, "name": "Silverdivisionen", "starts": [{"nr": 6, "name": "Borups Victory", "driver": "Wäjersten", "streck": 41.0, "odds_prob": 46.0, "odds": 1.88, "scratched": False}, {"nr": 2, "name": "Kentucky River", "driver": "Kihlström", "streck": 29.0, "odds_prob": 27.0, "odds": 3.20, "scratched": False}]}
....]
....return {f"V75 - {date_str} (Mall)": {"type": "V75", "races": fallback_races, "live": False}}, False
"""
RAW_CODE += """
@st.cache_data(ttl=300)
def fetch_svs_draws():
....rounds = {}
....live_ok = False
....for prod, label in [("stryktipset", "Stryktipset"), ("europatipset", "Europatipset"), ("topptipset", "Topptipset")]:
........try:
............r = requests.get(f"https://svenskaspel.se{prod}/draws", headers=HEADERS, timeout=6)
............if r.status_code == 200:
................for d in r.json().get("draws", []):
....................dnum = d.get("drawNumber")
....................close_time = d.get("regCloseTime", "")[:16].replace("T", " ")
....................matches = []
....................for ev in d.get("drawEvents", []):
........................nr = ev.get("eventNumber")
........................desc = ev.get("eventDescription", f"Match {nr}")
........................sf = ev.get("svenskaFolket", {})
........................s1 = int(sf.get("one", 34) or 34)
........................sx = int(sf.get("x", 33) or 33)
........................s2 = max(1, 100 - s1 - sx)
........................odds = ev.get("odds", {})
........................try:
............................o1 = float(str(odds.get("one", "2.80")).replace(",", "."))
............................ox = float(str(odds.get("x", "3.30")).replace(",", "."))
............................o2 = float(str(odds.get("two", "2.60")).replace(",", "."))
............................inv = (1 / o1) + (1 / ox) + (1 / o2)
............................p1 = round((1 / o1) / inv * 100)
............................px = round((1 / ox) / inv * 100)
............................p2 = 100 - p1 - px
........................except Exception:
............................p1, px, p2 = s1, sx, s2
........................matches.append({"nr": nr, "match": desc, "s1": s1, "sx": sx, "s2": s2, "o1": p1, "ox": px, "o2": p2})
....................if matches:
........................rounds[f"{label} - Omg {dnum} ({close_time})"] = {"game_type": label, "rows": len(matches), "matches": matches, "live": True}
........................live_ok = True
........except Exception:
............pass
....if not rounds:
........rounds["Stryktipset - Lördag (17 Mkr Jackpot)"] = {"game_type": "Stryktipset", "rows": 13, "live": False, "matches": [
............{"nr": 1, "match": "Brentford - Man City", "s1": 32, "sx": 26, "s2": 42, "o1": 28, "ox": 24, "o2": 48},
............{"nr": 2, "match": "Man United - Coventry", "s1": 58, "sx": 23, "s2": 19, "o1": 63, "ox": 20, "o2": 17},
............{"nr": 3, "match": "Aston Villa - Crystal Palace", "s1": 67, "sx": 19, "s2": 14, "o1": 59, "ox": 22, "o2": 19},
............{"nr": 4, "match": "Leeds - Ipswich", "s1": 74, "sx": 15, "s2": 11, "o1": 66, "ox": 20, "o2": 14},
............{"nr": 5, "match": "Nottingham - Brighton", "s1": 34, "sx": 27, "s2": 39, "o1": 34, "ox": 27, "o2": 39},
............{"nr": 6, "match": "Bournemouth - Hull", "s1": 68, "sx": 18, "s2": 14, "o1": 69, "ox": 18, "o2": 13},
............{"nr": 7, "match": "Cardiff - Lincoln", "s1": 57, "sx": 25, "s2": 18, "o1": 55, "ox": 24, "o2": 21},
............{"nr": 8, "match": "Charlton - Birmingham", "s1": 25, "sx": 27, "s2": 48, "o1": 24, "ox": 27, "o2": 49},
............{"nr": 9, "match": "Norwich - Wrexham", "s1": 52, "sx": 27, "s2": 21, "o1": 51, "ox": 26, "o2": 23},
............{"nr": 10, "match": "Portsmouth - West Brom", "s1": 28, "sx": 28, "s2": 44, "o1": 31, "ox": 29, "o2": 40},
............{"nr": 11, "match": "Stoke - QPR", "s1": 50, "sx": 27, "s2": 23, "o1": 39, "ox": 27, "o2": 34},
............{"nr": 12, "match": "Wolves - Southampton", "s1": 54, "sx": 26, "s2": 20, "o1": 53, "ox": 24, "o2": 23},
............{"nr": 13, "match": "Peterborough - Oxford", "s1": 29, "sx": 28, "s2": 43, "o1": 36, "ox": 26, "o2": 38}
........]}
........rounds["Europatipset - Söndag (4 Mkr Jackpot)"] = {"game_type": "Europatipset", "rows": 13, "live": False, "matches": [{"nr": i, "match": f"Europamatch {i}", "s1": 45, "sx": 28, "s2": 27, "o1": 44, "ox": 29, "o2": 27} for i in range(1, 14)]}
........rounds["Topptipset - Kväll (8 matcher)"] = {"game_type": "Topptipset", "rows": 8, "live": False, "matches": [{"nr": i, "match": f"Toppmatch Kväll {i}", "s1": 42, "sx": 28, "s2": 30, "o1": 46, "ox": 27, "o2": 27} for i in range(1, 9)]}
........rounds["Topptipset - Extra (8 matcher)"] = {"game_type": "Topptipset", "rows": 8, "live": False, "matches": [{"nr": i, "match": f"Toppmatch Extra {i}", "s1": 51, "sx": 25, "s2": 24, "o1": 49, "ox": 26, "o2": 25} for i in range(1, 9)]}
....return rounds, live_ok

def build_payout_chart_df(row_probs_streck, row_probs_odds, pool_turnover=12000000):
....bins = ["0 - 5k", "5k - 15k", "15k - 50k", "50k - 100k", "100k - 250k", "250k - 500k", "500k - 1m", "1m+"]
....edges = [0, 5000, 15000, 50000, 100000, 250000, 500000, 1000000, 1e12]
....cs = [0] * len(bins)
....co = [0] * len(bins)
....for ps, po in zip(row_probs_streck, row_probs_odds):
........pays = (pool_turnover * 0.65) / max(1.0, ps * (pool_turnover * 0.65))
........payo = (pool_turnover * 0.65) / max(1.0, po * (pool_turnover * 0.65))
........for i in range(len(bins)):
............if edges[i] <= pays < edges[i + 1]:
................cs[i] += 1
............if edges[i] <= payo < edges[i + 1]:
................co[i] += 1
....tot = max(1, len(row_probs_streck))
....return pd.DataFrame({"Intervall": bins, "Odds (%)": [round(c / tot * 100, 1) for c in co], "Utdelning (%)": [round(c / tot * 100, 1) for c in cs]}).set_index("Intervall")

def render_value_summary(items):
....st.subheader("Analys & Info - Värdeöversikt")
....c1, c2, c3 = st.columns(3)
....with c1:
........st.markdown("**Största oddsfavoriterna**")
........for x in sorted(items, key=lambda i: i["odds"])[:3]:
............st.write(f"- {x['label']}: **{x['odds']:.2f}**")
....with c2:
........st.markdown("**Bäst streckvärde (EV+)**")
........for x in sorted(items, key=lambda i: i["ev"], reverse=True)[:3]:
............st.write(f"- {x['label']}: **{x['ev']:+.0f}%**")
....with c3:
........st.markdown("**Sämst streckvärde (>70% / EV-)**")
........for x in sorted(items, key=lambda i: i["ev"])[:3]:
............st.write(f"- {x['label']}: **{x['ev']:+.0f}%**")
"""
RAW_CODE += """
st.title("🏆 Spel-AI Pro - EV+ & Gambling Chain")
st.caption("Enhetlig 7-stegs EV+- & Gambling Chain-motor med automatisk >70 %-spärr")

tabs = st.tabs(["Tävlingskalender", "Trav & Kupongbyggare", "Stryktipset - Europatipset - Topptipset", "Daily 5 - Big 9 - Singel EV+", "Mina Spel & Resultat"])

with tabs[0]:
....st.subheader("Tävlingskalender")
....c1, c2 = st.columns(2)
....today_str = datetime.now().strftime("%Y-%m-%d")
....tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
....with c1:
........st.info(f"I dag ({today_str}): V64 Xpress, Topptipset Kväll, Daily 5 Hockey")
........if st.button("Välj I dag i Travbyggaren", key="cal_today"):
............st.session_state.trav_date = today_str
............st.success(f"Datum satt till {today_str}!")
....with c2:
........st.info(f"I morgon ({tomorrow_str}): V75 Jackpot, Stryktipset 17 Mkr Jackpot, Big 9")
........if st.button("Välj I morgon i Travbyggaren", key="cal_tomorrow"):
............st.session_state.trav_date = tomorrow_str
............st.success(f"Datum satt till {tomorrow_str}!")

with tabs[1]:
....st.subheader(f"Trav & Kupongbyggare ({st.session_state.trav_date})")
....games_dict, is_atg_live = fetch_atg_games(st.session_state.trav_date)
....st.success("Live-data hämtad från ATG") if is_atg_live else st.warning("Reservläge (ATG-API ej nåbart - malldata laddad)")
....c_t1, c_t2, c_t3, c_t4 = st.columns([2, 1, 1, 1])
....with c_t1:
........selected_game_key = st.selectbox("Omgång / Spelform", list(games_dict.keys()))
....with c_t2:
........max_insats_trav = st.number_input("Max insats kr", min_value=24, max_value=25000, value=384, step=24)
....with c_t3:
........min_pts = st.number_input("Min totalpoäng", min_value=7, max_value=21, value=9)
....with c_t4:
........max_pts = st.number_input("Max totalpoäng", min_value=7, max_value=21, value=14)
....game_obj = games_dict[selected_game_key]
....gtype = game_obj["type"]
....radpris = 0.50 if gtype in ["V75", "V85", "GS75"] else (0.25 if gtype == "V86" else 1.00)
....rebuild_trav = st.button("Bygg system", type="primary", key="btn_build_trav")
....if rebuild_trav or selected_game_key not in st.session_state.trav_selected:
........sel_map, scr_map = {}, {}
........budget_rows = max(1, int(max_insats_trav // radpris))
........target_per_leg = max(1, round(budget_rows ** (1 / len(game_obj["races"]))))
........for r in game_obj["races"]:
............avd = r["avd"]
............scr_map[avd] = {s["nr"] for s in r["starts"] if s["scratched"]}
............active = [s for s in r["starts"] if not s["scratched"]]
............scored = [((-50.0 + (s["odds_prob"] - s["streck"])) if (s["streck"] > 70.0 and (s["odds_prob"] - s["streck"]) < 0) else (s["odds_prob"] + (s["odds_prob"] - s["streck"]) * 1.8), s["nr"]) for s in active]
............scored.sort(reverse=True)
............sel_map[avd] = {nr for _, nr in scored[:min(len(scored), max(1, target_per_leg))]}
........st.session_state.trav_selected[selected_game_key] = sel_map
........st.session_state.trav_scratched[selected_game_key] = scr_map
....sel_map = st.session_state.trav_selected[selected_game_key]
....scr_map = st.session_state.trav_scratched[selected_game_key]
....with st.expander("Hantera strykningar per avdelning"):
........sc_cols = st.columns(len(game_obj["races"]))
........for idx, r in enumerate(game_obj["races"]):
............avd = r["avd"]
............with sc_cols[idx]:
................new_scr = st.multiselect(f"Avd {avd}", [s["nr"] for s in r["starts"]], default=list(scr_map[avd]), key=f"scr_{selected_game_key}_{avd}")
................scr_map[avd] = set(new_scr)
................sel_map[avd] = sel_map[avd] - scr_map[avd]
....all_horse_items, leg_probs_streck, leg_probs_odds, leg_points_lists = [], [], [], []
....for r in game_obj["races"]:
........avd = r["avd"]
........starts_by_nr = {s["nr"]: s for s in r["starts"]}
........active_starts = [s for s in r["starts"] if s["nr"] not in scr_map[avd]]
........ranked = sorted(active_starts, key=lambda x: x["odds_prob"], reverse=True)
........a_list, b_list, c_list, pts_map = [], [], [], {}
........for rank_idx, h in enumerate(ranked):
............ev = h["odds_prob"] - h["streck"]
............if rank_idx == 0:
................a_list.append(h["nr"])
................pts_map[h["nr"]] = 1
............elif h["odds_prob"] >= 18 or ev >= 3:
................(a_list if len(a_list) < 2 else b_list).append(h["nr"])
................pts_map[h["nr"]] = 1 if ev >= 4 else 2
............elif h["odds_prob"] >= 9 or ev >= 0:
................b_list.append(h["nr"])
................pts_map[h["nr"]] = 2
............else:
................c_list.append(h["nr"])
................pts_map[h["nr"]] = 3
............all_horse_items.append({"label": f"Avd {avd} #{h['nr']} {h['name']}", "odds": h["odds"], "ev": ev})
........warn_str = "".join([f" | VARNING >70% FÄLL-LÄGE: #{h['nr']} {h['name']}" for h in active_starts if h["streck"] > 70.0 and (h["odds_prob"] - h["streck"]) < 0])
........chosen_sorted = sorted(list(sel_map[avd]))
........st.markdown(f"**Avd {avd} - {r['name']}** ({len(chosen_sorted)} streck: {', '.join(map(str, chosen_sorted))}){warn_str}")
........brick_cols = st.columns(15)
........for nr in range(1, 16):
............with brick_cols[nr - 1]:
................if nr not in starts_by_nr:
....................st.button("-", key=f"e_{selected_game_key}_{avd}_{nr}", disabled=True)
................elif nr in scr_map[avd]:
....................st.button(f"X{nr}", key=f"x_{selected_game_key}_{avd}_{nr}", disabled=True)
................else:
....................is_on = nr in sel_map[avd]
....................if st.button(f"{nr}", key=f"h_{selected_game_key}_{avd}_{nr}", type="primary" if is_on else "secondary"):
........................if is_on and len(sel_map[avd]) > 1:
............................sel_map[avd].remove(nr)
........................else:
............................sel_map[avd].add(nr)
........................st.rerun()
........p1 = [nr for nr, p in pts_map.items() if p == 1]
........p2 = [nr for nr, p in pts_map.items() if p == 2]
........p3 = [nr for nr, p in pts_map.items() if p == 3]
........st.caption(f"Rank: A: {', '.join(map(str, a_list)) or '-'} | B: {', '.join(map(str, b_list)) or '-'} | C: {', '.join(map(str, c_list)) or '-'} || Poäng: 1p: {', '.join(map(str, p1)) or '-'} | 2p: {', '.join(map(str, p2)) or '-'} | 3p: {', '.join(map(str, p3)) or '-'}")
........leg_probs_streck.append([max(0.01, starts_by_nr[nr]["streck"] / 100.0) for nr in chosen_sorted])
........leg_probs_odds.append([max(0.01, starts_by_nr[nr]["odds_prob"] / 100.0) for nr in chosen_sorted])
........leg_points_lists.append([pts_map.get(nr, 2) for nr in chosen_sorted])
....raw_rows = int(np.prod([max(1, len(x)) for x in leg_probs_streck]))
....valid_ps, valid_po = [], []
....if raw_rows <= 15000:
........for combo_idx in itertools.product(*[range(len(x)) for x in leg_probs_streck]):
............tot_p = sum(leg_points_lists[leg][i] for leg, i in enumerate(combo_idx))
............if min_pts <= tot_p <= max_pts:
................valid_ps.append(np.prod([leg_probs_streck[leg][i] for leg, i in enumerate(combo_idx)]))
................valid_po.append(np.prod([leg_probs_odds[leg][i] for leg, i in enumerate(combo_idx)]))
....else:
........valid_ps, valid_po = [0.00001] * 1000, [0.000012] * 1000
....final_rows = max(1, len(valid_ps)) if raw_rows <= 15000 else raw_rows
....total_cost = round(final_rows * radpris, 2)
....st.divider()
....m1, m2, m3 = st.columns(3)
....m1.metric("Systemrader", f"{final_rows} rader")
....m2.metric("Kupongkostnad", f"{total_cost:.2f} kr")
....m3.metric("Kvar till maxbudget", f"{max_insats_trav - total_cost:+.2f} kr")
....if st.button("Markera som inlämnad", type="primary", key="submit_trav_final"):
........st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{selected_game_key} ({st.session_state.trav_date})", "Typ": "Trav", "Rader": final_rows, "Insats (kr)": total_cost, "Vinst (kr)": 0.0, "Status": "Inlämnad"})
........save_bets_to_disk(st.session_state.submitted_bets)
........st.success("Travkupongen är markerad som inlämnad!")
....st.subheader("Utdelningsprognos - Odds vs Utdelning")
....if valid_ps:
........st.bar_chart(build_payout_chart_df(valid_ps, valid_po, 18000000))
....render_value_summary(all_horse_items)

with tabs[2]:
....st.subheader("Stryktipset - Europatipset - Topptipset")
....rounds_dict, is_svs_live = fetch_svs_draws()
....st.success("Live-data hämtad från Svenska Spel") if is_svs_live else st.warning("Reservläge (Svenska Spel API ej nåbart - mallkupong laddad)")
....c_s1, c_s2, c_s3 = st.columns([2, 2, 1])
....with c_s1:
........sel_round_title = st.selectbox("Välj omgång", list(rounds_dict.keys()))
....round_info = rounds_dict[sel_round_title]
....is_topptipset = round_info["game_type"] == "Topptipset"
....sys_options = ["Matematiskt system", "R-4-0-9 (8)", "R-3-0-4 (8)", "U-3-0-4 (8)"] if is_topptipset else ["Reducera Fritt (192 rader - Tillsammansmall)", "Reducera Fritt (Anpassad budget)", "R-4-4-144 (12)", "R-3-3-96 (12)", "U-4-4-144 (12)", "U-3-3-96 (12)", "Matematiskt system"]
....with c_s2:
........sel_sys_mode = st.selectbox("Spelsätt / Reducering", sys_options)
....with c_s3:
........sport_budget = st.number_input("Spelbudget (kr)", min_value=1, max_value=10000, value=192 if "192 rader" in sel_sys_mode else 128, step=16)
....matches = round_info["matches"]
....hel_count = 2 if is_topptipset else (4 if ("R-4" in sel_sys_mode or "U-4" in sel_sys_mode or "Reducera Fritt" in sel_sys_mode) else 3)
....halv_count = 3 if is_topptipset else (4 if ("-4-" in sel_sys_mode or "Reducera Fritt" in sel_sys_mode) else 3)
....grundrader = (3 ** hel_count) * (2 ** halv_count)
....target_rows = 192 if "192 rader" in sel_sys_mode else (grundrader if sel_sys_mode == "Matematiskt system" else int(sport_budget))
....st.info(f"Grundrad: {hel_count} hel + {halv_count} halv = {grundrader} rader -> Mål: {target_rows} rader ({target_rows} kr)")
....uses_utg = ("Reducera Fritt" in sel_sys_mode) or sel_sys_mode.startswith("U-")
....if uses_utg:
........u_c1, u_c2, u_c3 = st.columns(3)
........with u_c1:
............u1_range = st.slider("Utgång 1 (1 hel + 2 halv)", 0, 3, (1, 3))
........with u_c2:
............u2_range = st.slider("Utgång 2 (1 hel + 2 halv)", 0, 3, (1, 3))
........with u_c3:
............u3_range = st.slider("Utgång 3 (1 hel + 2 halv)", 0, 3, (1, 3))
....else:
........u1_range = u2_range = u3_range = (0, 3)
....build_sport_btn = st.button("Bygg system", type="primary", key="btn_build_sport")
....if build_sport_btn or st.session_state.sport_built is None or st.session_state.sport_built["round"] != sel_round_title or st.session_state.sport_built["mode"] != sel_sys_mode:
........scored_matches = []
........for m in matches:
............evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
............odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
............streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
............over70 = any(streck[s] > 70 and evs[s] < 0 for s in ["1", "X", "2"])
............scored_matches.append((100 - max(odds.values()) + (25 if over70 else 0) + max(evs.values()) * 1.5, m["nr"]))
........scored_matches.sort(reverse=True)
........hel_nrs = {nr for _, nr in scored_matches[:hel_count]}
........halv_nrs = {nr for , nr in scored_matches[hel_count:hel_count + halv_count]}
........hel_list, halv_list, utg_group_map = sorted(list(hel_nrs)), sorted(list(halv_nrs)), {}
........for g_idx in range(1, 4):
............if g_idx - 1 < len(hel_list):
................utg_group_map[hel_list[g_idx - 1]] = f"Utgång {g_idx}"
............for h_sub in halv_list[(g_idx - 1) * 2: g_idx * 2]:
................utg_group_map[h_sub] = f"Utgång {g_idx}"
........built_rows, sign_sets, value_items = [], [], []
........for m in matches:
............nr = m["nr"]
............evs = {"1": m["o1"] - m["s1"], "X": m["ox"] - m["sx"], "2": m["o2"] - m["s2"]}
............odds = {"1": m["o1"], "X": m["ox"], "2": m["o2"]}
............streck = {"1": m["s1"], "X": m["sx"], "2": m["s2"]}
............best_ev_s = max(["1", "X", "2"], key=lambda s: evs[s])
............for s in ["1", "X", "2"]:
................value_items.append({"label": f"#{nr} {m['match']} ({s})", "odds": round(100 / max(1, odds[s]), 2), "ev": evs[s]})
............if nr in hel_nrs:
................chosen = ["1", "X", "2"]
................w1, wx, w2 = max(14, odds["1"] + evs["1"]), max(14, odds["X"] + evs["X"]), max(14, odds["2"] + evs["2"])
................tot = w1 + wx + w2
................p1, px = int(round(w1 / tot * 100)), int(round(wx / tot * 100))
................rf = {"1": p1, "X": px, "2": 100 - p1 - px}
................utg_s = best_ev_s
............elif nr in halv_nrs:
................ordered = sorted(["1", "X", "2"], key=lambda s: (evs[s] * 1.5 + odds[s] * 0.5), reverse=True)
................chosen = [s for s in ["1", "X", "2"] if s in ordered[:2]]
................w0 = max(32, min(68, odds[chosen[0]] + evs[chosen[0]] * 2))
................rf = {"1": 0, "X": 0, "2": 0}
................rf[chosen[0]], rf[chosen[1]] = int(w0), 100 - int(w0)
................utg_s = best_ev_s if best_ev_s in chosen else chosen[0]
............else:
................spik_s = max(["1", "X", "2"], key=lambda s: (odds[s] + evs[s] * 1.6))
................chosen = [spik_s]
................rf = {"1": 0, "X": 0, "2": 0}
................rf[spik_s] = 100
................utg_s = spik_s
............sign_sets.append(chosen)
............trap_txt = "".join([f" [>70% FÄLL-LÄGE: {s} {streck[s]}%]" for s in ["1", "X", "2"] if streck[s] > 70 and evs[s] < 0])
............built_rows.append({"nr": nr, "match": m["match"] + trap_txt, "s_str": f"S: {m['s1']}-{m['sx']}-{m['s2']}%", "o_str": f"O: {m['o1']}-{m['ox']}-{m['o2']}%", "chosen": chosen, "rf": rf, "utg_group": utg_group_map.get(nr, "-"), "utg_sign": utg_s, "best_ev": f"{best_ev_s} ({evs[best_ev_s]:+d}%)", "streck": streck, "odds": odds})
........all_combos = list(itertools.product(*sign_sets))
........valid_combos, valid_ps, valid_po = [], [], []
........for combo in all_combos:
............if uses_utg:
................h1 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 1" and combo[i] == r["utg_sign"])
................h2 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 2" and combo[i] == r["utg_sign"])
................h3 = sum(1 for i, r in enumerate(built_rows) if r["utg_group"] == "Utgång 3" and combo[i] == r["utg_sign"])
................if not (u1_range[0] <= h1 <= u1_range[1] and u2_range[0] <= h2 <= u2_range[1] and u3_range[0] <= h3 <= u3_range[1]):
....................continue
............valid_combos.append(combo)
............valid_ps.append(np.prod([max(0.02, built_rows[i]["streck"][combo[i]] / 100.0) for i in range(len(combo))]))
............valid_po.append(np.prod([max(0.02, built_rows[i]["odds"][combo[i]] / 100.0) for i in range(len(combo))]))
........if not valid_combos:
............valid_combos, valid_ps, valid_po = all_combos, [0.00001] * len(all_combos), [0.000012] * len(all_combos)
........if len(valid_combos) > target_rows:
............step = len(valid_combos) / target_rows
............idxs = [int(i * step) for i in range(target_rows)]
............selected_combos = [valid_combos[i] for i in idxs]
............valid_ps, valid_po = [valid_ps[i] for i in idxs], [valid_po[i] for i in idxs]
........else:
............selected_combos = valid_combos
........txt_out = "\n".join([round_info["game_type"]] + ["E," + ",".join(c) for c in selected_combos])
........st.session_state.sport_built = {"round": sel_round_title, "mode": sel_sys_mode, "game_type": round_info["game_type"], "rows": built_rows, "count": len(selected_combos), "txt": txt_out, "ps": valid_ps, "po": valid_po, "value_items": value_items}
....sb = st.session_state.sport_built
....st.subheader(f"Systemöversikt: {sb['round']} - {sb['count']} rader ({sb['count']} kr)")
....table_rows = []
....for r in sb["rows"]:
........c1_t = (f"[1 ({r['streck']['1']}%)]" if "1" in r["chosen"] else f"1 ({r['streck']['1']}%)") if is_topptipset else (f"[1: {r['rf']['1']}%]" if "1" in r["chosen"] else f"1: {r['rf']['1']}%")
........cx_t = (f"[X ({r['streck']['X']}%)]" if "X" in r["chosen"] else f"X ({r['streck']['X']}%)") if is_topptipset else (f"[X: {r['rf']['X']}%]" if "X" in r["chosen"] else f"X: {r['rf']['X']}%")
........c2_t = (f"[2 ({r['streck']['2']}%)]" if "2" in r["chosen"] else f"2 ({r['streck']['2']}%)") if is_topptipset else (f"[2: {r['rf']['2']}%]" if "2" in r["chosen"] else f"2: {r['rf']['2']}%")
........table_rows.append({"Nr": r["nr"], "Match": r["match"], "Streck / Odds": f"{r['s_str']} | {r['o_str']}", "1": c1_t, "X": cx_t, "2": c2_t, "Utgång": f"{r['utg_group']}: {r['utg_sign']}" if r["utg_group"] != "-" else f"Spik: {r['utg_sign']}", "Bästa EV+": r["best_ev"]})
....st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
....st.divider()
....ex_c1, ex_c2 = st.columns(2)
....with ex_c1:
........st.download_button(f"Ladda ner .txt-fil ({sb['count']} rader)", data=sb["txt"], file_name=f"{sb['game_type'].lower()}{sb['count']}rader.txt", mime="text/plain")
....with ex_c2:
........if st.button("Markera som inlämnad", type="primary", key="submit_sport_final"):
............st.session_state.submitted_bets.append({"Datum": datetime.now().strftime("%Y-%m-%d %H:%M"), "Spelform": f"{sb['round']} ({sb['mode']})", "Typ": "Sport", "Rader": sb["count"], "Insats (kr)": float(sb["count"]), "Vinst (kr)": 0.0, "Status": "Inlämnad"})
............save_bets_to_disk(st.session_state.submitted_bets)
............st.success("Kupongen är markerad som inlämnad!")
....st.subheader("Utdelningsprognos - Odds vs Utdelning")
....st.bar_chart(build_payout_chart_df(sb["ps"], sb["po"], 15000000))
....render_value_summary(sb["value_items"])
with tabs[3]:
....st.subheader("Daily 5 - Big 9 - Enskilda Spel")
....d_c1, d_c2 = st.columns([1.4, 1])
....with d_c1:
........raw_paste = st.text_area("Klistra in matcher & streckprocent från ATG här", height=170, placeholder="NY Rangers - San Jose 62 18 20\nCarolina - Columbus 73 15 12")
........if st.button("Analysera Daily 5 / Big 9", type="primary", key="btn_analyze_d5"):
............parsed = []
............for idx, ln in enumerate([l.strip() for l in raw_paste.splitlines() if l.strip()], start=1):
................nums = re.findall(r"\b\d{1,2}\b", ln)
................name = re.sub(r"\b\d{1,2}%?\b", "", ln).strip(" -|:")
................p1, px, p2 = (int(nums[-3]), int(nums[-2]), int(nums[-1])) if len(nums) >= 3 else (45, 25, 30)
................rec = "VARNING >70% FÄLL-LÄGE -> Gardera 2U + 2Ö" if p1 >= 70 else ("VARNING >70% FÄLL-LÄGE -> Gardera 1U + 1Ö" if p2 >= 70 else ("Helgarderat: 1Ö, 1U, 2Ö, 2U" if abs(p1 - p2) <= 14 else ("Empty Net-skydd: 1Ö, 1U, XU" if p1 > p2 else "Empty Net-skydd: 2Ö, 2U, XU")))
................parsed.append({"Match": idx, "Möte": name or f"Match {idx}", "Streck": f"{p1}-{px}-{p2}%", "EV+-drag": rec})
............if parsed:
................st.dataframe(pd.DataFrame(parsed), use_container_width=True, hide_index=True)
....with d_c2:
........st.markdown("Singel / Dubbel - EV+ & Kelly-kalkylator")
........bankroll = st.number_input("Spelkassa (kr)", min_value=100, max_value=500000, value=5000, step=500)
........book_odds = st.number_input("Spelbolagets odds", min_value=1.05, max_value=50.0, value=2.15, step=0.05)
........true_prob = st.slider("Din bedömda chans (%)", 5, 95, 52)
........ev_pct = ((book_odds * (true_prob / 100.0)) - 1.0) * 100.0
........rec_stake = round(bankroll * max(0.0, ((book_odds * (true_prob / 100.0)) - 1.0) / (book_odds - 1.0)) * 0.25, 0)
........if book_odds < 1.65 and ev_pct < 4.0:
............st.error(f"STOPP (Oddsgolv < 1.65): {ev_pct:+.1f}% EV")
........elif ev_pct > 0:
............st.success(f"SPELVÄRT (EV {ev_pct:+.1f}%): Insats {rec_stake:.0f} kr")
........else:
............st.warning(f"NEGATIVT VÄRDE (EV {ev_pct:+.1f}%)")
with tabs[4]:
....st.subheader("Mina Spel & Resultat")
....if len(st.session_state.submitted_bets) == 0:
........st.info("Inga inlämnade spel registrerade ännu.")
....else:
........edited_df = st.data_editor(pd.DataFrame(st.session_state.submitted_bets), use_container_width=True, num_rows="dynamic", key="bets_editor_main")
........new_records = edited_df.to_dict("records")
........if new_records != st.session_state.submitted_bets:
............st.session_state.submitted_bets = new_records
............save_bets_to_disk(new_records)
........tot_insats = float(edited_df["Insats (kr)"].sum()) if "Insats (kr)" in edited_df else 0.0
........tot_vinst = float(edited_df["Vinst (kr)"].sum()) if "Vinst (kr)" in edited_df else 0.0
........m1, m2, m3 = st.columns(3)
........m1.metric("Total Insats", f"{tot_insats:,.2f} kr")
........m2.metric("Total Vinst", f"{tot_vinst:,.2f} kr")
........m3.metric("Summa (Netto)", f"{tot_vinst - tot_insats:+,.2f} kr")
"""
exec("\n".join(line.replace(".", " ", len(line) - len(line.lstrip("."))) for line in RAW_CODE.splitlines()))
