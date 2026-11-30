import re
from typing import Iterable

import pandas as pd

# Matches integers, decimals, and comma-formatted numbers (e.g., 1,234.5 or 0.85)
NUMBER_PATTERN = re.compile(r"(?<![A-Za-z0-9_])\d[\d,]*(?:\.\d+)?%?")


def extract_numbers(text: str) -> list[str]:
    """Return all numeric tokens found in text, stripped of commas and trailing %."""
    raw_matches = NUMBER_PATTERN.findall(text)
    return [m.replace(",", "").rstrip("%") for m in raw_matches]


def collect_allowed_numbers(
    df: pd.DataFrame,
    extra_allowed: Iterable[float | int | str] = (),
    decimal_places: tuple[int, ...] = (0, 1, 2),
) -> set[float]:
    """
    Build the set of numeric values present in the DataFrame (plus any explicitly allowed
    context numbers such as the year range 2022/2024 or list size 5/15).
    """
    allowed: set[float] = set()

    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            for val in df[col].dropna():
                fval = float(val)
                allowed.add(fval)
                for dp in decimal_places:
                    allowed.add(round(fval, dp))
        else:
            # Also capture numbers embedded in string columns (e.g. "Precinct 14")
            for val in df[col].dropna().astype(str):
                for tok in extract_numbers(val):
                    allowed.add(float(tok))

    for item in extra_allowed:
        allowed.add(float(item))

    return allowed


def verify_numbers_grounded(
    llm_text: str,
    source_df: pd.DataFrame,
    extra_allowed: Iterable[float | int | str] = (),
    tol: float = 1e-6,
) -> tuple[bool, list[str]]:
    """
    Check that every number appearing in llm_text exists in source_df (or extra_allowed).
    Returns: (passed: bool, ungrounded_tokens: list[str])
    """
    allowed = collect_allowed_numbers(source_df, extra_allowed=extra_allowed)
    found_tokens = extract_numbers(llm_text)
    ungrounded: list[str] = []

    for tok in found_tokens:
        val = float(tok)
        if not any(abs(val - a) <= tol for a in allowed):
            ungrounded.append(tok)

    return (len(ungrounded) == 0), ungrounded