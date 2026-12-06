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
import streamlit.components.v1 as components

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


def _build_session(use_proxy: bool = False):
    """Create a browser-like session; proxy is opt-in and never used for public feeds."""
    if curl_requests is not None:
        try:
            session = curl_requests.Session(impersonate="chrome")
        except Exception:
            session = requests.Session()
    else:
        session = requests.Session()
    if use_proxy:
        user, password, host = secret("PROXY_USER"), secret("PROXY_PASS"), secret("PROXY_HOST")
        if user and password and host:
            proxy = host if "://" in host else "http://" + host
            scheme, rest = proxy.split("://", 1)
            if "@" not in rest:
                proxy = f"{scheme}://{user}:{password}@{rest}"
            session.proxies = {"http": proxy, "https": proxy}
    session.headers.update({
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    })
    return session


@st.cache_resource
def direct_session():
    return _build_session(use_proxy=False)


@st.cache_resource
def http_session():
    """Shared Svenska Spel session; uses configured proxy where available."""
    return _build_session(use_proxy=True)


def _must_be_direct(url: str) -> bool:
    host = (requests.utils.urlparse(url).hostname or "").lower()
    return (host == "atg.se" or host.endswith(".atg.se") or host.endswith("kambicdn.com")
            or host.endswith("espn.com") or host.endswith("football-data.co.uk"))


def _is_proxy_failure(exc: Exception) -> bool:
    message = f"{type(exc).__name__}: {exc}".casefold()
    return ("402" in message or "407" in message or "proxyerror" in message
            or "connecterror" in message or "connectionerror" in message
            or "connect tunnel" in message or "tunnel connection failed" in message)


def request_with_fallback(url: str, *, params=None, timeout=12, headers=None, allow_proxy=True):
    """Use direct connection for ATG/Kambi/ESPN/football-data; retry Svenska Spel direct on proxy failure."""
    hdrs = headers or {}
    if _must_be_direct(url) or not allow_proxy:
        return direct_session().get(url, params=params, timeout=timeout, headers=hdrs)
    proxied = http_session()
    try:
        response = proxied.get(url, params=params, timeout=timeout, headers=hdrs)
        if response.status_code not in (402, 407):
            return response
        # Some proxy gateways return an HTTP response rather than raising CONNECT errors.
        return direct_session().get(url, params=params, timeout=timeout, headers=hdrs)
    except Exception as exc:
        if not _is_proxy_failure(exc):
            raise
        # A paid/blocked proxy must never take down the app; retry immediately without it.
        return direct_session().get(url, params=params, timeout=timeout, headers=hdrs)

SVENSKA_API_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

def svenska_spel_get(url: str):
    """Call Svenska Spel's API directly, without homepage cookies or browser-origin headers."""
    if curl_requests is not None:
        try:
            return curl_requests.get(url, headers=SVENSKA_API_HEADERS, impersonate="chrome", timeout=12)
        except Exception:
            # Fall back to the standard requests client if curl_cffi is unavailable or fails.
            pass
    return requests.get(url, headers=SVENSKA_API_HEADERS, timeout=12)

def get_json(url: str, params: dict | None = None, timeout: int = 12):
    try:
        host = (requests.utils.urlparse(url).hostname or "").lower()
        if host in {"api.spela.svenskaspel.se", "api.www.svenskaspel.se"}:
            r = svenska_spel_get(url)
            if params:
                # Preserve query parameters without routing Svenska Spel through a cookie-bearing session.
                r = svenska_spel_get(requests.Request("GET", url, params=params).prepare().url)
        else:
            r = request_with_fallback(url, params=params, timeout=timeout)
        r.raise_for_status()
        return r.json(), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def get_text(url: str, timeout: int = 15):
    try:
        r = request_with_fallback(url, timeout=timeout, headers={"User-Agent":"Mozilla/5.0", "Accept":"text/csv,*/*"})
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


def parse_triplet(obj: dict, keys: tuple[str, str, str]):
    """Read a 1/X/2 triplet from heterogeneous Svenska Spel JSON payloads."""
    if not isinstance(obj, dict):
        return None
    values = (sf(obj.get(keys[0])), sf(obj.get(keys[1])), sf(obj.get(keys[2])))
    return None if all(value <= 0 for value in values) else values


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
def atg_calendar_days(day_value: str):
    """Fetch only the exact ATG calendar day requested by the caller."""
    day = date.fromisoformat(day_value)
    payload, error = get_json(f"{ATG_BASE}/calendar/day/{day.isoformat()}")
    if error:
        return [], [f"{day}: {error}"]
    return ([(day.isoformat(), payload)] if payload else []), []


@st.cache_data(ttl=180, show_spinner=False)
def atg_game_cached(game_id: str):
    return get_json(f"{ATG_BASE}/games/{game_id}")


def walk_dicts(node: Any):
    if isinstance(node,dict):
        yield node
        for v in node.values(): yield from walk_dicts(v)
    elif isinstance(node,list):
        for v in node: yield from walk_dicts(v)


def calendar_game_product(game: dict) -> str | None:
    text = (clean(game.get("name")) + " " + clean(game.get("id"))).upper()
    return next((form for form in TRAV_FORMS if re.search(rf"(?<![A-Z0-9]){form}(?![A-Z0-9])", text)), None)


def calendar_games(payload: Any, daystr: str):
    out=[]; seen=set()
    for x in walk_dicts(payload):
        gid=x.get("id")
        # Only calendar game IDs (for example V85_...) are valid /games/{id} identifiers.
        if gid and "_" in str(gid) and str(gid) not in seen and any(k in x for k in ("name","productName","type","startTime")):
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
            if odds >= 99.0:
                odds = 0.0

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
            points={"A":1,"B":2,"C":3}[rank]
            active_rank+=1
        h["rank"]=rank; h["points"]=points
        h["overbet"]=(h["market_pct_norm"]>=68 and h["ev"]<=-10)
        h["spik_candidate"]=(rank=="A" and h["ai_pct"]>=42 and h["ev"]>=-3 and not h["overbet"] and not h["scratched"])
    return ranked


def build_trav_selections(race_analyses: list[list[dict]], budget_rows: int, max_spikes: int = 2):
    """Choose up to two strongest eligible spiks, then expand every other leg to 3–7 horses."""
    if not race_analyses or budget_rows < 1:
        return [[] for _ in race_analyses], 0

    ordered_races = [
        sorted((h for h in horses if not h.get("scratched")), key=lambda h: float(h.get("ai_pct", 0)), reverse=True)
        for horses in race_analyses
    ]
    spike_candidates = []
    fallback_candidates = []
    for race_idx, horses in enumerate(ordered_races):
        safe = [h for h in horses if not (float(h.get("market_pct_norm", 0)) >= 68.0 and float(h.get("ev", 0)) <= -10.0) and not h.get("overbet")]
        if safe:
            fallback_candidates.append((race_idx, safe[0]))
        strict = [
            h for h in safe
            if h.get("rank") == "A"
            and float(h.get("ai_pct", 0)) >= 42.0
            and float(h.get("ev", 0)) >= -3.0
        ]
        if strict:
            spike_candidates.append((race_idx, strict[0]))
    # If probability thresholds yield no qualifying spik (e.g. a very even field),
    # use the strongest non-overbet race favorites rather than silently making every leg a gardering.
    if len(spike_candidates) < 2:
        already={idx for idx,_ in spike_candidates}
        spike_candidates.extend(item for item in fallback_candidates if item[0] not in already)
    spike_candidates.sort(key=lambda item: (float(item[1].get("ai_pct", 0)), float(item[1].get("ev", 0))), reverse=True)

    spike_counts = list(range(min(2, max(0, int(max_spikes)), len(spike_candidates)), 0, -1)) or [0]
    best = None
    for spike_count in spike_counts:
        spike_map = {idx: horse for idx, horse in spike_candidates[:spike_count]}
        leg_options = []
        for idx, horses in enumerate(ordered_races):
            if idx in spike_map:
                leg_options.append([(1, [spike_map[idx]])])
                continue
            eligible = [h for h in horses if not h.get("overbet")]
            if len(eligible) < 3:
                eligible = horses
            options = [(n, eligible[:n]) for n in (3, 4, 5, 6, 7) if len(eligible) >= n]
            if not options and eligible:
                n = min(7, len(eligible))
                options = [(n, eligible[:n])]
            leg_options.append(options)

        if any(not opts for opts in leg_options):
            continue
        for combo in itertools.product(*leg_options):
            counts = [entry[0] for entry in combo]
            rows = math.prod(counts)
            if rows > budget_rows:
                continue
            quality = sum(
                sum(float(h.get("ai_pct", 0)) for h in entry[1]) / max(1, entry[0])
                for entry in combo
            )
            score = (rows, quality, spike_count, -sum(counts))
            if best is None or score > best[0]:
                best = (score, [entry[1] for entry in combo], rows)
    if best:
        return [[int(h["number"]) for h in selected] for selected in best[1]], best[2]

    picks = []
    for horses in ordered_races:
        picks.append([int(horses[0]["number"])] if horses else [])
    if not picks or any(not leg for leg in picks):
        return picks, 0
    rows = 1
    for i, horses in enumerate(ordered_races):
        for h in horses[1:]:
            trial = [list(x) for x in picks]
            trial[i].append(int(h["number"]))
            trial_rows = math.prod(len(x) for x in trial)
            if trial_rows <= budget_rows:
                picks = trial
                rows = trial_rows
    return picks, rows


def render_trav_tab():
    st.markdown("### 🐎 Trav · ATG")
    init_shared_date()
    pending = st.session_state.get("calendar_pending_trav")
    if pending:
        st.session_state["shared_date"] = date.fromisoformat(pending["day"])
    top=st.columns([1.2,1.1,1.0,1.55,1.0])
    with top[0]:
        prepare_date_widget("trav_date")
        selected_day=st.date_input("Datum",key="trav_date",on_change=sync_shared_date_from_widget,args=("trav_date",))
    day=selected_day if isinstance(selected_day,date) else date.fromisoformat(str(selected_day))
    st.session_state["active_day"]=day.isoformat()
    with st.spinner(f"Hämtar ATG-kalender för {day.isoformat()} …"):
        days,errors=atg_calendar_days(day.isoformat())
    if errors: st.warning("ATG-kalendern kunde inte hämtas: "+" | ".join(errors[:3]))
    games=[]
    for ds,payload in days:
        games.extend(calendar_games(payload,ds))
    games=[g for g in games if g.get("day")==day.isoformat()]
    unique_games={g["id"]:g for g in games}
    games=list(unique_games.values())
    available_forms=[form for form in TRAV_FORMS if any(calendar_game_product(g)==form for g in games)]
    if not available_forms:
        st.info("Inga spel på valt datum – byt datum ovan")
        return
    pending_form=pending.get("product") if pending else None
    default_form=pending_form if pending_form in available_forms else st.session_state.get("trav_form")
    if default_form not in available_forms: default_form=available_forms[0]
    with top[1]:
        old_options=st.session_state.get("_trav_form_options")
        if old_options != available_forms:
            st.session_state.pop("trav_form",None)
            st.session_state["_trav_form_options"]=available_forms
        product=st.selectbox("Omgång / Streckspel",available_forms,
                             index=available_forms.index(default_form),key="trav_form")
    relevant=[g for g in games if calendar_game_product(g)==product]
    row_price=TRAV_ROW_PRICES[product]
    if "trav_budget_stake" not in st.session_state: st.session_state["trav_budget_stake"]=192.0
    if "trav_budget_rows" not in st.session_state: st.session_state["trav_budget_rows"]=int(round(192.0/row_price))
    previous_row_price=st.session_state.get("_trav_row_price")
    if previous_row_price is None:
        st.session_state["_trav_row_price"]=row_price
    elif abs(float(previous_row_price)-float(row_price))>1e-9:
        st.session_state["trav_budget_rows"]=int(round(float(st.session_state["trav_budget_stake"])/row_price))
        st.session_state["_trav_row_price"]=row_price
    def _trav_stake_changed(price=row_price):
        st.session_state["trav_budget_rows"]=int(round(float(st.session_state["trav_budget_stake"])/price))
    def _trav_rows_changed(price=row_price):
        st.session_state["trav_budget_stake"]=round(int(st.session_state["trav_budget_rows"])*price,2)
    with top[2]: st.number_input("Insats (kr)",min_value=0.0,step=1.0,key="trav_budget_stake",on_change=_trav_stake_changed)
    with top[3]:
        build_col, reset_col = st.columns(2)
        with build_col:
            build_clicked=st.button("⚙ Bygg system (Omanalysera)",type="primary",key="trav_build",use_container_width=True)
        with reset_col:
            reset_clicked=st.button("🔄 Återställ AI-val",key="trav_reset_ai",use_container_width=True)
    with top[4]:
        if st.button("↻ Uppdatera omgångar",key="trav_refresh_draws",use_container_width=True):
            st.cache_data.clear(); st.rerun()
    with st.container():
        st.number_input("Antal rader",min_value=0,step=1,key="trav_budget_rows",on_change=_trav_rows_changed)
    budget=float(st.session_state["trav_budget_stake"]); target_rows=int(st.session_state["trav_budget_rows"])
    st.session_state["active_day"]=day.isoformat()
    labels=[f"{g['day']} · {g['name'] or product} · {g['track']} · {g['start']} · {g['id']}" for g in relevant]
    pending_id=pending.get("game_id") if pending else None
    default_game_index=next((i for i,g in enumerate(relevant) if g["id"]==pending_id),0)
    game_options_signature=(day.isoformat(),product,tuple(g["id"] for g in relevant))
    if st.session_state.get("_trav_game_options") != game_options_signature:
        st.session_state.pop("trav_game_choice",None)
        st.session_state["_trav_game_options"]=game_options_signature
    selected=st.selectbox("Välj omgång",range(len(relevant)),index=default_game_index,
                          format_func=lambda i:labels[i],key="trav_game_choice")
    game=relevant[selected]
    if pending and game["id"]==pending_id:
        st.session_state.pop("calendar_pending_trav",None)
    payload,error=atg_game_cached(game["id"])
    if error or not payload: st.warning("ATG:s startlista är tillfälligt otillgänglig: "+str(error or "tomt svar")); return
    races=normalize_races(payload, product)
    if not races: st.warning("ATG-svaret innehöll inga identifierbara lopp."); return
    race_analyses=[analyse_horses(r["runners"],r["track"],date.fromisoformat(game["day"])) for r in races]
    if (reset_clicked or build_clicked or "trav_built_selections" not in st.session_state
            or st.session_state.get("trav_built_game") != game["id"]
            or st.session_state.get("trav_built_rows") != target_rows):
        picks,actual=build_trav_selections(race_analyses,target_rows)
        st.session_state["trav_built_selections"]=picks
        st.session_state["trav_built_game"]=game["id"]
        st.session_state["trav_built_rows"]=target_rows
    selections=st.session_state.get("trav_built_selections",[])
    # Current analysis is shared with DD/LD and single-game tab.
    st.session_state["active_trav_analysis"]={"product":product,"game":game,"races":races,"analyses":race_analyses,"selections":selections,"row_price":row_price}
    row_count=math.prod(max(1,len(x)) for x in selections) if selections else 0
    actual_stake=row_count*row_price
    trav_spikes=[]; trav_falls=[]; trav_value=[]
    for race_no, ranked in enumerate(race_analyses,1):
        for horse in ranked:
            item=f"Avd {race_no}: {horse['number']} {horse['name']}"
            if horse.get("spik_candidate"): trav_spikes.append(item+f" ({horse['ai_pct']:.1f}% AI)")
            if horse.get("overbet"): trav_falls.append(item+f" (streck {horse.get('market_pct_norm',0):.1f}%, EV {horse.get('ev',0):.1f}%)")
            if horse.get("ev",0)>0 and not horse.get("overbet") and not horse.get("scratched"): trav_value.append(item+f" (EV {horse['ev']:.1f}%)")
    with st.expander("🧠 Sammanfattad omgångsanalys (Spikar, fällningar & bästa skrällar)", expanded=False):
        st.markdown("**Spikkandidater**\n\n"+("  \n".join(trav_spikes[:8]) if trav_spikes else "Inga hästar uppfyller spikkriterierna."))
        st.markdown("**Överstreckade favoriter som fälls**\n\n"+("  \n".join(trav_falls[:12]) if trav_falls else "Inga tydliga fällningar enligt skyddsregeln."))
        st.markdown("**Bästa positiva EV-drag**\n\n"+("  \n".join(sorted(trav_value,key=lambda x:float(re.search(r'EV ([+-]?[0-9.]+)%',x).group(1)),reverse=True)[:12]) if trav_value else "Inga positiva EV-värden med tillgängliga odds."))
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
        if st.button("✅ Markera som inlämnad",key="trav_submit",use_container_width=True):
            submit_bet("Trav",product,actual_stake,row_count,receipt,{"game_id":game["id"],"picks":selections}); st.success("Travkupongen sparad i submitted_bets.json.")

    # Full-width analysis below the complete coupon/receipt layout.
    st.markdown("### 📊 Hästanalys · A-B-C-rank & Poäng (A=1p · B=2p · C=3p)")
    st.caption("Lägst poäng är bäst. A = de två högst rankade aktiva hästarna, B = plats 3–4, C = övriga aktiva hästar. STR = struken.")
    for i, analys in enumerate(race_analyses):
        groups={rank:[] for rank in ("A","B","C")}; scratched=[]
        for h in analys:
            label=f'{h["number"]} {h["name"]}'
            if h.get("scratched") or h.get("rank")=="STR": scratched.append(label)
            elif h.get("rank") in groups: groups[h["rank"]].append(label)
        lines = [
            f"**Avd {i+1}**",
            f"🟢 **A · 1p:** {', '.join(groups['A']) or '—'}",
            f"🔵 **B · 2p:** {', '.join(groups['B']) or '—'}",
            f"⚪ **C · 3p:** {', '.join(groups['C']) or '—'}",
            f"🚫 **STR:** {', '.join(scratched) or '—'}",
        ]
        st.markdown("  \n".join(lines))
        st.divider()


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
@st.cache_data(ttl=180, show_spinner=False)
def fetch_svenska_spel_draws(product: str):
    """Fetch draws directly from the two official Svenska Spel API hosts."""
    hosts = ["https://api.spela.svenskaspel.se", "https://api.www.svenskaspel.se"]
    products = [product]
    if product == "topptipset":
        products = ["topptipset", "topptipsetfamily", "topptipsetextra"]

    urls = list(dict.fromkeys(
        f"{host}/draw/1/{slug}/draws"
        for host in hosts for slug in products
    ))
    errors, collected, used_urls, empty_200 = [], [], [], []
    for list_url in urls:
        try:
            response = svenska_spel_get(list_url)
            status = response.status_code
            body = response.text or ""
            if status < 200 or status >= 300:
                errors.append(f"{list_url}: HTTP {status} · {body[:200]!r}")
                continue
            used_urls.append(list_url)
            try:
                payload = response.json()
            except Exception as exc:
                empty_200.append(f"{list_url}: HTTP 200 men ej giltig JSON ({type(exc).__name__}) · {body[:200]!r}")
                continue
            draws = _extract_draw_list(payload)
            if not draws:
                empty_200.append(f"{list_url}: HTTP 200 men 0 identifierbara omgångar · {body[:200]!r}")
                continue
            slug = list_url.split("/draw/1/", 1)[1].split("/draws", 1)[0]
            host = list_url.split("/draw/1/", 1)[0]
            for draw in draws:
                draw_no = _dig_first(draw, ("drawNumber", "number", "id", "drawId"))
                if draw_no is None:
                    continue
                events = _extract_events(draw)
                detail_errors = []
                detail_url = f"{host}/draw/1/{slug}/draws/{draw_no}"
                detail, detail_err = get_json(detail_url)
                if detail_err:
                    detail_errors.append(detail_err)
                else:
                    detail_events = _extract_events(detail)
                    if detail_events:
                        events = detail_events
                        merged = dict(draw)
                        if isinstance(detail, dict): merged.update(detail)
                        draw = merged
                matches = _normalize_draw_matches(events)
                state = clean(_dig_first(draw, ("drawState", "state", "status")) or "Okänd status")
                date_value = _draw_date_value(draw)
                stop = _draw_stop_label(draw)
                name = clean(_dig_first(draw, ("drawName", "productName", "name", "gameName")) or product.title())
                label = f"{name} · {date_value or 'Datum saknas'}"
                if stop: label += f" · Stopp {stop}"
                label += f" (#{draw_no})"
                collected.append({"draw_number": str(draw_no), "draw_state": state, "draw_date": date_value,
                                  "stop_time": stop, "name": name, "label": label, "matches": matches,
                                  "raw": draw, "detail_error": "; ".join(detail_errors) if detail_errors else None,
                                  "api_host": host, "api_slug": slug})
        except Exception as exc:
            errors.append(f"{list_url}: {type(exc).__name__}: {exc}")

    unique = {}
    for draw in collected:
        key = (draw["draw_number"], draw["draw_date"])
        previous = unique.get(key)
        if previous is None or len(draw["matches"]) > len(previous["matches"]):
            unique[key] = draw
    collected = list(unique.values())
    collected.sort(key=lambda d: (d["draw_date"] or "9999-99-99", d["stop_time"] or "99:99", d["draw_number"]))
    if collected:
        error = None
    else:
        error = "Ingen omgång hittades via Svenska Spels officiella API-adresser."
        if errors: error += " HTTP-fel: " + " | ".join(errors[:6])
        if empty_200: error += " Tomma/oläsbara 200-svar: " + " | ".join(empty_200[:8])
    return collected, error, "; ".join(used_urls)


def fetch_svenska_spel(product: str):
    draws,err,url=fetch_svenska_spel_draws(product)
    for draw in draws:
        if draw["matches"]: return draw["matches"],None,url
    return [],err,url


@st.cache_data(ttl=180, show_spinner=False)
def fetch_espn_scoreboard(sport: str = "football", league: str = "eng.1", day_value: str | None = None):
    """Read ESPN's public scoreboard for the requested date."""
    if sport == "hockey":
        url = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard"
    else:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
    params = {"limit": 100}
    if day_value:
        params["dates"] = date.fromisoformat(day_value).strftime("%Y%m%d")
    return get_json(url, params, timeout=10)


def espn_football_matches_for_date(day_value: str, target_count: int) -> tuple[list[dict], list[str]]:
    """Collect real ESPN fixtures on the selected date across major soccer leagues."""
    leagues = ["eng.1", "eng.2", "eng.3", "esp.1", "esp.2", "ger.1", "ger.2", "ita.1", "ita.2", "fra.1", "ned.1", "por.1", "usa.1", "sco.1", "mex.1", "bra.1", "arg.1", "uefa.champions", "uefa.europa"]
    found, errors, seen = [], [], set()
    for league in leagues:
        payload, error = fetch_espn_scoreboard("football", league, day_value)
        if error:
            errors.append(f"{league}: {error}")
            continue
        for event in (payload or {}).get("events", []) if isinstance(payload, dict) else []:
            competitions = event.get("competitions") or []
            competitors = competitions[0].get("competitors", []) if competitions else []
            home = next((c for c in competitors if c.get("homeAway") == "home"), {})
            away = next((c for c in competitors if c.get("homeAway") == "away"), {})
            home_name = clean((home.get("team") or {}).get("displayName"))
            away_name = clean((away.get("team") or {}).get("displayName"))
            event_day = clean(event.get("date"))[:10]
            key = (home_name.casefold(), away_name.casefold(), event_day)
            if home_name and away_name and event_day == day_value and key not in seen:
                seen.add(key)
                found.append({"home": home_name, "away": away_name, "odds": {}, "folk": {},
                              "raw": event, "espn_id": event.get("id"), "league": league})
    found.sort(key=lambda m: clean(m.get("raw", {}).get("date")))
    return found[:target_count], errors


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


def auto_fill_football_selections(analyses: list[dict], model: str, target_rows: int = 192) -> list[str]:
    """AI-led auto-fill with overbet protection and row-budget-aware coverage."""
    n = len(analyses)
    if not n:
        return []

    def safe_rank(i):
        a = analyses[i]
        over = a.get("overbet", [False, False, False])
        allowed = [j for j in range(3) if not over[j]] or list(range(3))
        return sorted(allowed, key=lambda j: (float(a["prob"][j]), float(a["value_vs_folk"][j])), reverse=True)

    confidence = []
    for i, a in enumerate(analyses):
        ranked = safe_rank(i)
        confidence.append((float(a["prob"][ranked[0]] - a["prob"][ranked[1]]) if len(ranked)>1 else 1.0, i, ranked))

    # Fixed 4-6-3 architecture: exactly 3 singles, 4 full and 6 half covers.
    if model.startswith(("Jokersystemet", "Reducera Fritt")):
        if n != 13:
            raise ValueError("Jokersystemet 4-6-3 kräver 13 matcher.")
        safe = sorted(confidence, key=lambda x:x[0], reverse=True)
        singles = {x[1] for x in safe[:3]}
        remaining = [x for x in confidence if x[1] not in singles]
        full = {x[1] for x in sorted(remaining, key=lambda x:x[0])[:4]}
        result=[]
        for i,a in enumerate(analyses):
            ranked=safe_rank(i)
            if i in singles:
                result.append("1X2"[ranked[0]])
            elif i in full:
                result.append("1X2")
            else:
                result.append("".join(sorted(["1X2"[j] for j in ranked[:2]],key="1X2".index)))
        return result

    # Topptipset Reducerat: 2 singles + 2 full covers + 4 half covers.
    # The downstream builder reduces this base system to 16 AI-weighted rows.
    if model.startswith("Topptipset"):
        if n != 8:
            raise ValueError("Topptipset Reducerat kräver 8 matcher.")
        strongest=sorted(confidence,key=lambda x:x[0],reverse=True)
        singles={x[1] for x in strongest[:2]}
        remaining=[x for x in confidence if x[1] not in singles]
        weakest=sorted(remaining,key=lambda x:x[0])
        full={x[1] for x in weakest[:2]}
        result=[]
        for i in range(n):
            ranked=safe_rank(i)
            if i in singles:
                result.append("1X2"[ranked[0]])
            elif i in full:
                result.append("1X2")
            else:
                result.append("".join(sorted(["1X2"[j] for j in ranked[:2]],key="1X2".index)))
        return result

    # Official family systems require exact full/half counts from their published family spec.
    if model in R_SYSTEMS or model in U_SYSTEMS:
        meta=(R_SYSTEMS if model in R_SYSTEMS else U_SYSTEMS)[model]
        full_n,half_n=meta[0],meta[1]
        if full_n+half_n>n:
            raise ValueError(f"{model}: systemstorleken passar inte antalet matcher ({n}).")
        ordered=sorted(confidence,key=lambda x:x[0])
        full={x[1] for x in ordered[:full_n]}
        remaining=[x for x in confidence if x[1] not in full]
        singles={x[1] for x in sorted(remaining,key=lambda x:x[0],reverse=True)[:max(0,n-full_n-half_n)]}
        result=[]
        for i in range(n):
            ranked=safe_rank(i)
            if i in full: result.append("1X2")
            elif i in singles: result.append("1X2"[ranked[0]])
            else: result.append("".join(sorted(["1X2"[j] for j in ranked[:2]],key="1X2".index)))
        return result

    # Standard / mathematical: start with best safe singles and expand the least certain
    # matches by one sign at a time while the row product remains within the entered budget.
    target_rows=max(1,int(target_rows))
    result=["1X2"[safe_rank(i)[0]] for i in range(n)]
    row_count=1
    # Expand matches with the lowest confidence gap first; add a third outcome only if affordable.
    for _,i,_ in sorted(confidence,key=lambda x:x[0]):
        ranked=safe_rank(i)
        for size in (2,3):
            if size>len(ranked): continue
            current_size=len(result[i])
            if size<=current_size: continue
            multiplier=size/current_size
            if row_count*multiplier<=target_rows:
                result[i]="".join(sorted(["1X2"[j] for j in ranked[:size]],key="1X2".index))
                row_count=int(row_count*multiplier)
    return result


def render_football_tab():
    st.markdown("### ⚽ Fotboll · Svenska Spel")
    init_shared_date()
    top=st.columns([1.0,1.05,1.75,1.65,0.9,0.9,1.2])
    with top[0]:
        prepare_date_widget("fb_date")
        st.date_input("Datum",key="fb_date",on_change=sync_shared_date_from_widget,args=("fb_date",))
        selected_day=st.session_state["shared_date"]
    day_string=selected_day.isoformat() if isinstance(selected_day,date) else str(selected_day)

    # The fallback controls are deliberately visible in the main view, not hidden in an expander.
    st.markdown("**Reservläge – fungerar även när Svenska Spels moln-API ger 0 matcher**")
    fallback_col1,fallback_col2=st.columns([2.2,1.0])
    with fallback_col1:
        football_pasted_text=st.text_area("Klistra in kupongen från SvenskaSpel.se (Ctrl + A → Ctrl + C)",
                                          height=105,key="fb_pasted_coupon_text")
    with fallback_col2:
        st.write("")
        st.write("")
        espn_fallback_clicked=st.button("🌐 Hämta riktiga matcher från ESPN",key="fb_load_espn",use_container_width=True)
        st.caption("Hämtar matcher för valt datum från flera ligor.")
    pasted_football_matches=parse_pasted_atg_matches(football_pasted_text) if football_pasted_text.strip() else []

    if "fb_budget_stake" not in st.session_state: st.session_state["fb_budget_stake"]=192.0
    if "fb_budget_rows" not in st.session_state: st.session_state["fb_budget_rows"]=192
    # Fetch all products so the menu is driven by actual draws for the chosen date.
    all_product_draws={}; api_errors=[]
    for product_label, slug in FOOTBALL_PRODUCTS.items():
        product_draws, product_error, product_source=fetch_svenska_spel_draws(slug)
        matching=[d for d in product_draws if d.get("matches") and d.get("draw_date")==day_string]
        if matching:
            all_product_draws[product_label]=matching
        if product_error: api_errors.append(f"{product_label}: {product_error}")
    weekday=selected_day.weekday()
    allowed_weekday={"Stryktipset": {5}, "Europatipset": {2,6}, "Topptipset": set(range(7))}
    date_products=[name for name in FOOTBALL_PRODUCTS if name in all_product_draws and weekday in allowed_weekday[name]]
    if not date_products:
        # Respect the weekly schedule; do not offer a product on an unsupported weekday.
        date_products=[]
    current_product=st.session_state.get("fb_product","Stryktipset")
    if current_product not in date_products and date_products:
        current_product=date_products[0]
    with top[1]:
        if date_products:
            old_products=st.session_state.get("_fb_product_options")
            if old_products != date_products:
                st.session_state.pop("fb_product",None)
                st.session_state["_fb_product_options"]=date_products
            product_name=st.selectbox("Spel",date_products,index=date_products.index(current_product),key="fb_product")
        else:
            st.selectbox("Spel",["Inget tips för valt datum"],disabled=True,key=f"fb_no_product_{day_string}")
            product_name=current_product
    product=FOOTBALL_PRODUCTS.get(product_name,"stryktipset")
    visible_draws=all_product_draws.get(product_name,[])
    visible_draws=sorted(visible_draws,key=lambda d:(0 if any(token in str(d.get("draw_state"," ")).casefold() for token in ("open","active","upcoming","öppen","kommande","pågående")) else 1,d.get("stop_time") or "99:99",d.get("draw_number") or ""))
    with top[2]:
        if visible_draws:
            draw_options=list(range(len(visible_draws)))
            pending_draw_no=st.session_state.get("fb_pending_draw_number")
            pending_index=next((i for i,d in enumerate(visible_draws) if str(d.get("draw_number"))==str(pending_draw_no)),0)
            draw_index=st.selectbox("Omgång",draw_options,index=pending_index,
                                    format_func=lambda i:visible_draws[i].get("label") or f"{visible_draws[i]['draw_date']} (#{visible_draws[i]['draw_number']})",
                                    key=f"fb_draw_select_{product}_{day_string}")
            draw=visible_draws[draw_index]
            if pending_draw_no is not None and str(draw.get("draw_number"))==str(pending_draw_no):
                st.session_state.pop("fb_pending_draw_number",None)
        else:
            st.selectbox("Omgång",["Ingen omgång på valt datum"],disabled=True,key=f"fb_draw_empty_{product}_{day_string}")
            draw=None
    with top[3]:
        model_options=["Standard (Valfri budget)","Jokersystemet 4-6-3 (192 rader)","Reducera Fritt 1/X/2 % (192 rader)","Topptipset Reducerat (16 rader)","Matematiskt system"]+list(R_SYSTEMS)+list(U_SYSTEMS)
        model=st.selectbox("Spelsätt",model_options,index=0,key="fb_system_model")
    with top[4]:
        st.number_input("Insats (kr)",min_value=0.0,step=1.0,key="fb_budget_stake",on_change=lambda:st.session_state.update(fb_budget_rows=int(st.session_state.fb_budget_stake/FOOTBALL_ROW_PRICE)))
    with top[5]:
        st.number_input("Antal rader",min_value=0,step=1,key="fb_budget_rows",on_change=lambda:st.session_state.update(fb_budget_stake=round(st.session_state.fb_budget_rows*FOOTBALL_ROW_PRICE,2)))
    with top[6]:
        build_clicked=st.button("⚙ Bygg system",type="primary",key="fb_build",use_container_width=True)
        auto_fill_clicked=st.button("⚙ Auto-fyll kupong",key="fb_auto_fill",use_container_width=True)
        if st.button("↻ Uppdatera omgångar",key="fb_refresh_draws",use_container_width=True):
            st.cache_data.clear(); st.rerun()

    if espn_fallback_clicked:
        target_count=8 if product_name=="Topptipset" else 13
        espn_matches,espn_errors=espn_football_matches_for_date(day_string,target_count)
        if espn_matches:
            st.session_state["fb_espn_fallback_matches"]={"day":day_string,"product":product_name,"matches":espn_matches}
        else:
            st.session_state.pop("fb_espn_fallback_matches",None)
        if espn_errors and not espn_matches:
            st.warning("ESPN kunde inte leverera matcher: "+" | ".join(espn_errors[:4]))
    espn_fallback=st.session_state.get("fb_espn_fallback_matches") or {}
    if espn_fallback.get("day")==day_string and espn_fallback.get("product")==product_name:
        if not pasted_football_matches:
            pasted_football_matches=espn_fallback.get("matches",[])
        fallback_count=len(espn_fallback.get("matches",[]))
        required_count=8 if product_name=="Topptipset" else 13
        st.info(f"Reservläge aktivt: {fallback_count} verkliga ESPN-matcher för {day_string}. Odds/streck saknas och EV är inte verifierat.")
        if fallback_count < required_count:
            st.warning(f"ESPN har endast {fallback_count} matcher på valt datum; {required_count} krävs för full {product_name}-kupong. Inga matcher fylls på eller hittas på.")
    if pasted_football_matches:
        pasted_football_shares=parse_atg_coupon_text(football_pasted_text,pasted_football_matches) if football_pasted_text.strip() else {}
        pasted_draw_matches=[]
        for pasted_index,m in enumerate(pasted_football_matches):
            share=pasted_football_shares.get(pasted_index)
            folk={"one":share[0],"x":share[1],"two":share[2]} if share else {}
            pasted_draw_matches.append({"home":m["home"],"away":m["away"],"odds":{},"folk":folk,"raw":m.get("raw",{})})
        draw={"draw_number":"pasted","draw_date":day_string,"label":"Inklistrad reservkupong" if football_pasted_text.strip() else "ESPN-reservkupong",
              "matches":pasted_draw_matches,"draw_state":"Reservläge"}
        st.info(f"Använder {len(pasted_draw_matches)} matcher i reservläget. Saknade odds redovisas inte som verifierat spelvärde.")
    if api_errors and not visible_draws:
        st.warning("Svenska Spels live-data kunde inte hämtas för valt datum: "+str(api_errors[0]))
    if date_products:
        st.caption("Omgångsmenyn visar endast tips för valt datum. Svenska Spel API: direktanrop utan startsidescookie, Origin eller Referer.")
    else:
        st.info("Inget Svenska Spel-tips hittades för valt datum enligt veckoschemat. Använd reservläget ovan eller byt datum.")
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
    if auto_fill_clicked or build_clicked:
        auto_selections=auto_fill_football_selections(analyses,model,target_rows)
        for i,value in enumerate(auto_selections):
            st.session_state[f"fb_selection_{product}_{draw['draw_number']}_{i}"]=value
        selections=auto_selections
        st.session_state["fb_last_build_token"]=datetime.now().isoformat()
    fb_spikes=[]; fb_falls=[]; fb_value=[]
    for match_no,(match_item,analysis_item) in enumerate(zip(matches,analyses),1):
        selected_best=max(range(3),key=lambda j:analysis_item["prob"][j])
        sign_name=("1","X","2")[selected_best]
        fb_spikes.append(f"{match_no}. {match_item['home']} – {match_item['away']}: {sign_name} ({analysis_item['pct'][selected_best]}% AI)")
        for outcome_idx,sign in enumerate(("1","X","2")):
            if analysis_item["overbet"][outcome_idx]: fb_falls.append(f"{match_no}. {match_item['home']} – {match_item['away']}: {sign} (folk {analysis_item['folk'][outcome_idx]}%, AI {analysis_item['pct'][outcome_idx]}%)")
            if analysis_item["value_vs_folk"][outcome_idx]>=5 and not analysis_item["overbet"][outcome_idx]: fb_value.append((analysis_item["value_vs_folk"][outcome_idx],f"{match_no}. {match_item['home']} – {match_item['away']}: {sign} (värde +{analysis_item['value_vs_folk'][outcome_idx]:.1f}%)"))
    with st.expander("🧠 Sammanfattad omgångsanalys",expanded=False):
        st.markdown("**AI:s främsta tecken per match**\n\n"+("  \n".join(fb_spikes) if fb_spikes else "Ingen matchanalys tillgänglig."))
        st.markdown("**Överstreckade favoriter som fälls**\n\n"+("  \n".join(fb_falls) if fb_falls else "Inga tydliga fällningar enligt Gambling Cabin-skyddet."))
        st.markdown("**Bästa värdedrag (EV+ mot folkets streck)**\n\n"+("  \n".join(item for _,item in sorted(fb_value,reverse=True)[:12]) if fb_value else "Inga tydliga värdedrag identifierade."))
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


def _espn_team_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", clean(value).casefold())


@st.cache_data(ttl=900, show_spinner=False)
def fetch_espn_standings_strengths(sport: str) -> dict:
    """Fetch team-specific strength values from ESPN's public standings API."""
    if sport == "Hockey":
        url = "https://site.api.espn.com/apis/v2/sports/hockey/nhl/standings"
    else:
        url = "https://site.api.espn.com/apis/v2/sports/soccer/eng.1/standings"
    data, error = get_json(url, timeout=12)
    if error or not isinstance(data, dict):
        return {}
    strengths = {}
    for node in walk_dicts(data):
        team = node.get("team")
        stats = node.get("stats") or node.get("statistics") or []
        if not isinstance(team, dict):
            continue
        if isinstance(stats, dict):
            stats = list(stats.values())
        values = {}
        for stat in stats if isinstance(stats, list) else []:
            if not isinstance(stat, dict):
                continue
            key = clean(stat.get("name") or stat.get("abbreviation") or stat.get("shortDisplayName")).casefold()
            value = sf(stat.get("value"), float("nan"))
            if key and math.isfinite(value):
                values[key] = value
        pct = next((values[k] for k in ("winpercent", "winpct", "winningpercentage", "winpercentage") if k in values), None)
        wins = next((values[k] for k in ("wins", "win") if k in values), None)
        losses = next((values[k] for k in ("losses", "loss") if k in values), None)
        draws = next((values[k] for k in ("ties", "draws", "otlosses", "overtime losses") if k in values), 0.0)
        if pct is None and wins is not None and losses is not None and wins + losses + draws > 0:
            if sport == "Hockey":
                pct = (2.0 * wins + draws) / (2.0 * (wins + losses + draws))
            else:
                pct = wins / (wins + losses + draws)
        if pct is None:
            continue
        pct = float(np.clip(pct, 0.0, 1.0))
        name = team.get("displayName") or team.get("name") or team.get("shortDisplayName")
        team_id = str(team.get("id") or "")
        if name:
            strengths[_espn_team_key(name)] = pct
        if team_id:
            strengths["id:" + team_id] = pct
    return strengths


@st.cache_data(ttl=90, show_spinner=False)
def fetch_kambi(sport: str):
    """Fetch Kambi's Unibet Sweden feed, then live-open, then ESPN fixtures as a no-odds fallback."""
    if sport not in ("football", "ice_hockey"):
        return None, f"Okänd Kambi-sport: {sport}"
    expected_group = "Football" if sport == "football" else "Ice Hockey"
    base = "https://eu-offering-api.kambicdn.com/offering/v2018/ubse"
    endpoints = [
        (f"{base}/listView/{sport}/all/all/all/matches.json?lang=sv_SE&market=SE&client_id=2&channel_id=1&useCombined=true", "matches"),
        (f"{base}/event/live/open.json?lang=sv_SE&market=SE&client_id=2&channel_id=1", "live-open"),
    ]
    errors = []
    session = direct_session()
    headers = {"Accept": "application/json", "Accept-Language": "sv-SE,sv;q=0.9", "User-Agent": "Mozilla/5.0"}
    for url, source in endpoints:
        try:
            response = session.get(url, timeout=14, headers=headers)
            if response.status_code < 200 or response.status_code >= 300:
                errors.append(f"{source}: HTTP {response.status_code} · {(response.text or '')[:160]}")
                continue
            payload = response.json()
            if source == "live-open":
                grouped = []
                for node in walk_dicts(payload):
                    group = node.get("group") or node.get("groupName") or node.get("sport")
                    event = node.get("event") if isinstance(node.get("event"), dict) else node
                    if isinstance(group, dict):
                        group = group.get("name") or group.get("englishName")
                    if clean(group).casefold() == expected_group.casefold() and (event.get("eventId") or event.get("id") or event.get("name")):
                        grouped.append(event)
                if not grouped:
                    errors.append(f"{source}: inga event i gruppen {expected_group}")
                    continue
                payload = {"events": grouped}
            normalized = parse_kambi(payload, "Hockey" if sport == "ice_hockey" else "Fotboll")
            if normalized:
                return payload, None
            errors.append(f"{source}: HTTP 200 men inga matcher kunde tolkas")
        except Exception as exc:
            errors.append(f"{source}: {type(exc).__name__}: {exc}")

    # ESPN supplies real fixtures if Kambi is unavailable. It generally does not
    # provide the required Swedish bookmaker prices, so those remain explicitly absent.
    try:
        espn_url = ("https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard"
                    if sport == "ice_hockey" else
                    "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard")
        response = session.get(espn_url, timeout=12, headers=headers)
        if response.status_code == 200:
            data = response.json()
            sport_label = "Hockey" if sport == "ice_hockey" else "Fotboll"
            standings = fetch_espn_standings_strengths(sport_label)
            events = []
            for item in data.get("events", []) if isinstance(data, dict) else []:
                competitions = item.get("competitions") or []
                competitors = competitions[0].get("competitors", []) if competitions else []
                home_comp = next((c for c in competitors if c.get("homeAway") == "home"), {})
                away_comp = next((c for c in competitors if c.get("homeAway") == "away"), {})
                home = (home_comp.get("team") or {}).get("displayName", "")
                away = (away_comp.get("team") or {}).get("displayName", "")
                if home and away:
                    def record_summary(comp):
                        records = comp.get("records") or []
                        if isinstance(records, dict):
                            records = [records]
                        return clean(next((r.get("summary") or r.get("displayValue") for r in records
                                           if isinstance(r, dict) and clean(r.get("summary") or r.get("displayValue")) not in ("", "-", "—")), ""))
                    competition_odds = competitions[0].get("odds") or [] if competitions else []
                    if isinstance(competition_odds, dict):
                        competition_odds = [competition_odds]
                    over_under = 0.0
                    odds_details = ""
                    for odd in competition_odds:
                        if not isinstance(odd, dict):
                            continue
                        candidate = sf(odd.get("overUnder") or odd.get("total"), 0.0)
                        if candidate > 0:
                            over_under = candidate
                            odds_details = clean(odd.get("details") or odd.get("provider", {}).get("name", ""))
                            break
                    home_record = record_summary(home_comp)
                    away_record = record_summary(away_comp)
                    if not home_record:
                        home_pct = standings.get("id:" + str((home_comp.get("team") or {}).get("id", "")))
                        if home_pct is None: home_pct = standings.get(_espn_team_key(home))
                        if home_pct is not None: home_record = f"PCT:{home_pct:.5f}"
                    if not away_record:
                        away_pct = standings.get("id:" + str((away_comp.get("team") or {}).get("id", "")))
                        if away_pct is None: away_pct = standings.get(_espn_team_key(away))
                        if away_pct is not None: away_record = f"PCT:{away_pct:.5f}"
                    events.append({"id": item.get("id"), "eventId": item.get("id"), "name": f"{home} - {away}",
                                   "homeName": home, "awayName": away, "start": item.get("date"), "participants": [],
                                   "espn_home_record": home_record, "espn_away_record": away_record,
                                   "espn_over_under": over_under, "espn_odds_details": odds_details})
            if events:
                return {"events": events}, "Kambi saknas; visar riktiga matcher från ESPN. Odds saknas och EV är därför inte verifierat."
        else:
            errors.append(f"ESPN fallback: HTTP {response.status_code}")
    except Exception as exc:
        errors.append(f"ESPN fallback: {type(exc).__name__}: {exc}")
    return None, "; ".join(errors) if errors else "Kambi och ESPN returnerade inga matcher."


def _kambi_decimal_odds(value: Any) -> float:
    number=sf(value,0.0)
    if number>100: number/=1000.0
    elif number>40: number/=100.0
    return number if number>1.0 and number<100 else 0.0


def _kambi_event_markets(event: dict, sport_label: str) -> dict:
    offers=event.get("betOffers") or event.get("markets") or []
    if isinstance(offers,dict): offers=list(offers.values())
    one_x_two={}; totals={}
    for offer in offers if isinstance(offers,list) else []:
        if not isinstance(offer,dict): continue
        criterion=offer.get("criterion") or {}
        market_name=clean(criterion.get("label") or offer.get("label") or offer.get("name")).lower()
        outcomes=offer.get("outcomes") or []
        parsed=[]
        for outcome in outcomes:
            if not isinstance(outcome,dict): continue
            label=clean(outcome.get("label") or outcome.get("name") or "").lower()
            odds=_kambi_decimal_odds(outcome.get("odds") or outcome.get("decimalOdds"))
            if label and odds>1: parsed.append((label,odds))
        if not parsed: continue
        if any(x in market_name for x in ("1x2","match winner","moneyline","match result","vinnare")):
            for label,odd in parsed:
                if label in ("1","home","hemmalag"): one_x_two["1"]=odd
                elif label in ("x","draw","oavgjort"): one_x_two["X"]=odd
                elif label in ("2","away","bortalag"): one_x_two["2"]=odd
        if any(x in market_name for x in ("over/under","total goals","totals","mål över/under","total points")):
            target_line="5.5" if sport_label.lower()=="hockey" else "2.5"
            line_text=(market_name+" "+" ".join(label for label,_ in parsed)).replace(",",".")
            found_lines=re.findall(r"(?:^|\D)(\d+\.\d)(?:\D|$)",line_text)
            if found_lines and target_line not in found_lines:
                continue
            for label,odd in parsed:
                if "over" in label or "över" in label: totals["over"]=odd
                elif "under" in label: totals["under"]=odd
    # Fallback: search offer labels/outcomes even when Kambi's criterion label differs.
    return {"odds_1x2":[one_x_two.get(k,0.0) for k in ("1","X","2")],"over_odds":totals.get("over",0.0),"under_odds":totals.get("under",0.0)}


def parse_kambi(payload:Any,sport_label:str):
    events=[]
    for node in walk_dicts(payload or {}):
        if "event" in node and isinstance(node["event"],dict):
            event=dict(node["event"])
            if not event.get("betOffers") and node.get("betOffers"):
                event["betOffers"]=node.get("betOffers")
            events.append(event)
        elif "eventId" in node and ("homeName" in node or "name" in node): events.append(node)
    out=[];seen=set()
    for e in events:
        name=clean(e.get("name") or e.get("englishName"));lower=name.lower()
        if any(x in lower for x in ("esport","e-sport","virtual","2x4min","2x6min")): continue
        eid=str(e.get("id") or e.get("eventId") or name)
        if eid in seen: continue
        seen.add(eid)
        participants=e.get("participants") or []
        home=next((clean(p.get("name")) for p in participants if str(p.get("participantId")) in ("1","home")),clean(e.get("homeName")))
        away=next((clean(p.get("name")) for p in participants if str(p.get("participantId")) in ("2","away")),clean(e.get("awayName")))
        if not home and " - " in name: home,away=[x.strip() for x in name.split(" - ",1)]
        markets=_kambi_event_markets(e,sport_label)
        out.append({"id":eid,"name":name or f"{home} – {away}","home":home,"away":away,"start":e.get("start"),"odds_1x2":markets["odds_1x2"],"over_odds":markets["over_odds"],"under_odds":markets["under_odds"],"espn_home_record":e.get("espn_home_record", ""),"espn_away_record":e.get("espn_away_record", ""),"espn_over_under":sf(e.get("espn_over_under"),0.0),"espn_odds_details":e.get("espn_odds_details", ""),"raw":e})
    return out


def _espn_record_strength(summary: str, sport: str) -> float | None:
    """Return a bounded team strength from ESPN W-L-(D/OTL) records."""
    pct_match = re.search(r"PCT:([0-9]*\.?[0-9]+)", str(summary or ""), re.I)
    if pct_match:
        try: return float(np.clip(float(pct_match.group(1)), 0.0, 1.0))
        except Exception: return None
    nums = [int(x) for x in re.findall(r"\d+", str(summary or ""))]
    if len(nums) < 2:
        return None
    wins, losses = nums[0], nums[1]
    third = nums[2] if len(nums) >= 3 else 0
    games = wins + losses + third
    if games <= 0:
        return None
    if sport.lower() == "hockey":
        # NHL-style W-L-OTL: points percentage on a 2-point scale.
        return (2.0 * wins + third) / (2.0 * games)
    # Football-style W-L-D (or W-D-L): use the first two fields as W/L
    # and treat the third as draws. ESPN record formats vary by competition.
    return (3.0 * wins + third) / (3.0 * games)


def kambi_six_outcomes(match: dict, sport: str):
    odds=match.get("odds_1x2") or [0,0,0]
    valid=[x for x in odds if x>1]
    if len(valid)==3:
        implied=norm_probs([1/x for x in odds])
        probability_source="Kambi-odds"
    else:
        home_strength=_espn_record_strength(match.get("espn_home_record", ""), sport)
        away_strength=_espn_record_strength(match.get("espn_away_record", ""), sport)
        if home_strength is not None and away_strength is not None:
            # Record-derived rating with a restrained home advantage. The
            # draw mass is sport-specific and reduced as team-strength gap grows.
            gap=float(np.clip(home_strength-away_strength,-0.65,0.65))
            home_raw=math.exp(1.25*gap+0.12)
            away_raw=math.exp(-1.25*gap)
            draw_base=0.25 if sport=="Fotboll" else 0.22
            draw_raw=draw_base*math.exp(-1.0*abs(gap))
            implied=norm_probs([home_raw,draw_raw,away_raw])
            probability_source="ESPN-lagresultat"
        else:
            implied=np.array([.40,.27,.33]) if sport=="Fotboll" else np.array([.44,.0,.56])
            probability_source="generell reservmodell"
    over=match.get("over_odds",0); under=match.get("under_odds",0)
    if over>1 and under>1:
        p_over=float(norm_probs([1/over,1/under])[0])
        total_source="Kambi-odds"
    else:
        line=sf(match.get("espn_over_under"),0.0)
        home_strength=_espn_record_strength(match.get("espn_home_record", ""), sport)
        away_strength=_espn_record_strength(match.get("espn_away_record", ""), sport)
        if line>0 and home_strength is not None and away_strength is not None:
            # A competition-specific line anchors the estimate; team form
            # shifts it modestly. No bookmaker price is inferred from the line.
            baseline=0.535 if sport=="Fotboll" else 0.515
            strength_shift=float(np.clip((home_strength+away_strength-1.0)*0.10,-0.045,0.045))
            line_shift=float(np.clip((line-(2.5 if sport=="Fotboll" else 5.5))*0.025,-0.06,0.06))
            p_over=float(np.clip(baseline+strength_shift+line_shift,0.38,0.68))
            total_source="ESPN-lagresultat/totalgräns"
        elif home_strength is not None and away_strength is not None:
            combined=(home_strength+away_strength)/2.0
            p_over=float(np.clip((0.49 if sport=="Hockey" else 0.51)+(combined-0.5)*0.16,0.40,0.64))
            total_source="ESPN-lagresultat"
        else:
            p_over=.51 if sport=="Fotboll" else .50
            total_source="generell reservmodell"
    if sport=="Hockey":
        p_over=min(.95,p_over+.015)
    p_under=1-p_over
    probs=[];labels=[];evs=[];estimated_odds=[]
    for i,sign in enumerate(("1","X","2")):
        for total,pt in (("Ö",p_over),("U",p_under)):
            prob=float(implied[i]*pt)
            joint_odd=(odds[i]*(over if total=="Ö" else under)) if odds[i]>1 and (over if total=="Ö" else under)>1 else 0
            ev=(prob*joint_odd-1)*100 if joint_odd>1 else None
            labels.append(sign+total);probs.append(prob);estimated_odds.append(joint_odd);evs.append(ev)
    return {"labels":labels,"prob":probs,"odds":estimated_odds,"ev":evs,
            "market_available":len(valid)==3 and over>1 and under>1,"p_over":p_over,
            "result_prob":implied.tolist(),"probability_source":probability_source,
            "total_source":total_source,"home_record":match.get("espn_home_record", ""),
            "away_record":match.get("espn_away_record", ""),"espn_over_under":sf(match.get("espn_over_under"),0.0)}


def beam_coupon(match_models: list[dict], row_budget: int, max_xo: int, beam_width: int = 1000):
    """Beam search over 1–3 selected 1X2/total outcomes per match under a strict row cap."""
    if not match_models or row_budget < 1:
        return [[] for _ in match_models], 0
    # State: selected outcome-index lists, row product, cumulative log coverage, XÖ count.
    beam=[([],1,0.0,0)]
    for model in match_models:
        expanded=[]
        labels=model["labels"]; probs=model["prob"]
        allowed=list(range(6))
        # Gambling Cabin discipline: on a heavy 1/2 favorite, prefer the under outcome.
        result_probs=model.get("result_prob",[.43,.27,.30])
        favorite=int(np.argmax(result_probs))
        if result_probs[favorite]>=.55:
            favored_over={0:"1Ö",2:"2Ö"}.get(favorite)
            if favored_over in labels:
                allowed=[j for j in allowed if labels[j]!=favored_over]
        # XU is retained only when the model has positive estimated EV.
        for j,label in enumerate(labels):
            if label=="XU" and (model["ev"][j] is None or model["ev"][j]<=0):
                if j in allowed: allowed.remove(j)
        for picks,rows,log_score,xo_count in beam:
            for size in (1,2,3):
                for subset in itertools.combinations(allowed,size):
                    new_xo=xo_count + sum(labels[j]=="XÖ" for j in subset)
                    if new_xo>max_xo:
                        continue
                    new_rows=rows*size
                    if new_rows>row_budget:
                        continue
                    coverage=min(.999999,sum(float(probs[j]) for j in subset))
                    # Reward genuine priced value when present; never invent EV
                    # for ESPN-only estimates. Match-specific probability profiles
                    # already encode favorite/underdog strength in probs.
                    priced_evs=[model.get("ev", [None]*len(labels))[j] for j in subset]
                    known_evs=[float(v) for v in priced_evs if v is not None]
                    ev_bonus=(sum(max(-20.0,min(30.0,v)) for v in known_evs)/100.0) if known_evs else 0.0
                    strength_bonus=0.0
                    result_probs=model.get("result_prob", [])
                    for j in subset:
                        outcome=labels[j]
                        sign=outcome[0]
                        sign_idx={"1":0,"X":1,"2":2}.get(sign,1)
                        # Small preference for selections aligned with a strong
                        # model edge, without forcing the same market on every match.
                        strength_bonus += max(0.0,float(result_probs[sign_idx])-(1.0/3.0))*0.08
                    score=log_score+math.log(max(coverage,1e-9))+ev_bonus+strength_bonus
                    expanded.append((picks+[list(subset)],new_rows,score,new_xo))
        if not expanded:
            return [[] for _ in match_models],0
        # Keep diversity across row counts, then favor model coverage. Budget use is primary.
        expanded.sort(key=lambda state:(state[1],state[2],-state[3]),reverse=True)
        beam=expanded[:beam_width]
    best=max(beam,key=lambda state:(state[1],state[2],-state[3]))
    picks,rows,_,_=best
    return [[match_models[i]["labels"][j] for j in chosen] for i,chosen in enumerate(picks)],rows


def _clean_pasted_coupon_line(value: str) -> str:
    """Remove page chrome/league metadata while preserving plausible team names."""
    line = clean(value).strip(" |\t")
    line = re.sub(r"^\s*\d{1,2}[.)]\s*", "", line)
    line = re.sub(r"\d{1,3}(?:[,.]\d{1,2})?\s*%", " ", line)
    line = re.sub(r"\s+", " ", line).strip(" -–—|:")
    if not line:
        return ""
    low = line.casefold().strip()
    if low.startswith(("flag of ", "flag_", "flag-")):
        return ""
    if low in {"daily 5", "big 9", "spelstopp", "hemmalag", "bortalag", "hemma", "borta",
               "1", "2", "3", "4", "5", "6", "7", "8", "9", "fotboll", "hockey",
               "football", "ice hockey", "kupong", "matcher", "streck", "svenska folket",
               "x", "1x2", "över", "under", "ö", "u", "spela", "lägg till", "radpris"}:
        return ""
    if re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", line):
        return ""
    if re.fullmatch(r"\d{1,2}[./-]\d{1,2}([./-]\d{2,4})?", line):
        return ""
    if re.search(r"\b(spelstopp|daily\s*5|big\s*9|flag of|kupong|odds|streckprocent|1x2|över|under|spela|radpris)\b", low):
        return ""
    if low in {"spain", "spanien", "england", "italy", "italien", "germany", "tyskland", "france", "frankrike"}:
        return ""
    # League/round descriptors are not team names. Keep club names such as "Real Sociedad".
    if any(token in low for token in ("premier league", "la liga", "bundesliga", "serie a", "serie b",
                                      "champions league", "europa league", "conference league", "allsvenskan",
                                      "superettan", "league cup", "fa cup", "round of", "group stage")):
        return ""
    if len(line) > 70 or re.fullmatch(r"[\d.,%+\-]+", line):
        return ""
    return line


def parse_pasted_atg_matches(text: str) -> list[dict]:
    """Parse Ctrl+A/Ctrl+C pages where teams and 1/X/2 shares occupy separate lines."""
    found, seen = [], set()
    team_candidates = []
    for raw in (text or "").splitlines():
        # If a line contains team names plus a percentage, parse the fixture portion first.
        line = clean(raw)
        line = re.sub(r"\s+\d{1,3}(?:[,.]\d{1,2})?\s*%.*$", "", line).strip()
        line = _clean_pasted_coupon_line(line)
        if not line:
            continue
        explicit = re.search(r"^(.+?)\s+(?:–|—|\-|vs\.?|v)\s+(.+?)$", line, re.I)
        if explicit:
            home, away = clean(explicit.group(1)), clean(explicit.group(2))
            if len(home) >= 2 and len(away) >= 2:
                key = (home.casefold(), away.casefold())
                if key not in seen:
                    seen.add(key)
                    found.append({"id": f"pasted-{len(found)+1}", "name": f"{home} – {away}", "home": home, "away": away,
                                  "start": None, "odds_1x2": [0.0, 0.0, 0.0], "over_odds": 0.0, "under_odds": 0.0,
                                  "raw": {"source": "pasted coupon"}, "market_available": False})
            continue
        team_candidates.append(line)

    # Remove repeated team labels and pair the remaining consecutive team rows.
    deduped = []
    for candidate in team_candidates:
        if candidate.casefold() not in {"hemmalag", "bortalag"}:
            deduped.append(candidate)
    for pos in range(0, len(deduped) - 1, 2):
        home, away = deduped[pos], deduped[pos + 1]
        key = (home.casefold(), away.casefold())
        if key in seen:
            continue
        seen.add(key)
        found.append({"id": f"pasted-{len(found)+1}", "name": f"{home} – {away}", "home": home, "away": away,
                      "start": None, "odds_1x2": [0.0, 0.0, 0.0], "over_odds": 0.0, "under_odds": 0.0,
                      "raw": {"source": "pasted coupon"}, "market_available": False})
    return found

def parse_atg_coupon_text(text: str, matches: list[dict]) -> dict:
    """Extract three-way percentages by match order, including separate percentage lines."""
    if not text or not matches:
        return {}
    all_values=[]
    for line in (text or "").splitlines():
        values=re.findall(r"(?<![\w])([0-9]{1,3}(?:[,.][0-9]{1,2})?)\s*%",line)
        if values:
            all_values.extend(sf(x) for x in values)
    result={}
    for idx in range(min(len(matches),len(all_values)//3)):
        triple=all_values[idx*3:idx*3+3]
        if len(triple)==3 and sum(triple)>0:
            result[idx]=exact_percentages(triple)
    return result


def empty_net_adjusted_total(base_expected_goals: float, trailing_empty_net_factor: float = 0.12) -> float:
    """Simple late-game total-goals uplift for hockey totals; scenario assumption, not live model fit."""
    return max(0.0, float(base_expected_goals)) * (1.0 + max(0.0, float(trailing_empty_net_factor)))


def render_daily_big_tab():
    st.markdown("### 🏒⚽ Daily 5 & Big 9 · Kambi")
    with st.expander("📋 Klistra in exakt kupong från ATG.se (Ctrl + V)",expanded=False):
        pasted=st.text_area("Klistra in kupongtext inklusive streckprocent (%)",height=130,key="kambi_pasted_coupon")
    sport=st.radio("Sport",["Fotboll","Hockey"],horizontal=True,key="kambi_sport")
    kind_options=["Daily 5 Fotboll","Daily 5 Hockey","Nya Big 9 Fotboll"] if sport=="Fotboll" else ["Daily 5 Hockey"]
    kind=st.selectbox("Kupongtyp",kind_options,key="kambi_type")
    context=(sport,kind)
    if st.session_state.get("_kambi_last_context") != context:
        st.session_state.pop("kambi_selected",None)
        st.session_state["_kambi_last_context"]=context
    count=9 if kind.startswith("Nya Big") else 5
    slug="football" if sport=="Fotboll" else "ice_hockey"
    if sport=="Hockey":
        espn_hockey,espn_hockey_error=fetch_espn_scoreboard("hockey")
        st.caption("ESPN NHL-data används endast som kompletterande kontext." if not espn_hockey_error else "ESPN NHL-data saknas; Kambi-marknaderna används där de finns.")
    payload,error=fetch_kambi(slug)
    if error: st.warning("Kambi-utbudet kunde inte hämtas: "+error)
    matches=parse_kambi(payload,sport) if payload else []
    kambi_available = bool(matches)
    if not matches and pasted.strip():
        matches = parse_pasted_atg_matches(pasted)
        if matches:
            st.info("Kambi saknar för tillfället odds. Kupongen byggs fristående från inklistrade ATG-matcher; 1X2/ÖU-priser visas som saknade och EV lämnas obekräftat.")
        else:
            st.warning("Ingen Kambi-feed och kunde inte läsa några matchrader ur inklistringen. Klistra in rader i formatet 'Hemmalag – Bortalag', gärna med ATG-streckprocent.")
    if not matches:
        st.info("Vänta på Kambi eller klistra in ATG-kupongen ovan för att bygga utan Kambi-odds.")
        return
    indices=st.multiselect("Välj matcher",range(len(matches)),default=list(range(min(count,len(matches)))),format_func=lambda i:matches[i]["name"],key="kambi_selected")
    row_price=.5 if kind.startswith("Nya Big") else 1.0
    if "kambi_stake" not in st.session_state: st.session_state["kambi_stake"]=50.0
    if "kambi_rows" not in st.session_state: st.session_state["kambi_rows"]=int(50.0/row_price)
    if st.session_state.get("_kambi_row_price") != row_price:
        st.session_state["kambi_rows"]=int(float(st.session_state["kambi_stake"])/row_price)
        st.session_state["_kambi_row_price"]=row_price
    def _kambi_stake_changed():
        st.session_state["kambi_rows"]=int(float(st.session_state["kambi_stake"])/row_price)
    def _kambi_rows_changed():
        st.session_state["kambi_stake"]=round(int(st.session_state["kambi_rows"])*row_price,2)
    stake_col,row_col=st.columns(2)
    with stake_col: stake=st.number_input("Insats (kr)",min_value=0.0,step=1.0,key="kambi_stake",on_change=_kambi_stake_changed)
    with row_col: max_rows=st.number_input("Antal rader",min_value=0,step=1,key="kambi_rows",on_change=_kambi_rows_changed)
    row_budget=min(int(stake/row_price),int(max_rows)) if row_price else 0
    if len(indices)>count: indices=indices[:count]
    selected_matches=[matches[i] for i in indices]
    models=[kambi_six_outcomes(m,sport) for m in selected_matches]
    pasted_shares=parse_atg_coupon_text(pasted,selected_matches)
    for i, (match, model) in enumerate(zip(selected_matches, models)):
        shares = pasted_shares.get(i)
        if shares:
            model["atg_shares"] = shares
            share_probs = norm_probs(shares)
            # ESPN's match-specific probabilities are the model baseline when
            # bookmaker markets are absent. Blend only the pasted ATG pool shares.
            if not model.get("market_available"):
                model["result_prob"] = norm_probs(.70 * np.asarray(model["result_prob"]) + .30 * share_probs).tolist()
                model["prob"] = norm_probs([
                    model["result_prob"][("1", "X", "2").index(label[0])] *
                    (model["p_over"] if label.endswith("Ö") else 1-model["p_over"])
                    for label in model["labels"]
                ]).tolist()
                model["fallback_note"] = (f"{model.get('probability_source', 'ESPN-modell')} + "
                                           f"{model.get('total_source', 'totalmodell')}; ATG-streck vägs in 30 %. "
                                           "Inga verifierade marknadsodds.")
            else:
                model["result_prob"] = norm_probs(.85 * np.asarray(model["result_prob"]) + .15 * share_probs).tolist()
                adjusted=[]
                for j,label in enumerate(model["labels"]):
                    result_index=("1","X","2").index(label[0])
                    total_prob=model["p_over"] if label.endswith("Ö") else 1-model["p_over"]
                    crowd_joint=float(share_probs[result_index]*total_prob)
                    adjusted.append(.85*float(model["prob"][j])+.15*crowd_joint)
                model["prob"]=norm_probs(adjusted).tolist()
        elif not model.get("market_available"):
            # Preserve match-specific ESPN probabilities from kambi_six_outcomes().
            # Do not replace them with a neutral Dixon-Coles prior on an empty frame.
            model["fallback_note"] = (f"{model.get('probability_source', 'ESPN-modell')} + "
                                       f"{model.get('total_source', 'totalmodell')}; "
                                       "Kambi-odds saknas och EV är inte verifierat.")
    max_xo=1 if kind.startswith("Daily 5") else 2
    selections,rows=beam_coupon(models,row_budget,max_xo)
    actual_stake=rows*row_price
    st.caption(f"Radpris {row_price:.2f} kr · budgettak {row_budget:,} rader · beräknad kupong {rows:,} rader / {actual_stake:.2f} kr")
    left,right=st.columns([2.0,1.0])
    receipt_lines=[f"{kind} · {sport}",f"{rows} rader × {row_price:.2f} kr = {actual_stake:.2f} kr"]
    with left:
        for i,(m,model,picks) in enumerate(zip(selected_matches,models,selections),1):
            lines=[]
            for j,label in enumerate(model["labels"]):
                odds=model["odds"][j]; ev=model["ev"][j]
                if label in picks:
                    lines.append(f"<span class='sign-on'>{label}</span>")
                else:
                    lines.append(f"<span class='sign-off'>{label}</span>")
                evtext=(f"EV {ev:+.1f}%" if ev is not None else "EV saknas")
                lines.append(f"<small>{odds:.2f} · {evtext}</small>")
            shares=model.get("atg_shares")
            share_text=f" · ATG-streck {shares[0]}-{shares[1]}-{shares[2]}%" if shares else ""
            st.markdown(f"<div class='match-card'><b>{i}. {m['home']} – {m['away']}</b><div class='muted'>1X2 {m['odds_1x2']} · Ö/U {m['over_odds'] or '—'}/{m['under_odds'] or '—'}{share_text}</div><div style='display:flex;gap:6px;flex-wrap:wrap;margin-top:8px'>{' '.join(lines)}</div><div class='muted'>Valda: {', '.join(picks)} · P(Ö) {model['p_over']*100:.1f}%</div></div>",unsafe_allow_html=True)
            receipt_lines.append(f"{i}. {m['name']}: {', '.join(picks)}")
            if model.get("fallback_note"):
                receipt_lines.append("   Modell: " + model["fallback_note"])
    summary="\n".join(receipt_lines)
    with right:
        st.markdown('<div class="receipt-box"><div class="receipt-hdr">🧾 SPELKVITTO</div></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-card"><b>ANTAL RADER</b><h3>{rows:,}</h3></div><div class="kpi-card"><b>TOTAL INSATS</b><h3>{actual_stake:.2f} kr</h3></div><div class="kpi-card"><b>RADPRIS</b><h3>{row_price:.2f} kr</h3></div>',unsafe_allow_html=True)
        with st.popover("▣ Kopiera kupong",use_container_width=True): st.text_area("Kupongtext",summary,height=180,key="kambi_receipt")
        if st.button("✅ Markera som inlämnad",key="kambi_submit",disabled=not selected_matches or rows<1):
            submit_bet("ATG Sport",kind,actual_stake,rows,summary,{"matches":[m["id"] for m in selected_matches],"selections":selections,"row_price":row_price})
            st.success("Kupongen sparad i submitted_bets.json.")
    if not all(m["market_available"] for m in models):
        st.caption("Obs: Kambi-odds saknas för minst en match. Kupongen kan ändå byggas med matchspecifik ESPN-lagstyrka/totalmodell och, när du klistrat in dem, 70/30-blandning med ATG-streckprocent. Odds/EV markeras inte som verifierade utan marknadspriser.")


def render_card_actions(prefix: str, kind: str, product: str, stake: float, rows: int, description: str, copy_text: str, metadata: dict | None = None):
    """Render browser-side clipboard action and a persistent submitted-bet action."""
    safe_text=json.dumps(copy_text, ensure_ascii=False)
    html=f"""<div style='display:flex;gap:8px;align-items:center;margin:6px 0 10px'>
    <button id='copy_{prefix}' style='background:#fff;border:1px solid #94a3b8;border-radius:7px;padding:7px 11px;font-weight:700;cursor:pointer'>▣ Kopiera spel</button>
    <span id='copymsg_{prefix}' style='font:12px Segoe UI;color:#475569'></span></div>
    <script>
    const b=document.getElementById('copy_{prefix}');
    b.addEventListener('click',async()=>{{try{{await navigator.clipboard.writeText({safe_text});document.getElementById('copymsg_{prefix}').textContent='Kopierat!';}}catch(e){{document.getElementById('copymsg_{prefix}').textContent='Kopiering blockerades av webbläsaren.';}}}});
    </script>"""
    components.html(html,height=48)
    if st.button("✅ Markera som inlämnad",key=f"{prefix}_submit",use_container_width=True):
        submit_bet(kind,product,stake,rows,description,metadata or {})
        st.success(f"{product} sparat som inlämnat.")

# ------------------------------ single games ----------------------------------
def render_single_bets_tab():
    st.markdown("### 🎯 DD/LD & Enloppsspel")
    st.caption("Förslagen använder aktiv Trav- och Sportanalys. Spelvärden är modellskattningar; marknadsodds måste finnas för verifierat EV.")
    active_trav=st.session_state.get("active_trav_analysis")
    active_sport=st.session_state.get("active_sport_analysis")
    left,right=st.columns([1.25,1.0])
    with left:
        st.markdown('<div class="atg-hdr">🐎 TRAV · DD / LD / TOP7 / TRIO</div>',unsafe_allow_html=True)
        if active_trav and active_trav.get("analyses"):
            analyses=active_trav["analyses"]; selections=active_trav.get("selections",[])
            st.markdown('<div class="atg-card"><div class="atg-card-top">DD / LD · två sista avdelningarna</div>',unsafe_allow_html=True)
            last=analyses[-2:] if len(analyses)>=2 else analyses
            for offset,hs in enumerate(last):
                avd=len(analyses)-len(last)+offset+1
                chosen=set(selections[avd-1] if avd-1<len(selections) else [])
                picks=[h for h in hs if not h.get("scratched") and (not chosen or h["number"] in chosen)]
                picks=sorted(picks,key=lambda h:h.get("ai_pct",0),reverse=True)[:4]
                st.write(f"Avd {avd}: "+(" · ".join(f"{h['number']} {h['name']} ({h['ai_pct']:.1f}%)" for h in picks) if picks else "Saknar hästdata"))
            dd_counts=[]
            for offset, hs in enumerate(last):
                selection_index=len(analyses)-len(last)+offset
                selected_numbers=selections[selection_index] if selection_index < len(selections) else []
                dd_counts.append(max(1, len([h for h in hs if not h.get("scratched") and (not selected_numbers or h["number"] in selected_numbers)])))
            dd_rows=math.prod(dd_counts)
            dd_stake=st.number_input("DD/LD · Insats per rad (kr)",min_value=0.0,value=1.0,step=.5,key="single_dd_price")
            st.caption(f"Kombinationer i underlaget: {dd_rows} · beräknad insats {dd_rows*dd_stake:.2f} kr (utdelningsodds ej tillgängliga)")
            dd_text="DD/LD\n"+"\n".join(f"Avd {len(analyses)-len(last)+offset+1}: "+", ".join(f"{h['number']} {h['name']}" for h in hs if not h.get("scratched") and (not (selections[len(analyses)-len(last)+offset] if len(analyses)-len(last)+offset < len(selections) else []) or h["number"] in selections[len(analyses)-len(last)+offset])) for offset,hs in enumerate(last))
            render_card_actions("single_dd","Trav","DD/LD",dd_rows*dd_stake,dd_rows,"Aktivt DD/LD-underlag",dd_text,{"selections":selections[-2:]})
            st.markdown('</div>',unsafe_allow_html=True)

            st.markdown('<div class="atg-card"><div class="atg-card-top">TOP7 · rankade hästar i bästa loppet</div>',unsafe_allow_html=True)
            valid_races=[(i+1,sorted([h for h in hs if not h.get("scratched")],key=lambda h:h["ai_pct"],reverse=True)) for i,hs in enumerate(analyses) if any(not h.get("scratched") for h in hs)]
            top7_race=max(valid_races,key=lambda item:item[1][0]["ai_pct"]) if valid_races else None
            top7_horses=top7_race[1][:7] if top7_race else []
            if top7_horses:
                st.write(f"Valt lopp: Avd {top7_race[0]}")
                st.write(f"1:a-spik: #{top7_horses[0]['number']} {top7_horses[0]['name']}")
                st.write("2:a–3:e: "+" · ".join(f"#{h['number']} {h['name']}" for h in top7_horses[1:3]))
                st.write("4:e–7:e: "+" · ".join(f"#{h['number']} {h['name']}" for h in top7_horses[3:7]))
            st.caption("Top7 är ett rankningsunderlag från en avdelning; officiella ATG-marknadsrader/utdelningsodds måste verifieras separat.")
            top7_text="TOP7 · Avd "+(str(top7_race[0]) if top7_race else "-")+"\n"+"\n".join(f"{i+1}. #{h['number']} {h['name']}" for i,h in enumerate(top7_horses))
            render_card_actions("single_top7","Trav","Top7",1.0,1,top7_text,top7_text,{"race":top7_race[0] if top7_race else None,"horses":[h["number"] for h in top7_horses]})
            st.markdown('</div>',unsafe_allow_html=True)

            st.markdown('<div class="atg-card"><div class="atg-card-top">TRIO · 1:a + 3 motbud</div>',unsafe_allow_html=True)
            trio_orders = []
            if top7_horses:
                first=top7_horses[0]; opponents=top7_horses[1:4]
                st.write(f"1:a: #{first['number']} {first['name']}")
                st.write("Motbud: "+(" · ".join(f"#{h['number']} {h['name']}" for h in opponents) if opponents else "Saknas"))
                trio_orders = list(itertools.permutations([h["number"] for h in opponents], 2)) if len(opponents) >= 3 else []
                if trio_orders:
                    spike_number = top7_horses[0]["number"]
                    st.write("Sex kombinationer: " + " · ".join(f'{spike_number}-{second}-{third}' for second, third in trio_orders))
                st.caption("Kombinationsunderlag: spiken först och två av tre motbud i ordnad följd. ATG:s aktuella Trio-pris behöver kontrolleras separat.")
            trio_text="TRIO\n"+"\n".join(f"{top7_horses[0]['number']}-{second}-{third}" for second,third in trio_orders) if top7_horses and len(top7_horses)>=4 else "TRIO · underlag saknas"
            trio_count=len(trio_orders) if top7_horses and len(top7_horses)>=4 else 0
            render_card_actions("single_trio","Trav","Trio",float(trio_count),trio_count,trio_text,trio_text,{"combinations":trio_orders if top7_horses and len(top7_horses)>=4 else []})
            st.markdown('</div>',unsafe_allow_html=True)

            st.markdown('<div class="atg-card"><div class="atg-card-top">VINNARE / PLATS · EV+</div>',unsafe_allow_html=True)
            value_horses=[h for hs in analyses for h in hs if not h.get("scratched") and h.get("odds",0)>1 and h.get("ev",-999)>0]
            value_horses=sorted(value_horses,key=lambda h:h["ev"],reverse=True)[:8]
            if value_horses:
                for h in value_horses: st.write(f"#{h['number']} {h['name']} · odds {h['odds']:.2f} · AI {h['ai_pct']:.1f}% · EV {h['ev']:+.1f}%")
            else: st.caption("Inga positiva vinnar-EV hittades med tillgängliga odds. Platsodds saknas i den hämtade datan.")
            value_text="VINNARE / PLATS · EV+\n"+"\n".join(f"#{h['number']} {h['name']} · odds {h['odds']:.2f} · EV {h['ev']:+.1f}%" for h in value_horses)
            render_card_actions("single_winplace","Trav","Vinnare/Plats",float(len(value_horses)),len(value_horses),value_text,value_text,{"horses":[h["number"] for h in value_horses]})
            st.markdown('</div>',unsafe_allow_html=True)
        else:
            st.info("Välj och analysera en ATG-omgång i Trav-fliken först.")

    with right:
        st.markdown('<div class="svs-hdr">⚽ SPORT · AUTOMATISKA EV+ & 1/4 KELLY</div>',unsafe_allow_html=True)
        bankroll=st.number_input("Tillgänglig spelkassa (kr)",min_value=0.0,value=500.0,step=25.0,key="single_bankroll")
        positive=[]
        if active_sport:
            for m,a in zip(active_sport.get("matches",[]),active_sport.get("analyses",[])):
                for j,sign in enumerate(("1","X","2")):
                    odd=a["odds"][j]
                    if odd>1 and a["ev"][j]>0:
                        prob=float(a["prob"][j]); kelly=max(0,(prob*odd-1)/(odd-1)); quarter=bankroll*kelly*.25
                        positive.append({"Match":f"{m['home']} – {m['away']}","Tecken":sign,"AI %":a["pct"][j],"Odds":odd,"EV %":round(a["ev"][j],1),"1/4 Kelly kr":round(quarter,2)})
            if positive:
                st.dataframe(pd.DataFrame(positive).sort_values("EV %",ascending=False),use_container_width=True,hide_index=True)
            else: st.info("Inga automatiska EV+-spel med tillgängliga 1X2-odds i aktiv omgång.")
        else: st.info("Välj en omgång i Fotbollsfliken för automatiska sportdrag.")
        st.markdown('<div class="match-card"><b>ENLOPPSPEL · KELLY-KALKYLATOR</b>',unsafe_allow_html=True)
        prob=st.slider("Egen vinstsannolikhet (%)",1,99,40,key="single_prob")/100
        odds=st.number_input("Odds",min_value=1.01,value=2.5,step=.05,key="single_odds")
        ev=prob*odds-1; full_kelly=max(0,ev/(odds-1)); quarter=bankroll*full_kelly*.25
        c=st.columns(3);c[0].metric("EV",f"{ev*100:+.1f}%");c[1].metric("Full Kelly",f"{full_kelly*100:.1f}%");c[2].metric("1/4 Kelly",f"{quarter:.2f} kr")
        bet_type=st.selectbox("Speltyp",["DD","LD","Top7","Trio","Tvilling","Komb","Vinnare","Plats","Fotboll – singel"],key="single_bet_type")
        desc=st.text_input("Val / beskrivning",key="single_bet_desc")
        if st.button("✅ Markera som inlämnad",key="single_submit"):
            submit_bet("Enloppsspel",bet_type,quarter,1,desc or bet_type,{"probability":prob,"odds":odds,"quarter_kelly":quarter,"ev":ev});st.success("Spelet sparat.")
        st.markdown('</div>',unsafe_allow_html=True)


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
    st.markdown("### 📅 Tävlingskalender")
    init_shared_date()
    prepare_date_widget("cal_date")
    chosen=st.date_input("Översiktsdatum",key="cal_date",on_change=sync_shared_date_from_widget,args=("cal_date",))
    base_day = st.session_state["shared_date"]
    st.session_state["active_day"] = base_day.isoformat()
    day_specs=[("I dag",base_day), ("I morgon",base_day+timedelta(days=1)), ("Övermorgon",base_day+timedelta(days=2))]
    day_map={}; calendar_errors=[]
    for _, day_value in day_specs:
        one_day, one_errors=atg_calendar_days(day_value.isoformat())
        day_map.update({d:payload for d,payload in one_day})
        calendar_errors.extend(one_errors)
    if calendar_errors:
        st.warning("Kalenderfel: "+" | ".join(calendar_errors[:3]))
    cols=st.columns(3)
    for col,(heading,day_value) in zip(cols,day_specs):
        with col:
            st.markdown(f'<div class="atg-hdr">{heading} · {day_value.strftime("%d/%m")}</div>',unsafe_allow_html=True)
            games=calendar_games(day_map.get(day_value.isoformat(),{}),day_value.isoformat())
            if not games:
                st.markdown('<div class="atg-card"><span class="muted">Inga tävlingar hittades för dagen.</span></div>',unsafe_allow_html=True)
            for n,g in enumerate(games):
                product_match=next((p for p in TRAV_FORMS if p.lower() in (g["name"]+" "+g["id"]).lower()), None)
                product_match=product_match or clean(g["name"]).upper()
                title=clean(g.get("name")) or product_match or "ATG-omgång"
                track=clean(g.get("track")) or "Bana ej angiven"
                start_time=clean(g.get("start"))
                st.markdown(f'<div class="atg-card"><div class="atg-card-top">{title}</div><b>{track}</b><br><span class="muted">{start_time} · {g["id"]}</span></div>',unsafe_allow_html=True)
                if st.button("🔍 Öppna kupong",key=f"cal_open_{day_value.isoformat()}_{g["id"]}",use_container_width=True):
                    form=product_match if product_match in TRAV_FORMS else "V85"
                    st.session_state["calendar_pending_trav"]={"day":day_value.isoformat(),"product":form,"game_id":g["id"]}
                    st.session_state["shared_date"]=day_value
                    st.session_state["active_day"]=day_value.isoformat()
                    st.success(f"{title} vald. Öppna Trav-fliken för att visa kupongen.")
    st.markdown("### ⚽ Aktuella fotbollsomgångar")
    football_cols=st.columns(3)
    for col,(name,slug) in zip(football_cols,FOOTBALL_PRODUCTS.items()):
        with col:
            draws,error,source=fetch_svenska_spel_draws(slug)
            candidates=[d for d in draws if d.get("matches")]
            candidates=sorted(candidates,key=lambda d:(0 if any(t in str(d.get("draw_state","")).casefold() for t in ("open","active","upcoming","öppen","kommande","pågående")) else 1,d.get("draw_date") or "9999"))
            current=candidates[0] if candidates else None
            st.markdown(f'<div class="atg-card"><div class="atg-card-top">{name}</div>{(current.get("label") or current.get("draw_date") or "Ingen omgång hittades") if current else "Ingen omgång hittades"}</div>',unsafe_allow_html=True)
            if st.button("🔍 Öppna i Fotboll",key=f"cal_fb_{slug}",use_container_width=True,disabled=not current):
                st.session_state["fb_product"]=name
                st.session_state["fb_pending_draw_number"]=current.get("draw_number")
                st.success(f"{name} vald. Öppna Fotboll-fliken.")
            if error and not current:
                st.caption(f"API: {error}")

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
        st.caption("Automatisk datahämtning · ATG · Svenska Spel · Kambi · Football-Data · Dixon–Coles")
    tabs = st.tabs([
        "📅 Tävlingskalender",
        "🐎 Trav | V85 · V75 · V86 · GS75 · V64 · V65 · V5 · V4 · V3",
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
