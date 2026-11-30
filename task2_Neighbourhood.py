#Average incidents in this month for 2022-2024

#Seasonal changes in incidents per area

#The 5 neighbourhoods with the most incidents in the chosen month, the 5 with the largest seasonal increase, and the 5 with the fewest incidents. Show the persons/property split for each.

import argparse
import calendar
from pathlib import Path

import pandas as pd

# from grounding import verify_numbers_grounded
# from llm_client import call_llm

# ---------------------------------------------------------------------------
# Configuration: update these column names to match neighbourhood_month.parquet
# ---------------------------------------------------------------------------
PARQUET_PATH = Path("neighbourhood_month.parquet")

SCHEMA = {
    "neighbourhood": "neighbourhood",      # e.g., "community_area" or "neighbourhood"
    "year": "year",                        # integer year (2022-2024)
    "month": "month",                      # integer month (1-12)
    "total": "total_incidents",            # total incidents in that neighbourhood-year-month
    "persons": "crimes_against_persons",   # count of crimes against persons
    "property": "crimes_against_property", # count of crimes against property
    "other": "other",                      # count of other incidents
}

YEARS_COUNT = 3        # 2022, 2023, 2024
TOTAL_MONTHS = 36      # 3 years * 12 months

SYSTEM_PROMPT = (
    "You are a factual travel-data assistant. Summarize the provided monthly police "
    "incident statistics for a traveler in 1-2 short paragraphs.\n"
    "Rules:\n"
    "1. Use ONLY numbers that appear verbatim in the provided CSV data. Do not calculate, "
    "round differently, or invent any new numbers.\n"
    "2. Describe places responsibly: refer to 'reported incidents' or areas with 'more/fewer "
    "reported incidents', NEVER call any area 'dangerous' or 'unsafe'.\n"
    "3. Highlight the areas with the most reported incidents, the largest seasonal increase, "
    "and the fewest reported incidents, noting the persons vs. property split."
)


# ---------------------------------------------------------------------------
# Core Data Functions (import these in Tasks 4, 5, and 8)
# ---------------------------------------------------------------------------
def load_neighbourhood_month(parquet_path: Path = PARQUET_PATH) -> pd.DataFrame:
    """Load Task 1 summary parquet and normalize column names internally."""
    df = pd.read_parquet(parquet_path)
    rename_map = {v: k for k, v in SCHEMA.items()}
    missing = [v for v in SCHEMA.values() if v not in df.columns]
    if missing:
        raise KeyError(
            f"Columns {missing} not found in {parquet_path}. "
            f"Available columns: {list(df.columns)}"
        )
    return df.rename(columns=rename_map)


def compute_monthly_outlook(
    month: int,
    parquet_path: Path = PARQUET_PATH,
) -> pd.DataFrame:
    """
    Compute level, city share, seasonal ratio, and persons/property split
    for every neighbourhood in the given month (1-12).
    """
    if not 1 <= month <= 12:
        raise ValueError("month must be an integer between 1 and 12.")

    df = load_neighbourhood_month(parquet_path)

    # All-months average per neighbourhood (divide by TOTAL_MONTHS so zero-incident
    # months aren't dropped; switch to .mean() if your Task 1 table already includes 0-rows)
    all_months_avg = (
        df.groupby("neighbourhood", as_index=False)["total"]
        .sum()
        .assign(all_months_avg=lambda d: d["total"] / TOTAL_MONTHS)
        [["neighbourhood", "all_months_avg"]]
    )

    # Chosen-month averages across the 3 years
    month_df = df[df["month"] == month]
    month_agg = (
        month_df.groupby("neighbourhood", as_index=False)[["total", "persons", "property", "other"]]
        .sum()
    )
    month_agg["month_avg"] = month_agg["total"] / YEARS_COUNT
    month_agg["persons_avg"] = month_agg["persons"] / YEARS_COUNT
    month_agg["property_avg"] = month_agg["property"] / YEARS_COUNT
    month_agg["other_avg"] = month_agg["other"] / YEARS_COUNT

    outlook = pd.merge(all_months_avg, month_agg, on="neighbourhood", how="left").fillna(0.0)

    city_month_total = outlook["month_avg"].sum()
    outlook["city_share_pct"] = (
        (outlook["month_avg"] / city_month_total) * 100.0 if city_month_total > 0 else 0.0
    )
    outlook["seasonal_ratio"] = outlook.apply(
        lambda r: (r["month_avg"] / r["all_months_avg"]) if r["all_months_avg"] > 0 else 0.0,
        axis=1,
    )
    outlook["persons_pct"] = outlook.apply(
        lambda r: (r["persons_avg"] / r["month_avg"]) * 100.0 if r["month_avg"] > 0 else 0.0,
        axis=1,
    )
    outlook["property_pct"] = outlook.apply(
        lambda r: (r["property_avg"] / r["month_avg"]) * 100.0 if r["month_avg"] > 0 else 0.0,
        axis=1,
    )

    # Round display metrics consistently so CSV values match what the LLM sees
    round_cols = [
        "month_avg", "all_months_avg", "city_share_pct", "seasonal_ratio",
        "persons_avg", "property_avg", "persons_pct", "property_pct",
    ]
    outlook[round_cols] = outlook[round_cols].round(2)

    return outlook[
        [
            "neighbourhood",
            "month_avg",
            "all_months_avg",
            "city_share_pct",
            "seasonal_ratio",
            "persons_avg",
            "property_avg",
            "persons_pct",
            "property_pct",
        ]
    ].sort_values("month_avg", ascending=False).reset_index(drop=True)


def select_top_lists(outlook_df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Build the 15-row table: top-5 most incidents, top-5 largest seasonal increase,
    and bottom-5 fewest incidents.
    """
    most = outlook_df.nlargest(n, "month_avg").assign(group="most_incidents")
    seasonal = outlook_df.nlargest(n, "seasonal_ratio").assign(group="largest_seasonal_increase")
    fewest = outlook_df.nsmallest(n, "month_avg").assign(group="fewest_incidents")
    return pd.concat([most, seasonal, fewest], ignore_index=True)


def get_top5_neighbourhoods(month: int, parquet_path: Path = PARQUET_PATH) -> list[str]:
    """Helper for Task 4: return the top-5 neighbourhoods by reported incidents for a month."""
    outlook = compute_monthly_outlook(month, parquet_path)
    return outlook.nlargest(5, "month_avg")["neighbourhood"].tolist()


# ---------------------------------------------------------------------------
# Grounded LLM Summary
# ---------------------------------------------------------------------------
def generate_grounded_summary(
    month: int,
    fifteen_rows_df: pd.DataFrame,
    provider: str = "groq",
    max_retries: int = 2,
) -> dict:
    """
    Send the 15 rows as CSV text to the main LLM and verify every number in its reply.
    Returns: {"summary": str | None, "passed": bool, "ungrounded": list[str], "meta": dict}
    """
    month_name = calendar.month_name[month]
    csv_text = fifteen_rows_df.to_csv(index=False)

    base_user_prompt = (
        f"Month: {month_name} (2022-2024 averages)\n"
        f"Data (CSV):\n{csv_text}\n"
        "Write a concise traveler-friendly summary using ONLY the numbers in the CSV above."
    )

    last_ungrounded: list[str] = []
    last_meta: dict = {}

    for attempt in range(max_retries + 1):
        prompt = base_user_prompt
        if attempt > 0:
            prompt += (
                f"\nPrevious attempt failed number verification because these numbers were "
                f"not in the CSV: {last_ungrounded}. Rewrite using ONLY exact numbers from the CSV."
            )

        result = call_llm(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
            provider=provider,
            use_cache=(attempt == 0),
        )
        passed, ungrounded = verify_numbers_grounded(
            llm_text=result["content"],
            source_df=fifteen_rows_df,
            extra_allowed=(2022, 2024, 5, 15),
        )
        last_ungrounded = ungrounded
        last_meta = result

        if passed:
            return {
                "summary": result["content"],
                "passed": True,
                "ungrounded": [],
                "meta": result,
            }

    return {
        "summary": None,
        "passed": False,
        "ungrounded": last_ungrounded,
        "meta": last_meta,
    }


# ---------------------------------------------------------------------------
# End-to-End Task 2 Runner (also callable from Task 5 Streamlit app)
# ---------------------------------------------------------------------------
def run_task2(
    month: int,
    output_dir: Path = Path("."),
    provider: str = "groq",
    save_files: bool = True,
) -> dict:
    month_slug = calendar.month_name[month].lower()
    outlook_df = compute_monthly_outlook(month)
    fifteen_df = select_top_lists(outlook_df, n=5)
    summary_res = generate_grounded_summary(month, fifteen_df, provider=provider)

    if save_files:
        output_dir.mkdir(parents=True, exist_ok=True)
        csv_path = output_dir / f"t2_outlook_{month_slug}.csv"
        md_path = output_dir / f"t2_summary_{month_slug}.md"

        outlook_df.to_csv(csv_path, index=False)

        md_lines = [
            f"# Monthly Neighbourhood Outlook — {calendar.month_name[month]} (2022–2024)",
            "",
            f"_Source: Task 1 processed incident data (`{PARQUET_PATH.name}`). "
            f"LLM provider: {summary_res['meta'].get('provider')} "
            f"({summary_res['meta'].get('model')}), retrieved {summary_res['meta'].get('retrieved_at')}._",
            "",
        ]
        if summary_res["passed"] and summary_res["summary"]:
            md_lines.extend(["## Traveler Summary", "", summary_res["summary"], ""])
        else:
            md_lines.extend([
                "## Traveler Summary",
                "",
                f"_LLM summary withheld: failed number check (ungrounded values: {summary_res['ungrounded']}). "
                "Showing verified table only._",
                "",
            ])

        md_lines.extend(["## Selected Neighbourhoods (15 Rows)", "", fifteen_df.to_markdown(index=False), ""])
        md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "month": month,
        "outlook_df": outlook_df,
        "fifteen_df": fifteen_df,
        "summary_result": summary_res,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Task 2: Monthly Neighbourhood Outlook")
    parser.add_argument(
        "--months",
        nargs="+",
        type=int,
        default=[1, 7],
        help="Month numbers (1-12) to generate outputs for (at least two required).",
    )
    parser.add_argument("--provider", default="groq", choices=["groq", "openrouter", "ollama"])
    args = parser.parse_args()

    for m in args.months:
        res = run_task2(month=m, provider=args.provider, save_files=True)
        status = "PASSED" if res["summary_result"]["passed"] else "FAILED (table only)"
        print(f"[Task 2] {calendar.month_name[m]}: number check {status}")


if __name__ == "__main__":
    main()