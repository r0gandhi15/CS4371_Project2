import os, time, json, pathlib, requests

BASE = "https://data.cityofnewyork.us/resource/qgea-i56i.json"
SELECT = ("cmplnt_num,cmplnt_fr_dt,cmplnt_fr_tm,addr_pct_cd,boro_nm,"
          "ofns_desc,pd_desc,law_cat_cd,latitude,longitude")
PAGE = 20000
HEADERS = {"X-App-Token": os.environ["SOCRATA_APP_TOKEN"],
           "User-Agent": "cs4371-gp2-safestay"}

CACHE = pathlib.Path("cache/incidents")
CACHE.mkdir(parents=True, exist_ok=True)

def month_windows():
    for year in (2022, 2023, 2024):
        for month in range(1, 13):
            start = f"{year}-{month:02d}-01T00:00:00"
            ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
            end = f"{ny}-{nm:02d}-01T00:00:00"
            yield f"{year}-{month:02d}", start, end

def get_with_retry(params, tries=5):
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(BASE, headers=HEADERS, params=params, timeout=(15, 120))
            r.raise_for_status()
            return r
        except requests.exceptions.RequestException as e:
            wait = 5 * attempt
            print(f"  attempt {attempt} failed ({type(e).__name__}); waiting {wait}s")
            time.sleep(wait)
    raise RuntimeError("API kept failing; try again later or lower PAGE")

for label, start, end in month_windows():
    where = f"cmplnt_fr_dt >= '{start}' and cmplnt_fr_dt < '{end}'"
    offset = 0
    while True:
        stem = f"{label}_p{offset:06d}"
        page_file = CACHE / f"{stem}.json"
        meta_file = CACHE / f"{stem}.meta.json"
        if page_file.exists():
            rows = json.loads(page_file.read_text(encoding="utf-8"))
            print(f"{stem}: {len(rows)} rows (from cache)")
        else:
            r = get_with_retry({"$select": SELECT, "$where": where,
                                "$order": "cmplnt_num",
                                "$limit": PAGE, "$offset": offset})
            rows = r.json()
            page_file.write_text(json.dumps(rows), encoding="utf-8")
            meta_file.write_text(json.dumps({
                "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "url": r.url}), encoding="utf-8")
            print(f"{stem}: {len(rows)} rows (downloaded)")
            time.sleep(1)   # required: at least 1 second between calls
        if len(rows) < PAGE:
            break
        offset += PAGE