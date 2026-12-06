import calendar
import hashlib
import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

import pandas as pd
import requests

# =============================================================================
# Configuration — update ASSIGNED_CITY to match your group's assigned city
# =============================================================================
ASSIGNED_CITY = os.getenv("SAFESTAY_CITY", "New York")
BASE_DIR = Path(__file__).resolve().parent
LLM_CACHE_DIR = BASE_DIR / "cache" / "llm"
MIN_CALL_INTERVAL_SEC = 1.0

PROVIDERS = {
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "openai/gpt-oss-120b",
        "env_key": "GROQ_API_KEY",
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "openai/gpt-oss-120b:free",
        "env_key": "OPENROUTER_API_KEY",
    },
}

REQUIRED_SLOTS = {
    "task2_outlook": ["month"],
    "task4_hotels": ["check_in", "nights", "guests", "max_price_per_night"],
    "task4_nearby": ["check_in", "nights"],
    "task6_best_month": [],
    "task8_places": ["month"],
}

_last_call_times: dict[str, float] = {}
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])\d[\d,]*(?:\.\d+)?%?")

MONTH_LOOKUP: dict[str, int] = {}
for _m in range(1, 13):
    MONTH_LOOKUP[calendar.month_name[_m].lower()] = _m
    MONTH_LOOKUP[calendar.month_abbr[_m].lower()] = _m
    MONTH_LOOKUP[str(_m)] = _m


def normalize_month(val: Any) -> Optional[int]:
    """Convert 6, '6', 'June', 'june', 'Jun' -> 6. Returns None if invalid."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int) and 1 <= val <= 12:
        return val
    if isinstance(val, float) and val.is_integer() and 1 <= int(val) <= 12:
        return int(val)
    if isinstance(val, str):
        key = val.strip().lower().rstrip(".")
        return MONTH_LOOKUP.get(key)
    return None


def resolve_month_from_text(text: str, today: Optional[date] = None) -> Optional[int]:
    """Dynamically resolve month names or relative phrases ('next month', 'this month')."""
    today = today or date.today()
    low = text.lower()

    if "next month" in low:
        return (today.month % 12) + 1
    if "this month" in low or "current month" in low:
        return today.month

    for name, num in MONTH_LOOKUP.items():
        if name.isalpha() and re.search(rf"\b{re.escape(name)}\b", low):
            return num
    return None

# =============================================================================
# LLM Client (temperature=0, disk cache with timestamps, >=1s throttle)
# =============================================================================
def _throttle(provider: str) -> None:
    now = time.monotonic()
    elapsed = now - _last_call_times.get(provider, 0.0)
    if elapsed < MIN_CALL_INTERVAL_SEC:
        time.sleep(MIN_CALL_INTERVAL_SEC - elapsed)
    _last_call_times[provider] = time.monotonic()


def call_llm(
    system_prompt: str,
    user_prompt: str,
    provider: str = "groq",
    use_cache: bool = True,
    timeout: int = 60,
) -> dict[str, Any]:
    cfg = PROVIDERS[provider]
    payload_key = json.dumps(
        {"provider": provider, "model": cfg["model"], "system": system_prompt, "user": user_prompt},
        sort_keys=True,
    )
    digest = hashlib.sha256(payload_key.encode("utf-8")).hexdigest()
    LLM_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = LLM_CACHE_DIR / f"{provider}_{digest}.json"

    if use_cache and cache_path.exists():
        saved = json.loads(cache_path.read_text(encoding="utf-8"))
        return {
            "content": saved["content"],
            "cached": True,
            "retrieved_at": saved.get("retrieved_at", "unknown"),
            "provider": provider,
            "model": cfg["model"],
        }

    api_key = os.getenv(cfg["env_key"])
    if not api_key:
        raise EnvironmentError(
            f"Missing environment variable {cfg['env_key']}. "
            "Set it in your shell before starting Streamlit."
        )

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    body = {
        "model": cfg["model"],
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    _throttle(provider)
    resp = requests.post(cfg["url"], headers=headers, json=body, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    retrieved_at = datetime.now(timezone.utc).isoformat()

    cache_path.write_text(
        json.dumps(
            {
                "retrieved_at": retrieved_at,
                "provider": provider,
                "model": cfg["model"],
                "content": content,
                "raw_response": data,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "content": content,
        "cached": False,
        "retrieved_at": retrieved_at,
        "provider": provider,
        "model": cfg["model"],
    }


# =============================================================================
# Number Grounding
# =============================================================================
def _extract_numbers(text: str) -> list[str]:
    return [m.replace(",", "").rstrip("%") for m in _NUMBER_RE.findall(text)]


def verify_numbers_grounded(
    llm_text: str,
    source_dfs: list[pd.DataFrame],
    extra_allowed: tuple[float | int, ...] = (),
    tol: float = 1e-6,
) -> tuple[bool, list[str]]:
    allowed: set[float] = {float(x) for x in extra_allowed}

    for df in source_dfs:
        if df is None or df.empty:
            continue
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                for val in df[col].dropna():
                    fval = float(val)
                    allowed.add(fval)
                    for dp in (0, 1, 2):
                        allowed.add(round(fval, dp))
            else:
                for val in df[col].dropna().astype(str):
                    for tok in _extract_numbers(val):
                        allowed.add(float(tok))

    ungrounded: list[str] = []
    for tok in _extract_numbers(llm_text):
        val = float(tok)
        if not any(abs(val - a) <= tol for a in allowed):
            ungrounded.append(tok)

    return len(ungrounded) == 0, ungrounded


# =============================================================================
# Helpers for Column Auto-Detection & File Cache Age
# =============================================================================
def _find_col(df: pd.DataFrame, candidates: list[str]) -> Optional[str]:
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def _file_age_label(path: Path) -> tuple[str, str]:
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    delta = datetime.now(timezone.utc) - mtime
    hours = delta.total_seconds() / 3600.0
    if hours < 1:
        age = f"{int(delta.total_seconds() // 60)} min ago"
    elif hours < 48:
        age = f"{hours:.1f} hours ago"
    else:
        age = f"{delta.days} days ago"
    return mtime.strftime("%Y-%m-%d %H:%M UTC"), age


# =============================================================================
# Task 2, 4, 6, 8 Data Runners
# =============================================================================
def run_task2_outlook(month: int) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Compute Task 2 monthly outlook directly from neighbourhood_month.parquet."""
    pq_path = BASE_DIR / "neighbourhood_month.parquet"
    if not pq_path.exists():
        raise FileNotFoundError(f"Missing {pq_path}")

    df = pd.read_parquet(pq_path)
    col_hood = _find_col(df, ["neighbourhood", "neighborhood", "community_area", "precinct", "addr_pct_cd"])
    col_month = _find_col(df, ["month"])
    col_total = _find_col(df, ["total_incidents", "total", "incident_count", "count"])
    col_persons = _find_col(df, ["crimes_against_persons", "persons", "person_crimes"])
    col_property = _find_col(df, ["crimes_against_property", "property", "property_crimes"])

    if not all([col_hood, col_month, col_total]):
        raise KeyError(f"Unexpected columns in neighbourhood_month.parquet: {list(df.columns)}")

    all_avg = (
        df.groupby(col_hood, as_index=False)[col_total]
        .sum()
        .assign(all_months_avg=lambda d: d[col_total] / 36.0)
        [[col_hood, "all_months_avg"]]
    )

    m_df = df[df[col_month] == month]
    agg_cols = [c for c in [col_total, col_persons, col_property] if c is not None]
    m_agg = m_df.groupby(col_hood, as_index=False)[agg_cols].sum()
    m_agg["month_avg"] = m_agg[col_total] / 3.0
    if col_persons:
        m_agg["persons_avg"] = m_agg[col_persons] / 3.0
    if col_property:
        m_agg["property_avg"] = m_agg[col_property] / 3.0

    outlook = pd.merge(all_avg, m_agg, on=col_hood, how="left").fillna(0.0)
    outlook = outlook.rename(columns={col_hood: "neighbourhood"})
    city_total = outlook["month_avg"].sum()
    outlook["city_share_pct"] = (outlook["month_avg"] / city_total * 100.0) if city_total > 0 else 0.0
    outlook["seasonal_ratio"] = outlook.apply(
        lambda r: (r["month_avg"] / r["all_months_avg"]) if r["all_months_avg"] > 0 else 0.0,
        axis=1,
    )

    keep_cols = ["neighbourhood", "month_avg", "all_months_avg", "city_share_pct", "seasonal_ratio"]
    for extra in ("persons_avg", "property_avg"):
        if extra in outlook.columns:
            keep_cols.append(extra)

    outlook = outlook[keep_cols].copy()
    num_cols = [c for c in keep_cols if c != "neighbourhood"]
    outlook[num_cols] = outlook[num_cols].round(2)
    outlook = outlook.sort_values("month_avg", ascending=False).reset_index(drop=True)

    fifteen = pd.concat(
        [
            outlook.nlargest(5, "month_avg").assign(group="most_incidents"),
            outlook.nlargest(5, "seasonal_ratio").assign(group="largest_seasonal_increase"),
            outlook.nsmallest(5, "month_avg").assign(group="fewest_incidents"),
        ],
        ignore_index=True,
    )
    source = "Task 1/2: City open-data police incident reports (2022–2024, neighbourhood_month.parquet)"
    return outlook, fifteen, source


def run_task4_hotels(
    month: Optional[int],
    max_price: Optional[float],
    include_nearby: bool = False,
) -> tuple[pd.DataFrame, Optional[pd.DataFrame], str]:
    candidates: list[Path] = []
    if month:
        m_name = calendar.month_name[month].lower()
        candidates.append(BASE_DIR / f"t4_hotels_{m_name}.csv")
    candidates.append(BASE_DIR / "t4_hotels.csv")

    csv_path = next((p for p in candidates if p.exists()), None)
    if csv_path is None:
        raise FileNotFoundError("No Task 4 hotel CSV found (expected t4_hotels.csv).")

    hotels_df = pd.read_csv(csv_path)
    price_col = _find_col(hotels_df, ["cheapest_price", "min_price", "nightly_price", "price_per_night", "price"])

    if max_price is not None and price_col:
        hotels_df[price_col] = pd.to_numeric(hotels_df[price_col], errors="coerce")
        filtered = hotels_df[hotels_df[price_col] <= float(max_price)].sort_values(price_col)
    elif price_col:
        hotels_df[price_col] = pd.to_numeric(hotels_df[price_col], errors="coerce")
        filtered = hotels_df.sort_values(price_col)
    else:
        filtered = hotels_df

    retrieved_at, age = _file_age_label(csv_path)
    source = f"Task 4: Hotel prices from {csv_path.name} (cached, retrieved {retrieved_at}, {age})"

    nearby_df = None
    nearby_path = BASE_DIR / "t4_nearby.csv"
    if include_nearby and nearby_path.exists():
        nearby_df = pd.read_csv(nearby_path)

    return filtered.head(15).reset_index(drop=True), nearby_df, source


def run_task6_best_months() -> tuple[pd.DataFrame, str]:
    path = BASE_DIR / "t6_best_months.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}")
    df = pd.read_csv(path)
    source = "Task 6: city_temperature.csv (2020–2024) + Task 1 incident totals (t6_best_months.csv)"
    return df, source


def run_task8_places(month: int) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    m_name = calendar.month_name[month].lower()
    attr_path = BASE_DIR / f"t8_attractions_{m_name}.csv"
    hood_path = BASE_DIR / f"t8_neighbourhoods_{m_name}.csv"

    # Fall back to any available t8 month CSV if the requested month isn't precomputed
    if not attr_path.exists():
        avail = sorted(BASE_DIR.glob("t8_attractions_*.csv"))
        if not avail:
            raise FileNotFoundError("No Task 8 attractions CSV found.")
        attr_path = avail[0]
    if not hood_path.exists():
        avail = sorted(BASE_DIR.glob("t8_neighbourhoods_*.csv"))
        if not avail:
            raise FileNotFoundError("No Task 8 neighbourhoods CSV found.")
        hood_path = avail[0]

    attr_df = pd.read_csv(attr_path).head(10).reset_index(drop=True)
    hood_df = pd.read_csv(hood_path).head(5).reset_index(drop=True)
    source = (
        f"Task 8: OpenStreetMap Overpass API ({attr_path.name}, {hood_path.name}; "
        "© OpenStreetMap contributors, ODbL)"
    )
    return attr_df, hood_df, source


# =============================================================================
# Slot Extraction, Validation, and Conversation Handler
# =============================================================================
def empty_slots() -> dict[str, Any]:
    return {
        "city": None,
        "check_in": None,
        "nights": None,
        "guests": None,
        "max_price_per_night": None,
        "month": None,
        "preferences": None,
    }


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = re.sub(r"```(?:json)?|```", "", raw_text).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in LLM response.")
    return json.loads(cleaned[start : end + 1])


def parse_and_validate_request(
    user_message: str,
    current_slots: dict[str, Any],
    provider: str = "groq",
) -> dict[str, Any]:
    today = date.today()
    next_month_num = (today.month % 12) + 1
    next_month_name = calendar.month_name[next_month_num]
    system_prompt = (
        f"You are a strict JSON parser for a travel assistant covering ONLY {ASSIGNED_CITY}.\n"
        f"Today is {today.isoformat()} ({calendar.month_name[today.month]} {today.year}). "
        f"'next month' means month {next_month_num} ({next_month_name}).\n"
        "Return ONLY a single valid JSON object with these keys:\n"
        "  tasks: array containing one or more of:\n"
        "    - 'task2_outlook': questions about reported incidents, areas with most/fewest incidents, "
        "or neighbourhoods where incidents rise/increase seasonally in a month\n"
        "    - 'task4_hotels': finding/comparing hotels, prices, or cheapest hotel\n"
        "    - 'task4_nearby': cheaper or nearby hotels near a specific hotel/landmark\n"
        "    - 'task6_best_month': best month/time of year to visit (temperature + incidents)\n"
        "    - 'task8_places': places to visit, attractions, museums, parks, or best neighbourhoods to stay\n"
        "    - 'out_of_scope': requests about a different city or unrelated topics\n"
        "  city: string or null\n"
        "  check_in: 'YYYY-MM-DD' string or null (resolve relative dates like 'next weekend' using today's date)\n"
        "  nights: positive integer or null\n"
        "  guests: positive integer or null\n"
        "  max_price_per_night: positive number or null\n"
        "  month: integer 1-12 or null (convert month names and 'next month' to 1-12)\n"
        "  preferences: string or null\n"
        "  out_of_scope_reason: string or null\n"
        "Do NOT guess missing values; set them to null. Output valid JSON only."
    )
    user_prompt = (
        f"Previously collected details: {json.dumps(current_slots)}\n"
        f"Latest user message: {user_message}"
    )

    llm_res = call_llm(system_prompt, user_prompt, provider=provider, use_cache=True)

    try:
        parsed = _extract_json_object(llm_res["content"])
    except Exception:
        return {"valid": False, "error": "I could not parse your request. Could you rephrase it?"}

    # Validate tasks list in Python
    raw_tasks = parsed.get("tasks")
    if isinstance(raw_tasks, str):
        raw_tasks = [raw_tasks]
    if not isinstance(raw_tasks, list):
        raw_tasks = []

    tasks = [t for t in raw_tasks if t in REQUIRED_SLOTS or t == "out_of_scope"]
    if not tasks and parsed.get("out_of_scope_reason"):
        tasks = ["out_of_scope"]

    merged = dict(current_slots)
    if isinstance(parsed.get("city"), str) and parsed["city"].strip():
        merged["city"] = parsed["city"].strip()

    raw_date = parsed.get("check_in")
    if isinstance(raw_date, str) and raw_date.strip():
        try:
            d = date.fromisoformat(raw_date.strip())
            if date.today() <= d <= date.today() + timedelta(days=340):
                merged["check_in"] = d.isoformat()
                if parsed.get("month") is None:
                    merged["month"] = d.month
        except ValueError:
            pass

    for int_field in ("nights", "guests"):
        val = parsed.get(int_field)
        if isinstance(val, (int, float)) and int(val) > 0:
            merged[int_field] = int(val)

    price = parsed.get("max_price_per_night")
    if isinstance(price, (int, float)) and float(price) > 0:
        merged["max_price_per_night"] = float(price)

    m_val = normalize_month(parsed.get("month"))
    if m_val is None:
        m_val = resolve_month_from_text(user_message)
    if m_val is not None:
        merged["month"] = m_val

    if isinstance(parsed.get("preferences"), str) and parsed["preferences"].strip():
        merged["preferences"] = parsed["preferences"].strip()

    return {
        "valid": True,
        "tasks": tasks,
        "slots": merged,
        "out_of_scope_reason": parsed.get("out_of_scope_reason"),
    }


def handle_user_message(
    user_message: str,
    current_slots: dict[str, Any],
    provider: str = "groq",
) -> dict[str, Any]:
    """
    Main entry point for both app.py (Task 5) and your Task 7 evaluation script.
    Returns:
      {
        "reply": str,
        "slots": dict,
        "intent": str,
        "action": "answer" | "clarify" | "decline" | "error",
        "passed_number_check": bool,
        "tables": list[tuple[str, pd.DataFrame]],
        "sources": list[str],
      }
    """
    parsed = parse_and_validate_request(user_message, current_slots, provider=provider)
    if not parsed["valid"]:
        return {
            "reply": parsed["error"],
            "slots": current_slots,
            "intent": "unknown",
            "tasks": [],
            "action": "clarify",
            "passed_number_check": True,
            "tables": [],
            "sources": [],
        }

    tasks = parsed["tasks"]
    intent = tasks[0] if len(tasks) == 1 else ("combined" if tasks else "unknown")
    slots = parsed["slots"]
    out_reason = parsed["out_of_scope_reason"]

    # 1. Decline out-of-scope city or topic
    if "out_of_scope" in tasks or out_reason:
        return {
            "reply": (
                f"Sorry, I can only help plan stays in {ASSIGNED_CITY} using our city incident, "
                "hotel, temperature, and OpenStreetMap data."
            ),
            "slots": slots,
            "intent": "out_of_scope",
            "tasks": ["out_of_scope"],
            "action": "decline",
            "passed_number_check": True,
            "tables": [],
            "sources": [],
        }

    if slots["city"] and slots["city"].lower() != ASSIGNED_CITY.lower():
        return {
            "reply": (
                f"I only have data for {ASSIGNED_CITY}, so I can't answer requests about "
                f"{slots['city']}."
            ),
            "slots": slots,
            "intent": "out_of_scope",
            "tasks": ["out_of_scope"],
            "action": "decline",
            "passed_number_check": True,
            "tables": [],
            "sources": [],
        }

    if not tasks:
        return {
            "reply": (
                f"Could you clarify what you'd like to know about {ASSIGNED_CITY}—such as "
                "monthly reported incidents, hotels, best month to visit, or places to visit?"
            ),
            "slots": slots,
            "intent": "unknown",
            "tasks": [],
            "action": "clarify",
            "passed_number_check": True,
            "tables": [],
            "sources": [],
        }

    # 2. Ask a follow-up if required fields are missing for the requested tasks
    needed: list[str] = []
    for t in tasks:
        for field in REQUIRED_SLOTS.get(t, []):
            if field not in needed:
                needed.append(field)

    missing = [f for f in needed if slots.get(f) is None]
    if missing:
        nice_names = {
            "month": "which month you plan to visit",
            "check_in": "your check-in date (within the next 11 months)",
            "nights": "how many nights you are staying",
            "guests": "how many guests are traveling",
            "max_price_per_night": "your maximum nightly hotel budget",
        }
        asked = ", ".join(nice_names.get(m, m) for m in missing)
        return {
            "reply": f"To look that up accurately, could you tell me {asked}?",
            "slots": slots,
            "intent": intent,
            "tasks": tasks,
            "action": "clarify",
            "passed_number_check": True,
            "tables": [],
            "sources": [],
        }

    # 3. Run only the requested Task 2 / 4 / 6 / 8 pipelines
    facts_blocks: list[str] = []
    tables: list[tuple[str, pd.DataFrame]] = []
    sources: list[str] = []

    if "task2_outlook" in tasks:
        _, fifteen_df, src = run_task2_outlook(slots["month"])
        facts_blocks.append("TASK 2 MONTHLY OUTLOOK (CSV):\n" + fifteen_df.to_csv(index=False))
        tables.append((f"Task 2: Monthly Outlook ({calendar.month_name[slots['month']]})", fifteen_df))
        sources.append(src)

    if "task4_hotels" in tasks or "task4_nearby" in tasks:
        hotels_df, nearby_df, src = run_task4_hotels(
            month=slots["month"],
            max_price=slots["max_price_per_night"],
            include_nearby=("task4_nearby" in tasks),
        )
        facts_blocks.append("TASK 4 HOTELS (CSV):\n" + hotels_df.to_csv(index=False))
        tables.append(("Task 4: Matching Hotels", hotels_df))
        if nearby_df is not None and not nearby_df.empty:
            facts_blocks.append("TASK 4 NEARBY HOTELS (CSV):\n" + nearby_df.to_csv(index=False))
            tables.append(("Task 4: Nearby Alternatives (within 2 km)", nearby_df))
        sources.append(src)

    if "task6_best_month" in tasks:
        t6_df, src = run_task6_best_months()
        facts_blocks.append("TASK 6 BEST MONTHS (CSV):\n" + t6_df.to_csv(index=False))
        tables.append(("Task 6: Best Months to Visit", t6_df))
        sources.append(src)

    if "task8_places" in tasks:
        attr_df, hood_df, src = run_task8_places(slots["month"])
        facts_blocks.append("TASK 8 TOP 10 ATTRACTIONS (CSV):\n" + attr_df.to_csv(index=False))
        facts_blocks.append("TASK 8 TOP 5 NEIGHBOURHOODS (CSV):\n" + hood_df.to_csv(index=False))
        tables.append((f"Task 8: Top 10 Places ({calendar.month_name[slots['month']]})", attr_df))
        tables.append((f"Task 8: Top 5 Neighbourhoods ({calendar.month_name[slots['month']]})", hood_df))
        sources.append(src)

    # 4. Generate grounded answer + verify every number
    answer_system = (
        f"You are SafeStay, a factual travel assistant for {ASSIGNED_CITY}.\n"
        "Rules:\n"
        "1. Answer using ONLY numbers that appear verbatim in the CSV data below. "
        "Never invent, estimate, or recalculate numbers.\n"
        "2. Describe areas responsibly: use 'reported incidents', never call any neighbourhood "
        "'dangerous', 'unsafe', or 'high-crime'.\n"
        "3. Keep the answer concise, helpful, and directly tied to the user's request."
    )
    base_user = (
        f"User question: {user_message}\n"
        f"Trip details: {json.dumps(slots)}\n\n"
        + "\n\n".join(facts_blocks)
    )

    source_dfs = [df for _, df in tables]
    extra_nums = tuple(
        v
        for v in (
            2020, 2022, 2024, 1, 2, 5, 10, 15,
            slots.get("nights"),
            slots.get("guests"),
            slots.get("max_price_per_night"),
        )
        if v is not None
    )

    last_ungrounded: list[str] = []
    for attempt in range(3):
        prompt = base_user
        if attempt > 0:
            prompt += (
                f"\nYour previous reply contained ungrounded numbers: {last_ungrounded}. "
                "Rewrite using ONLY exact numbers from the CSV tables above."
            )
        llm_res = call_llm(answer_system, prompt, provider=provider, use_cache=(attempt == 0))
        passed, ungrounded = verify_numbers_grounded(
            llm_res["content"], source_dfs, extra_allowed=extra_nums
        )
        if passed:
            return {
                "reply": llm_res["content"],
                "slots": slots,
                "intent": intent,
                "action": "answer",
                "passed_number_check": True,
                "tables": tables,
                "sources": sources,
            }
        last_ungrounded = ungrounded

    return {
        "reply": (
            "The generated text did not pass automated number verification "
            f"(ungrounded values: {last_ungrounded}). Showing verified data tables only."
        ),
        "slots": slots,
        "intent": intent,
        "action": "answer",
        "passed_number_check": False,
        "tables": tables,
        "sources": sources,
    }