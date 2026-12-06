from __future__ import annotations

import itertools
import json
import math
import os
import re
from datetime import date, datetime, timedelta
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


# =============================================================================
# Spel-AI Pro 4.0
# A single-file Streamlit application. External APIs are best-effort and their
# responses are normalized defensively because public endpoints can change.
# =============================================================================

APP_NAME = "Spel-AI Pro 4.0"
BASE_DIR = Path(__file__).resolve().parent
BET_FILE = BASE_DIR / "submitted_bets.json"
FOOTBALL_DATA_BASE = "https://www.football-data.co.uk/mmz4281"
ATG_BASE = "https://www.atg.se/services/racinginfo/v1/api"
KAMBI_BASE = "https://eu-offering-api.kambicdn.com/offering/v2018/atg/listView"
SVENSKA_ENDPOINTS = [
    "https://svenskaspel.se/{prod}/draws",
    "https://api.spela.svenskaspel.se/draw/1/{prod}/draws",
]

TRAV_FORMS = ["V85", "V75", "V86", "GS75", "V64", "V65", "V5", "V4", "V3"]
TRAV_ROW_PRICES = {
    "V85": 0.50, "V75": 0.50, "V86": 0.25, "GS75": 1.00,
    "V64": 1.00, "V65": 1.00, "V5": 1.00, "V4": 2.00, "V3": 10.00,
}
FOOTBALL_PRODUCTS = {
    "Stryktipset": "stryktipset",
    "Europatipset": "europatipset",
    "Topptipset": "topptipset",
}
OPEN_STRETCH_TRACKS = {"Åby", "Skellefteå", "Färjestad", "Östersund", "Gävle"}
OPEN_STRETCH_POSTS = {1, 2, 8, 9}


# ------------------------------- HTTP / secrets ------------------------------

def _secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        return str(value) if value is not None else default
    except Exception:
        return default


def make_session():
    """Create Chrome-impersonating session when curl_cffi is installed."""
    if curl_requests is not None:
        try:
            session = curl_requests.Session(impersonate="chrome")
        except Exception:
            session = requests.Session()
    else:
        session = requests.Session()

    user = _secret("PROXY_USER")
    password = _secret("PROXY_PASS")
    host = _secret("PROXY_HOST")
    if user and password and host:
        proxy = host if "://" in host else f"http://{host}"
        if "@" not in proxy:
            scheme, rest = proxy.split("://", 1)
            proxy = f"{scheme}://{user}:{password}@{rest}"
        session.proxies = {"http": proxy, "https": proxy}
    return session


@st.cache_resource
def http_session():
    return make_session()


def http_get_json(url: str, params: dict | None = None, timeout: int = 12):
    try:
        response = http_session().get(
            url, params=params, timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()
        return response.json(), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def http_get_text(url: str, timeout: int = 15):
    try:
        response = http_session().get(
            url, timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"}
        )
        response.raise_for_status()
        return response.text, None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


# -------------------------------- persistence ---------------------------------

def load_bets() -> list[dict]:
    if not BET_FILE.exists():
        return []
    try:
        data = json.loads(BET_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_bets(rows: list[dict]) -> None:
    temp = BET_FILE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(BET_FILE)


def add_submitted_bet(kind: str, product: str, stake: float, description: str,
                      rows: int = 1, metadata: dict | None = None):
    bets = load_bets()
    bets.append({
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "datum": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "typ": kind,
        "spel": product,
        "insats_kr": round(float(stake), 2),
        "vinst_kr": 0.0,
        "netto_kr": round(-float(stake), 2),
        "rader": int(rows),
        "beskrivning": description,
        "status": "Inlämnad",
        "metadata": metadata or {},
    })
    save_bets(bets)


# ---------------------------------- helpers -----------------------------------

def as_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        if isinstance(value, str):
            value = value.replace("%", "").replace(",", ".").strip()
        return float(value)
    except (TypeError, ValueError):
        return default


def norm_name(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def normalize_probs(values: Iterable[float]) -> np.ndarray:
    arr = np.array(list(values), dtype=float)
    arr = np.where(np.isfinite(arr) & (arr > 0), arr, 0.001)
    total = arr.sum()
    return arr / total if total else np.ones(len(arr)) / max(len(arr), 1)


def logit(p: float) -> float:
    p = min(max(float(p), 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(min(x, 30), -30)))


def ev_percent(probability: float, odds: float) -> float:
    if odds <= 1:
        return -100.0
    return (probability * odds - 1.0) * 100.0


def today_string() -> str:
    return date.today().isoformat()


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def extract_nested(obj: Any, keys: tuple[str, ...], default=None):
    current = obj
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


# -------------------------------- ATG racing ----------------------------------

def atg_day_calendar(day: date):
    return http_get_json(f"{ATG_BASE}/calendar/day/{day.isoformat()}")


def atg_products(day: date, product: str):
    return http_get_json(f"{ATG_BASE}/products/{product}", params={"date": day.isoformat()})


def atg_game(game_id: str):
    return http_get_json(f"{ATG_BASE}/games/{game_id}")


def _find_dicts_with_keys(data: Any, required: set[str]) -> list[dict]:
    found = []
    def walk(node):
        if isinstance(node, dict):
            if required.issubset(node.keys()):
                found.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(data)
    return found


def normalize_atg_calendar(data: Any) -> list[dict]:
    candidates = _find_dicts_with_keys(data, {"id"}) if data else []
    output, seen = [], set()
    for item in candidates:
        game_id = str(item.get("id", ""))
        if not game_id or game_id in seen:
            continue
        seen.add(game_id)
        output.append({
            "id": game_id,
            "name": norm_name(item.get("name") or item.get("productName") or item.get("type")),
            "track": norm_name(item.get("track") or extract_nested(item, ("track", "name"), "")),
            "start": norm_name(item.get("startTime") or item.get("start") or ""),
            "raw": item,
        })
    return output


def normalize_runners(game_data: Any) -> list[list[dict]]:
    """Extract races/runners from common ATG game payload shapes."""
    races = []
    if not isinstance(game_data, dict):
        return races
    raw_races = game_data.get("races") or extract_nested(game_data, ("game", "races"), [])
    for race_index, race in enumerate(as_list(raw_races), start=1):
        if not isinstance(race, dict):
            continue
        runners = race.get("starts") or race.get("runners") or race.get("horses") or []
        normalized = []
        for runner in as_list(runners):
            if not isinstance(runner, dict):
                continue
            horse = runner.get("horse") if isinstance(runner.get("horse"), dict) else {}
            driver = runner.get("driver") if isinstance(runner.get("driver"), dict) else {}
            number = safe_float(runner.get("number") or runner.get("startNumber"), len(normalized) + 1)
            normalized.append({
                "number": int(number),
                "name": norm_name(horse.get("name") or runner.get("name") or f"Häst {int(number)}"),
                "driver": norm_name(driver.get("name") or runner.get("driverName")),
                "win_pct": safe_float(runner.get("winPercentage") or runner.get("winPercent")),
                "driver_pct": safe_float(driver.get("winPercentage") or runner.get("driverWinPercentage")),
                "odds": safe_float(runner.get("odds") or runner.get("winOdds"), 0),
                "market_pct": safe_float(runner.get("betDistribution") or runner.get("percentage")),
                "post": int(number),
                "start_method": norm_name(race.get("startMethod") or race.get("startType")),
                "track": norm_name(race.get("track") or extract_nested(game_data, ("track", "name"), "")),
                "shoe": norm_name(runner.get("shoe") or runner.get("shoes")),
                "bike": norm_name(runner.get("sulky") or runner.get("bike")),
                "gallop": safe_float(runner.get("gallopRisk"), 0),
                "raw": runner,
            })
        if normalized:
            races.append(normalized)
    return races


def is_barefoot_ban(day: date) -> bool:
    # Swedish winter shoeing restriction window requested in the specification.
    return (day.month == 12) or (day.month == 1) or (day.month == 2)


def analyse_race(runners: list[dict], track: str, day: date,
                 start_method: str = "auto") -> list[dict]:
    if not runners:
        return []
    raw_scores = []
    for h in runners:
        post = h["post"]
        method = (start_method or h.get("start_method") or "auto").lower()
        score = 0.0
        if "volt" in method:
            score += 0.18 if post in (6, 7) else 0
        elif "auto" in method or "autostart" in method:
            score += 0.18 if post in (4, 5) else 0
            if "sprint" in method:
                score += 0.18 if post == 1 else 0
        if track in OPEN_STRETCH_TRACKS and post in OPEN_STRETCH_POSTS:
            score += 0.12
        score += min(h.get("win_pct", 0), 50) / 100 * 0.65
        score += min(h.get("driver_pct", 0), 50) / 100 * 0.35
        shoe = h.get("shoe", "").lower()
        if ("barfota" in shoe or "utan skor" in shoe) and not is_barefoot_ban(day):
            score += 0.08
        bike = h.get("bike", "").lower()
        if "amerikansk" in bike or "bike" in bike or "jänkar" in bike:
            score += 0.06
        score -= min(max(h.get("gallop", 0), 0), 100) / 100 * 0.35
        raw_scores.append(max(score + 0.08, 0.01))

    form_probs = normalize_probs(raw_scores)
    market_raw = []
    for h in runners:
        odds = h.get("odds", 0)
        market_raw.append(1 / odds if odds > 1 else max(h.get("market_pct", 0), 0.1))
    market_probs = normalize_probs(market_raw)

    analysed = []
    for i, h in enumerate(runners):
        # Log-odds blend, 60% form/context and 40% market probability.
        blended_logit = 0.60 * logit(form_probs[i]) + 0.40 * logit(market_probs[i])
        ai_prob = sigmoid(blended_logit)
        # Renormalize blended probabilities over the race.
        analysed.append({**h, "form_probability": float(form_probs[i]),
                         "market_probability": float(market_probs[i]),
                         "ai_probability_raw": ai_prob})
    total = sum(x["ai_probability_raw"] for x in analysed)
    for h in analysed:
        h["ai_probability"] = h["ai_probability_raw"] / total if total else 1 / len(analysed)
        market = h["market_pct"]
        if market > 1:
            market /= 100
        h["ev"] = ev_percent(h["ai_probability"], h["odds"]) if h["odds"] > 1 else 0
        h["market_share"] = market
        h["rank_score"] = round(h["ai_probability"] * 100)
        h["rank"] = "A" if h["rank_score"] >= 20 else ("B" if h["rank_score"] >= 8 else "C")
        h["rank_points"] = {"A": 3, "B": 2, "C": 1}[h["rank"]]
        h["warning"] = (
            "FÄLL – kraftigt överstreckad" if market >= 0.68 and h["ev"] <= -10
            else "Spikkandidat" if h["ai_probability"] >= 0.42 and h["ev"] >= -3
            else ""
        )
    return sorted(analysed, key=lambda x: x["ai_probability"], reverse=True)


def render_trav_tab(active_day: date):
    st.subheader("Trav – ATG live")
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        product = st.selectbox("Spelform", TRAV_FORMS, key="trav_product")
    with c2:
        if st.button("Hämta ATG-omgångar", key="trav_fetch"):
            st.session_state["trav_calendar"] = None
            st.session_state["trav_game"] = None
    with c3:
        st.caption(f"Datum: {active_day.isoformat()} · Radpris {TRAV_ROW_PRICES[product]:.2f} kr")

    if "trav_calendar" not in st.session_state or st.session_state.get("trav_calendar") is None:
        with st.spinner("Hämtar ATG-kalender..."):
            payload, error = atg_day_calendar(active_day)
            st.session_state["trav_calendar"] = payload
            st.session_state["trav_calendar_error"] = error
    payload = st.session_state.get("trav_calendar")
    if st.session_state.get("trav_calendar_error"):
        st.warning("ATG-kalendern kunde inte hämtas: " + st.session_state["trav_calendar_error"])
    games = normalize_atg_calendar(payload)
    st.caption(f"Kalenderposter identifierade: {len(games)}")
    if games:
        labels = [f'{g["name"] or "Omgång"} · {g["track"]} · {g["start"]} · ID {g["id"]}' for g in games]
        selected = st.selectbox("Välj identifierad ATG-omgång", range(len(games)),
                                format_func=lambda i: labels[i], key="trav_game_choice")
        game = games[selected]
        if st.button("Hämta vald omgång / startlista", key="trav_load_game"):
            game_payload, error = atg_game(game["id"])
            st.session_state["trav_game"] = game_payload
            st.session_state["trav_game_error"] = error
            st.session_state["trav_game_id"] = game["id"]
        game_payload = st.session_state.get("trav_game")
        if st.session_state.get("trav_game_error"):
            st.error("Kunde inte läsa omgången: " + st.session_state["trav_game_error"])
        if game_payload:
            races = normalize_runners(game_payload)
            st.write(f"Avdelningar med identifierade startande: {len(races)}")
            selected_races = []
            all_picks = {}
            total_rows = 1
            for race_idx, runners in enumerate(races, start=1):
                track = runners[0].get("track", game.get("track", ""))
                analysed = analyse_race(runners, track, active_day)
                st.markdown(f"**Avdelning {race_idx} – {track or 'Bana'}**")
                df = pd.DataFrame([{
                    "Nr": h["number"], "Häst": h["name"], "Kusk": h["driver"],
                    "AI %": round(h["ai_probability"] * 100, 1),
                    "Marknad %": round(h["market_share"] * 100, 1),
                    "EV %": round(h["ev"], 1), "Rank": h["rank"],
                    "Poäng": h["rank_points"], "Kommentar": h["warning"]
                } for h in analysed])
                st.dataframe(df, use_container_width=True, hide_index=True)
                defaults = [h["number"] for h in analysed[:2]]
                chosen = st.multiselect(
                    f"Valda hästar avdelning {race_idx}", 
                    options=[h["number"] for h in analysed],
                    default=defaults, key=f"trav_picks_{race_idx}",
                    format_func=lambda n, hs=analysed: f'{n}. {next((x["name"] for x in hs if x["number"] == n), "")}'
                )
                cols = st.columns([1, 1, 3])
                with cols[0]:
                    if st.button("ALLA", key=f"trav_all_{race_idx}"):
                        st.session_state[f"trav_picks_{race_idx}"] = [h["number"] for h in analysed]
                        st.rerun()
                with cols[1]:
                    if st.button("AI-val", key=f"trav_ai_{race_idx}"):
                        st.session_state[f"trav_picks_{race_idx}"] = defaults
                        st.rerun()
                chosen = st.session_state.get(f"trav_picks_{race_idx}", chosen)
                selected_races.append(chosen)
                all_picks[f"Avd {race_idx}"] = chosen
                total_rows *= max(len(chosen), 1)
            if selected_races:
                stake = total_rows * TRAV_ROW_PRICES[product]
                st.metric("Rader", f"{total_rows:,}".replace(",", " "))
                st.metric("Beräknad insats", f"{stake:,.2f} kr".replace(",", " "))
                receipt = "\n".join(f"{key}: {', '.join(map(str, val)) or 'INGEN'}" for key, val in all_picks.items())
                receipt += f"\n{product}: {total_rows} rader · {stake:.2f} kr"
                st.text_area("Spelkvitto / text för ombud och Tillsammans", receipt, height=180)
                if st.button("Markera travkupong som inlämnad", key="trav_submit"):
                    add_submitted_bet("Trav", product, stake, receipt, total_rows,
                                      {"game_id": game["id"], "picks": all_picks})
                    st.success("Kupongen har sparats lokalt i submitted_bets.json.")
    else:
        st.info("Inga omgångar kunde normaliseras från kalendern. Du kan fortfarande använda övriga flikar. ATG:s publika JSON-struktur kan ändras.")


# ------------------------------- football data -------------------------------

def current_football_season() -> str:
    now = date.today()
    start_year = now.year if now.month >= 7 else now.year - 1
    end_year = (start_year + 1) % 100
    return f"{start_year % 100:02d}{end_year:02d}"


def load_football_csv(country_code: str, league_code: str, season: str):
    url = f"{FOOTBALL_DATA_BASE}/{season}/{country_code}{league_code}.csv"
    text, error = http_get_text(url)
    if error:
        return pd.DataFrame(), error, url
    try:
        from io import StringIO
        return pd.read_csv(StringIO(text)), None, url
    except Exception as exc:
        return pd.DataFrame(), f"CSV-fel: {exc}", url


def team_form_probabilities(df: pd.DataFrame, home: str, away: str) -> tuple[float, float, float, str]:
    if df.empty or not {"HomeTeam", "AwayTeam", "FTHG", "FTAG"}.issubset(df.columns):
        return 0.43, 0.27, 0.30, "Saknar tillräcklig historisk CSV-data – neutral grundprofil."
    played = df.dropna(subset=["FTHG", "FTAG"]).copy()
    recent_home = played[(played["HomeTeam"] == home) | (played["AwayTeam"] == home)].tail(8)
    recent_away = played[(played["HomeTeam"] == away) | (played["AwayTeam"] == away)].tail(8)
    def points(row, team):
        hg, ag = safe_float(row["FTHG"]), safe_float(row["FTAG"])
        if row["HomeTeam"] == team:
            return 3 if hg > ag else (1 if hg == ag else 0)
        return 3 if ag > hg else (1 if ag == hg else 0)
    hp = np.mean([points(row, home) for _, row in recent_home.iterrows()]) if len(recent_home) else 1.0
    ap = np.mean([points(row, away) for _, row in recent_away.iterrows()]) if len(recent_away) else 1.0
    # Soft form adjustment around a conservative baseline.
    delta = max(min((hp - ap) * 0.035, 0.12), -0.12)
    probs = normalize_probs([0.43 + delta, 0.27 - delta * 0.15, 0.30 - delta * 0.85])
    return float(probs[0]), float(probs[1]), float(probs[2]), f"CSV-formpoäng senaste matcher: {home} {hp:.2f}, {away} {ap:.2f}."


def find_matches_in_payload(payload: Any) -> list[dict]:
    matches = []
    candidates = _find_dicts_with_keys(payload, {"homeTeam", "awayTeam"}) if payload else []
    for item in candidates:
        home = item.get("homeTeam")
        away = item.get("awayTeam")
        if isinstance(home, dict):
            home = home.get("name") or home.get("teamName")
        if isinstance(away, dict):
            away = away.get("name") or away.get("teamName")
        if home and away:
            matches.append({
                "home": norm_name(home), "away": norm_name(away),
                "odds": item.get("odds") or item.get("odds1X2") or {},
                "raw": item,
            })
    # Deduplicate preserving order.
    result, seen = [], set()
    for m in matches:
        key = (m["home"], m["away"])
        if key not in seen:
            seen.add(key)
            result.append(m)
    return result


def fetch_svenska_spel(product: str):
    errors = []
    for template in SVENSKA_ENDPOINTS:
        url = template.format(prod=product)
        payload, error = http_get_json(url)
        if payload:
            matches = find_matches_in_payload(payload)
            if matches:
                return matches, None, url
            errors.append(f"{url}: inget matchformat kunde kännas igen")
        else:
            errors.append(f"{url}: {error}")
    return [], " | ".join(errors), ""


def get_odds_1x2(match: dict) -> tuple[float, float, float]:
    odds = match.get("odds", {})
    if isinstance(odds, list):
        odds = {str(x.get("outcome") or x.get("type")): x.get("odds") for x in odds if isinstance(x, dict)}
    if not isinstance(odds, dict):
        odds = {}
    def get(*keys):
        for key in keys:
            if key in odds:
                val = safe_float(odds[key])
                if val > 1:
                    return val
        return 0.0
    return get("1", "home", "homeOdds"), get("X", "draw", "drawOdds"), get("2", "away", "awayOdds")


def analyse_football_match(match: dict, form: tuple[float, float, float, str]):
    odds = get_odds_1x2(match)
    if all(x > 1 for x in odds):
        market = normalize_probs([1 / x for x in odds])
    else:
        market = np.array([0.43, 0.27, 0.30])
    form_probs = normalize_probs(form[:3])
    blended = normalize_probs(np.exp(
        0.60 * np.log(np.maximum(form_probs, 1e-6)) +
        0.40 * np.log(np.maximum(market, 1e-6))
    ))
    outcomes = ["1", "X", "2"]
    details = []
    for i, outcome in enumerate(outcomes):
        ev = ev_percent(float(blended[i]), odds[i]) if odds[i] > 1 else 0.0
        status = "EV+" if ev >= 5 else ("FÄLL" if ev <= -10 else "VARNING")
        details.append({"tecken": outcome, "prob": float(blended[i]), "odds": odds[i],
                        "ev": ev, "status": status})
    best = max(details, key=lambda x: x["prob"])
    comment = f"{form[3]} Modellens förstaval: {best['tecken']} ({best['prob']*100:.1f} %)."
    return details, comment


# --------------------------- football system builder -------------------------

def combinations_for_match(selection: str) -> list[str]:
    return [x for x in "1X2" if x in selection]


def build_joker_463(selections: list[str], groups: list[list[int]] | None = None):
    """Build 4-6-3 structure with 3 disjoint groups, each 1 full + 2 half."""
    if len(selections) != 13:
        raise ValueError("Jokersystemet 4-6-3 kräver 13 matcher.")
    # positions 0..3 full, 4..9 half; last three singles
    full = [i for i, s in enumerate(selections) if len(s) == 3]
    half = [i for i, s in enumerate(selections) if len(s) == 2]
    singles = [i for i, s in enumerate(selections) if len(s) == 1]
    if len(full) != 4 or len(half) != 6 or len(singles) != 3:
        raise ValueError("Systemet kräver exakt 4 hel, 6 halv och 3 spikar.")
    if groups is None:
        groups = [[full[0], half[0], half[1]],
                  [full[1], half[2], half[3]],
                  [full[2], half[4], half[5]]]
    if len(groups) != 3 or any(len(g) != 3 for g in groups):
        raise ValueError("Tre utgångsgrupper med tre matcher vardera krävs.")
    if len(set(i for g in groups for i in g)) != 9:
        raise ValueError("Utgångsgrupperna måste vara disjunkta.")
    all_rows = list(itertools.product(*[combinations_for_match(s) for s in selections]))
    kept = []
    for row in all_rows:
        valid = True
        for group in groups:
            hits = sum(row[i] in selections[i] for i in group)
            # Every row is in selections; a system outcome filter needs designated
            # banker outcomes. This deterministic construction treats the first
            # listed sign in each selection as the row's selected outcome.
            hits = sum(row[i] == selections[i][0] for i in group)
            if hits != 2:
                valid = False
                break
        if valid:
            kept.append(row)
    return kept


def build_reduced_probability_rows(probabilities: list[list[float]], target_rows: int = 192):
    """Sample weighted rows reproducibly, without duplicate rows."""
    rng = np.random.default_rng(42)
    signs = ["1", "X", "2"]
    rows = set()
    max_attempts = max(target_rows * 100, 1000)
    for _ in range(max_attempts):
        row = tuple(rng.choice(signs, p=normalize_probs(p)) for p in probabilities)
        rows.add(row)
        if len(rows) >= target_rows:
            break
    return sorted(rows)[:target_rows]


def build_topptipset_reduced(selections: list[str]):
    if len(selections) != 8:
        raise ValueError("Topptipset kräver 8 matcher.")
    # Two singles plus two disjoint groups, each containing one full and two halves.
    singles = [i for i, s in enumerate(selections) if len(s) == 1]
    halves = [i for i, s in enumerate(selections) if len(s) == 2]
    fulls = [i for i, s in enumerate(selections) if len(s) == 3]
    if len(singles) != 2 or len(halves) != 4 or len(fulls) != 2:
        raise ValueError("Välj 2 spikar, 4 halvor och 2 helgarderingar.")
    groups = [[fulls[0], halves[0], halves[1]],
              [fulls[1], halves[2], halves[3]]]
    all_rows = itertools.product(*[combinations_for_match(s) for s in selections])
    kept = []
    for row in all_rows:
        valid = True
        for group in groups:
            hits = sum(row[i] == selections[i][0] for i in group)
            if hits != 2:
                valid = False
                break
        if valid:
            kept.append(row)
    if len(kept) != 16:
        raise RuntimeError(f"Topptipset-reduceringen gav {len(kept)} rader, förväntat 16.")
    return kept


def export_coupon_txt(rows: list[tuple[str, ...]], product: str) -> str:
    lines = [f"{product} – Spel-AI Pro 4.0", "E,1,X,2"]
    for row in rows:
        lines.append(",".join(row))
    return "\n".join(lines)


def render_football_tab():
    st.subheader("Fotboll – Svenska Spel och lagform")
    product_name = st.selectbox("Spel", list(FOOTBALL_PRODUCTS.keys()), key="football_product")
    product = FOOTBALL_PRODUCTS[product_name]
    if st.button("Hämta matcher från Svenska Spel", key="football_fetch"):
        matches, error, source = fetch_svenska_spel(product)
        st.session_state["football_matches"] = matches
        st.session_state["football_error"] = error
        st.session_state["football_source"] = source
    matches = st.session_state.get("football_matches", [])
    if st.session_state.get("football_error"):
        st.warning("Svenska Spel-data: " + st.session_state["football_error"])
    if st.session_state.get("football_source"):
        st.caption("Datakälla: " + st.session_state["football_source"])
    if not matches:
        st.info("Tryck på hämta för att läsa aktuella matcher. Om API-formatet ändrats kan matcher läggas in manuellt nedan.")
        manual_count = 8 if product_name == "Topptipset" else 13
        manual = st.text_area("Manuella matcher – en per rad: Hemmalag;Bortalag",
                              placeholder="Exempel: Malmö FF;AIK", height=110)
        if st.button("Läs in manuella matcher", key="manual_football"):
            parsed = []
            for line in manual.splitlines():
                parts = [x.strip() for x in line.split(";")]
                if len(parts) == 2 and all(parts):
                    parsed.append({"home": parts[0], "away": parts[1], "odds": {}, "raw": {}})
            st.session_state["football_matches"] = parsed
            matches = parsed
        if not matches:
            return

    country = st.selectbox("football-data.co.uk land", ["Sweden", "England", "Germany", "Spain", "Italy", "France"],
                           key="fd_country")
    country_codes = {"Sweden": "S", "England": "E", "Germany": "D", "Spain": "SP", "Italy": "I", "France": "F"}
    league_code = st.text_input("Ligakod (exempel: Allsvenskan SE, Premier League E0, Championship E1)",
                                value="SE" if country == "Sweden" else ("E0" if country == "England" else "D1"))
    season = st.text_input("Säsongskod", value=current_football_season())
    if st.button("Hämta lagform CSV", key="football_csv"):
        df, error, url = load_football_csv(country_codes[country], league_code, season)
        st.session_state["football_csv"] = df
        st.session_state["football_csv_error"] = error
        st.session_state["football_csv_url"] = url
    df = st.session_state.get("football_csv", pd.DataFrame())
    if st.session_state.get("football_csv_error"):
        st.warning("Lagform kunde inte hämtas: " + st.session_state["football_csv_error"])
    if st.session_state.get("football_csv_url"):
        st.caption(st.session_state["football_csv_url"])

    analyses = []
    for idx, match in enumerate(matches):
        form = team_form_probabilities(df, match["home"], match["away"])
        details, comment = analyse_football_match(match, form)
        analyses.append((match, details, comment))
    st.markdown("#### Matchanalys")
    for idx, (match, details, comment) in enumerate(analyses, start=1):
        with st.expander(f"{idx}. {match['home']} – {match['away']}", expanded=True):
            cols = st.columns(3)
            for col, item in zip(cols, details):
                color = "🟢" if item["status"] == "EV+" else ("🔴" if item["status"] == "FÄLL" else "🟡")
                col.metric(f"{color} {item['tecken']}", f"{item['prob']*100:.1f} %",
                           f"EV {item['ev']:+.1f} %" if item["odds"] > 1 else "Odds saknas")
            st.caption(comment)

    st.markdown("#### Systembyggare")
    if product_name == "Topptipset":
        default_selections = ["1", "X2", "1X2", "1X2", "1", "1X2", "1X2", "1X2"]
    else:
        default_selections = ["1X2"] * 4 + ["1X"] * 6 + ["1"] * 3
    if len(matches) != len(default_selections):
        st.warning(f"Antalet matcher ({len(matches)}) matchar inte standardsystemet ({len(default_selections)}).")
    selections = []
    for idx in range(len(matches)):
        default = default_selections[idx] if idx < len(default_selections) else "1X2"
        selections.append(st.selectbox(
            f"{idx+1}. {matches[idx]['home']} – {matches[idx]['away']}",
            ["1", "X", "2", "1X", "X2", "12", "1X2"],
            index=["1", "X", "2", "1X", "X2", "12", "1X2"].index(default),
            key=f"football_select_{idx}"
        ))
    model = st.selectbox("Systemmodell",
                         ["Jokersystemet 4-6-3", "Reducera Fritt – 192 rader",
                          "Topptipset Reducerat", "Matematiskt system"], key="football_model")
    if st.button("Bygg system", key="build_football"):
        try:
            probabilities = []
            for _, details, _ in analyses:
                probabilities.append([next(x["prob"] for x in details if x["tecken"] == s) for s in ["1", "X", "2"]])
            if model == "Jokersystemet 4-6-3":
                rows = build_joker_463(selections)
                # A 4-6-3 reduction with the stated group constraints can vary in
                # row count depending on sign structure; report actual result.
            elif model == "Topptipset Reducerat":
                rows = build_topptipset_reduced(selections)
            elif model == "Matematiskt system":
                rows = list(itertools.product(*[combinations_for_match(s) for s in selections]))
            else:
                rows = build_reduced_probability_rows(probabilities, 192)
            st.session_state["football_rows"] = rows
            st.session_state["football_export"] = export_coupon_txt(rows, product_name)
            st.success(f"System byggt: {len(rows)} rader.")
        except Exception as exc:
            st.error(f"Kunde inte bygga system: {exc}")
    rows = st.session_state.get("football_rows")
    if rows:
        stake_per_row = 1.0
        stake = len(rows) * stake_per_row
        st.metric("Rader", f"{len(rows):,}".replace(",", " "))
        st.metric("Insats (beräknad 1 kr/rad)", f"{stake:,.2f} kr".replace(",", " "))
        st.text_area("Ombudssammanfattning / delningstext", 
                     f"{product_name} · {len(rows)} rader · {stake:.2f} kr\n" +
                     "\n".join(f"{i+1}. {m['home']} – {m['away']}" for i, (m, _, _) in enumerate(analyses)),
                     height=140)
        export_text = st.session_state.get("football_export", "")
        st.download_button("Ladda ned .txt-kupong", export_text.encode("utf-8"),
                           file_name=f"{product.lower()}_spel-ai-pro.txt", mime="text/plain")
        if st.button("Markera fotbollskupong som inlämnad", key="football_submit"):
            add_submitted_bet("Fotboll", product_name, stake,
                              f"{model}, {len(rows)} rader", len(rows),
                              {"model": model, "rows": len(rows)})
            st.success("Kupongen har sparats.")


# ----------------------------- Kambi sports tab ------------------------------

def fetch_kambi(sport: str):
    url = f"{KAMBI_BASE}/{sport}/all/all/all/matches.json"
    return http_get_json(url, params={"lang": "sv_SE", "market": "SE", "client_id": "2", "channel_id": "1"})


def normalize_kambi_matches(payload: Any, sport_label: str) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    events = payload.get("events") or extract_nested(payload, ("liveEvents",), []) or []
    output = []
    for event in as_list(events):
        if not isinstance(event, dict):
            continue
        event_obj = event.get("event") if isinstance(event.get("event"), dict) else event
        name = norm_name(event_obj.get("name") or event_obj.get("eventName"))
        category = norm_name(event_obj.get("categoryName") or event_obj.get("sport"))
        if re.search(r"esport|e-sport|virtual|simulated|cyber", (name + " " + category), re.I):
            continue
        offers = event.get("betOffers") or event_obj.get("betOffers") or []
        target_line = "2.5" if sport_label == "Fotboll" else "5.5"
        total_offer = None
        for offer in as_list(offers):
            if not isinstance(offer, dict):
                continue
            offer_name = norm_name(offer.get("criterion") or offer.get("betOfferType") or offer.get("name"))
            if re.search(r"total|over.?under|mål|goals", offer_name, re.I):
                outcomes = offer.get("outcomes") or []
                if any(target_line in norm_name(o.get("label") or o.get("type")) for o in as_list(outcomes) if isinstance(o, dict)):
                    total_offer = offer
                    break
        output.append({
            "name": name,
            "category": category,
            "start": event_obj.get("start"),
            "offer": total_offer,
            "market": f"Ö/U {target_line}",
        })
    return output


def render_daily_big_tab():
    st.subheader("Daily 5 & Big 9 – ATG Sport / Kambi")
    sport_label = st.radio("Sport", ["Fotboll", "Hockey"], horizontal=True)
    sport_slug = "football" if sport_label == "Fotboll" else "icehockey"
    target = "2.5" if sport_label == "Fotboll" else "5.5"
    if st.button("Hämta Kambi-utbud", key="kambi_fetch"):
        payload, error = fetch_kambi(sport_slug)
        st.session_state["kambi_payload"] = payload
        st.session_state["kambi_error"] = error
        st.session_state["kambi_matches"] = normalize_kambi_matches(payload, sport_label)
    if st.session_state.get("kambi_error"):
        st.warning("Kambi kunde inte hämtas: " + st.session_state["kambi_error"])
    matches = st.session_state.get("kambi_matches", [])
    if not matches:
        st.info("Hämta Kambi-utbud för att visa matcher. E-sport och virtuella matcher filtreras bort.")
        return
    st.caption(f"{len(matches)} matcher efter filtrering · marknadsmål Ö/U {target}")
    df = pd.DataFrame([{"Match": m["name"], "Kategori": m["category"],
                        "Start": m["start"], "Marknad": m["market"],
                        "Marknad hittad": bool(m["offer"])} for m in matches])
    st.dataframe(df, use_container_width=True, hide_index=True)
    game_type = st.selectbox("Kupongtyp", ["Daily 5 Fotboll", "Daily 5 Hockey", "Nya Big 9 Fotboll"])
    count = 5 if game_type.startswith("Daily 5") else 9
    selected_indices = st.multiselect("Välj matcher", list(range(len(matches))),
                                      default=list(range(min(count, len(matches)))),
                                      format_func=lambda i: matches[i]["name"])
    stake = st.number_input("Total insats (kr)", min_value=0.0, value=50.0, step=1.0)
    if st.button("Spara vald Daily 5 / Big 9-kupong", key="kambi_submit"):
        chosen = [matches[i]["name"] for i in selected_indices]
        add_submitted_bet("Sport", game_type, stake, "\n".join(chosen), len(chosen),
                          {"matches": chosen, "market": f"Ö/U {target}"})
        st.success("Kupongen har sparats i Mina Spel.")


# ------------------------------- single bets ---------------------------------

def render_single_bets_tab():
    st.subheader("DD/LD & Enloppsspel")
    st.caption("Insatsberäkningen är ett matematiskt beslutsstöd, inte en garanti. Spela ansvarsfullt.")
    bankroll = st.number_input("Tillgänglig spelkassa (kr)", min_value=0.0, value=500.0, step=50.0)
    probability = st.slider("Egen uppskattad vinstsannolikhet (%)", 1, 99, 40) / 100
    odds = st.number_input("Odds", min_value=1.01, value=2.50, step=0.05)
    edge = probability * odds - 1
    full_kelly = max(0.0, edge / (odds - 1))
    quarter_kelly = bankroll * full_kelly * 0.25
    c1, c2, c3 = st.columns(3)
    c1.metric("Förväntat värde", f"{edge*100:+.1f} %")
    c2.metric("Full Kelly", f"{full_kelly*100:.1f} %")
    c3.metric("1/4 Kelly", f"{quarter_kelly:.2f} kr")
    if edge <= 0:
        st.warning("Inget positivt beräknat spelvärde med angivna antaganden – avstå enligt modellen.")
    st.markdown("**Speltyper som kan registreras:** DD/LD, Top7, Trio, Tvilling/Komb, Vinnare/Plats samt enskilda fotbollsdrag.")
    bet_type = st.selectbox("Speltyp", ["DD", "LD", "Top7", "Trio", "Tvilling", "Komb", "Vinnare", "Plats", "Fotboll – singel"])
    description = st.text_input("Val / beskrivning")
    stake = st.number_input("Insats att registrera (kr)", min_value=0.0, value=float(round(quarter_kelly, 2)), step=1.0)
    if st.button("Registrera enskilt spel", key="single_submit"):
        add_submitted_bet("Enloppsspel", bet_type, stake, description or bet_type, 1,
                          {"probability": probability, "odds": odds, "quarter_kelly": quarter_kelly})
        st.success("Spelet har sparats.")


# ------------------------------- results tab ---------------------------------

def render_results_tab():
    st.subheader("Mina Spel & Resultat")
    bets = load_bets()
    if not bets:
        st.info("Inga inlämnade spel finns ännu. När du markerar en kupong som inlämnad sparas den lokalt i submitted_bets.json.")
        return
    df = pd.DataFrame(bets)
    for col, default in [("insats_kr", 0.0), ("vinst_kr", 0.0), ("netto_kr", 0.0)]:
        if col not in df:
            df[col] = default
    edited = st.data_editor(
        df.drop(columns=["metadata"], errors="ignore"),
        use_container_width=True, num_rows="dynamic", key="bets_editor",
        column_config={
            "id": st.column_config.TextColumn("ID", disabled=True),
            "datum": st.column_config.TextColumn("Datum"),
            "insats_kr": st.column_config.NumberColumn("Insats", min_value=0.0, format="%.2f"),
            "vinst_kr": st.column_config.NumberColumn("Vinst", min_value=0.0, format="%.2f"),
            "netto_kr": st.column_config.NumberColumn("Netto", format="%.2f"),
            "status": st.column_config.SelectboxColumn("Status", options=["Inlämnad", "Vunnen", "Förlorad", "Återbetalning"]),
        }
    )
    if st.button("Spara ändringar i spelhistoriken", key="save_bets"):
        old_by_id = {str(x.get("id")): x for x in bets}
        updated = []
        for row in edited.to_dict("records"):
            old = old_by_id.get(str(row.get("id")), {})
            row["metadata"] = old.get("metadata", {})
            stake = safe_float(row.get("insats_kr"))
            win = safe_float(row.get("vinst_kr"))
            row["netto_kr"] = round(win - stake, 2)
            updated.append(row)
        save_bets(updated)
        st.success("Spelhistoriken har uppdaterats.")
        st.rerun()
    total_stake = sum(safe_float(x.get("insats_kr")) for x in bets)
    total_win = sum(safe_float(x.get("vinst_kr")) for x in bets)
    total_net = total_win - total_stake
    c1, c2, c3 = st.columns(3)
    c1.metric("Total insats", f"{total_stake:,.2f} kr".replace(",", " "))
    c2.metric("Total vinst", f"{total_win:,.2f} kr".replace(",", " "))
    c3.metric("Nettoresultat", f"{total_net:+,.2f} kr".replace(",", " "))
    st.download_button("Exportera spelhistorik JSON",
                       json.dumps(bets, ensure_ascii=False, indent=2).encode("utf-8"),
                       file_name="spel-ai-pro-historik.json", mime="application/json")


# --------------------------------- calendar -----------------------------------

def render_calendar_tab():
    st.subheader("Tävlingskalender")
    default_day = date.fromisoformat(st.session_state.get("active_day", today_string()))
    quick1, quick2, quick3 = st.columns(3)
    if quick1.button("Idag", use_container_width=True):
        st.session_state["active_day"] = date.today().isoformat()
        st.rerun()
    if quick2.button("Imorgon", use_container_width=True):
        st.session_state["active_day"] = (date.today() + timedelta(days=1)).isoformat()
        st.rerun()
    if quick3.button("Övermorgon", use_container_width=True):
        st.session_state["active_day"] = (date.today() + timedelta(days=2)).isoformat()
        st.rerun()
    chosen = st.date_input("Aktivt startdatum", value=default_day, key="calendar_date")
    st.session_state["active_day"] = chosen.isoformat()
    st.write(f"**Aktivt datum:** {chosen.strftime('%A %d %B %Y')}")
    if st.button("Hämta ATG:s tävlingskalender", key="calendar_atg"):
        payload, error = atg_day_calendar(chosen)
        st.session_state["calendar_payload"] = payload
        st.session_state["calendar_error"] = error
    if st.session_state.get("calendar_error"):
        st.warning(st.session_state["calendar_error"])
    payload = st.session_state.get("calendar_payload")
    if payload:
        entries = normalize_atg_calendar(payload)
        if entries:
            st.dataframe(pd.DataFrame([{
                "Omgång": x["name"], "Bana": x["track"], "Start": x["start"], "ID": x["id"]
            } for x in entries]), use_container_width=True, hide_index=True)
        else:
            st.info("Kalenderdata mottogs men formatet kunde inte tolkas automatiskt.")


# ----------------------------------- main --------------------------------------

def main():
    st.set_page_config(page_title=APP_NAME, page_icon="🏁", layout="wide")
    st.title("🏁 " + APP_NAME)
    st.caption("Trav · Fotboll · Daily 5 / Big 9 · Spelhistorik")
    with st.sidebar:
        st.markdown("### Systemstatus")
        st.write("Lokal historik:", "Tillgänglig" if BET_FILE.exists() else "Skapas vid första inlämning")
        st.write("HTTP-session:", "curl_cffi Chrome" if curl_requests is not None else "requests fallback")
        st.caption("Proxy läses från Streamlit secrets: PROXY_USER, PROXY_PASS, PROXY_HOST.")
        st.divider()
        st.markdown("### Ansvarsfullt spelande")
        st.caption("Modellvärden är uppskattningar. Kontrollera alltid officiell kupong, odds, startlistor och regler före inlämning.")

    tabs = st.tabs([
        "Tävlingskalender", "Trav", "Fotboll", "DD/LD & Enloppsspel",
        "Daily 5 & Big 9", "Mina Spel & Resultat"
    ])
    active_day = date.fromisoformat(st.session_state.get("active_day", today_string()))
    with tabs[0]:
        render_calendar_tab()
    active_day = date.fromisoformat(st.session_state.get("active_day", today_string()))
    with tabs[1]:
        render_trav_tab(active_day)
    with tabs[2]:
        render_football_tab()
    with tabs[3]:
        render_single_bets_tab()
    with tabs[4]:
        render_daily_big_tab()
    with tabs[5]:
        render_results_tab()


if __name__ == "__main__":
    main()
