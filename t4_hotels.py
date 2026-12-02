import argparse, os, sys
import pandas as pd
from datetime import date, timedelta
from geo import haversine_km, load_precincts, find_precinct
from xotelo import list_hotels, get_rates

NYC_KEY = "g60763"

def top5_precincts(month):
    """Top 5 precincts by average incidents in this month (2022-2024). Task 2 will reuse this idea."""
    df = pd.read_parquet("neighbourhood_month.parquet")
    avg = df[df["month"] == month].groupby("precinct")["total"].mean()
    return set(avg.sort_values(ascending=False).head(5).index.astype(int))

def build_table(check_in, nights, guests, want, offline):
    check_out = (date.fromisoformat(check_in) + timedelta(days=nights)).isoformat()
    precincts = load_precincts()
    hotels = list_hotels(NYC_KEY, want=want, offline=offline)[:want]
    rows = []
    for i, h in enumerate(hotels, 1):
        h["precinct"] = find_precinct(h["lat"], h["lon"], precincts)
        res = get_rates(h["hotel_key"], check_in, check_out, guests, 1, offline)
        print(f"[{i}/{len(hotels)}] {h['hotel']}: {len(res['sites'])} sites ({res['source']})")
        row = dict(h, check_in=check_in, check_out=check_out, nights=nights, guests=guests,
                   retrieved_utc=res["retrieved_utc"], price_source=res["source"],
                   price_age_hours=res["age_hours"])
        for site, v in res["sites"].items():
            row[f"price_{site}"] = v["rate"]
        if res["sites"]:
            best_site = min(res["sites"], key=lambda s: res["sites"][s]["rate"])
            row["cheapest_site"] = best_site
            row["cheapest_nightly"] = res["sites"][best_site]["rate"]
            row["tax_per_night_at_cheapest"] = res["sites"][best_site]["tax"]
            row["total_stay"] = round(row["cheapest_nightly"] * nights, 2)
        rows.append(row)
    return pd.DataFrame(rows)

def nearby(df, hotel_key, radius_km=2.0):
    o = df[df["hotel_key"] == hotel_key].iloc[0]
    out = []
    for _, h in df[df["hotel_key"] != hotel_key].iterrows():
        d = haversine_km(o["lat"], o["lon"], h["lat"], h["lon"])
        if d <= radius_km:
            out.append({"origin_hotel": o["hotel"], "hotel": h["hotel"],
                        "distance_km": round(d, 2), "precinct": h["precinct"],
                        "cheapest_nightly": h.get("cheapest_nightly"),
                        "cheapest_site": h.get("cheapest_site"),
                        "retrieved_utc": h.get("retrieved_utc"),
                        "price_source": h.get("price_source")})
    out = pd.DataFrame(out)
    if out.empty:
        return out
    return out.sort_values("cheapest_nightly", na_position="last").reset_index(drop=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-in", required=True)      # e.g. 2027-03-12 (future, within ~11 months)
    ap.add_argument("--nights", type=int, default=2)
    ap.add_argument("--guests", type=int, default=2)
    ap.add_argument("--budget", type=float, default=250)
    ap.add_argument("--hotels", type=int, default=80)  # use e.g. 20 for a fast live demo
    ap.add_argument("--offline", action="store_true")  # force cache only
    ap.add_argument("--nearby", action="append", default=[])  # name fragment of hotel(s)
    a = ap.parse_args()

    month = int(a.check_in[5:7])
    top5 = top5_precincts(month)
    df = build_table(a.check_in, a.nights, a.guests, a.hotels, a.offline)
    df.to_csv("t4_hotels.csv", index=False)
    print(f"\nHotels: {len(df)}, with a price: {df['cheapest_nightly'].notna().sum()}")
    print("Top-5 precincts by incidents in month", month, ":", sorted(top5))

    ok = df[df["cheapest_nightly"].notna() & (df["cheapest_nightly"] <= a.budget)]
    cols = ["hotel", "precinct", "cheapest_site", "cheapest_nightly", "total_stay", "retrieved_utc", "price_source"]
    if ok.empty:
        print("No hotel within budget.")
    else:
        print("\nCheapest within budget:")
        print(ok.sort_values("cheapest_nightly").head(1)[cols].to_string(index=False))
        calm = ok[~ok["precinct"].isin(top5)]
        print("\nCheapest within budget NOT in a top-5 precinct:")
        print(calm.sort_values("cheapest_nightly").head(1)[cols].to_string(index=False)
              if not calm.empty else "none")

    # nearby alternatives for at least two chosen hotels
    chosen = []
    for frag in a.nearby:
        m = df[df["hotel"].str.contains(frag, case=False, na=False)]
        if not m.empty:
            chosen.append(m.iloc[0]["hotel_key"])
    if len(chosen) < 2:
        chosen += [k for k in ok.sort_values("cheapest_nightly")["hotel_key"].head(2)
                   if k not in chosen][: 2 - len(chosen)]
    frames = [nearby(df, k) for k in chosen]
    pd.concat([f for f in frames if not f.empty] or [pd.DataFrame()]).to_csv("t4_nearby.csv", index=False)
    print("\nwrote t4_hotels.csv and t4_nearby.csv for", len(chosen), "chosen hotels")