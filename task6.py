
# Task 6: Best Month to Visit
# Author: Julianna Dino
# Course: CS 4371 - Group Project 2

import pandas as pd
import calendar
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TEMP_PATH = BASE_DIR / "city_temperature.csv"
CRIME_PATH = BASE_DIR / "neighbourhood_month.parquet"
OUTPUT_PATH = BASE_DIR / "t6_best_months.csv"

COMFORT_TEMP = 70
TEMP_WEIGHT = 0.5
CRIME_WEIGHT = 0.5


# Calculate average monthly temperatures from 2020-2024
def load_temperatures():
    df = pd.read_csv(TEMP_PATH)

    df = df[
        (df["City"].str.strip().str.lower() == "new york")
        & (df["Country"] == "US")
        & (df["Year"].between(2020, 2024))
    ].copy()

    df["AvgTemperature"] = pd.to_numeric(
        df["AvgTemperature"], errors="coerce"
    )

    # Remove missing temperatures and invalid sentinel values
    df = df.dropna(subset=["AvgTemperature"])
    df = df[df["AvgTemperature"] != -99]

    if df.empty:
        raise ValueError("No valid New York temperature data found.")

    expected = {
        (year, month)
        for year in range(2020, 2025)
        for month in range(1, 13)
    }

    observed = set(zip(df["Year"], df["Month"]))

    if not expected.issubset(observed):
        raise ValueError("Temperature data is missing year-month groups.")

    monthly = (
        df.groupby("Month", as_index=False)["AvgTemperature"]
        .mean()
        .rename(columns={
            "Month": "month",
            "AvgTemperature": "avg_temperature_f"
        })
    )

    monthly["distance_from_70_f"] = (
        monthly["avg_temperature_f"] - COMFORT_TEMP
    ).abs()

    return monthly


# Calculate citywide monthly incident averages from 2022-2024
def load_crime():
    df = pd.read_parquet(CRIME_PATH)

    df = df[df["year"].between(2022, 2024)].copy()

    # Sum incidents across all precincts for each year and month
    city_totals = (
        df.groupby(["year", "month"], as_index=False)["total"]
        .sum()
    )

    if len(city_totals) != 36:
        raise ValueError("Expected 36 citywide monthly totals.")

    # Average each calendar month across the three years
    monthly = (
        city_totals.groupby("month", as_index=False)["total"]
        .mean()
        .rename(columns={
            "total": "avg_monthly_incidents"
        })
    )

    return monthly


# Normalize values to a scale between 0 and 1
def normalize(values):
    minimum = values.min()
    maximum = values.max()

    if maximum == minimum:
        return values * 0.0

    return (values - minimum) / (maximum - minimum)


# Combine temperature and incident data and rank the months
def rank_months():
    temperatures = load_temperatures()
    crime = load_crime()

    results = temperatures.merge(
        crime, on="month", validate="one_to_one"
    )

    if len(results) != 12:
        raise ValueError("Expected results for all 12 months.")

    results["month_name"] = results["month"].apply(
        lambda m: calendar.month_name[int(m)]
    )

    results["temperature_score"] = normalize(
        results["distance_from_70_f"]
    )

    results["crime_score"] = normalize(
        results["avg_monthly_incidents"]
    )

    results["score"] = (
        TEMP_WEIGHT * results["temperature_score"]
        + CRIME_WEIGHT * results["crime_score"]
    )

    # Lower scores are preferred
    results = results.sort_values(
        ["score", "month"]
    ).reset_index(drop=True)

    results["rank"] = results.index + 1
    results["recommended"] = results["rank"] <= 3

    results = results[
        [
            "rank",
            "month",
            "month_name",
            "avg_temperature_f",
            "distance_from_70_f",
            "avg_monthly_incidents",
            "temperature_score",
            "crime_score",
            "score",
            "recommended"
        ]
    ]

    return results


def main():
    results = rank_months()

    results.to_csv(
        OUTPUT_PATH, index=False, float_format="%.6f"
    )

    print("\nTASK 6: BEST MONTH TO VISIT NEW YORK")
    print("=" * 60)

    print("\nAll months ranked:")
    print(results.round(4).to_string(index=False))

    print("\nTop three recommended months:")
    print(
        results.head(3)[
            [
                "rank",
                "month_name",
                "avg_temperature_f",
                "avg_monthly_incidents",
                "score"
            ]
        ].round(4).to_string(index=False)
    )

    print("\nScoring rule:")
    print("50% normalized distance from 70 F")
    print("50% normalized reported incident total")
    print("Lower scores are preferred.")

    print(f"\nResults saved to {OUTPUT_PATH.name}")


if __name__ == "__main__":
    main()
