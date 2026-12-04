import json, time, hashlib, pathlib, requests
from datetime import datetime, timezone

BASE = "https://data.xotelo.com/api"
HEADERS = {"User-Agent": "cs4371-gp2-safestay"}
CACHE = pathlib.Path("cache/xotelo"); CACHE.mkdir(parents=True, exist_ok=True)
_last_call = [0.0]

def _now():
    return datetime.now(timezone.utc)

def _key(endpoint, params):
    s = endpoint + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    return CACHE / (hashlib.sha1(s.encode()).hexdigest() + ".json")

def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def cached_get(endpoint, params, offline=False, tries=3):
    """Returns (response_json, retrieved_utc_iso, source) with source in live/cache/cache-fallback.
    Raises RuntimeError if no live answer and nothing cached."""
    path = _key(endpoint, params)
    if path.exists():                                  # reuse saved responses (cache everything)
        d = _read(path)
        return d["response"], d["retrieved_utc"], "cache"
    if offline:
        raise RuntimeError("offline mode and not cached")
    last_err = None
    for attempt in range(1, tries + 1):
        wait = 1.0 - (time.time() - _last_call[0])    # at least 1 second between calls
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get(f"{BASE}/{endpoint}", params=params, headers=HEADERS, timeout=(10, 60))
            _last_call[0] = time.time()
            r.raise_for_status()
            data = r.json()
            if data.get("error"):
                raise RuntimeError(str(data["error"]))
            path.write_text(json.dumps({"retrieved_utc": _now().isoformat(timespec="seconds"),
                                        "url": r.url, "response": data}), encoding="utf-8")
            return data, _now().isoformat(timespec="seconds"), "live"
        except (requests.RequestException, RuntimeError, ValueError) as e:
            last_err = e
            time.sleep(2 * attempt)
    raise RuntimeError(f"Xotelo failed: {last_err}")

def list_hotels(location_key, want=80, offline=False):
    hotels, offset, limit = [], 0, 30
    while len(hotels) < want:
        data, _, _ = cached_get("list", {"location_key": location_key, "offset": offset,
                                         "limit": limit}, offline)
        items = (data.get("result") or {}).get("list") or []
        if not items:
            break
        for it in items:
            geo = it.get("geo") or {}
            lat, lon = geo.get("latitude"), geo.get("longitude")
            if it.get("key") and lat is not None and lon is not None:
                hotels.append({"hotel_key": it["key"], "hotel": it.get("name"),
                               "type": it.get("accommodation_type"),
                               "lat": float(lat), "lon": float(lon)})
        offset += limit
        if offset > 600:
            break
    return hotels

def get_rates(hotel_key, check_in, check_out, adults=2, rooms=1, offline=False):
    """Returns dict with per-site nightly prices, retrieval time, source, and age in hours.
    If the live call fails, falls back to a cached answer for the same request."""
    params = {"hotel_key": hotel_key, "chk_in": check_in, "chk_out": check_out,
              "adults": adults, "rooms": rooms, "currency": "USD"}
    try:
        data, when, src = cached_get("rates", params, offline)
    except RuntimeError as e:
        return {"sites": {}, "retrieved_utc": None, "source": "none", "age_hours": None, "error": str(e)}
    sites = {}
    for rt in (data.get("result") or {}).get("rates") or []:
        name = rt.get("name") or rt.get("code")
        price = rt.get("rate")
        if name and price is not None:
            sites[name] = {"rate": float(price), "tax": float(rt.get("tax") or 0)}
    age = (_now() - datetime.fromisoformat(when)).total_seconds() / 3600
    return {"sites": sites, "retrieved_utc": when, "source": src, "age_hours": round(age, 1), "error": None}