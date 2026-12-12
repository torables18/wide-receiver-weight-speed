#!/usr/bin/env python3
"""Run the approved Welch comparison for the M310 project.

This public-safe version reads combine_results.csv from /kaggle/input, applies
the approved draft_year, position, missing-value, and weight-group rules, and
reports group-level results plus non-destructive diagnostics. Individual
identifiers and measurements are not returned in diagnostic output.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


KAGGLE_INPUT_ROOT = Path("/kaggle/input")


EXPECTED_SOURCE_COLUMNS = [
    "draft_year",
    "nfl_id",
    "combine_position",
    "combine_height",
    "combine_weight",
    "hand_size",
    "arm_length",
    "wing_span",
    "ten_yd_split",
    "forty",
    "vertical",
    "broad_jump",
    "three_cone",
    "short_shuttle",
    "bench_reps",
    "ngs_athleticism_score",
    "ngs_college_production_score",
    "ngs_final_score",
]

YEAR_SCOPE = {2023, 2024, 2025}
POSITION = "WR"
WEIGHT_CUTOFF = 199
ALPHA = 0.05


def resolve_source_path(source_path: Path | None = None) -> Path:
    """Locate combine_results.csv under Kaggle's input directory."""
    if source_path is not None:
        if source_path.is_file():
            return source_path
        raise FileNotFoundError(
            f"Explicit source file was not found: {source_path}"
        )

    candidates = [
        KAGGLE_INPUT_ROOT / "nfl-big-data-bowl-2027" / "combine_results.csv",
        KAGGLE_INPUT_ROOT / "nfl-big-data-bowl-2027" / "data" / "combine_results.csv",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    matches = (
        sorted(KAGGLE_INPUT_ROOT.glob("**/combine_results.csv"))
        if KAGGLE_INPUT_ROOT.is_dir()
        else []
    )
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise FileNotFoundError(
            "Could not locate combine_results.csv under /kaggle/input."
        )
    raise RuntimeError(
        "Multiple combine_results.csv files were found under /kaggle/input: "
        f"{matches}. Pass --source explicitly."
    )


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    return str(value).strip().upper() in {"", "NA", "N/A", "NULL", "NONE"}


def as_float(value: Any, field: str, row_number: int) -> float | None:
    if is_missing(value):
        return None
    try:
        number = float(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Row {row_number}: {field} is not numeric: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Row {row_number}: {field} is not finite: {value!r}")
    return number


def quantiles(values: list[float]) -> dict[str, float]:
    q1, median, q3 = np.quantile(np.asarray(values, dtype=float), [0.25, 0.50, 0.75], method="linear")
    return {"q1": float(q1), "median": float(median), "q3": float(q3)}


def group_diagnostics(records: list[dict[str, Any]]) -> dict[str, Any]:
    times = np.asarray([record["forty"] for record in records], dtype=float)
    q = quantiles(times.tolist())
    iqr = q["q3"] - q["q1"]
    lower_fence = q["q1"] - 1.5 * iqr
    upper_fence = q["q3"] + 1.5 * iqr
    outlier_count = sum(
        record["forty"] < lower_fence
        or record["forty"] > upper_fence
        for record in records
    )
    shapiro_w, shapiro_p = stats.shapiro(times)
    return {
        "n": int(len(times)),
        "min": float(np.min(times)),
        "q1": q["q1"],
        "median": q["median"],
        "q3": q["q3"],
        "max": float(np.max(times)),
        "skewness": float(stats.skew(times, bias=False)),
        "shapiro_w": float(shapiro_w),
        "shapiro_p": float(shapiro_p),
        "iqr": float(iqr),
        "lower_fence": float(lower_fence),
        "upper_fence": float(upper_fence),
        "outlier_count": int(outlier_count),
        "outliers": ["potential_outlier"] * int(outlier_count),
    }


def run_analysis(source_path: Path) -> dict[str, Any]:
    with source_path.open("r", newline="", encoding="utf-8-sig") as source_file:
        reader = csv.DictReader(source_file)
        if reader.fieldnames != EXPECTED_SOURCE_COLUMNS:
            raise ValueError(
                "Source columns do not match the approved exact schema.\n"
                f"Expected: {EXPECTED_SOURCE_COLUMNS}\n"
                f"Found: {reader.fieldnames}"
            )
        rows = list(reader)

    if len(rows) != 510:
        raise ValueError(f"Expected 510 source rows, found {len(rows)}")

    wide_receivers: list[dict[str, Any]] = []
    all_ids: list[str] = []
    for row_number, row in enumerate(rows, start=2):
        nfl_id = str(row["nfl_id"]).strip()
        if not nfl_id.isdigit():
            raise ValueError(f"Row {row_number}: invalid nfl_id {nfl_id!r}")
        all_ids.append(nfl_id)
        year = int(str(row["draft_year"]).strip())
        position = str(row["combine_position"]).strip()
        if year in YEAR_SCOPE and position == POSITION:
            weight = as_float(row["combine_weight"], "combine_weight", row_number)
            forty = as_float(row["forty"], "forty", row_number)
            if weight is None or weight <= 0:
                raise ValueError(f"Row {row_number}: invalid in-scope combine_weight")
            if forty is not None and forty <= 0:
                raise ValueError(f"Row {row_number}: invalid in-scope forty")
            wide_receivers.append(
                {
                    "draft_year": year,
                    "nfl_id": int(nfl_id),
                    "combine_weight": weight,
                    "forty": forty,
                }
            )

    if len(all_ids) != len(set(all_ids)):
        raise ValueError("Duplicate nfl_id values found in the source")
    if len(wide_receivers) != 107:
        raise ValueError(f"Expected 107 wide receivers, found {len(wide_receivers)}")

    complete = [record for record in wide_receivers if record["forty"] is not None]
    lighter = [record for record in complete if record["combine_weight"] <= WEIGHT_CUTOFF]
    heavier = [record for record in complete if record["combine_weight"] > WEIGHT_CUTOFF]
    if (len(lighter), len(heavier)) != (49, 48):
        raise ValueError(f"Unexpected approved group counts: {len(lighter)}, {len(heavier)}")

    lighter_times = np.asarray([record["forty"] for record in lighter], dtype=float)
    heavier_times = np.asarray([record["forty"] for record in heavier], dtype=float)
    lighter_weights = np.asarray([record["combine_weight"] for record in lighter], dtype=float)
    heavier_weights = np.asarray([record["combine_weight"] for record in heavier], dtype=float)

    lighter_mean = float(np.mean(lighter_times))
    heavier_mean = float(np.mean(heavier_times))
    lighter_sd = float(np.std(lighter_times, ddof=1))
    heavier_sd = float(np.std(heavier_times, ddof=1))
    mean_difference = heavier_mean - lighter_mean
    lighter_variance_term = lighter_sd**2 / len(lighter_times)
    heavier_variance_term = heavier_sd**2 / len(heavier_times)
    standard_error = math.sqrt(lighter_variance_term + heavier_variance_term)
    t_statistic = mean_difference / standard_error
    degrees_of_freedom = (lighter_variance_term + heavier_variance_term) ** 2 / (
        lighter_variance_term**2 / (len(lighter_times) - 1)
        + heavier_variance_term**2 / (len(heavier_times) - 1)
    )
    p_value = float(2 * stats.t.sf(abs(t_statistic), degrees_of_freedom))
    critical_t = float(stats.t.ppf(1 - ALPHA / 2, degrees_of_freedom))
    ci_half_width = critical_t * standard_error
    confidence_interval = [mean_difference - ci_half_width, mean_difference + ci_half_width]

    pooled_sd = math.sqrt(
        ((len(heavier_times) - 1) * heavier_sd**2 + (len(lighter_times) - 1) * lighter_sd**2)
        / (len(heavier_times) + len(lighter_times) - 2)
    )
    cohens_d = mean_difference / pooled_sd

    lighter_weight_mean = float(np.mean(lighter_weights))
    heavier_weight_mean = float(np.mean(heavier_weights))
    lighter_diag = group_diagnostics(lighter)
    heavier_diag = group_diagnostics(heavier)

    return {
        "source_rows": len(rows),
        "source_columns": len(EXPECTED_SOURCE_COLUMNS),
        "scope": {"draft_years": sorted(YEAR_SCOPE), "position": POSITION},
        "cutoff": WEIGHT_CUTOFF,
        "group_rules": {"lighter": "<= 199 lb", "heavier": "> 199 lb"},
        "missing_forty_excluded": len(wide_receivers) - len(complete),
        "groups": {
            "lighter": {
                "n": len(lighter),
                "mean_weight": lighter_weight_mean,
                "mean_forty": lighter_mean,
                "sd_forty": lighter_sd,
                "diagnostics": lighter_diag,
            },
            "heavier": {
                "n": len(heavier),
                "mean_weight": heavier_weight_mean,
                "mean_forty": heavier_mean,
                "sd_forty": heavier_sd,
                "diagnostics": heavier_diag,
            },
        },
        "test": {
            "method": "Welch's independent-samples t-test",
            "alternative": "two-sided",
            "alpha": ALPHA,
            "mean_difference_heavier_minus_lighter": mean_difference,
            "standard_error": standard_error,
            "t_statistic": t_statistic,
            "degrees_of_freedom": degrees_of_freedom,
            "p_value": p_value,
            "cohens_d": cohens_d,
            "cohens_d_method": "pooled standard deviation",
            "confidence_level": 0.95,
            "confidence_interval": confidence_interval,
        },
        "independence": {
            "source_unique_nfl_ids": len(set(all_ids)) == len(all_ids),
            "source_duplicate_nfl_ids": len(all_ids) - len(set(all_ids)),
            "note": "Unique player IDs support one-row-per-player independence, but observational data cannot prove complete independence of player characteristics across cohorts.",
        },
        "limitations": [
            "The analysis is observational and does not establish that weight causes slower or faster dash times.",
            "Ten wide receivers have missing forty values and are preserved but excluded from the test.",
            "Distribution diagnostics describe the observed sample; they do not prove normality.",
            "The 199-pound median split improves balance but may not represent a universal scouting threshold.",
            "Combine timing conditions and year-to-year measurement consistency were not independently verified.",
        ],
    }


def print_report(results: dict[str, Any]) -> None:
    lighter = results["groups"]["lighter"]
    heavier = results["groups"]["heavier"]
    test = results["test"]
    print("Approved Welch comparison")
    print(f"Scope: draft_year 2023–2025, combine_position = WR, cutoff = {results['cutoff']} lb")
    print(f"Lighter (<=199 lb): n={lighter['n']}, mean weight={lighter['mean_weight']:.3f} lb, mean forty={lighter['mean_forty']:.4f} s, SD={lighter['sd_forty']:.4f} s")
    print(f"Heavier (>199 lb): n={heavier['n']}, mean weight={heavier['mean_weight']:.3f} lb, mean forty={heavier['mean_forty']:.4f} s, SD={heavier['sd_forty']:.4f} s")
    print(f"Mean difference, heavier - lighter: {test['mean_difference_heavier_minus_lighter']:.4f} s")
    print(f"Welch t={test['t_statistic']:.4f}, df={test['degrees_of_freedom']:.4f}, two-sided p={test['p_value']:.6f}")
    print(f"Cohen's d ({test['cohens_d_method']}): {test['cohens_d']:.4f}")
    ci_low, ci_high = test["confidence_interval"]
    print(f"95% CI for mean difference: [{ci_low:.4f}, {ci_high:.4f}] s")
    print(f"Shapiro-Wilk p-values: lighter={lighter['diagnostics']['shapiro_p']:.6f}, heavier={heavier['diagnostics']['shapiro_p']:.6f}")
    print(f"Tukey IQR outliers: lighter={len(lighter['diagnostics']['outliers'])}, heavier={len(heavier['diagnostics']['outliers'])}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON instead of the report")
    args = parser.parse_args()
    results = run_analysis(resolve_source_path(args.source))
    if args.json:
        print(json.dumps(results, indent=2, sort_keys=True))
    else:
        print_report(results)


if __name__ == "__main__":
    main()

