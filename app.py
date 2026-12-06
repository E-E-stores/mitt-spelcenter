from __future__ import annotations

import itertools
import json
import math
import re
from datetime import date, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import streamlit as st

try:
    from curl_cffi import requests as curl_requests
except Exception:
    curl_requests = None
import requests

APP_NAME = "Spel-AI Pro 4.0"
BASE_DIR = Path(__file__).resolve().parent
BET_FILE = BASE_DIR / "submitted_bets.json"
ATG_BASE = "https://www.atg.se/services/racinginfo/v1/api"
KAMBI_BASE = "https://eu-offering-api.kambicdn.com/offering/v2018/atg/listView"
FOOTBALL_DATA_BASE = "https://www.football-data.co.uk/mmz4281"
TRAV_FORMS = ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"]
TRAV_ROW_PRICES = {"V85": .50, "V75": .50, "V86": .25, "GS75": 1., "V64": 1., "V65": 1., "V5": 1., "V4": 2., "V3": 10.}
FOOTBALL_PRODUCTS = {"Stryktipset": "stryktipset", "Europatipset": "europatipset", "Topptipset": "topptipset"}
FOOTBALL_ROW_PRICE = 1.0
OPEN_STRETCH_TRACKS = {"åby", "skellefteå", "färjestad", "östersund", "gävle"}
OPEN_STRETCH_POSTS = {1, 2, 8, 9}
PROFILES = ["Balanserad (AI + Värde)", "Skrälljakt (Max EV+)", "Säker / Favoritbetonad"]

# Svenska Spels systemfamiljer. Garantietiketter återges enligt den angivna systemlistan.
R_SYSTEMS = {
    "R-0-7-16": (0, 7, 16, "12 rätt"),
    "R-3-3-24": (3, 3, 24, "12 rätt"),
    "R-4-0-9": (4, 0, 9, "12 rätt"),
    "R-4-4-24": (4, 4, 24, "11 rätt"),
    "R-4-4-144": (4, 4, 144, "12 rätt"),
    "R-4-6-72": (4, 6, 72, "11 rätt"),
    "R-5-2-108": (5, 2, 108, "12 rätt"),
    "R-6-0-72": (6, 0, 72, "12 rätt"),
    "R-6-3-432": (6, 3, 432, "12 rätt"),
    "R-7-0-162": (7, 0, 162, "12 rätt"),
}
U_SYSTEMS = {
    "U-0-7-16": (0, 7, 16, "12 rätt"),
    "U-3-5-96": (3, 5, 96, "12 rätt"),
    "U-3-6-50": (3, 6, 50, "13 rätt vid U"),
    "U-3-7-98": (3, 7, 98, "13 rätt vid U"),
    "U-4-3-66": (4, 3, 66, "13 rätt vid U"),
    "U-4-4-144": (4, 4, 144, "12 rätt"),
    "U-5-2-108": (5, 2, 108, "12 rätt"),
    "U-5-5-176": (5, 5, 176, "13 rätt vid U"),
    "U-6-0-72": (6, 0, 72, "12 rätt"),
    "U-7-0-162": (7, 0, 162, "12 rätt"),
    "U-9-2-202": (9, 2, 202, "13 rätt vid U"),
}

# ------------------------------ styling ---------------------------------------
def inject_css():
    st.markdown("""
    <style>
    .stApp { background:#f4f6f9; color:#0f172a; font-family:'Segoe UI',Roboto,sans-serif; }
    html, body, [class*="css"] { font-family:'Segoe UI',Roboto,sans-serif; color:#0f172a; }
    .block-container { max-width:1600px; padding-top:1.2rem; }
    .atg-hdr { background:linear-gradient(90deg,#003876 0%,#0055a5 100%); color:#fff; font-weight:800; padding:14px 18px; border-radius:8px 8px 0 0; margin:8px 0 0; }
    .atg-card { background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:12px; margin:8px 0; }
    .atg-card-top { background:#e8eef5; color:#003876; font-weight:800; padding:8px 10px; border-radius:6px; margin:-2px -2px 10px; }
    .tag-spik { background:#16a34a; color:#fff; padding:3px 8px; border-radius:5px; font-weight:800; }
    .tag-las { background:#0284c7; color:#fff; padding:3px 8px; border-radius:5px; font-weight:800; }
    .tag-gard { background:#d97706; color:#fff; padding:3px 8px; border-radius:5px; font-weight:800; }
    .svs-hdr { background:#003057; color:#fff; font-weight:800; padding:12px 16px; border-radius:8px 8px 0 0; }
    .svs-row-even { background:#fff; border:1px solid #cbd5e1; padding:10px; }
    .svs-row-odd { background:#f8fafc; border:1px solid #cbd5e1; padding:10px; }
    .sign-on { background:#003057; color:#fff; border:1px solid #003057; border-radius:6px; padding:5px 10px; font-weight:800; }
    .sign-u { background:#16a34a; color:#fff; border:1px solid #16a34a; border-radius:6px; padding:5px 10px; font-weight:800; }
    .sign-ev { background:#fef3c7; color:#92400e; border:1px solid #f59e0b; border-radius:6px; padding:5px 10px; font-weight:800; }
    .sign-off { background:#fff; color:#334155; border:1px solid #cbd5e1; border-radius:6px; padding:5px 10px; font-weight:700; }
    .badge-red { background:#fee2e2; color:#991b1b; border-radius:999px; padding:3px 9px; font-size:.76rem; font-weight:800; }
    .badge-yellow { background:#fef3c7; color:#92400e; border-radius:999px; padding:3px 9px; font-size:.76rem; font-weight:800; }
    .badge-green { background:#dcfce7; color:#166534; border-radius:999px; padding:3px 9px; font-size:.76rem; font-weight:800; }
    .rank-a { background:#16a34a; color:#fff; padding:3px 7px; border-radius:5px; }
    .rank-b { background:#0284c7; color:#fff; padding:3px 7px; border-radius:5px; }
    .rank-c { background:#64748b; color:#fff; padding:3px 7px; border-radius:5px; }
    .receipt-box { background:#fff; border:1px solid #cbd5e1; border-radius:8px; overflow:hidden; padding:12px; }
    .receipt-hdr { background:#0f172a; color:#fff; font-weight:800; padding:12px; margin:-12px -12px 12px; }
    .kpi-card { background:#f8fafc; border:1px solid #cbd5e1; border-radius:7px; padding:8px; text-align:center; }
    .match-card { background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:10px; margin:6px 0; }
    .match-title { color:#0f172a; font-weight:800; }
    .muted { color:#475569; font-size:.84rem; }
    .receipt { background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:12px; }
    .section-label { color:#003876; font-weight:800; letter-spacing:.02em; }
    div.stButton>button { border-radius:7px; font-weight:700; border-color:#cbd5e1; }
    div.stButton>button[kind="primary"] { background:#003876; border-color:#003876; color:#fff; }
    div[data-testid="stMetric"] { background:#fff; border:1px solid #cbd5e1; padding:9px 12px; border-radius:8px; }
    </style>
    """, unsafe_allow_html=True)

# ------------------------------ network ---------------------------------------
def secret(name: str, default: str = "") -> str:
    try:
        val = st.secrets.get(name, default)
        return str(val) if val is not None else default
    except Exception:
        return default


def make_session():
    if curl_requests is not None:
        try:
            session = curl_requests.Session(impersonate="chrome")
        except Exception:
            session = requests.Session()
    else:
        session = requests.Session()
    user, password, host = secret("PROXY_USER"), secret("PROXY_PASS"), secret("PROXY_HOST")
    if user and password and host:
        proxy = host if "://" in host else "http://" + host
        scheme, rest = proxy.split("://", 1)
        if "@" not in rest:
            proxy = f"{scheme}://{user}:{password}@{rest}"
        session.proxies = {"http": proxy, "https": proxy}
    return session


@st.cache_resource
def http_session():
    return make_session()


def get_json(url: str, params: dict | None = None, timeout: int = 12):
    try:
        r = http_session().get(url, params=params, timeout=timeout, headers={"Accept":"application/json", "User-Agent":"Mozilla/5.0"})
        r.raise_for_status()
        return r.json(), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def get_text(url: str, timeout: int = 15):
    try:
        r = http_session().get(url, timeout=timeout, headers={"User-Agent":"Mozilla/5.0", "Accept":"text/csv,*/*"})
        r.raise_for_status()
        return r.text, None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"

# ------------------------------ helpers ---------------------------------------
def sf(v: Any, default: float = 0.) -> float:
    try:
        if v is None or v == "": return default
        return float(str(v).replace("%", "").replace(",", ".").strip())
    except Exception:
        return default


def clean(v: Any) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


def as_list(v: Any) -> list:
    if isinstance(v, list): return v
    if isinstance(v, dict): return list(v.values())
    return []


def norm_probs(values: Iterable[float]) -> np.ndarray:
    a = np.asarray(list(values), dtype=float)
    a = np.where(np.isfinite(a) & (a > 0), a, .0001)
    return a / a.sum() if a.sum() else np.ones(len(a))/max(1,len(a))


def exact_percentages(values: Iterable[float]) -> list[int]:
    """Largest-remainder integer percentages; always sums to exactly 100."""
    p = norm_probs(values) * 100
    base = np.floor(p).astype(int)
    remainder = 100 - int(base.sum())
    order = np.argsort(-(p-base))
    for i in order[:remainder]: base[i] += 1
    return base.tolist()


def logit(p: float) -> float:
    p = min(max(float(p), 1e-8), 1-1e-8)
    return math.log(p/(1-p))


def sigmoid(x: float) -> float:
    return 1/(1+math.exp(-max(-30,min(30,x))))


def load_bets() -> list[dict]:
    try:
        data = json.loads(BET_FILE.read_text(encoding="utf-8")) if BET_FILE.exists() else []
        return data if isinstance(data,list) else []
    except Exception: return []


def save_bets(rows: list[dict]):
    tmp = BET_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(BET_FILE)


def submit_bet(kind: str, product: str, stake: float, rows: int, description: str, metadata: dict | None = None):
    bets=load_bets(); bets.append({"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"datum":datetime.now().strftime("%Y-%m-%d %H:%M"),"typ":kind,"spel":product,"insats_kr":round(stake,2),"vinst_kr":0.0,"netto_kr":round(-stake,2),"rader":int(rows),"beskrivning":description,"status":"Inlämnad","metadata":metadata or {}}); save_bets(bets)


def sync_budget(prefix: str, row_price: float, default_stake: float = 100.0):
    """Two-way kr/rows controls with stable widget keys."""
    kr_key, row_key, trigger = f"{prefix}_stake", f"{prefix}_rows", f"_{prefix}_sync"
    if trigger not in st.session_state:
        st.session_state[kr_key] = float(default_stake)
        st.session_state[row_key] = max(0, int(default_stake / row_price))
        st.session_state[trigger] = "kr"
    def kr_changed():
        st.session_state[row_key] = max(0, int(float(st.session_state[kr_key]) / row_price + 1e-9))
        st.session_state[trigger] = "kr"
    def rows_changed():
        st.session_state[kr_key] = round(int(st.session_state[row_key]) * row_price, 2)
        st.session_state[trigger] = "rows"
    a,b=st.columns(2)
    with a: st.number_input("Insats (kr)",min_value=0.0,step=1.0,key=kr_key,on_change=kr_changed)
    with b: st.number_input("Antal rader",min_value=0,step=1,key=row_key,on_change=rows_changed)
    return float(st.session_state[kr_key]), int(st.session_state[row_key])


def badge_for(ev: float, profile: str = PROFILES[0]):
    if ev >= 5: return "🟢 VÄRDE EV+", "badge-green"
    if ev <= -10: return "🔴 FÄLL", "badge-red"
    return "🟡 VARNING", "badge-yellow"


def exact_odds_probs(odds: tuple[float,float,float]):
    if all(x>1 for x in odds): return norm_probs([1/x for x in odds])
    return np.array([.43,.27,.30])

# ------------------------------ ATG data --------------------------------------
@st.cache_data(ttl=180, show_spinner=False)
def atg_calendar_days(start_day: str):
    results=[]; errors=[]
    d0=date.fromisoformat(start_day)
    for offset in range(4):
        d=d0+timedelta(days=offset)
        payload,err=get_json(f"{ATG_BASE}/calendar/day/{d.isoformat()}")
        if err: errors.append(f"{d}: {err}")
        elif payload: results.append((d.isoformat(),payload))
    return results, errors


@st.cache_data(ttl=180, show_spinner=False)
def atg_game_cached(game_id: str):
    return get_json(f"{ATG_BASE}/games/{game_id}")


def walk_dicts(node: Any):
    if isinstance(node,dict):
        yield node
        for v in node.values(): yield from walk_dicts(v)
    elif isinstance(node,list):
        for v in node: yield from walk_dicts(v)


def calendar_games(payload: Any, daystr: str):
    out=[]; seen=set()
    for x in walk_dicts(payload):
        gid=x.get("id")
        if gid and str(gid) not in seen and any(k in x for k in ("name","productName","type","startTime")):
            seen.add(str(gid)); out.append({"id":str(gid),"name":clean(x.get("name") or x.get("productName") or x.get("type")),"track":clean(x.get("track") if isinstance(x.get("track"),str) else (x.get("track") or {}).get("name")),"start":clean(x.get("startTime") or x.get("start") or ""),"day":daystr})
    return out


def normalize_races(payload: Any):
    races=payload.get("races",[]) if isinstance(payload,dict) else []
    output=[]
    for ri,race in enumerate(races,1):
        starts=race.get("starts") or race.get("runners") or []
        track=clean((race.get("track") or {}).get("name") if isinstance(race.get("track"),dict) else race.get("track"))
        arr=[]
        for s in starts:
            horse=s.get("horse") or {}; driver=s.get("driver") or {}; num=int(sf(s.get("number"),len(arr)+1))
            arr.append({"number":num,"name":clean(horse.get("name") or s.get("name") or f"Häst {num}"),"driver":clean(driver.get("name")),"win_pct":sf(s.get("winPercentage") or s.get("winPercent")),"driver_pct":sf((driver.get("statistics") or {}).get("winPercentage") or driver.get("winPercentage")),"odds":sf(s.get("odds") or s.get("winOdds")),"market_pct":sf(s.get("betDistribution") or s.get("percentage")),"post":int(sf(s.get("postPosition"),num)),"shoe":clean(s.get("shoe") or s.get("shoes")),"bike":clean(s.get("sulky") or s.get("bike")),"gallops":int(sf(s.get("gallopsLastFive") or s.get("gallopCount"))),"scratched":bool(s.get("scratched")),"track":track,"start_method":clean(race.get("startMethod"))})
        if arr: output.append({"race_no":ri,"track":track,"start_method":clean(race.get("startMethod")),"runners":arr})
    return output


def analyse_horses(runners: list[dict], track: str, day: date):
    if not runners:return []
    form=[]; market=[]
    for h in runners:
        p=h["post"]; method=(h.get("start_method") or "auto").lower(); score=.08
        if "volt" in method and p in (6,7):score+=.18
        elif "auto" in method:
            if p in (4,5):score+=.18
            if "sprint" in method and p==1:score+=.18
        if track.lower() in OPEN_STRETCH_TRACKS and p in OPEN_STRETCH_POSTS:score+=.12
        score+=min(h["win_pct"],50)/100*.65+min(h["driver_pct"],50)/100*.35
        barefoot=("barfota" in h["shoe"].lower() or "utan skor" in h["shoe"].lower())
        if barefoot and day.month not in (12,1,2):score+=.08
        if any(t in h["bike"].lower() for t in ("amerikansk","jänkar","bike")):score+=.06
        score-=min(h["gallops"],5)*.07
        form.append(max(.01,score)); market.append(1/h["odds"] if h["odds"]>1 else max(h["market_pct"],.1))
    fp=norm_probs(form); mp=norm_probs(market); blended=norm_probs(np.exp(.6*np.log(np.maximum(fp,1e-8))+.4*np.log(np.maximum(mp,1e-8))))
    out=[]
    for i,h in enumerate(runners):
        m=h["market_pct"]/100 if h["market_pct"]>1 else h["market_pct"]
        ev=(blended[i]*h["odds"]-1)*100 if h["odds"]>1 else 0
        rank="A" if i<2 else "B" if i<4 else "C"
        over=m>=.68 and ev<=-10
        spik=(blended[i]>=.42 and ev>=-3) or (blended[i]>=.38 and False)
        out.append({**h,"ai_pct":float(blended[i]*100),"market_pct_norm":m*100,"ev":ev,"rank":rank,"points":{"A":3,"B":2,"C":1}[rank],"overbet":over,"spik_candidate":spik})
    return sorted(out,key=lambda x:x["ai_pct"],reverse=True)


def render_trav_tab():
    st.markdown("### 🐎 Trav · ATG")
    top=st.columns([1.2,1.2,1.3,1.2,1.2])
    with top[0]: product=st.selectbox("Spelform",TRAV_FORMS,key="trav_form")
    with top[1]: profile=st.selectbox("Spelprofil",PROFILES,key="trav_profile")
    with top[2]: max_spikes=st.selectbox("Max antal spikar",["Auto","0","1","2","3"],key="trav_max_spikes")
    with top[3]: auto_fell=st.checkbox("Fäll överstreckade favoriter automatiskt",True,key="trav_fell")
    with top[4]: st.metric("Radpris",f"{TRAV_ROW_PRICES[product]:.2f} kr")
    budget, target_rows=sync_budget("trav_budget",TRAV_ROW_PRICES[product],100)
    day=date.fromisoformat(st.session_state.get("active_day",date.today().isoformat()))
    with st.spinner("Hämtar ATG-kalender för idag och tre dagar framåt …"):
        days,errors=atg_calendar_days(day.isoformat())
    if errors: st.warning("Vissa ATG-datum kunde inte hämtas: "+" | ".join(errors[:3]))
    games=[]
    for ds,p in days:games.extend(calendar_games(p,ds))
    relevant=[g for g in games if product.lower() in (g["name"]+" "+g["id"]).lower()]
    if not relevant: relevant=games
    if not relevant:
        st.info("Ingen ATG-omgång kunde identifieras för de kommande fyra dagarna. Övriga flikar fungerar ändå.")
        return
    labels=[f"{g['day']} · {g['name'] or product} · {g['track']} · {g['start']} · {g['id']}" for g in relevant]
    selected=st.selectbox("Omgång",range(len(relevant)),format_func=lambda i:labels[i],key="trav_game_choice")
    game=relevant[selected]
    payload,error=atg_game_cached(game["id"])
    if error or not payload:
        st.warning("ATG:s startlista är tillfälligt otillgänglig: "+str(error or "tomt svar")); return
    races=normalize_races(payload)
    if not races: st.warning("ATG-svaret innehöll inga identifierbara lopp."); return
    st.caption("A/B/C-poäng: A=3, B=2, C=1 · Benter-blend: 60 % form/context + 40 % marknad · barfotaförbud dec–feb")
    selections=[]; race_meta=[]
    for race in races:
        analysed=analyse_horses(race["runners"],race["track"],date.fromisoformat(game["day"]))
        st.markdown(f"**Avdelning {race['race_no']} · {race['track'] or 'Bana'}**")
        if analysed:
            best=analysed[0]
            st.caption(f"AI-kommentar: {best['name']} toppar rankingen med {best['ai_pct']:.1f} % AI-chans. Kontrollera sena ändringar och odds före inlämning.")
        options=[h["number"] for h in analysed if not h["scratched"]]
        key=f"trav_pick_{race['race_no']}"
        default=[h["number"] for h in analysed[:2] if not h["scratched"]]
        if key not in st.session_state:st.session_state[key]=default
        cols=st.columns(min(5,max(1,len(analysed))))
        for j,h in enumerate(analysed):
            with cols[j%len(cols)]:
                label=f"🚫 {h['number']} {h['name']}" if h["scratched"] else f"{h['number']} {h['name']}\n{h['rank']} · {h['points']}p · {h['ai_pct']:.0f}%"
                checked=st.checkbox(label,value=(h["number"] in st.session_state[key]),disabled=h["scratched"],key=f"trav_h_{race['race_no']}_{h['number']}")
                if checked and h["number"] not in st.session_state[key]:st.session_state[key].append(h["number"])
                if not checked and h["number"] in st.session_state[key]:st.session_state[key].remove(h["number"])
        b1,b2=st.columns([1,4])
        with b1:
            if st.button("ALLA",key=f"trav_all_{race['race_no']}"):
                st.session_state[key]=options; st.rerun()
        with b2:
            if st.button("AI-val",key=f"trav_ai_{race['race_no']}"):
                st.session_state[key]=default; st.rerun()
        chosen=[n for n in st.session_state[key] if n in options]
        if not chosen and options:st.warning("Välj minst en häst i avdelningen för att skapa rader.")
        selections.append(chosen); race_meta.append(analysed)
        with st.expander("📊 Hästanalys · A-B-C-rank & Poäng (1–3)"):
            st.dataframe(pd.DataFrame([{"Nr":h["number"],"Häst":h["name"],"Kusk":h["driver"],"AI %":round(h["ai_pct"],1),"Marknad %":round(h["market_pct_norm"],1),"EV %":round(h["ev"],1),"Rank":h["rank"],"Poäng":h["points"],"Spikspärr":("FÄLL" if h["overbet"] else "Kandidat" if h["spik_candidate"] else "—")} for h in analysed]),use_container_width=True,hide_index=True)
    row_count=math.prod(max(1,len(x)) for x in selections)
    # budget target is a ceiling; keep the manually selected structure intact rather than silently pruning horses.
    actual_stake=row_count*TRAV_ROW_PRICES[product]
    c1,c2,c3=st.columns(3);c1.metric("Faktiska rader",f"{row_count:,}".replace(","," "));c2.metric("Faktisk insats",f"{actual_stake:.2f} kr");c3.metric("Budgetmål",f"{budget:.2f} kr")
    if actual_stake>budget:st.warning("Valda hästar ger fler rader än budgetmålet. Systemet har inte kapats automatiskt; minska antal val för att hålla budgeten.")
    receipt="\n".join(f"Avd {i+1}: {', '.join(map(str,picks))}" for i,picks in enumerate(selections))+f"\n{product}: {row_count} rader · {actual_stake:.2f} kr"
    st.text_area("Spelkvitto · ATG / ombud",receipt,height=150,key="trav_receipt")
    st.download_button("Ladda ned travkupong (.txt)",receipt.encode(),file_name=f"{product.lower()}_kupong.txt",mime="text/plain")
    if st.button("✅ Markera som inlämnad",key="trav_submit"):
        submit_bet("Trav",product,actual_stake,row_count,receipt,{"game_id":game["id"],"picks":selections});st.success("Travkupongen sparad i submitted_bets.json.")

# ------------------------------ football --------------------------------------
@st.cache_data(ttl=180, show_spinner=False)
def fetch_svenska_spel_draws(product: str):
    """
    Hämtar samtliga tillgängliga omgångar från Svenska Spels draw-API.
    drawState används endast som metadata – omgångar filtreras aldrig bort på status.
    """
    base = f"https://api.spela.svenskaspel.se/draw/1/{product}/draws"
    payload, err = get_json(base)
    if err:
        return [], err, base

    raw_draws = []
    if isinstance(payload, dict):
        raw_draws = payload.get("draws") or payload.get("data") or payload.get("drawsList") or []
        if not raw_draws:
            # API-varianter kan kapsla listan en nivå längre ned.
            for key in ("result", "response", "content"):
                value = payload.get(key)
                if isinstance(value, dict):
                    raw_draws = value.get("draws") or value.get("data") or []
                    if raw_draws:
                        break
    if isinstance(raw_draws, dict):
        raw_draws = [raw_draws]
    if not isinstance(raw_draws, list):
        raw_draws = []

    normalized = []
    for draw in raw_draws:
        if not isinstance(draw, dict):
            continue
        draw_no = draw.get("drawNumber") or draw.get("number") or draw.get("id")
        events = draw.get("drawEvents") or draw.get("events") or []
        detail_error = None
        if not events and draw_no:
            detail, detail_error = get_json(f"{base}/{draw_no}")
            if not detail_error and isinstance(detail, dict):
                events = detail.get("drawEvents") or detail.get("events") or []
                # Behåll metadata från listsvaret men låt detaljsvaret fylla på.
                merged = dict(draw)
                merged.update({k: v for k, v in detail.items() if v is not None})
                draw = merged

        matches = []
        for ev in events if isinstance(events, list) else []:
            if not isinstance(ev, dict):
                continue
            home = ev.get("homeTeam") or ev.get("home") or {}
            away = ev.get("awayTeam") or ev.get("away") or {}
            if isinstance(home, dict):
                home = home.get("name") or home.get("teamName") or ""
            if isinstance(away, dict):
                away = away.get("name") or away.get("teamName") or ""
            if not home or not away:
                continue
            folk = ev.get("svenskaFolket") or ev.get("betDistribution") or {}
            odds = ev.get("odds") or {}
            matches.append({
                "home": clean(home), "away": clean(away),
                "odds": odds, "folk": folk, "raw": ev
            })

        normalized.append({
            "draw_number": str(draw_no or ""),
            "draw_state": clean(draw.get("drawState") or draw.get("state") or "Okänd status"),
            "draw_date": clean(draw.get("drawDate") or draw.get("date") or draw.get("startTime") or draw.get("closeTime") or ""),
            "name": clean(draw.get("name") or draw.get("productName") or product),
            "matches": matches,
            "raw": draw,
            "detail_error": detail_error,
        })

    # Sortera kronologiskt där datum finns; omgångar utan datum hamnar sist.
    def sort_key(item):
        raw_date = item["draw_date"]
        return (0 if raw_date else 1, raw_date, item["draw_number"])
    normalized.sort(key=sort_key)

    # Om API:t returnerar själva omgången direkt i stället för en draws-lista.
    if not normalized and isinstance(payload, dict):
        events = payload.get("drawEvents") or payload.get("events") or []
        if events:
            matches = []
            for ev in events:
                if not isinstance(ev, dict):
                    continue
                home = ev.get("homeTeam") or ev.get("home") or {}
                away = ev.get("awayTeam") or ev.get("away") or {}
                if isinstance(home, dict): home = home.get("name") or home.get("teamName") or ""
                if isinstance(away, dict): away = away.get("name") or away.get("teamName") or ""
                if home and away:
                    matches.append({"home": clean(home), "away": clean(away),
                                    "odds": ev.get("odds") or {},
                                    "folk": ev.get("svenskaFolket") or ev.get("betDistribution") or {},
                                    "raw": ev})
            normalized.append({
                "draw_number": str(payload.get("drawNumber") or payload.get("number") or ""),
                "draw_state": clean(payload.get("drawState") or payload.get("state") or "Okänd status"),
                "draw_date": clean(payload.get("drawDate") or payload.get("date") or ""),
                "name": clean(payload.get("name") or product),
                "matches": matches, "raw": payload, "detail_error": None
            })
    return normalized, None, base


def fetch_svenska_spel(product: str):
    """Bakåtkompatibelt hjälpanrop: returnerar första omgången med matcher."""
    draws, err, url = fetch_svenska_spel_draws(product)
    if err:
        return [], err, url
    for draw in draws:
        if draw["matches"]:
            return draw["matches"], None, url
    return [], None, url


@st.cache_data(ttl=180,show_spinner=False)
def load_form_csv(country_code: str, league_code: str, season: str):
    url=f"{FOOTBALL_DATA_BASE}/{season}/{country_code}{league_code}.csv"
    txt,err=get_text(url)
    if err:return pd.DataFrame(),err,url
    try:return pd.read_csv(StringIO(txt)),None,url
    except Exception as exc:return pd.DataFrame(),f"CSV-fel: {exc}",url


def form_probs(df: pd.DataFrame,home: str,away: str):
    if df.empty or not {"HomeTeam","AwayTeam","FTHG","FTAG"}.issubset(df.columns):return (.43,.27,.30,"Historisk lagform saknas; neutral grundprofil används.")
    played=df.dropna(subset=["FTHG","FTAG"])
    def points(team):
        rows=played[(played.HomeTeam==team)|(played.AwayTeam==team)].tail(8);vals=[]
        for _,r in rows.iterrows():
            gf,ga=(r.FTHG,r.FTAG) if r.HomeTeam==team else (r.FTAG,r.FTHG)
            vals.append(3 if gf>ga else 1 if gf==ga else 0)
        return float(np.mean(vals)) if vals else 1.0
    delta=max(-.12,min(.12,(points(home)-points(away))*.035))
    p=norm_probs([.43+delta,.27-delta*.15,.30-delta*.85])
    return (*map(float,p),f"Senaste tillgängliga lagresultat: {home} {points(home):.2f} poäng/match, {away} {points(away):.2f}.")


def parse_triplet(obj: Any, keys: tuple[str,...]):
    if not isinstance(obj,dict):return None
    vals=[]
    for k in keys:
        vals.append(sf(obj.get(k),-1))
    return tuple(vals) if all(x>=0 for x in vals) else None


def match_analysis(match: dict,df:pd.DataFrame):
    home,away=match["home"],match["away"]
    form=form_probs(df,home,away)
    oddsobj=match.get("odds") or {}
    odds=parse_triplet(oddsobj,("one","x","two")) or parse_triplet(oddsobj,("1","X","2")) or (0,0,0)
    market=norm_probs([1/x if x>1 else p for x,p in zip(odds,(.43,.27,.30))])
    blended=norm_probs(np.exp(.6*np.log(norm_probs(form[:3]))+.4*np.log(market)))
    pct=exact_percentages(blended)
    folkobj=match.get("folk") or {}
    folk=parse_triplet(folkobj,("one","x","two")) or parse_triplet(folkobj,("1","X","2"))
    if folk is None:folk=tuple(exact_percentages(market))
    else:folk=tuple(exact_percentages(folk))
    ev=[(blended[i]*odds[i]-1)*100 if odds[i]>1 else 0 for i in range(3)]
    statuses=[badge_for(x)[0] for x in ev]
    return {"prob":blended,"pct":pct,"folk":folk,"odds":odds,"ev":ev,"statuses":statuses,"comment":form[3]}


def combos(selection: str):return list(selection)


def build_joker_463(selections: list[str],u_signs: list[str] | None=None):
    if len(selections)!=13:raise ValueError("Jokersystemet kräver 13 matcher.")
    singles=[i for i,s in enumerate(selections) if len(s)==1]
    full=[i for i,s in enumerate(selections) if len(s)==3]
    half=[i for i,s in enumerate(selections) if len(s)==2]
    if len(singles)!=3 or len(full)!=4 or len(half)!=6:raise ValueError("Välj 3 spikar, 4 helgarderingar och 6 halvgarderingar.")
    groups=[[full[0],half[0],half[1]],[full[1],half[2],half[3]],[full[2],half[4],half[5]]]
    rows=[]
    for row in itertools.product(*[combos(s) for s in selections]):
        if all(sum(row[i]==(u_signs[i] if u_signs and u_signs[i] in selections[i] else selections[i][0]) for i in g)==2 for g in groups):rows.append(row)
    if len(rows)!=192:raise ValueError(f"Reduceringsvillkoret gav {len(rows)} rader, inte 192. Kontrollera teckenval och U-nycklar.")
    return rows,groups


def build_weighted_rows(selections:list[str],probabilities:list[list[float]],count:int,u_signs:list[str]|None=None):
    """Deterministic top-likelihood subset; U key row is forcibly included."""
    options=[combos(s) for s in selections]
    if math.prod(len(x) for x in options)<=100000:
        allrows=list(itertools.product(*options))
        def score(row):return sum(math.log(max(probabilities[i]["1X2".index(sign)],1e-10)) for i,sign in enumerate(row))
        allrows.sort(key=score,reverse=True)
        chosen=allrows[:count]
    else:
        rng=np.random.default_rng(42);seen=set()
        for _ in range(max(count*300,10000)):
            row=tuple(rng.choice(options[i],p=norm_probs([probabilities[i]["1X2".index(s)] for s in options[i]])) for i in range(len(options)))
            seen.add(row)
            if len(seen)>=count*3:break
        chosen=sorted(seen,key=lambda r:sum(math.log(max(probabilities[i]["1X2".index(s)],1e-10)) for i,s in enumerate(r)),reverse=True)[:count]
    if u_signs:
        keyrow=tuple(u_signs)
        if len(keyrow)==len(selections) and all(keyrow[i] in options[i] for i in range(len(options))):
            if keyrow in chosen:pass
            elif chosen:chosen[-1]=keyrow
            else:chosen=[keyrow]
    return chosen


def u_key_for_selections(selections:list[str],analyses:list[dict]):
    key=[]
    for i,s in enumerate(selections):
        if len(s)==1:key.append(s)
        else:
            probs=analyses[i]["prob"]
            # U-sign = most likely selected sign; stable deterministic tie-break.
            key.append(max(s,key=lambda x:probs["1X2".index(x)]))
    return key


def export_rows(rows,product):
    return "\n".join([f"{product} – Spel-AI Pro","E,1,X,2"]+[",".join(r) for r in rows])


def render_match_row(i:int,match:dict,analysis:dict,selection:str,model:str,u_sign:str|None=None):
    pct=analysis["pct"];folk=analysis["folk"]
    # status represents the strongest selected outcome, with overbet favorite felling prioritized.
    selected_ev=[analysis["ev"]["1X2".index(s)] for s in selection]
    max_ev=max(selected_ev) if selected_ev else -100
    status,badge=badge_for(max_ev)
    if max_ev<=-10:status,badge="🔴 FÄLL","badge-red"
    st.markdown(f'''<div class="match-card"><div class="match-title">{i+1}. {match['home']} – {match['away']} &nbsp; <span class="{badge}">{status}</span></div><div class="muted">AI: {pct[0]}-{pct[1]}-{pct[2]}% &nbsp; · &nbsp; Streck: {folk[0]}-{folk[1]}-{folk[2]}%'''+(f" &nbsp; · &nbsp; AI-fördelning: 1={pct[0]}% | X={pct[1]}% | 2={pct[2]}%" if model=="Reducera Fritt 1/X/2 %" else "")+"</div></div>",unsafe_allow_html=True)
    cols=st.columns(7)
    for j,s in enumerate(["1","X","2"]):
        with cols[j]:
            label=s+(" (U)" if u_sign==s else "")
            checked=s in selection
            if st.button(("✓ " if checked else "＋ ")+label,key=f"fb_{i}_{s}",type="primary" if checked else "secondary",use_container_width=True):
                new=selection if checked else selection+s
                if checked and len(selection)>1:new=selection.replace(s,"")
                st.session_state[f"fb_selection_{i}"]=new
                st.rerun()
    with cols[3]:st.caption(f"EV 1: {analysis['ev'][0]:+.1f}%")
    with cols[4]:st.caption(f"X: {analysis['ev'][1]:+.1f}%")
    with cols[5]:st.caption(f"2: {analysis['ev'][2]:+.1f}%")
    with cols[6]:st.caption(f"{len(selection)} tecken")
    st.caption(analysis["comment"])


def build_official_family_rows(name:str,selections:list[str],analyses:list[dict],u_system:bool):
    """Build row set of requested size and force U key row. See UI note: guarantees require verified template table."""
    meta=(U_SYSTEMS if u_system else R_SYSTEMS)[name]
    full_n,half_n,row_n,_=meta
    full=[i for i,s in enumerate(selections) if len(s)==3]
    half=[i for i,s in enumerate(selections) if len(s)==2]
    if len(full)!=full_n or len(half)!=half_n:
        raise ValueError(f"{name} kräver {full_n} helgarderingar och {half_n} halvgarderingar. Nuvarande kupong har {len(full)} hel och {len(half)} halv.")
    probs=[{"1X2":a["prob"]} for a in analyses]
    ukey=u_key_for_selections(selections,analyses) if u_system else None
    rows=build_weighted_rows(selections,probs,row_n,ukey)
    return rows,ukey


def render_football_tab():
    st.markdown("### ⚽ Fotboll · Svenska Spel")
    cols=st.columns([1.3,1.3,1.2,1.5])
    with cols[0]:product_name=st.selectbox("Spel",list(FOOTBALL_PRODUCTS),key="fb_product")
    with cols[1]:profile=st.selectbox("Spelprofil",PROFILES,key="fb_profile")
    with cols[2]:max_spikes=st.selectbox("Max antal spikar",["Auto","0","1","2","3"],key="fb_max_spikes")
    with cols[3]:auto_fell=st.checkbox("Fäll överstreckade favoriter automatiskt",True,key="fb_auto_fell")
    budget,target_rows=sync_budget("fb_budget",FOOTBALL_ROW_PRICE,192)
    product=FOOTBALL_PRODUCTS[product_name]
    draws,error,source=fetch_svenska_spel_draws(product)
    if error:st.warning("Svenska Spels live-data kunde inte hämtas just nu: "+error)
    if source:st.caption("Källa: Svenska Spels draw-API · alla returnerade omgångar visas oavsett drawState.")
    available_draws=[d for d in draws if d.get("matches")]
    if available_draws:
        def draw_label(d):
            date_label=d.get("draw_date") or "Datum saknas"
            number_label=f" · omgång {d['draw_number']}" if d.get("draw_number") else ""
            return f"{date_label}{number_label} · {d.get('draw_state') or 'Okänd status'} · {len(d['matches'])} matcher"
        chosen_draw=st.selectbox("Välj omgång",range(len(available_draws)),
                                 format_func=lambda i:draw_label(available_draws[i]),
                                 key=f"fb_draw_{product}")
        matches=available_draws[chosen_draw]["matches"]
        st.caption(f"Vald omgång: {available_draws[chosen_draw].get('name') or product} · {draw_label(available_draws[chosen_draw])}")
    else:
        matches=[]
    if not matches:
        st.info("Ingen aktiv kupong kunde läsas från API:et. Du kan lägga in matcherna manuellt tills API:et svarar.")
        raw=st.text_area("Manuella matcher – Hemmalag;Bortalag (en per rad)",key="fb_manual")
        if st.button("Läs in manuella matcher",key="fb_manual_load"):
            matches=[{"home":p[0].strip(),"away":p[1].strip(),"odds":{},"folk":{}} for line in raw.splitlines() if len(p:=line.split(";"))==2 and all(x.strip() for x in p)]
            st.session_state["fb_manual_matches"]=matches
        matches=st.session_state.get("fb_manual_matches",matches)
    if not matches:return
    # Football-data form lookup is automatic, cache protects upstream service.
    country=st.selectbox("Lagformsdata",["Sverige","England","Tyskland","Spanien","Italien","Frankrike"],key="fb_country")
    codes={"Sverige":("S","SE"),"England":("E","E0"),"Tyskland":("D","D1"),"Spanien":("SP","SP1"),"Italien":("I","I1"),"Frankrike":("F","F1")}
    season_start=date.today().year if date.today().month>=7 else date.today().year-1
    season=f"{season_start%100:02d}{(season_start+1)%100:02d}"
    df,csv_error,csv_url=load_form_csv(*codes[country],season)
    if csv_error:st.warning("Lagformsdata saknas: "+csv_error)
    analyses=[match_analysis(m,df) for m in matches]
    model_options=["Standard (Valfri budget)","Jokersystemet 4-6-3","Reducera Fritt 1/X/2 %","Topptipset Reducerat","Matematiskt system"]+list(R_SYSTEMS)+list(U_SYSTEMS)
    model=st.selectbox("Systemmodell",model_options,index=0,key="fb_system_model")
    topptip=product_name=="Topptipset"
    if topptip and len(matches)!=8:st.warning(f"Topptipset har normalt 8 matcher; API:t gav {len(matches)}.")
    default_selections=( ["1","1X","1X2","1X2","1","1X2","1X2","1X2"] if topptip and len(matches)==8 else ["1X2"]*4+["1X"]*6+["1"]*3 )
    selections=[]
    for i,(m,a) in enumerate(zip(matches,analyses)):
        key=f"fb_selection_{i}"
        if key not in st.session_state:
            # default selection follows best sign, but preserve full coupon options for editing
            best="1X2".index(max("1X2",key=lambda s:a["prob"]["1X2".index(s)]))
            st.session_state[key]=default_selections[i] if i<len(default_selections) else "1X2"
        sel=st.session_state[key]
        u_sign=max(sel,key=lambda s:a["prob"]["1X2".index(s)])
        render_match_row(i,m,a,sel,model,u_sign if model.startswith("U-") else None)
        selections.append(st.session_state.get(key,sel))
    u_signs=u_key_for_selections(selections,analyses)
    rows=[]; system_note=""; u_key=None
    try:
        if model=="Jokersystemet 4-6-3":
            rows,groups=build_joker_463(selections,u_signs)
            system_note="Tre matematiska villkorsgrupper: exakt 2 av 3 U-träffar i varje grupp; fri fjärde helgardering."
        elif model=="Reducera Fritt 1/X/2 %":
            if len(selections)!=13 or [sum(len(s)==n for s in selections) for n in (1,2,3)] != [3,6,4]:
                raise ValueError("Reducera Fritt kräver 13 matcher med 3 spikar, 6 halvor och 4 helgarderingar för exakt 192 rader.")
            probs=[{"1X2":a["prob"]} for a in analyses]
            rows,groups=build_joker_463(selections,u_signs)
            system_note="Exakt 192 rader via tre disjunkta 2-av-3-grupper och en fri helgardering. AI-procent visas i kupongraderna och sammanfattningen."
        elif model=="Topptipset Reducerat":
            if len(selections)!=8:raise ValueError("Topptipset kräver 8 matcher.")
            rows=build_weighted_rows(selections,[{"1X2":a["prob"]} for a in analyses],16)
        elif model=="Matematiskt system":
            rows=list(itertools.product(*[combos(s) for s in selections]))
        elif model in R_SYSTEMS:
            rows,u_key=build_official_family_rows(model,selections,analyses,False)
            system_note=f"Systemmall med {R_SYSTEMS[model][3]} enligt vald systemetikett. Kontrollera officiell nyckelrad innan spel."
        elif model in U_SYSTEMS:
            rows,u_key=build_official_family_rows(model,selections,analyses,True)
            system_note=f"U-nyckelrad obligatoriskt inkluderad · {U_SYSTEMS[model][3]}. U-tecknen visas på varje match."
        else:
            # Standard: generate full combination system, if above row ceiling sample highest-probability rows to target.
            total=math.prod(len(s) for s in selections)
            target=max(0,min(target_rows,int(budget/FOOTBALL_ROW_PRICE)))
            rows=build_weighted_rows(selections,[{"1X2":a["prob"]} for a in analyses],min(target,total))
            system_note="Standardläget anpassar radantalet efter angiven budget. Raderna prioriteras efter AI-sannolikhet."
        if model.startswith("U-") and u_key is None:u_key=u_signs
    except Exception as exc:
        st.error(f"Systemet kunde inte byggas: {exc}")
        rows=[]
    if rows:
        actual_stake=len(rows)*FOOTBALL_ROW_PRICE
        pct_lines="\n".join(f"{i+1}. {m['home']} – {m['away']}: 1={a['pct'][0]}% | X={a['pct'][1]}% | 2={a['pct'][2]}%" for i,(m,a) in enumerate(zip(matches,analyses))) if model=="Reducera Fritt 1/X/2 %" else ""
        u_lines="\n".join(f"{i+1}: {selections[i]} (U: {u_key[i]})" for i in range(len(selections))) if model.startswith("U-") and u_key else ""
        summary=f"SYSTEMKUPONG FÖR OMBUD\n{product_name} · {model}\n{len(rows)} rader · {actual_stake:.2f} kr\n{system_note}\n"
        if u_lines:summary+="\nU-TECKEN PER MATCH\n"+u_lines+"\n"
        if pct_lines:summary+="\nAI-VIKTAD PROCENTFÖRDELNING\n"+pct_lines+"\n"
        summary+="\nKUPONGRADER\n"+"\n".join(",".join(r) for r in rows[:250])
        with st.container(border=True):
            st.markdown("#### 🧾 SYSTEMKUPONG FÖR OMBUD")
            k1,k2,k3=st.columns(3);k1.metric("ANTAL RADER",f"{len(rows):,}".replace(","," "));k2.metric("TOTAL INSATS",f"{actual_stake:.2f} kr");k3.metric("VINSTGARANTI",(R_SYSTEMS.get(model) or U_SYSTEMS.get(model) or (0,0,0,"—"))[3] if model in R_SYSTEMS or model in U_SYSTEMS else "Enligt systemtyp")
            if model in R_SYSTEMS or model in U_SYSTEMS:
                st.warning("Viktigt: garantietiketten visas enligt vald systemvariant, men de genererade raderna är sannolikhetsrankade och inte verifierade mot Svenska Spels officiella nyckelradsmall. Behandla därför inte detta som en certifierad 12-/13-rättsgaranti förrän originalmallen har verifierats.")
            if u_lines:st.markdown("**U-TECKEN**\n\n"+"  \n".join(u_lines.splitlines()))
            if pct_lines:st.markdown("**AI-VIKTAD PROCENTFÖRDELNING · ALLA MATCHER**\n\n"+"  \n".join(pct_lines.splitlines()))
            st.caption(system_note)
            st.text_area("Kopierbar ombudstext",summary,height=260,key="fb_receipt")
        st.download_button("Ladda ned .txt-kupong (E,1,X,2)",export_rows(rows,product_name).encode("utf-8"),file_name=f"{product}_spel-ai-pro.txt",mime="text/plain")
        if st.button("✅ Markera som inlämnad",key="fb_submit"):
            submit_bet("Fotboll",product_name,actual_stake,len(rows),summary,{"model":model,"u_key":u_key,"rows":len(rows)});st.success("Fotbollskupongen sparad i submitted_bets.json.")

# ------------------------------ Kambi / Daily 5 -------------------------------
@st.cache_data(ttl=180,show_spinner=False)
def fetch_kambi(sport:str):
    url=f"{KAMBI_BASE}/{sport}/all/all/all/matches.json"
    return get_json(url,{"lang":"sv_SE","market":"SE","client_id":"2","channel_id":"1","includeParticipants":"true","useCombined":"true","useCombinedLive":"true"})


def parse_kambi(payload:Any,sport_label:str):
    events=[]
    for node in walk_dicts(payload or {}):
        if "event" in node and isinstance(node["event"],dict):events.append(node["event"])
        elif "eventId" in node and ("homeName" in node or "name" in node):events.append(node)
    out=[];seen=set()
    for e in events:
        name=clean(e.get("name") or e.get("englishName"));lower=name.lower()
        if any(x in lower for x in ("esport","e-sport","virtual","2x4min","2x6min")):continue
        eid=str(e.get("id") or e.get("eventId") or name)
        if eid in seen:continue
        seen.add(eid)
        participants=e.get("participants") or []
        home=next((clean(p.get("name")) for p in participants if p.get("participantId")==1),"")
        away=next((clean(p.get("name")) for p in participants if p.get("participantId")==2),"")
        if not home and " - " in name:home,away=[x.strip() for x in name.split(" - ",1)]
        out.append({"id":eid,"name":name or f"{home} – {away}","home":home,"away":away,"start":e.get("start"),"raw":e})
    return out


def render_daily_big_tab():
    st.markdown("### 🏒⚽ Daily 5 & Big 9 · Kambi")
    sport=st.radio("Sport",["Fotboll","Hockey"],horizontal=True,key="kambi_sport")
    slug="football" if sport=="Fotboll" else "ice_hockey"
    payload,error=fetch_kambi(slug)
    if error:st.warning("Kambi-utbudet kunde inte hämtas: "+error)
    matches=parse_kambi(payload,sport) if payload else []
    if not matches:st.info("Inga matcher kunde identifieras just nu. Kambi-data laddas om automatiskt efter cacheperioden.");return
    kind=st.selectbox("Kupongtyp",["Daily 5 Fotboll","Daily 5 Hockey","Nya Big 9 Fotboll"] if sport=="Fotboll" else ["Daily 5 Hockey"],key="kambi_type")
    count=9 if kind.startswith("Nya Big") else 5
    indices=st.multiselect("Välj matcher",range(len(matches)),default=list(range(min(count,len(matches)))),format_func=lambda i:matches[i]["name"],key="kambi_selected")
    stake=st.number_input("Insats (kr)",min_value=0.0,value=50.0,step=1.0,key="kambi_stake")
    st.dataframe(pd.DataFrame([{"Match":matches[i]["name"],"Start":matches[i]["start"]} for i in indices]),use_container_width=True,hide_index=True)
    if st.button("✅ Markera som inlämnad",key="kambi_submit"):
        desc="\n".join(matches[i]["name"] for i in indices);submit_bet("ATG Sport",kind,stake,len(indices),desc,{"matches":[matches[i] for i in indices]});st.success("Kupongen sparad.")

# ------------------------------ single games ----------------------------------
def render_single_bets_tab():
    st.markdown("### 🎯 DD/LD & Enloppsspel")
    st.caption("Spelbeslut och Kelly är beslutsstöd, inte garanti. Ingen rekommendation utan positivt beräknat värde.")
    bankroll=st.number_input("Tillgänglig spelkassa (kr)",min_value=0.0,value=500.0,step=25.0,key="single_bankroll")
    prob=st.slider("Egen vinstsannolikhet (%)",1,99,40,key="single_prob")/100
    odds=st.number_input("Odds",min_value=1.01,value=2.5,step=.05,key="single_odds")
    ev=prob*odds-1;kelly=max(0,ev/(odds-1));quarter=bankroll*kelly*.25
    c=st.columns(3);c[0].metric("Förväntat värde",f"{ev*100:+.1f}%");c[1].metric("Full Kelly",f"{kelly*100:.1f}%");c[2].metric("1/4 Kelly",f"{quarter:.2f} kr")
    if ev<=0:st.warning("Inget positivt EV med angivna antaganden – avstå.")
    kind=st.selectbox("Speltyp",["DD","LD","Top7","Trio","Tvilling","Komb","Vinnare","Plats","Fotboll – singel"])
    desc=st.text_input("Val / beskrivning")
    stake=st.number_input("Insats att registrera (kr)",min_value=0.0,value=round(quarter,2),step=1.0)
    if st.button("✅ Markera som inlämnad",key="single_submit"):
        submit_bet("Enloppsspel",kind,stake,1,desc or kind,{"probability":prob,"odds":odds,"quarter_kelly":quarter});st.success("Spelet sparat.")

# ------------------------------ results ---------------------------------------
def render_results_tab():
    st.markdown("### 📊 Mina Spel & Resultat")
    bets=load_bets()
    if not bets:st.info("Inga spel har registrerats ännu.");return
    df=pd.DataFrame(bets)
    for c in ("insats_kr","vinst_kr","netto_kr","rader"):
        if c not in df:df[c]=0
    edited=st.data_editor(df.drop(columns=["metadata"],errors="ignore"),use_container_width=True,num_rows="dynamic",key="bets_editor",column_config={"id":st.column_config.TextColumn("ID",disabled=True),"insats_kr":st.column_config.NumberColumn("Insats (kr)",min_value=0,format="%.2f"),"vinst_kr":st.column_config.NumberColumn("Vinst (kr)",min_value=0,format="%.2f"),"netto_kr":st.column_config.NumberColumn("Netto (kr)",format="%.2f"),"status":st.column_config.SelectboxColumn("Status",options=["Inlämnad","Vunnen","Förlorad","Återbetalning"])})
    if st.button("Spara spelhistorik",key="save_results"):
        old={str(x.get("id")):x for x in bets};out=[]
        for row in edited.to_dict("records"):
            row["metadata"]=old.get(str(row.get("id")),{}).get("metadata",{});row["netto_kr"]=round(sf(row.get("vinst_kr"))-sf(row.get("insats_kr")),2);out.append(row)
        save_bets(out);st.success("Historiken uppdaterad.");st.rerun()
    total=sum(sf(x.get("insats_kr")) for x in bets);win=sum(sf(x.get("vinst_kr")) for x in bets)
    a,b,c=st.columns(3);a.metric("Total insats",f"{total:.2f} kr");b.metric("Total vinst",f"{win:.2f} kr");c.metric("Nettoresultat",f"{win-total:+.2f} kr")

# ------------------------------ calendar --------------------------------------
def render_calendar_tab():
    st.markdown("### 🗓️ Tävlingskalender")
    chosen=st.date_input("Startdatum",value=date.today(),key="active_day_picker")
    st.session_state["active_day"]=chosen.isoformat()
    days,errors=atg_calendar_days(chosen.isoformat())
    if errors:st.warning("Kalenderfel: "+" | ".join(errors[:3]))
    rows=[]
    for d,p in days:rows.extend([{**g,"datum":d} for g in calendar_games(p,d)])
    if rows:st.dataframe(pd.DataFrame(rows)[["datum","name","track","start","id"]],use_container_width=True,hide_index=True)
    else:st.info("Inga kalenderposter kunde hämtas.")

# -------------------------------- main ----------------------------------------
def main():
    st.set_page_config(page_title=APP_NAME, page_icon="🏆", layout="wide")
    inject_css()
    st.markdown("## 🏆 Spel-AI Pro 4.0 · Analys, kupong och historik")
    refresh_col, status_col = st.columns([1, 4])
    with refresh_col:
        if st.button("↻ Uppdatera live-data", key="global_refresh"):
            st.cache_data.clear()
            st.rerun()
    with status_col:
        st.caption("Automatisk datahämtning · ATG · Svenska Spel · Kambi · Football-data.co.uk")
    tabs = st.tabs([
        "📅 Tävlingskalender",
        "🐎 Trav | V85 · V75 · V86 · GS75 · V64 · V5 · V4",
        "⚽ Fotboll | Stryktipset · Europatipset · Topptipset",
        "🎯 DD/LD & Enloppsspel (Trav & Sport EV+)",
        "🏒 Daily 5 & Big 9 (Live ATG Sport)",
        "📊 Mina Spel & Resultat",
    ])
    with tabs[0]: render_calendar_tab()
    with tabs[1]: render_trav_tab()
    with tabs[2]: render_football_tab()
    with tabs[3]: render_single_bets_tab()
    with tabs[4]: render_daily_big_tab()
    with tabs[5]: render_results_tab()

if __name__=="__main__":
    main()
