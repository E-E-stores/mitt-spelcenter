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
    .receipt-box { background:#0f172a; color:#fff; border:1px solid #0f172a; border-radius:8px; overflow:hidden; padding:12px; }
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

def init_shared_date():
    """Initialize the one canonical date shared by Calendar, Trav and Football."""
    if "shared_date" not in st.session_state:
        st.session_state["shared_date"] = date.today()


def sync_shared_date_from_widget(widget_key: str):
    """Copy a tab-specific date widget value to the shared date in on_change."""
    value = st.session_state.get(widget_key)
    if isinstance(value, date):
        st.session_state["shared_date"] = value


def prepare_date_widget(widget_key: str):
    """Seed each uniquely keyed widget from shared_date before rendering it."""
    init_shared_date()
    st.session_state[widget_key] = st.session_state["shared_date"]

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
    session = make_session()
    # Keep one browser-like session so homepage cookies are reused by every API call.
    session.headers.update({
        "Accept": "application/json",
        "Accept-Language": "sv-SE,sv;q=0.9",
        "Origin": "https://spela.svenskaspel.se",
        "Referer": "https://spela.svenskaspel.se/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    })
    return session


def prime_svenska_session():
    """GET the Svenska Spel homepage once per shared session to establish cookies."""
    session = http_session()
    if getattr(session, "_svenska_spel_primed", False):
        return None
    try:
        response = session.get("https://spela.svenskaspel.se/", timeout=15, headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "sv-SE,sv;q=0.9",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        })
        response.raise_for_status()
        setattr(session, "_svenska_spel_primed", True)
        return None
    except Exception as exc:
        # Continue with API calls even if the public homepage is temporarily unavailable.
        setattr(session, "_svenska_spel_primed", True)
        return f"Startsidesession kunde inte etableras: {type(exc).__name__}: {exc}"


def get_json(url: str, params: dict | None = None, timeout: int = 12):
    try:
        session = http_session()
        if "api.spela.svenskaspel.se" in url:
            prime_svenska_session()
        r = session.get(url, params=params, timeout=timeout, headers={
            "Accept":"application/json",
            "Accept-Language":"sv-SE,sv;q=0.9",
            "Origin":"https://spela.svenskaspel.se",
            "Referer":"https://spela.svenskaspel.se/",
            "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        })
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


def _atg_number(value: Any, *, kind: str = "plain") -> float:
    """Normalize ATG numeric values; odds may be hundredths and pools are % or hundredths of %."""
    if isinstance(value, dict):
        # API variants wrap scalar values in objects.
        for key in ("value", "odds", "betDistribution", "percentage", "percent", "winOdds"):
            if key in value and value[key] is not None:
                value = value[key]
                break
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    number = sf(value, 0.0)
    if kind == "odds" and number > 40:
        number /= 100.0
    elif kind == "percent" and number > 100:
        number /= 100.0
    return number


def normalize_races(payload: Any, game_type: str = ""):
    races=payload.get("races",[]) if isinstance(payload,dict) else []
    output=[]
    pool_keys=[]
    if game_type:
        pool_keys.extend([game_type, game_type.lower(), game_type.upper(), game_type.replace("-", "")])
    # ATG payloads can use product-specific aliases; check common pool names too.
    pool_keys.extend(["vinnare", "Vinnare", "winner"])
    for ri,race in enumerate(races,1):
        starts=race.get("starts") or race.get("runners") or []
        track=clean((race.get("track") or {}).get("name") if isinstance(race.get("track"),dict) else race.get("track"))
        arr=[]
        for s in starts:
            horse=s.get("horse") or {}; driver=s.get("driver") or {}; num=int(sf(s.get("number"),len(arr)+1))
            pools=s.get("pools") if isinstance(s.get("pools"),dict) else {}
            winner_pool=pools.get("vinnare") or pools.get("Vinnare") or pools.get("winner") or {}
            raw_odds=(winner_pool.get("odds") if isinstance(winner_pool,dict) else None)
            if raw_odds is None:
                raw_odds=s.get("odds") if s.get("odds") is not None else s.get("winOdds")
            odds=_atg_number(raw_odds,kind="odds")

            raw_distribution=None
            # The selected streckspel's pool is authoritative when available.
            for key in pool_keys:
                pool=pools.get(key)
                if isinstance(pool,dict) and pool.get("betDistribution") is not None:
                    raw_distribution=pool.get("betDistribution")
                    break
            if raw_distribution is None:
                raw_distribution=s.get("betDistribution") if s.get("betDistribution") is not None else s.get("percentage")
            market_pct=_atg_number(raw_distribution,kind="percent")

            arr.append({"number":num,"name":clean(horse.get("name") or s.get("name") or f"Häst {num}"),"driver":clean(driver.get("name")),"win_pct":_atg_number(s.get("winPercentage") or s.get("winPercent"),kind="percent"),"driver_pct":_atg_number((driver.get("statistics") or {}).get("winPercentage") or driver.get("winPercentage"),kind="percent"),"odds":odds,"market_pct":market_pct,"post":int(sf(s.get("postPosition"),num)),"shoe":clean(s.get("shoe") or s.get("shoes")),"bike":clean(s.get("sulky") or s.get("bike")),"gallops":int(sf(s.get("gallopsLastFive") or s.get("gallopCount"))),"scratched":bool(s.get("scratched")),"track":track,"start_method":clean(race.get("startMethod"))})
        if arr: output.append({"race_no":ri,"track":track,"start_method":clean(race.get("startMethod")),"runners":arr})
    return output


def analyse_horses(runners: list[dict], track: str, day: date):
    if not runners: return []
    form=[]; market=[]
    for h in runners:
        p=h["post"]; method=(h.get("start_method") or "auto").lower(); score=.08
        if "volt" in method and p in (6,7): score+=.18
        elif "auto" in method:
            if p in (4,5): score+=.18
            if "sprint" in method and p==1: score+=.18
        if track.lower() in OPEN_STRETCH_TRACKS and p in OPEN_STRETCH_POSTS: score+=.12
        score+=min(h["win_pct"],50)/100*.65+min(h["driver_pct"],50)/100*.35
        barefoot=("barfota" in h["shoe"].lower() or "utan skor" in h["shoe"].lower())
        if barefoot and day.month not in (12,1,2): score+=.08
        if any(t in h["bike"].lower() for t in ("amerikansk","jänkar","bike")): score+=.06
        score-=min(h["gallops"],5)*.07
        form.append(max(.01,score))
        # Prefer the actual game-pool bet distribution; otherwise derive market strength from win odds.
        if h["market_pct"] > 0:
            market.append(h["market_pct"])
        elif h["odds"] > 1:
            market.append(1.0 / h["odds"])
        else:
            market.append(max(h["win_pct"], .1))
    fp=norm_probs(form); mp=norm_probs(market)
    blended=norm_probs(np.exp(.6*np.log(np.maximum(fp,1e-8))+.4*np.log(np.maximum(mp,1e-8))))
    ranked=[]
    for i,h in enumerate(runners):
        m=h["market_pct"]/100 if h["market_pct"]>1 else h["market_pct"]
        ev=(blended[i]*h["odds"]-1)*100 if h["odds"]>1 else 0
        ranked.append({**h,"ai_pct":float(blended[i]*100),"market_pct_norm":m*100,"ev":ev})
    # Rank and points are assigned only AFTER sorting by AI probability.
    ranked.sort(key=lambda x:x["ai_pct"],reverse=True)
    active_rank=0
    for h in ranked:
        if h["scratched"]: rank="STR"; points=0
        else:
            rank="A" if active_rank<2 else "B" if active_rank<4 else "C"
            points={"A":3,"B":2,"C":1}[rank]
            active_rank+=1
        h["rank"]=rank; h["points"]=points
        h["overbet"]=(h["market_pct_norm"]>=68 and h["ev"]<=-10)
        h["spik_candidate"]=(rank=="A" and h["ai_pct"]>=42 and h["ev"]>=-3 and not h["overbet"] and not h["scratched"])
    return ranked


def build_trav_selections(race_analyses:list[list[dict]], budget_rows:int, max_spikes:int=2):
    """Build a probability-ranked system with 1–2 non-overbet spiks and a strict row ceiling."""
    if not race_analyses or budget_rows < 1:
        return [[] for _ in race_analyses], 0

    # One best non-struken/non-grovt-överstreckad A/B horse per race is a spike candidate.
    candidates=[]
    for race_idx, horses in enumerate(race_analyses):
        ordered=sorted(horses,key=lambda h:float(h.get("ai_pct",0)),reverse=True)
        eligible=[h for h in ordered if not h.get("scratched") and not h.get("overbet")]
        if eligible:
            best=eligible[0]
            candidates.append((race_idx,best))
    candidates.sort(key=lambda item:float(item[1].get("ai_pct",0)),reverse=True)

    # Try two spiks first, then one. This makes a 6-leg V64/192-row structure feasible
    # (1×1×3×4×4×4 = 192) while retaining the strongest race favorites.
    max_try=min(2,max(1,int(max_spikes)),len(candidates))
    for spike_count in range(max_try,0,-1):
        spike_map={idx:horse for idx,horse in candidates[:spike_count]}
        per_race=[]
        for idx,horses in enumerate(race_analyses):
            ordered=sorted(horses,key=lambda h:float(h.get("ai_pct",0)),reverse=True)
            if idx in spike_map:
                per_race.append([(1,[spike_map[idx]])])
                continue
            eligible=[h for h in ordered if h.get("rank") in ("A","B") and not h.get("scratched") and not h.get("overbet")]
            # Keep the best A/B runners, with 3–5 selections when the field permits.
            options=[(n,eligible[:n]) for n in (3,4,5) if len(eligible)>=n]
            if not options:
                # Small/exceptional fields: use as many eligible runners as available.
                fallback=[h for h in ordered if not h.get("scratched") and not h.get("overbet")]
                n=min(3,len(fallback))
                options=[(n,fallback[:n])] if n else [(0,[])]
            per_race.append(options)

        best=None
        for combo in itertools.product(*per_race):
            counts=[entry[0] for entry in combo]
            if any(n<1 for n in counts):
                continue
            rows=math.prod(counts)
            if rows>budget_rows:
                continue
            # Maximize budget use; on ties prefer fewer total selections and stronger AI-ranked picks.
            quality=sum(sum(float(h.get("ai_pct",0)) for h in entry[1]) for entry in combo)
            score=(rows,quality,-sum(counts))
            if best is None or score>best[0]:
                best=(score,[entry[1] for entry in combo],rows)
        if best:
            return [[int(h["number"]) for h in selected] for selected in best[1]],best[2]

    # If even a one-spike/three-per-other-leg system exceeds budget, create the
    # largest strictly affordable minimal selection; never return an over-budget coupon.
    fallback=[]
    for horses in race_analyses:
        ordered=[h for h in sorted(horses,key=lambda h:float(h.get("ai_pct",0)),reverse=True) if not h.get("scratched")]
        fallback.append(ordered)
    # Greedily add selections only while the row product remains under the ceiling.
    picks=[[h["number"]] if h else [] for h in fallback]
    rows=math.prod(max(1,len(x)) for x in picks) if picks else 0
    for i,ordered in enumerate(fallback):
        for h in ordered[1:5]:
            trial=[list(x) for x in picks]
            if h["number"] not in trial[i]:
                trial[i].append(h["number"])
            trial_rows=math.prod(max(1,len(x)) for x in trial)
            if trial_rows<=budget_rows:
                picks=trial; rows=trial_rows
    return picks,rows if rows<=budget_rows else 0


def render_trav_tab():
    st.markdown("### 🐎 Trav · ATG")
    top=st.columns([1.45,1.0,1.0,1.2,1.0])
    init_shared_date()
    with top[0]:
        prepare_date_widget("trav_date")
        selected_day=st.date_input("Datum",key="trav_date",on_change=sync_shared_date_from_widget,args=("trav_date",))
        product=st.selectbox("Omgång / Streckspel",TRAV_FORMS,key="trav_form")
    # budget sync values are displayed as the only two numeric controls in the top panel.
    row_price=TRAV_ROW_PRICES[product]
    if "trav_budget_stake" not in st.session_state: st.session_state["trav_budget_stake"]=192.0
    if "trav_budget_rows" not in st.session_state: st.session_state["trav_budget_rows"]=int(192/row_price)
    with top[1]: st.number_input("Insats (kr)",min_value=0.0,step=1.0,key="trav_budget_stake",on_change=lambda:st.session_state.update(trav_budget_rows=int(st.session_state.trav_budget_stake/row_price)))
    with top[2]: st.number_input("Antal rader",min_value=0,step=1,key="trav_budget_rows",on_change=lambda:st.session_state.update(trav_budget_stake=round(st.session_state.trav_budget_rows*row_price,2)))
    with top[3]: build_clicked=st.button("⚙ Bygg system (Omanalysera)",type="primary",key="trav_build",use_container_width=True)
    with top[4]:
        if st.button("↻ Uppdatera omgångar",key="trav_refresh_draws",use_container_width=True):
            st.cache_data.clear(); st.rerun()
    budget=float(st.session_state["trav_budget_stake"]); target_rows=int(st.session_state["trav_budget_rows"])
    day=selected_day if isinstance(selected_day,date) else date.fromisoformat(str(selected_day))
    st.session_state["active_day"]=day.isoformat()
    with st.spinner("Hämtar ATG-kalender och startlistor …"):
        days,errors=atg_calendar_days(day.isoformat())
    if errors: st.warning("Vissa ATG-datum kunde inte hämtas: "+" | ".join(errors[:3]))
    games=[]
    for ds,payload in days: games.extend(calendar_games(payload,ds))
    relevant=[g for g in games if product.lower() in (g["name"]+" "+g["id"]).lower()]
    if not relevant: relevant=games
    if not relevant:
        st.info("Ingen ATG-omgång kunde identifieras för de kommande fyra dagarna."); return
    labels=[f"{g['day']} · {g['name'] or product} · {g['track']} · {g['start']} · {g['id']}" for g in relevant]
    selected=st.selectbox("Välj omgång",range(len(relevant)),format_func=lambda i:labels[i],key="trav_game_choice")
    game=relevant[selected]; payload,error=atg_game_cached(game["id"])
    if error or not payload: st.warning("ATG:s startlista är tillfälligt otillgänglig: "+str(error or "tomt svar")); return
    races=normalize_races(payload, product)
    if not races: st.warning("ATG-svaret innehöll inga identifierbara lopp."); return
    race_analyses=[analyse_horses(r["runners"],r["track"],date.fromisoformat(game["day"])) for r in races]
    if build_clicked or "trav_built_selections" not in st.session_state or st.session_state.get("trav_built_game")!=game["id"]:
        picks,actual=build_trav_selections(race_analyses,target_rows)
        st.session_state["trav_built_selections"]=picks; st.session_state["trav_built_game"]=game["id"]
    selections=st.session_state.get("trav_built_selections",[])
    # Current analysis is shared with DD/LD and single-game tab.
    st.session_state["active_trav_analysis"]={"product":product,"game":game,"races":races,"analyses":race_analyses,"selections":selections,"row_price":row_price}
    row_count=math.prod(max(1,len(x)) for x in selections) if selections else 0
    actual_stake=row_count*row_price
    col_left,col_right=st.columns([2.25,1.05])
    with col_left:
        st.markdown(f'<div class="atg-hdr">{product} · {game["track"] or "ATG"} · INSATS: {row_count} × {row_price:.2f} kr = {actual_stake:.2f} kr</div>',unsafe_allow_html=True)
        for idx,(race,analysed) in enumerate(zip(races,race_analyses)):
            chosen=set(selections[idx] if idx<len(selections) else [])
            count=len(chosen); tag="SPIK" if count==1 else "LÅS" if count==2 else "GARDERING"
            tag_cls="tag-spik" if count==1 else "tag-las" if count==2 else "tag-gard"
            best=analysed[0] if analysed else None
            comment=f'💬 {best["name"]} toppar AI-rankingen med {best["ai_pct"]:.1f} %.' if best else "💬 Ingen analyserbar häst."
            st.markdown(f'<div class="atg-card"><div class="atg-card-top">AVD {idx+1} · {race["track"] or "Bana"} · {race.get("start_method") or "Distans ej angiven"} · Uttagna: {", ".join(map(str,sorted(chosen))) or "—"} &nbsp; <span class="{tag_cls}">{tag}</span></div><div>{comment}</div></div>',unsafe_allow_html=True)
            cols=st.columns([1]*15 + [1.7])
            for j in range(1,16):
                h=next((x for x in analysed if x["number"]==j),None)
                with cols[j-1]:
                    if h is None: st.button("–",key=f"trav_empty_{idx}_{j}",disabled=True,use_container_width=True)
                    elif h["scratched"]: st.button("🚫",key=f"trav_scr_{idx}_{j}",disabled=True,use_container_width=True,help=f'{j} {h["name"]} struken')
                    else:
                        if st.button(str(j),key=f"trav_toggle_{idx}_{j}",type="primary" if j in chosen else "secondary",use_container_width=True):
                            updated=[list(x) for x in selections]
                            if j in updated[idx]: updated[idx].remove(j)
                            else: updated[idx].append(j)
                            st.session_state["trav_built_selections"]=updated; st.rerun()
            with cols[15]:
                if st.button("ALLA",key=f"trav_all_{idx}",use_container_width=True):
                    st.session_state["trav_built_selections"][idx]=[h["number"] for h in analysed if not h["scratched"]]; st.rerun()
    selections=st.session_state.get("trav_built_selections",selections)
    row_count=math.prod(max(1,len(x)) for x in selections) if selections else 0; actual_stake=row_count*row_price
    receipt="\n".join(f"Avd {i+1}: {', '.join(map(str,picks))}" for i,picks in enumerate(selections))+f"\n{product}: {row_count} rader × {row_price:.2f} kr = {actual_stake:.2f} kr"
    with col_right:
        st.markdown('<div class="receipt-box"><div class="receipt-hdr">🧾 SPELKVITTO</div></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-card"><b>ANTAL RADER</b><h3>{row_count:,}</h3></div><div class="kpi-card"><b>TOTAL INSATS</b><h3>{actual_stake:.2f} kr</h3></div><div class="kpi-card"><b>VINSTGARANTI</b><h3>Ej garanterad</h3></div>',unsafe_allow_html=True)
        with st.popover("▣ Kopiera till ombud / Tillsammans",use_container_width=True): st.text_area("Kopierbar ATG-kupong",receipt,height=180,key="trav_receipt_copy")
        st.download_button("↓ Spara .txt",receipt.encode("utf-8"),file_name=f"{product.lower()}_spel-ai-pro.txt",mime="text/plain",use_container_width=True)
        if st.button("✅ Markera som inlämnad",key="trav_submit",use_container_width=True):
            submit_bet("Trav",product,actual_stake,row_count,receipt,{"game_id":game["id"],"picks":selections}); st.success("Travkupongen sparad i submitted_bets.json.")
        with st.expander("📊 Hästanalys · A-B-C-rank & Poäng (1–3)"):
            st.caption("Sortering efter ai_pct: topp 2 A · 3p, plats 3–4 B · 2p, resterande C · 1p. Strukna markeras STR.")
            for i,analys in enumerate(race_analyses):
                st.markdown(f"**Avdelning {i+1}**")
                st.dataframe(pd.DataFrame([{"Nr":h["number"],"Häst":h["name"],"Kusk":h["driver"],"Odds":h["odds"],"Streck %":round(h["market_pct_norm"],1),"AI %":round(h["ai_pct"],1),"EV %":round(h["ev"],1),"Rank":h["rank"],"Poäng":h["points"]} for h in analys]),use_container_width=True,hide_index=True)


# ------------------------------ football --------------------------------------
def _dig_first(node: Any, keys: tuple[str, ...]):
    if isinstance(node, dict):
        for key in keys:
            if key in node and node[key] not in (None, ""):
                return node[key]
        for value in node.values():
            found = _dig_first(value, keys)
            if found not in (None, ""):
                return found
    elif isinstance(node, list):
        for value in node:
            found = _dig_first(value, keys)
            if found not in (None, ""):
                return found
    return None


def _draw_date_value(draw: dict) -> str:
    raw = _dig_first(draw, ("drawDate", "startTime", "closeTime", "stopTime", "drawStartTime", "date"))
    if raw is None:
        return ""
    if isinstance(raw, (int, float)):
        try:
            # Svenska Spel date values may be milliseconds or seconds.
            stamp = raw / 1000 if raw > 10_000_000_000 else raw
            return datetime.fromtimestamp(stamp).date().isoformat()
        except Exception:
            return ""
    value = clean(raw)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except Exception:
        m = re.search(r"(20\d{2}-\d{2}-\d{2})", value)
        return m.group(1) if m else ""


def _draw_stop_label(draw: dict) -> str:
    raw = _dig_first(draw, ("stopTime", "closeTime", "salesStopTime", "drawCloseTime", "startTime"))
    if raw is None:
        return ""
    value = clean(raw)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.strftime("%H:%M")
    except Exception:
        m = re.search(r"T(\d{2}:\d{2})", value)
        return m.group(1) if m else ""


def _extract_draw_list(payload: Any) -> list[dict]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("draws", "data", "drawList", "drawsList", "items"):
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
        if isinstance(value, dict):
            nested = _extract_draw_list(value)
            if nested:
                return nested
    if _dig_first(payload, ("drawNumber", "drawId")) is not None:
        return [payload]
    return []


def _extract_events(payload: Any) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    for key in ("drawEvents", "events", "matches"):
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
        if isinstance(value, dict):
            nested = value.get("drawEvents") or value.get("events") or value.get("items")
            if isinstance(nested, list):
                return [x for x in nested if isinstance(x, dict)]
    # Some API responses wrap the draw object.
    for key in ("draw", "data", "result"):
        value = payload.get(key)
        if isinstance(value, dict):
            found = _extract_events(value)
            if found:
                return found
    return []


def _normalize_draw_matches(events: list[dict]) -> list[dict]:
    matches=[]
    for ev in events:
        home=ev.get("homeTeam") or ev.get("home") or ev.get("team1") or {}
        away=ev.get("awayTeam") or ev.get("away") or ev.get("team2") or {}
        if isinstance(home,dict): home=home.get("name") or home.get("teamName") or home.get("displayName") or ""
        if isinstance(away,dict): away=away.get("name") or away.get("teamName") or away.get("displayName") or ""
        if not home or not away:
            # A few draw-event schemas keep names in participants.
            participants=ev.get("participants") or []
            if len(participants)>=2:
                home=home or (participants[0].get("name") if isinstance(participants[0],dict) else "")
                away=away or (participants[1].get("name") if isinstance(participants[1],dict) else "")
        if home and away:
            matches.append({"home":clean(home),"away":clean(away),"odds":ev.get("odds") or {},"folk":ev.get("svenskaFolket") or ev.get("betDistribution") or {},"raw":ev})
    return matches


@st.cache_data(ttl=180, show_spinner=False)
def fetch_svenska_spel_draws(product: str):
    """Fetch every draw and its detail events using one cookie-bearing browser session."""
    prime_error=prime_svenska_session()
    slugs=[product]
    if product=="topptipset":
        slugs=["topptipset", "topptipsetfamily"]
    errors=[]; collected=[]; used_urls=[]
    list_urls=[f"https://api.spela.svenskaspel.se/draw/1/{slug}/draws" for slug in slugs]
    # User-requested generic Topptipset fallback endpoint.
    if product=="topptipset":
        list_urls.append("https://api.spela.svenskaspel.se/draw/1/draws")
    for list_url in list_urls:
        payload,err=get_json(list_url,timeout=18)
        if err:
            errors.append(f"{list_url.rsplit('/',2)[-2]}: {err}")
            continue
        used_urls.append(list_url)
        draws=_extract_draw_list(payload)
        # Generic /draw/1/draws may return several products; retain only matching product draws when tagged.
        for draw in draws:
            draw_no=_dig_first(draw,("drawNumber","number","id","drawId"))
            if draw_no is None:
                continue
            draw_product=clean(_dig_first(draw,("productName","product","gameName","name")) or "")
            if list_url.endswith("/draws") and list_url.endswith("/draw/1/draws") and draw_product:
                if product not in draw_product.lower() and not (product=="topptipset" and "topptipset" in draw_product.lower()):
                    continue
            events=_extract_events(draw)
            # Fetch the detail endpoint for every listed draw; prefer its full drawEvents payload.
            detail_errors=[]
            detail_slugs=[list_url.split("/draw/1/",1)[1].split("/draws",1)[0]]
            if detail_slugs[0]=="draws":
                detail_slugs=slugs
            for detail_slug in detail_slugs:
                detail_url=f"https://api.spela.svenskaspel.se/draw/1/{detail_slug}/draws/{draw_no}"
                detail,detail_err=get_json(detail_url,timeout=18)
                if detail_err:
                    detail_errors.append(detail_err)
                    continue
                detail_events=_extract_events(detail)
                if detail_events:
                    events=detail_events
                    merged=dict(draw); merged.update(detail if isinstance(detail,dict) else {})
                    draw=merged
                    break
            matches=_normalize_draw_matches(events)
            state=clean(_dig_first(draw,("drawState","state","status")) or "Okänd status")
            date_value=_draw_date_value(draw)
            stop=_draw_stop_label(draw)
            name=clean(_dig_first(draw,("drawName","productName","name","gameName")) or product.title())
            label=f"{name} · {date_value or 'Datum saknas'}"
            if stop: label+=f" · Stopp {stop}"
            label+=f" (#{draw_no})"
            collected.append({"draw_number":str(draw_no),"draw_state":state,"draw_date":date_value,"stop_time":stop,"name":name,"label":label,"matches":matches,"raw":draw,"detail_error":"; ".join(detail_errors) if detail_errors else None})
    # Deduplicate draws returned by both Topptipset endpoints.
    unique={}
    for draw in collected:
        key=(draw["draw_number"],draw["draw_date"])
        previous=unique.get(key)
        if previous is None or len(draw["matches"])>len(previous["matches"]):
            unique[key]=draw
    collected=list(unique.values())
    collected.sort(key=lambda d:(d["draw_date"] or "9999-99-99",d["stop_time"] or "99:99",d["draw_number"]))
    error=None if collected else " | ".join(errors) if errors else (prime_error or "API:t returnerade inga omgångar.")
    return collected,error,"; ".join(used_urls)


def fetch_svenska_spel(product: str):
    draws,err,url=fetch_svenska_spel_draws(product)
    for draw in draws:
        if draw["matches"]: return draw["matches"],None,url
    return [],err,url


@st.cache_data(ttl=180, show_spinner=False)
def fetch_espn_scoreboard(sport: str = "football", league: str = "eng.1"):
    """Read ESPN's public scoreboard JSON; failures never block the coupon."""
    if sport == "hockey":
        url = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard"
    else:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
    return get_json(url, {"limit": 100}, timeout=10)


@st.cache_data(ttl=180,show_spinner=False)
def load_form_csv(country_code: str, league_code: str, season: str):
    url=f"{FOOTBALL_DATA_BASE}/{season}/{country_code}{league_code}.csv"
    txt,err=get_text(url)
    if err:return pd.DataFrame(),err,url
    try:return pd.read_csv(StringIO(txt)),None,url
    except Exception as exc:return pd.DataFrame(),f"CSV-fel: {exc}",url


def _poisson_pmf(lam: float, maximum: int = 9) -> np.ndarray:
    lam = max(0.05, min(float(lam), 5.5))
    vals = [math.exp(-lam)]
    for k in range(1, maximum + 1):
        vals.append(vals[-1] * lam / k)
    arr = np.asarray(vals, dtype=float)
    return arr / arr.sum()


def dixon_coles_tau(x: int, y: int, lam_home: float, lam_away: float, rho: float = -0.08) -> float:
    """Low-score Dixon-Coles correction; conservative rho until fitted data exists."""
    if x == 0 and y == 0:
        return max(0.01, 1 - lam_home * lam_away * rho)
    if x == 0 and y == 1:
        return max(0.01, 1 + lam_home * rho)
    if x == 1 and y == 0:
        return max(0.01, 1 + lam_away * rho)
    if x == 1 and y == 1:
        return max(0.01, 1 - rho)
    return 1.0


def dixon_coles_probs(df: pd.DataFrame, home: str, away: str) -> tuple[np.ndarray, str, tuple[float, float]]:
    """Estimate goal rates from available Football-Data results and calculate 1X2."""
    required = {"HomeTeam", "AwayTeam", "FTHG", "FTAG"}
    if df.empty or not required.issubset(df.columns):
        return np.array([.43, .27, .30]), "Resultatdata saknas; neutral 1X2-profil används.", (1.35, 1.15)
    played = df.dropna(subset=["FTHG", "FTAG"]).copy()
    if played.empty:
        return np.array([.43, .27, .30]), "Inga färdiga matcher i resultatfilen; neutral profil används.", (1.35, 1.15)
    for col in ("FTHG", "FTAG"):
        played[col] = pd.to_numeric(played[col], errors="coerce")
    played = played.dropna(subset=["FTHG", "FTAG"])
    if played.empty:
        return np.array([.43, .27, .30]), "Målkolumnerna saknar användbara värden.", (1.35, 1.15)
    league_home = max(.2, float(played.FTHG.mean()))
    league_away = max(.2, float(played.FTAG.mean()))

    def team_rates(team: str):
        home_rows = played[played.HomeTeam.astype(str).str.casefold() == team.casefold()].tail(10)
        away_rows = played[played.AwayTeam.astype(str).str.casefold() == team.casefold()].tail(10)
        scored, conceded = [], []
        for _, row in home_rows.iterrows():
            scored.append(float(row.FTHG)); conceded.append(float(row.FTAG))
        for _, row in away_rows.iterrows():
            scored.append(float(row.FTAG)); conceded.append(float(row.FTHG))
        if not scored:
            return league_home * .75 + league_away * .25, league_away * .75 + league_home * .25
        return float(np.mean(scored)), float(np.mean(conceded))

    h_for, h_against = team_rates(home)
    a_for, a_against = team_rates(away)
    lam_h = max(.25, min(4.0, .55 * h_for + .45 * (league_home * a_against / max(.2, league_away))))
    lam_a = max(.20, min(3.8, .55 * a_for + .45 * (league_away * h_against / max(.2, league_home))))
    ph, pa = _poisson_pmf(lam_h), _poisson_pmf(lam_a)
    matrix = np.outer(ph, pa)
    for x in range(2):
        for y in range(2):
            matrix[x, y] *= dixon_coles_tau(x, y, lam_h, lam_a)
    matrix /= matrix.sum()
    p_home = float(np.tril(matrix, -1).sum())
    p_draw = float(np.trace(matrix))
    p_away = float(np.triu(matrix, 1).sum())
    probs = norm_probs([p_home, p_draw, p_away])
    note = f"Dixon–Coles: λ hemma {lam_h:.2f}, λ borta {lam_a:.2f}; senaste tillgängliga resultat i Football-Data."
    return probs, note, (lam_h, lam_a)


def form_probs(df: pd.DataFrame, home: str, away: str):
    probs, note, _ = dixon_coles_probs(df, home, away)
    return (*map(float, probs), note)


def match_analysis(match: dict, df: pd.DataFrame):
    home, away = match["home"], match["away"]
    model_probs, comment, lambdas = dixon_coles_probs(df, home, away)
    oddsobj = match.get("odds") or {}
    odds = parse_triplet(oddsobj, ("one", "x", "two")) or parse_triplet(oddsobj, ("1", "X", "2")) or (0, 0, 0)
    folkobj = match.get("folk") or {}
    folk = parse_triplet(folkobj, ("one", "x", "two")) or parse_triplet(folkobj, ("1", "X", "2"))
    if all(x > 1 for x in odds):
        market_probs = norm_probs([1 / x for x in odds])
    elif folk:
        market_probs = norm_probs(folk)
    else:
        market_probs = model_probs.copy()
    # 70% independent football model / 30% market consensus.
    blended = norm_probs(np.exp(.70 * np.log(np.maximum(model_probs, 1e-9)) + .30 * np.log(np.maximum(market_probs, 1e-9))))
    pct = exact_percentages(blended)
    if folk is None:
        folk_pct = tuple(exact_percentages(market_probs))
    else:
        folk_pct = tuple(exact_percentages(folk))
    # EV from bookmaker odds where present; otherwise value is measured against pool share.
    ev_odds = [(blended[i] * odds[i] - 1) * 100 if odds[i] > 1 else 0.0 for i in range(3)]
    value_vs_folk = [(blended[i] / max(folk_pct[i] / 100, .001) - 1) * 100 for i in range(3)]
    overbet = [folk_pct[i] >= 70 and (folk_pct[i] / 100 - blended[i]) >= .08 for i in range(3)]
    statuses = []
    for i in range(3):
        if overbet[i]: statuses.append("🔴 FÄLL")
        elif value_vs_folk[i] >= 5: statuses.append("🟢 EV+")
        else: statuses.append("🟡 VARNING")
    return {"prob": blended, "model_prob": model_probs, "market_prob": market_probs,
            "pct": pct, "folk": folk_pct, "odds": odds, "ev": ev_odds,
            "value_vs_folk": value_vs_folk, "overbet": overbet,
            "statuses": statuses, "comment": comment, "lambdas": lambdas}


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
    selected_idx=["1X2".index(s) for s in selection]
    if any(analysis.get("overbet", [False]*3)[j] for j in selected_idx):
        status,badge="🔴 FÄLL","badge-red"
    elif selected_idx and max(analysis.get("value_vs_folk", [0,0,0])[j] for j in selected_idx)>=5:
        status,badge="🟢 EV+","badge-green"
    else:
        status,badge="🟡 VARNING","badge-yellow"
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
    init_shared_date()
    model_options=["Standard (Valfri budget)","Jokersystemet 4-6-3 (192 rader)","Reducera Fritt 1/X/2 % (192 rader)","Topptipset Reducerat (16 rader)","Matematiskt system"]+list(R_SYSTEMS)+list(U_SYSTEMS)
    if "fb_budget_stake" not in st.session_state: st.session_state["fb_budget_stake"]=192.0
    if "fb_budget_rows" not in st.session_state: st.session_state["fb_budget_rows"]=192

    # Fetch before rendering the controls, but never let an empty response hide the panel.
    selected_day=st.session_state["shared_date"]
    product_name=st.session_state.get("fb_product","Stryktipset")
    product=FOOTBALL_PRODUCTS.get(product_name,"stryktipset")
    draws,error,source=fetch_svenska_spel_draws(product)
    available=[d for d in draws if d.get("matches")]
    day_string=selected_day.isoformat() if isinstance(selected_day,date) else str(selected_day)
    day_draws=[d for d in available if not d.get("draw_date") or d.get("draw_date")==day_string]
    # Keep the selected date's draws first; if API dates are unavailable, don't silently discard them.
    visible_draws=day_draws
    if not visible_draws and any(not d.get("draw_date") for d in available):
        visible_draws=[d for d in available if not d.get("draw_date")]

    top=st.columns([1.0,1.05,1.75,1.65,0.9,0.9,1.2])
    with top[0]:
        prepare_date_widget("fb_date")
        st.date_input("Datum",key="fb_date",on_change=sync_shared_date_from_widget,args=("fb_date",))
    with top[1]:
        product_name=st.selectbox("Spel",list(FOOTBALL_PRODUCTS),index=list(FOOTBALL_PRODUCTS).index(product_name),key="fb_product")
    # Product may have changed through the widget during this rerun; reload the matching cached data.
    product=FOOTBALL_PRODUCTS[product_name]
    if product != st.session_state.get("_fb_last_product"):
        draws,error,source=fetch_svenska_spel_draws(product)
        available=[d for d in draws if d.get("matches")]
        selected_day=st.session_state["shared_date"]
        day_string=selected_day.isoformat() if isinstance(selected_day,date) else str(selected_day)
        day_draws=[d for d in available if not d.get("draw_date") or d.get("draw_date")==day_string]
        visible_draws=day_draws or [d for d in available if not d.get("draw_date")]
        st.session_state["_fb_last_product"]=product
    with top[2]:
        if visible_draws:
            draw_options=list(range(len(visible_draws)))
            draw_index=st.selectbox("Omgång",draw_options,format_func=lambda i:visible_draws[i].get("label") or f"{visible_draws[i]['draw_date']} (#{visible_draws[i]['draw_number']})",key=f"fb_draw_select_{product}_{day_string}")
            draw=visible_draws[draw_index]
        else:
            st.selectbox("Omgång",["Ingen omgång hittades"],disabled=True,key=f"fb_draw_empty_{product}_{day_string}")
            draw=None
    with top[3]:
        model=st.selectbox("Spelsätt",model_options,index=0,key="fb_system_model")
    with top[4]:
        st.number_input("Insats (kr)",min_value=0.0,step=1.0,key="fb_budget_stake",on_change=lambda:st.session_state.update(fb_budget_rows=int(st.session_state.fb_budget_stake/FOOTBALL_ROW_PRICE)))
    with top[5]:
        st.number_input("Antal rader",min_value=0,step=1,key="fb_budget_rows",on_change=lambda:st.session_state.update(fb_budget_stake=round(st.session_state.fb_budget_rows*FOOTBALL_ROW_PRICE,2)))
    with top[6]:
        build_clicked=st.button("⚙ Bygg system",type="primary",key="fb_build",use_container_width=True)
        if st.button("↻ Uppdatera omgångar",key="fb_refresh_draws",use_container_width=True):
            st.cache_data.clear()
            try:
                setattr(http_session(),"_svenska_spel_primed",False)
            except Exception:
                pass
            st.rerun()

    if error:
        st.warning("Svenska Spels live-data kunde inte hämtas: "+str(error))
    if source:
        st.caption("Källa: Svenska Spels draw-API · gemensam cookiebärande session.")
    budget=float(st.session_state["fb_budget_stake"]); target_rows=int(st.session_state["fb_budget_rows"])
    if draw is None:
        col_left,col_right=st.columns([2.25,1.05])
        with col_left:
            st.markdown(f'<div class="svs-hdr">{product_name} · {day_string}</div>',unsafe_allow_html=True)
            st.info("Ingen omgång med matcher kunde hämtas för valt datum. Toppanelen och Spelsätt-menyn är fortfarande tillgängliga. Använd ↻ Uppdatera omgångar för ett nytt försök.")
        with col_right:
            st.markdown('<div class="receipt-box"><div class="receipt-hdr">🧾 SPELKVITTO · SYSTEMKUPONG FÖR OMBUD</div></div>',unsafe_allow_html=True)
            st.markdown('<div class="kpi-card"><b>ANTAL RADER</b><h3>0</h3></div><div class="kpi-card"><b>TOTAL INSATS</b><h3>0.00 kr</h3></div><div class="kpi-card"><b>VINSTGARANTI</b><h3>Ej garanterad</h3></div>',unsafe_allow_html=True)
        return

    matches=draw["matches"]
    country="England"; codes={"Sverige":("S","SE"),"England":("E","E0"),"Tyskland":("D","D1"),"Spanien":("SP","SP1"),"Italien":("I","I1"),"Frankrike":("F","F1")}
    season_start=date.today().year if date.today().month>=7 else date.today().year-1
    season=f"{season_start%100:02d}{(season_start+1)%100:02d}"
    df,csv_error,csv_url=load_form_csv(*codes[country],season)
    if csv_error: st.caption("Lagformsdata: neutral grundprofil används där data saknas.")
    analyses=[match_analysis(m,df) for m in matches]
    default_selections=( ["1","1X","1X2","1X2","1","1X2","1X2","1X2"] if product_name=="Topptipset" and len(matches)==8 else ["1X2"]*4+["1X"]*6+["1"]*3 )
    selections=[]
    for i,(m,a) in enumerate(zip(matches,analyses)):
        key=f"fb_selection_{product}_{draw['draw_number']}_{i}"
        if key not in st.session_state: st.session_state[key]=default_selections[i] if i<len(default_selections) else "1X2"
        selections.append(st.session_state[key])
    if build_clicked:
        st.session_state["fb_last_build_token"]=datetime.now().isoformat()
    st.session_state["active_sport_analysis"]={"product":product_name,"draw":draw,"matches":matches,"analyses":analyses,"selections":selections,"model":model}

    col_left,col_right=st.columns([2.25,1.05])
    with col_left:
        st.markdown(f'<div class="svs-hdr">{product_name} · {draw["label"]}</div>',unsafe_allow_html=True)
        for i,(m,a) in enumerate(zip(matches,analyses)):
            key=f"fb_selection_{product}_{draw['draw_number']}_{i}"
            sel=st.session_state[key]
            u_sign=max(sel,key=lambda x:a["prob"]["1X2".index(x)]) if sel else None
            chosen_ev=[a["ev"]["1X2".index(x)] for x in sel]
            badge_text,badge_class=badge_for(max(chosen_ev) if chosen_ev else -100)
            pills=[]
            for sign,j in (("1",0),("X",1),("2",2)):
                cls="sign-u" if model.startswith("U-") and sign==u_sign else "sign-on" if sign in sel else "sign-off"
                if a["ev"][j]>=5 and sign not in sel: cls="sign-ev"
                pills.append(f'<span class="{cls}">{sign}{" (U)" if model.startswith("U-") and sign==u_sign else ""} · {a["pct"][j]}%</span>')
            st.markdown(f'<div class="{"svs-row-even" if i%2==0 else "svs-row-odd"}"><b>{i+1}. {m["home"]} – {m["away"]}</b> &nbsp; <span class="{badge_class}">{badge_text}</span><br><span class="muted">AI {a["pct"][0]}-{a["pct"][1]}-{a["pct"][2]}% · Folk {a["folk"][0]}-{a["folk"][1]}-{a["folk"][2]}%</span><br>{" &nbsp; ".join(pills)}<br><span class="muted">{a["comment"]}</span></div>',unsafe_allow_html=True)
            bcols=st.columns(3)
            for j,sign in enumerate(("1","X","2")):
                with bcols[j]:
                    selected_sign=sign in sel
                    label=sign+(" (U)" if model.startswith("U-") and u_sign==sign else "")
                    if st.button(label,key=f"fb_button_{product}_{draw['draw_number']}_{i}_{sign}",type="primary" if selected_sign else "secondary",use_container_width=True):
                        new=sel if selected_sign else sel+sign
                        if selected_sign and len(sel)>1: new=sel.replace(sign,"")
                        st.session_state[key]=new; st.rerun()

    selections=[st.session_state[f"fb_selection_{product}_{draw['draw_number']}_{i}"] for i in range(len(matches))]
    u_signs=u_key_for_selections(selections,analyses)
    rows=[]; system_note=""; u_key=None
    try:
        if model.startswith("Jokersystemet") or model.startswith("Reducera Fritt"):
            if len(selections)!=13: raise ValueError("Detta spelsätt kräver 13 matcher.")
            rows,groups=build_joker_463(selections,u_signs)
            system_note="Tre separata grupper: exakt 2 av 3 U-tecken per grupp; fjärde helgarderingen fri. 192 rader."
        elif model.startswith("Topptipset"):
            if len(selections)!=8: raise ValueError("Topptipset Reducerat kräver 8 matcher.")
            rows=build_weighted_rows(selections,[{"1X2":a["prob"]} for a in analyses],16)
            system_note="16 AI-viktade rader."
        elif model=="Matematiskt system":
            total=math.prod(len(x) for x in selections)
            rows=build_weighted_rows(selections,[{"1X2":a["prob"]} for a in analyses],min(total,max(1,target_rows)))
            system_note="Matematiskt system, radantal begränsat av vald budget."
        elif model in R_SYSTEMS:
            rows,u_key=build_official_family_rows(model,selections,analyses,False)
            system_note=f'{model}: visad garantietikett {R_SYSTEMS[model][3]}. Mallraderna är inte verifierade mot officiell originalmall.'
        elif model in U_SYSTEMS:
            rows,u_key=build_official_family_rows(model,selections,analyses,True)
            system_note=f'{model}: U-nyckelrad inkluderas. Visad garantietikett {U_SYSTEMS[model][3]}; originalmall ej verifierad.'
        else:
            total=math.prod(len(x) for x in selections)
            rows=build_weighted_rows(selections,[{"1X2":a["prob"]} for a in analyses],min(total,max(1,target_rows)))
            system_note="Standard: AI-viktade rader inom angivet radantal/budget."
        if model.startswith("U-") and u_key is None: u_key=u_signs
    except Exception as exc:
        st.error(f"Systemet kunde inte byggas: {exc}"); rows=[]

    with col_right:
        row_count=len(rows); actual_stake=row_count*FOOTBALL_ROW_PRICE
        guarantee=(R_SYSTEMS.get(model) or U_SYSTEMS.get(model) or (0,0,0,"Ej garanterad"))[3]
        st.markdown('<div class="receipt-box"><div class="receipt-hdr">🧾 SPELKVITTO · SYSTEMKUPONG FÖR OMBUD</div></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-card"><b>ANTAL RADER</b><h3>{row_count:,}</h3></div><div class="kpi-card"><b>TOTAL INSATS</b><h3>{actual_stake:.2f} kr</h3></div><div class="kpi-card"><b>VINSTGARANTI</b><h3>{guarantee}</h3></div>',unsafe_allow_html=True)
        u_lines="\n".join(f'{i+1}: {selections[i]} (U: {u_key[i] if u_key else u_signs[i]})' for i in range(len(selections))) if model.startswith("U-") else ""
        pct_lines="\n".join(f'{i+1}. {m["home"]} – {m["away"]}: 1={a["pct"][0]}% | X={a["pct"][1]}% | 2={a["pct"][2]}%' for i,(m,a) in enumerate(zip(matches,analyses))) if model.startswith("Reducera Fritt") else ""
        summary=f"SYSTEMKUPONG FÖR OMBUD\n{product_name} · {draw['label']} · {model}\n{row_count} rader · {actual_stake:.2f} kr\n{system_note}\n"
        if u_lines: summary+="\nU-TECKEN\n"+u_lines+"\n"
        if pct_lines: summary+="\nAI-PROCENTFÖRDELNING\n"+pct_lines+"\n"
        summary+="\nKUPONGRADER\n"+"\n".join(",".join(r) for r in rows[:500])
        if u_lines: st.markdown("**U-TECKEN PER MATCH**\n\n"+"  \n".join(u_lines.splitlines()))
        if pct_lines: st.markdown("**REDUCERA FRITT · 1/X/2 %**\n\n"+"  \n".join(pct_lines.splitlines()))
        with st.popover("▣ Kopiera till ombud / Tillsammans",use_container_width=True): st.text_area("Kopierbar ombudstext",summary,height=220,key="fb_receipt_copy")
        st.download_button("↓ Spara .txt",export_rows(rows,product_name).encode("utf-8"),file_name=f"{product}_spel-ai-pro.txt",mime="text/plain",use_container_width=True,disabled=not rows)
        if st.button("✅ Markera som inlämnad",key="fb_submit",use_container_width=True,disabled=not rows):
            submit_bet("Fotboll",product_name,actual_stake,row_count,summary,{"model":model,"u_key":u_key,"rows":row_count,"draw_number":draw["draw_number"]}); st.success("Fotbollskupongen sparad i submitted_bets.json.")
        st.caption(system_note)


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


def empty_net_adjusted_total(base_expected_goals: float, trailing_empty_net_factor: float = 0.12) -> float:
    """Simple late-game total-goals uplift for hockey totals; scenario assumption, not live model fit."""
    return max(0.0, float(base_expected_goals)) * (1.0 + max(0.0, float(trailing_empty_net_factor)))


def render_daily_big_tab():
    st.markdown("### 🏒⚽ Daily 5 & Big 9 · Kambi")
    sport=st.radio("Sport",["Fotboll","Hockey"],horizontal=True,key="kambi_sport")
    slug="football" if sport=="Fotboll" else "ice_hockey"
    if sport == "Hockey":
        espn_hockey, espn_hockey_error = fetch_espn_scoreboard("hockey")
        if espn_hockey_error:
            st.caption("ESPN NHL-data ej tillgänglig just nu; Kambi-hämtningen fortsätter ändå.")
        else:
            st.caption("ESPN NHL scoreboard ansluten som kompletterande hockeykontext. Empty-net-justering är en separat scenariofaktor.")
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
    st.caption("Aktiv analys från vald trav-/sportomgång används där den finns. Kelly är beslutsstöd, inte garanti.")
    active_trav=st.session_state.get("active_trav_analysis")
    active_sport=st.session_state.get("active_sport_analysis")
    if active_trav:
        st.markdown(f"**Aktiv travomgång:** {active_trav['product']} · {active_trav['game'].get('track','')}")
        picks=active_trav.get("selections",[])
        st.caption("Uttagna hästar: "+" | ".join(f"Avd {i+1}: {','.join(map(str,x))}" for i,x in enumerate(picks)))
        with st.expander("DD/LD och kombinationsunderlag från aktiv travanalys"):
            for i,hs in enumerate(active_trav.get("analyses",[])):
                top=next((h for h in hs if not h.get("scratched")),None)
                if top: st.write(f"Avd {i+1}: {top['number']} {top['name']} · AI {top['ai_pct']:.1f}% · EV {top['ev']:+.1f}%")
    if active_sport:
        st.markdown(f"**Aktiv sportomgång:** {active_sport['product']} · {active_sport['draw'].get('draw_number','')}")
        with st.expander("Aktiva sportspel · 1/4 Kelly-underlag"):
            for m,a in zip(active_sport.get("matches",[]),active_sport.get("analyses",[])):
                best=max(range(3),key=lambda j:a['prob'][j]); sign=('1','X','2')[best]
                st.write(f"{m['home']} – {m['away']}: {sign} · AI {a['pct'][best]}% · EV {a['ev'][best]:+.1f}%")
    if active_trav:
        st.markdown("#### Aktiva travförslag från AI-analysen")
        top_horses=[]
        for avd,hs in enumerate(active_trav.get("analyses",[]),1):
            selected_numbers=set(active_trav.get("selections",[])[avd-1] if avd-1<len(active_trav.get("selections",[])) else [])
            candidates=[h for h in hs if not h.get("scratched") and (not selected_numbers or h["number"] in selected_numbers)]
            if candidates: top_horses.append((avd,candidates[0]))
        if top_horses:
            st.dataframe(pd.DataFrame([{"Avd":i,"Häst":h["name"],"Nr":h["number"],"AI %":round(h["ai_pct"],1),"Odds":h["odds"],"EV %":round(h["ev"],1)} for i,h in top_horses]),use_container_width=True,hide_index=True)
            if len(top_horses)>=2:
                st.caption("DD/LD-kandidat: "+" + ".join(f"Avd {i}: {h['number']} {h['name']}" for i,h in top_horses[:2]))
            st.caption("Top7/Trio/Tvilling/Komb: underlaget är rankat från samma aktiva A-B-C-analys. Exakta spelpriser/utdelningsodds måste hämtas från respektive ATG-marknad innan EV kan räknas.")
    if active_sport:
        positive=[]
        for m,a in zip(active_sport.get("matches",[]),active_sport.get("analyses",[])):
            j=max(range(3),key=lambda k:a["prob"][k]); odd=a["odds"][j]
            if odd>1 and a["ev"][j]>0:
                prob=float(a["prob"][j]); kelly=max(0,(prob*odd-1)/(odd-1)); quarter=st.session_state.get("single_bankroll",500.0)*kelly*.25
                positive.append({"Match":f"{m['home']} – {m['away']}","Tecken":("1","X","2")[j],"AI %":a["pct"][j],"Odds":odd,"EV %":round(a["ev"][j],1),"1/4 Kelly kr":round(quarter,2)})
        if positive:
            st.markdown("#### Sport · positiva EV+-singlar")
            st.dataframe(pd.DataFrame(positive),use_container_width=True,hide_index=True)
        else:
            st.caption("Ingen aktiv sport-singel har positivt EV med tillgängliga odds – avstå tills bättre oddsdata finns.")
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
    init_shared_date()
    prepare_date_widget("cal_date")
    chosen=st.date_input("Datum",key="cal_date",on_change=sync_shared_date_from_widget,args=("cal_date",))
    st.session_state["active_day"]=st.session_state["shared_date"].isoformat()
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
            try:
                setattr(http_session(), "_svenska_spel_primed", False)
            except Exception:
                pass
            st.rerun()
    with status_col:
        st.caption("Automatisk datahämtning · ATG · Svenska Spel · Kambi · Football-Data · Dixon–Coles")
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
