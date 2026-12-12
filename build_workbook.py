#!/usr/bin/env python3
"""Build Ables_FINAL.xlsx from Kaggle competition input.

This public-safe builder reads combine_results.csv from /kaggle/input and
writes the workbook to /kaggle/working when explicitly executed. It contains
no embedded individual player records. Local student verification is
documented only in aggregate; individual identifiers and measurements are
omitted from the public copy.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Any

import xlsxwriter

from run_tests import run_analysis


KAGGLE_INPUT_ROOT = Path("/kaggle/input")
KAGGLE_WORKING_ROOT = Path("/kaggle/working")
DEFAULT_OUTPUT_PATH = KAGGLE_WORKING_ROOT / "Ables_FINAL.xlsx"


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

DATA_COLUMNS = [
    "draft_year",
    "nfl_id",
    "combine_position",
    "combine_weight",
    "forty",
]

YEAR_SCOPE = {2023, 2024, 2025}
POSITION = "WR"
WEIGHT_CUTOFF = 199
EXPECTED_SOURCE_ROWS = 510
EXPECTED_WR_ROWS = 107
EXPECTED_MISSING_FORTY = 10
EXPECTED_COMPLETE_ROWS = 97
EXPECTED_LIGHTER_ROWS = 49
EXPECTED_HEAVIER_ROWS = 48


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
        raise ValueError(
            f"Row {row_number}: {field} is not numeric: {value!r}"
        ) from exc
    if not math.isfinite(number):
        raise ValueError(f"Row {row_number}: {field} is not finite: {value!r}")
    return number


def as_year(value: Any, row_number: int) -> int:
    try:
        year = int(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Row {row_number}: invalid draft_year {value!r}") from exc
    return year


def as_id(value: Any, row_number: int) -> int:
    text = str(value).strip()
    if not text.isdigit():
        raise ValueError(f"Row {row_number}: invalid nfl_id {value!r}")
    return int(text)


def validate_and_select(source_path: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    with source_path.open("r", newline="", encoding="utf-8-sig") as source_file:
        reader = csv.DictReader(source_file)
        if reader.fieldnames != EXPECTED_SOURCE_COLUMNS:
            raise ValueError(
                "Source columns do not match the approved exact schema.\n"
                f"Expected: {EXPECTED_SOURCE_COLUMNS}\n"
                f"Found: {reader.fieldnames}"
            )
        rows = list(reader)

    if len(rows) != EXPECTED_SOURCE_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_SOURCE_ROWS} source rows, found {len(rows)}"
        )

    selected: list[dict[str, Any]] = []
    all_ids: list[int] = []
    for row_number, row in enumerate(rows, start=2):
        if row.get(None) is not None:
            raise ValueError(f"Row {row_number}: unexpected extra CSV fields")
        all_ids.append(as_id(row["nfl_id"], row_number))
        year = as_year(row["draft_year"], row_number)
        position = str(row["combine_position"]).strip()
        if year in YEAR_SCOPE and position == POSITION:
            weight = as_float(row["combine_weight"], "combine_weight", row_number)
            forty = as_float(row["forty"], "forty", row_number)
            if weight is None:
                raise ValueError(
                    f"Row {row_number}: approved WR population has missing weight"
                )
            if weight <= 0:
                raise ValueError(
                    f"Row {row_number}: approved WR population has nonpositive weight"
                )
            if forty is not None and forty <= 0:
                raise ValueError(
                    f"Row {row_number}: approved WR population has nonpositive forty"
                )
            selected.append(
                {
                    "draft_year": year,
                    "nfl_id": as_id(row["nfl_id"], row_number),
                    "combine_position": position,
                    "combine_weight": weight,
                    "forty": forty,
                }
            )

    if len(set(all_ids)) != len(all_ids):
        raise ValueError("Source contains duplicate nfl_id values")
    if len(selected) != EXPECTED_WR_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_WR_ROWS} in-scope wide receivers, found {len(selected)}"
        )

    selected_ids = [row["nfl_id"] for row in selected]
    if len(set(selected_ids)) != len(selected_ids):
        raise ValueError("In-scope wide receivers contain duplicate nfl_id values")

    missing_forty = sum(row["forty"] is None for row in selected)
    complete = [row for row in selected if row["forty"] is not None]
    lighter = sum(row["combine_weight"] <= WEIGHT_CUTOFF for row in complete)
    heavier = sum(row["combine_weight"] > WEIGHT_CUTOFF for row in complete)

    if missing_forty != EXPECTED_MISSING_FORTY:
        raise ValueError(
            f"Expected {EXPECTED_MISSING_FORTY} missing forty values, found {missing_forty}"
        )
    if len(complete) != EXPECTED_COMPLETE_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_COMPLETE_ROWS} complete cases, found {len(complete)}"
        )
    if (lighter, heavier) != (EXPECTED_LIGHTER_ROWS, EXPECTED_HEAVIER_ROWS):
        raise ValueError(
            "Approved group counts do not match: "
            f"expected {(EXPECTED_LIGHTER_ROWS, EXPECTED_HEAVIER_ROWS)}, "
            f"found {(lighter, heavier)}"
        )

    profile = {
        "source_rows": len(rows),
        "source_columns": len(EXPECTED_SOURCE_COLUMNS),
        "wr_rows": len(selected),
        "wr_2023": sum(row["draft_year"] == 2023 for row in selected),
        "wr_2024": sum(row["draft_year"] == 2024 for row in selected),
        "wr_2025": sum(row["draft_year"] == 2025 for row in selected),
        "missing_weight": sum(row["combine_weight"] is None for row in selected),
        "missing_forty": missing_forty,
        "complete_rows": len(complete),
        "lighter_rows": lighter,
        "heavier_rows": heavier,
        "duplicate_ids": 0,
        "invalid_numeric_flags": 0,
    }
    return selected, profile


def write_value(worksheet: xlsxwriter.worksheet.Worksheet, row: int, col: int,
                value: Any, cell_format: xlsxwriter.format.Format) -> None:
    if value is None:
        worksheet.write_blank(row, col, None, cell_format)
    elif isinstance(value, bool):
        worksheet.write_boolean(row, col, value, cell_format)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        worksheet.write_number(row, col, value, cell_format)
    else:
        worksheet.write(row, col, value, cell_format)


def build_workbook(source_path: Path, output_path: Path) -> dict[str, int]:
    selected, profile = validate_and_select(source_path)
    results = run_analysis(source_path)
    complete = [row for row in selected if row["forty"] is not None]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook = xlsxwriter.Workbook(str(output_path))
    workbook.set_properties(
        {
            "title": "M310 Analytics in Sport Final Project",
            "subject": "Approved exploratory workbook structure",
            "author": "M310 Analytics in Sport student",
            "comments": "Public-safe build: reads Kaggle input and writes to Kaggle working. Generated workbook contains restricted player-level records and must remain private.",
        }
    )
    workbook.set_calc_mode("auto")

    navy = "#1F4E78"
    blue = "#D9EAF7"
    light_blue = "#EEF5FB"
    gray = "#F2F2F2"
    green = "#E2F0D9"
    amber = "#FFF2CC"
    red = "#FCE4D6"
    border = "#B7C9D6"

    title_fmt = workbook.add_format({"bold": True, "font_size": 14, "font_color": navy})
    subtitle_fmt = workbook.add_format({"italic": True, "font_color": "#666666", "text_wrap": True})
    header_fmt = workbook.add_format(
        {"bold": True, "font_color": "#FFFFFF", "bg_color": navy, "border": 1, "border_color": border}
    )
    section_fmt = workbook.add_format(
        {"bold": True, "font_color": navy, "bg_color": blue, "bottom": 1, "bottom_color": border}
    )
    text_fmt = workbook.add_format({"font_color": "#222222", "valign": "vcenter"})
    text_wrap_fmt = workbook.add_format({"font_color": "#222222", "text_wrap": True, "valign": "top"})
    integer_fmt = workbook.add_format({"num_format": "0", "align": "right", "valign": "vcenter"})
    decimal_fmt = workbook.add_format({"num_format": "0.00", "align": "right", "valign": "vcenter"})
    time_fmt = workbook.add_format({"num_format": "0.00", "align": "right", "valign": "vcenter"})
    percent_fmt = workbook.add_format({"num_format": "0.00%", "align": "right", "valign": "vcenter"})
    formula_fmt = workbook.add_format({"num_format": "0", "align": "right", "bg_color": light_blue})
    stat_fmt = workbook.add_format({"num_format": "0.000000", "align": "right", "bg_color": light_blue})
    stat_p_fmt = workbook.add_format({"num_format": "0.000000", "align": "right", "bg_color": light_blue})
    stat_text_fmt = workbook.add_format({"align": "center", "bg_color": light_blue})
    status_fmt = workbook.add_format({"bold": True, "align": "center", "bg_color": green, "border": 1, "border_color": border})
    reserved_fmt = workbook.add_format({"bg_color": amber, "font_color": "#7F6000", "text_wrap": True})
    warning_fmt = workbook.add_format({"bg_color": red, "font_color": "#9C0006", "text_wrap": True})
    note_fmt = workbook.add_format({"italic": True, "font_color": "#666666", "text_wrap": True, "valign": "top"})
    url_fmt = workbook.add_format({"font_color": "#0563C1", "underline": 1, "text_wrap": True})

    # Data sheet: all 107 in-scope WR records, including the 10 missing forty values.
    data_ws = workbook.add_worksheet("Data")
    data_ws.hide_gridlines(2)
    data_ws.write("A1", "Wide receiver source population", title_fmt)
    data_ws.merge_range("A2:E2", "All 107 wide receivers with draft_year 2023–2025. Source measurements are preserved; missing forty values remain marked NA.", subtitle_fmt)
    data_ws.set_row(1, 30)
    data_ws.write_row("A5", DATA_COLUMNS, header_fmt)
    for offset, record in enumerate(selected, start=5):
        values = [
            record["draft_year"],
            record["nfl_id"],
            record["combine_position"],
            record["combine_weight"],
            "NA" if record["forty"] is None else record["forty"],
        ]
        for col, value in enumerate(values):
            cell_fmt = integer_fmt if col in (0, 1) else decimal_fmt if col == 3 else time_fmt if col == 4 and value != "NA" else text_fmt
            write_value(data_ws, offset, col, value, cell_fmt)
    data_ws.autofilter(4, 0, 4 + len(selected), len(DATA_COLUMNS) - 1)
    data_ws.freeze_panes(5, 0)
    data_ws.set_column("A:A", 12, integer_fmt)
    data_ws.set_column("B:B", 12, integer_fmt)
    data_ws.set_column("C:C", 18, text_fmt)
    data_ws.set_column("D:D", 18, decimal_fmt)
    data_ws.set_column("E:E", 12, time_fmt)

    # Clean sheet: complete cases only, with a formula-driven approved group assignment.
    clean_ws = workbook.add_worksheet("Clean")
    clean_ws.hide_gridlines(2)
    clean_ws.write("A1", "Complete analytic cases", title_fmt)
    clean_ws.merge_range("A2:E2", "The 97 wide receivers with valid combine_weight and forty values. Group assignment uses the approved 199-pound cutoff stored on Decision_Log.", subtitle_fmt)
    clean_ws.set_row(1, 30)
    clean_headers = ["draft_year", "nfl_id", "combine_weight", "forty", "weight_group"]
    clean_ws.write_row("A5", clean_headers, header_fmt)
    for offset, record in enumerate(complete, start=5):
        clean_ws.write_number(offset, 0, record["draft_year"], integer_fmt)
        clean_ws.write_number(offset, 1, record["nfl_id"], integer_fmt)
        clean_ws.write_number(offset, 2, record["combine_weight"], decimal_fmt)
        clean_ws.write_number(offset, 3, record["forty"], time_fmt)
        excel_row = offset + 1
        expected_group = "Lighter" if record["combine_weight"] <= WEIGHT_CUTOFF else "Heavier"
        clean_ws.write_formula(
            offset,
            4,
            f'=IF(C{excel_row}<=Decision_Log!$B$5,"Lighter","Heavier")',
            text_fmt,
            expected_group,
        )
    clean_ws.autofilter(4, 0, 4 + len(complete), len(clean_headers) - 1)
    clean_ws.freeze_panes(5, 0)
    clean_ws.set_column("A:B", 12, integer_fmt)
    clean_ws.set_column("C:D", 18, decimal_fmt)
    clean_ws.set_column("E:E", 16, text_fmt)

    # Decision log: approved decisions, actual profile findings, and future-review placeholders.
    log_ws = workbook.add_worksheet("Decision_Log")
    log_ws.hide_gridlines(2)
    log_ws.write("A1", "Decision log and approved project plan", title_fmt)
    log_ws.merge_range("A2:E2", "Approved decisions, statistical results, and review decisions are documented here. The HTML report is built separately from the workbook's Checks sheet.", subtitle_fmt)
    log_ws.set_row(1, 30)
    log_ws.write_row("A4", ["Approved parameter", "Value", "Basis or handling"], header_fmt)
    approved_rows = [
        ("Weight cutoff (lb)", WEIGHT_CUTOFF, "Approved median split established before hypothesis testing."),
        ("Lighter group rule", "<= 199", "combine_weight less than or equal to the approved cutoff."),
        ("Heavier group rule", "> 199", "combine_weight greater than the approved cutoff."),
        ("Significance level", 0.05, "Approved two-sided test threshold."),
        ("Test", "Two-sided Welch independent-samples t-test", "Approved and calculated in this build."),
        ("Mean difference", "Heavier minus lighter", "Positive means slower times among heavier players."),
        ("Missing forty handling", "Preserve in Data; exclude from Clean", "No imputation and no source-value changes."),
        ("Valid outlier handling", "Preserve", "Do not remove valid outliers without new approval."),
    ]
    for row_idx, row_values in enumerate(approved_rows, start=4):
        for col_idx, value in enumerate(row_values):
            fmt = percent_fmt if row_idx == 7 and col_idx == 1 else integer_fmt if row_idx == 4 and col_idx == 1 else text_wrap_fmt
            write_value(log_ws, row_idx, col_idx, value, fmt)

    log_ws.write("A14", "Actual exploratory profile findings", section_fmt)
    log_ws.write_row("A15", ["Finding", "Observed value", "Notes"], header_fmt)
    findings = [
        ("Original source rows", profile["source_rows"], "Rows excluding the header."),
        ("Exact source column count", profile["source_columns"], "Builder validated exact names and order before writing."),
        ("Wide receiver rows", profile["wr_rows"], "combine_position = WR and draft_year in 2023–2025."),
        ("Wide receivers in 2023", profile["wr_2023"], "Filtered using draft_year."),
        ("Wide receivers in 2024", profile["wr_2024"], "Filtered using draft_year."),
        ("Wide receivers in 2025", profile["wr_2025"], "Filtered using draft_year."),
        ("Missing combine_weight", profile["missing_weight"], "No missing wide receiver weights."),
        ("Missing forty", profile["missing_forty"], "Preserved in Data and excluded from Clean."),
        ("Complete analytic cases", profile["complete_rows"], "Valid combine_weight and forty."),
        ("Lighter complete cases", profile["lighter_rows"], "Weight <= 199 lb."),
        ("Heavier complete cases", profile["heavier_rows"], "Weight > 199 lb."),
        ("Duplicate nfl_id values", profile["duplicate_ids"], "No duplicates identified."),
        ("Potential invalid numeric flags", profile["invalid_numeric_flags"], "No nonnumeric nonmissing or nonpositive weight/forty flags."),
    ]
    for row_idx, row_values in enumerate(findings, start=15):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write_number(row_idx, 1, row_values[1], integer_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A30", "Exact source columns", section_fmt)
    log_ws.write("A31", "Column order", header_fmt)
    for idx, name in enumerate(EXPECTED_SOURCE_COLUMNS, start=32):
        log_ws.write_number(idx - 1, 0, idx - 31, integer_fmt)
        log_ws.write(idx - 1, 1, name, text_fmt)

    log_ws.write("D30", "Future review placeholders", section_fmt)
    log_ws.write("D31", "Independent Excel checks", header_fmt)
    log_ws.write("D32", "Reserved for student entry. No independent verification has been fabricated.", reserved_fmt)
    log_ws.write("D34", "Second-session review", header_fmt)
    log_ws.write("D35", "Reserved for future review. No second-session review has been fabricated.", reserved_fmt)
    log_ws.write("D37", "Analysis/report status", header_fmt)
    log_ws.write("D38", "Hypothesis test calculated; HTML report is built separately from Checks.", note_fmt)

    # Approved statistical method, actual results, and assumption diagnostics.
    lighter_result = results["groups"]["lighter"]
    heavier_result = results["groups"]["heavier"]
    test_result = results["test"]
    lighter_diag = lighter_result["diagnostics"]
    heavier_diag = heavier_result["diagnostics"]
    ci_low, ci_high = test_result["confidence_interval"]
    significance_text = (
        "Statistically significant at alpha = 0.05"
        if test_result["p_value"] < test_result["alpha"]
        else "Not statistically significant at alpha = 0.05"
    )
    lighter_outlier_text = "Individual IDs and measurements omitted from public copy."
    heavier_outlier_text = "Individual IDs and measurements omitted from public copy."

    log_ws.write("A52", "Approved statistical method and actual results", section_fmt)
    log_ws.write_row("A53", ["Metric", "Actual result", "Method or interpretation"], header_fmt)
    actual_results = [
        ("Method", test_result["method"], "Approved two-sided comparison; calculated by run_tests.py."),
        ("Alternative", test_result["alternative"], "Two-sided."),
        ("Significance level", test_result["alpha"], "Approved alpha."),
        ("Lighter sample size", lighter_result["n"], "combine_weight <= 199 lb."),
        ("Heavier sample size", heavier_result["n"], "combine_weight > 199 lb."),
        ("Lighter mean weight (lb)", lighter_result["mean_weight"], "Descriptive group statistic."),
        ("Heavier mean weight (lb)", heavier_result["mean_weight"], "Descriptive group statistic."),
        ("Lighter mean forty (s)", lighter_result["mean_forty"], "Descriptive group statistic."),
        ("Heavier mean forty (s)", heavier_result["mean_forty"], "Descriptive group statistic."),
        ("Lighter forty SD (s)", lighter_result["sd_forty"], "Sample standard deviation."),
        ("Heavier forty SD (s)", heavier_result["sd_forty"], "Sample standard deviation."),
        ("Mean difference (s)", test_result["mean_difference_heavier_minus_lighter"], "Heavier minus lighter; positive means slower heavier-group times."),
        ("Welch t-statistic", test_result["t_statistic"], "Welch unequal-variance t statistic."),
        ("Welch degrees of freedom", test_result["degrees_of_freedom"], "Welch-Satterthwaite approximation."),
        ("Two-sided p-value", test_result["p_value"], "Two-sided p-value."),
        ("Cohen's d", test_result["cohens_d"], "Pooled standard deviation method."),
        ("95% CI lower bound (s)", ci_low, "95% CI for heavier minus lighter."),
        ("95% CI upper bound (s)", ci_high, "95% CI for heavier minus lighter."),
        ("Significance conclusion", significance_text, "Statistical significance is not practical significance."),
    ]
    for row_idx, row_values in enumerate(actual_results, start=53):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        value = row_values[1]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value_fmt = percent_fmt if row_values[0] == "Significance level" else stat_fmt
            log_ws.write_number(row_idx, 1, value, value_fmt)
        else:
            log_ws.write(row_idx, 1, value, text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A75", "Assumption and limitation diagnostics", section_fmt)
    log_ws.write_row("A76", ["Diagnostic", "Observed result", "Interpretation"], header_fmt)
    diagnostics = [
        ("Unique player IDs", results["independence"]["source_unique_nfl_ids"], "Supports one row per player; it cannot prove complete independence across cohorts."),
        ("Lighter Shapiro-Wilk p-value", lighter_diag["shapiro_p"], "Indicates departure from normality at conventional thresholds; retain all observations."),
        ("Heavier Shapiro-Wilk p-value", heavier_diag["shapiro_p"], "No strong evidence of departure from normality in this diagnostic."),
        ("Lighter skewness", lighter_diag["skewness"], "Positive skew is driven by the slower tail."),
        ("Heavier skewness", heavier_diag["skewness"], "Near-zero skewness in this diagnostic."),
        ("Lighter Tukey IQR outlier count", len(lighter_diag["outliers"]), f"Potential values retained: {lighter_outlier_text}."),
        ("Heavier Tukey IQR outlier count", len(heavier_diag["outliers"]), f"Potential values retained: {heavier_outlier_text}."),
    ]
    for row_idx, row_values in enumerate(diagnostics, start=76):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        if isinstance(row_values[1], bool):
            log_ws.write_boolean(row_idx, 1, row_values[1], text_fmt)
        elif isinstance(row_values[1], (int, float)):
            log_ws.write_number(row_idx, 1, row_values[1], stat_fmt)
        else:
            log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A85", "Independent second-session review and accepted recommendations", section_fmt)
    log_ws.write_row("A86", ["Review item", "Finding or accepted decision", "Reasoning"], header_fmt)
    review_rows = [
        ("Review status", "Complete; all statistical results independently reproduced with no computational errors.", "The independent reviewer recalculated the analysis from the local source."),
        ("Research question", "Do heavier wide receivers record slower 40-yard dash times than lighter wide receivers?", "The revised wording matches the measured outcome and avoids causal language."),
        ("Cutoff and test", "Retain the approved 199-pound cutoff and Welch's t-test.", "Both decisions were established and approved before the statistical analysis."),
        ("Potential outliers", "Retain all four potential lighter-group IQR outliers.", "No measurement errors were identified, so valid observations remain in the analysis."),
        ("Distribution shape", "Disclose the lighter group's right skew and potential outliers.", "The diagnostic results are relevant to interpretation even though the approved method is retained."),
        ("Interpretation", "Describe an association, not causation, and avoid generalizing beyond sampled Combine players.", "The design is observational and limited to the 2023–2025 local sample."),
        ("Effect size and interval", "Document pooled-standard-deviation Cohen's d and the Welch-based confidence interval.", "These definitions make the reported calculations reproducible."),
        ("Terminology and validation", "Use draft_year accurately and distinguish builder-level source validation from Excel-formula checks.", "The source has draft_year rather than a separately labeled Combine-year field, and the two validation layers serve different purposes."),
    ]
    for row_idx, row_values in enumerate(review_rows, start=86):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A96", "Course skill recovery, use, and review findings", section_fmt)
    log_ws.write_row("A97", ["Skill or finding", "Status or observed result", "Documentation"], header_fmt)
    skill_rows = [
        ("Recovery date", "December 7, 2026", "Course skills were recovered after the earlier project stages; they were unavailable before recovery."),
        ("officecli-xlsx", "Recovered; not executed", "The skill is present in .agents/skills/officecli-xlsx, but officecli was unavailable and its uninspected remote installer was not run. A local read-only workbook fallback was used."),
        ("q-eda", "Recovered and used", "The provided run_eda.py was run after preview/classification on the unchanged CSV. Outputs were written to a private temporary directory."),
        ("nfl-scout-results", "Recovered, adapted, and used", "Created from the previous scout-results skill for the approved NFL WR question and applied to the local HTML report."),
        ("q-eda scope confirmation", "510 rows x 18 columns; WR grouped result n = 107; valid WR forty n = 97", "Matches the approved profile. Final analysis remains restricted to WR and draft_year 2023–2025."),
        ("q-eda broader missingness", "Full-source missingness is high for three_cone, short_shuttle, and bench_reps", "These fields are outside the approved analysis and were not used to change decisions."),
        ("q-eda broader correlation", "Full-source combine_weight-forty correlation is position-confounded", "The full dataset combines positions; it is not a WR-specific result and is not used in the final report."),
        ("Previous assignments", "Unchanged", "No files in the previous Lab 4 or Lab 5 materials were modified."),
    ]
    for row_idx, row_values in enumerate(skill_rows, start=97):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A108", "Final HTML report design and skill use", section_fmt)
    log_ws.write_row("A109", ["Report item", "Actual use or decision", "Reasoning and traceability"], header_fmt)
    report_rows = [
        ("nfl-scout-results use", "Used to create Ables_FINAL.html", "Adapted reporting guidance was applied to the approved NFL wide receiver question, stakeholder, association language, and bounded recommendation."),
        ("Report numerical source", "Workbook Checks sheet", "Every report number and chart value is read from a verified Checks result; report traceability maps each item to a Checks cell."),
        ("Chart design", "Three group-summary inline SVG charts", "The charts show mean dash times, the heavier-minus-lighter estimate with its 95% interval, and group sample sizes. Quantitative axes begin at zero."),
        ("Offline design", "Self-contained HTML", "CSS and SVG are embedded; no external fonts, scripts, remote images, or player-level records are included."),
        ("Audience and interpretation", "NFL scouting director; association, not causation", "The report separates statistical significance from practical scouting relevance and avoids treating 199 pounds as a universal threshold."),
        ("Report status", "Created for local review; not published", "The HTML remains local with competition data and is not shared through GitHub or another external service."),
    ]
    for row_idx, row_values in enumerate(report_rows, start=109):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A117", "Student visual review of Ables_FINAL.html", section_fmt)
    log_ws.write_row("A118", ["Review item", "Observed issue or approved correction", "Review scope and reasoning"], header_fmt)
    visual_review_rows = [
        ("Review status", "Completed by the student after opening and visually reviewing Ables_FINAL.html in a browser.", "This is a student visual review, not independent numerical verification."),
        ("Sample-size chart", "Use vertical-axis ticks at 0, 10, 20, 30, 40, 50, and 60; display bar labels as 49 and 48.", "The original tick density caused overlapping labels and unnecessary decimal formatting."),
        ("Confidence interval wording", "Use “a 95% confidence interval of 0.015 to 0.084 seconds.”", "The original primary-finding sentence redundantly displayed the interval endpoints."),
        ("Primary-finding contrast", "Increase contrast for the PRIMARY FINDING label.", "The label must remain readable against the callout background."),
        ("Data source attribution", "Identify the NFL Big Data Bowl 2027 dataset and combine_results.csv in the methodology and source attribution.", "This makes the report's source explicit while keeping the restricted data local."),
        ("Traceability precision", "Display appropriate rounded precision in the HTML traceability table while retaining full-precision workbook values.", "The workbook Checks sheet remains the numerical source of truth."),
        ("Timing-condition limitation", "Add that consistency of Combine timing conditions across years was not verified.", "This qualifies comparisons across draft years without changing the approved analysis."),
    ]
    for row_idx, row_values in enumerate(visual_review_rows, start=118):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.write("A127", "Student independent Excel verification and record comparisons", section_fmt)
    log_ws.write_row("A128", ["Verification item", "Observed evidence", "Documentation"], header_fmt)
    student_log_rows = [
        ("Verification status", "Completed locally in Microsoft Excel on December 8, 2026.", "The public copy records the verification status without embedding individual identifiers or measurements."),
        ("Formula verification outcome", "Six Excel formulas were entered; each final observed result matched the corresponding Python result.", "Detailed formulas, observed results, Python results, and comparisons are preserved in Checks rows 59–64."),
        ("Formula troubleshooting", "The full lighter-group formula initially returned 0; criteria were tested individually and the formula was reentered successfully with result 49.", "The exact cause of the initial zero was not established and is not inferred here."),
        ("Record comparisons", "Three local source-to-Data record comparisons were completed and matched.", "Individual IDs, weights, and dash times are intentionally omitted from this public-safe copy."),
        ("Verification boundary", "No additional student verification is recorded.", "This documentation does not claim independent reproduction of the statistical test or other results beyond the supplied formulas and three record comparisons."),
    ]
    for row_idx, row_values in enumerate(student_log_rows, start=128):
        log_ws.write(row_idx, 0, row_values[0], text_fmt)
        log_ws.write(row_idx, 1, row_values[1], text_wrap_fmt)
        log_ws.write(row_idx, 2, row_values[2], text_wrap_fmt)

    log_ws.set_column("A:A", 30, text_fmt)
    log_ws.set_column("B:B", 28, text_fmt)
    log_ws.set_column("C:C", 58, text_wrap_fmt)
    log_ws.set_column("D:D", 48, text_wrap_fmt)
    log_ws.set_column("E:E", 18, text_fmt)

    # Checks sheet: formulas are terminal validation evidence; blank areas are reserved for future review.
    checks_ws = workbook.add_worksheet("Checks")
    checks_ws.hide_gridlines(2)
    checks_ws.write("A1", "Formula-based validation checks", title_fmt)
    checks_ws.merge_range("A2:E2", "These checks validate the approved workbook population, group rules, and statistical results. Student verification is recorded where supplied; report-number verification remains blank by design.", subtitle_fmt)
    checks_ws.set_row(1, 30)
    checks_ws.write_row("A4", ["Check", "Formula result", "Expected", "Status", "Notes"], header_fmt)

    data_first = 6
    data_last = 5 + len(selected)
    clean_first = 6
    clean_last = 5 + len(complete)
    check_rows = [
        ("Original source rows documented", "=Decision_Log!$B$16", EXPECTED_SOURCE_ROWS, "Profile value recorded in Decision_Log."),
        ("Exact source column count", "=Decision_Log!$B$17", len(EXPECTED_SOURCE_COLUMNS), "Exact names/order validated by builder."),
        ("Data wide receiver rows", f"=COUNTA(Data!$A${data_first}:$A${data_last})", EXPECTED_WR_ROWS, "All in-scope WR records preserved."),
        ("Data position count", f'=COUNTIF(Data!$C${data_first}:$C${data_last},"WR")', EXPECTED_WR_ROWS, "Included population uses combine_position = WR."),
        ("Data 2023 count", f"=COUNTIF(Data!$A${data_first}:$A${data_last},2023)", profile["wr_2023"], "Year scope uses draft_year."),
        ("Data 2024 count", f"=COUNTIF(Data!$A${data_first}:$A${data_last},2024)", profile["wr_2024"], "Year scope uses draft_year."),
        ("Data 2025 count", f"=COUNTIF(Data!$A${data_first}:$A${data_last},2025)", profile["wr_2025"], "Year scope uses draft_year."),
        ("Unique Data nfl_id count", f"=SUMPRODUCT(1/COUNTIF(Data!$B${data_first}:$B${data_last},Data!$B${data_first}:$B${data_last}))", EXPECTED_WR_ROWS, "Unique player IDs."),
        ("Missing Data combine_weight", f'=COUNTBLANK(Data!$D${data_first}:$D${data_last})+COUNTIF(Data!$D${data_first}:$D${data_last},"NA")', 0, "No missing WR weights."),
        ("Missing Data forty", f'=COUNTBLANK(Data!$E${data_first}:$E${data_last})+COUNTIF(Data!$E${data_first}:$E${data_last},"NA")', EXPECTED_MISSING_FORTY, "Missing times preserved as NA."),
        ("Data valid or missing forty total", f'=COUNT(Data!$E${data_first}:$E${data_last})+COUNTIF(Data!$E${data_first}:$E${data_last},"NA")', EXPECTED_WR_ROWS, "Every Data row has a numeric time or preserved NA."),
        ("Clean complete-case rows", f"=COUNTA(Clean!$A${clean_first}:$A${clean_last})", EXPECTED_COMPLETE_ROWS, "Complete cases only."),
        ("Clean missing weight or forty", f"=COUNTBLANK(Clean!$C${clean_first}:$D${clean_last})", 0, "No missing analytic measurements."),
        ("Clean group assignment consistency", f'=SUMPRODUCT(--(Clean!$E${clean_first}:$E${clean_last}=IF(Clean!$C${clean_first}:$C${clean_last}<=Decision_Log!$B$5,"Lighter","Heavier")))', EXPECTED_COMPLETE_ROWS, "Every assignment follows the approved 199-lb rule."),
        ("Lighter group count", f'=COUNTIF(Clean!$E${clean_first}:$E${clean_last},"Lighter")', EXPECTED_LIGHTER_ROWS, "Weight <= 199 lb."),
        ("Heavier group count", f'=COUNTIF(Clean!$E${clean_first}:$E${clean_last},"Heavier")', EXPECTED_HEAVIER_ROWS, "Weight > 199 lb."),
        ("Clean group total", f'=COUNTIF(Clean!$E${clean_first}:$E${clean_last},"Lighter")+COUNTIF(Clean!$E${clean_first}:$E${clean_last},"Heavier")', EXPECTED_COMPLETE_ROWS, "All Clean rows assigned to one approved group."),
        ("Approved weight cutoff (lb)", "=Decision_Log!$B$5", WEIGHT_CUTOFF, "Approved median-based cutoff."),
        ("Approved significance level", "=Decision_Log!$B$8", 0.05, "Approved alpha for the two-sided Welch test."),
    ]
    for row_idx, (label, formula, expected, notes) in enumerate(check_rows, start=4):
        checks_ws.write(row_idx, 0, label, text_fmt)
        checks_ws.write_formula(row_idx, 1, formula, formula_fmt, expected)
        checks_ws.write_number(row_idx, 2, expected, integer_fmt)
        checks_ws.write_formula(row_idx, 3, f'=IF(B{row_idx + 1}=C{row_idx + 1},"PASS","REVIEW")', status_fmt, "PASS")
        checks_ws.write(row_idx, 4, notes, text_wrap_fmt)

    # Statistical results are independently recomputed with Excel formulas and
    # compared with the reproducible run_tests.py values in the Expected column.
    stats_section_row = 25
    stats_header_row = 26
    stats_data_start = 27
    checks_ws.write(stats_section_row, 0, "Statistical results: independent Excel formulas", section_fmt)
    checks_ws.write_row(stats_header_row, 0, ["Metric", "Excel formula result", "Python expected", "Status", "Notes"], header_fmt)

    stats_rows = {
        "n_lighter": stats_data_start + 1,
        "n_heavier": stats_data_start + 2,
        "mean_weight_lighter": stats_data_start + 3,
        "mean_weight_heavier": stats_data_start + 4,
        "mean_time_lighter": stats_data_start + 5,
        "mean_time_heavier": stats_data_start + 6,
        "sd_time_lighter": stats_data_start + 7,
        "sd_time_heavier": stats_data_start + 8,
        "mean_difference": stats_data_start + 9,
        "standard_error": stats_data_start + 10,
        "t_statistic": stats_data_start + 11,
        "degrees_of_freedom": stats_data_start + 12,
        "p_value": stats_data_start + 13,
        "cohens_d": stats_data_start + 14,
        "ci_lower": stats_data_start + 15,
        "ci_upper": stats_data_start + 16,
        "significance": stats_data_start + 17,
    }
    clean_group_range = f"Clean!$E${clean_first}:$E${clean_last}"
    clean_weight_range = f"Clean!$C${clean_first}:$C${clean_last}"
    clean_time_range = f"Clean!$D${clean_first}:$D${clean_last}"
    b = lambda name: f"B{stats_rows[name]}"
    expected_stat_rows = [
        ("Lighter sample size", "n_lighter", f'=COUNTIF({clean_group_range},"Lighter")', lighter_result["n"], integer_fmt, "Excel COUNTIF using approved group labels."),
        ("Heavier sample size", "n_heavier", f'=COUNTIF({clean_group_range},"Heavier")', heavier_result["n"], integer_fmt, "Excel COUNTIF using approved group labels."),
        ("Lighter mean weight (lb)", "mean_weight_lighter", f'=AVERAGEIF({clean_group_range},"Lighter",{clean_weight_range})', lighter_result["mean_weight"], stat_fmt, "Excel AVERAGEIF."),
        ("Heavier mean weight (lb)", "mean_weight_heavier", f'=AVERAGEIF({clean_group_range},"Heavier",{clean_weight_range})', heavier_result["mean_weight"], stat_fmt, "Excel AVERAGEIF."),
        ("Lighter mean forty (s)", "mean_time_lighter", f'=AVERAGEIF({clean_group_range},"Lighter",{clean_time_range})', lighter_result["mean_forty"], stat_fmt, "Excel AVERAGEIF."),
        ("Heavier mean forty (s)", "mean_time_heavier", f'=AVERAGEIF({clean_group_range},"Heavier",{clean_time_range})', heavier_result["mean_forty"], stat_fmt, "Excel AVERAGEIF."),
        ("Lighter forty SD (s)", "sd_time_lighter", f'=SQRT(SUMPRODUCT(({clean_group_range}="Lighter")*({clean_time_range}-{b("mean_time_lighter")})^2)/({b("n_lighter")}-1))', lighter_result["sd_forty"], stat_fmt, "Sample SD recomputed with SUMPRODUCT."),
        ("Heavier forty SD (s)", "sd_time_heavier", f'=SQRT(SUMPRODUCT(({clean_group_range}="Heavier")*({clean_time_range}-{b("mean_time_heavier")})^2)/({b("n_heavier")}-1))', heavier_result["sd_forty"], stat_fmt, "Sample SD recomputed with SUMPRODUCT."),
        ("Mean difference, heavier - lighter (s)", "mean_difference", f'={b("mean_time_heavier")}-{b("mean_time_lighter")}', test_result["mean_difference_heavier_minus_lighter"], stat_fmt, "Positive means slower heavier-group times."),
        ("Welch standard error (s)", "standard_error", f'=SQRT({b("sd_time_heavier")}^2/{b("n_heavier")}+{b("sd_time_lighter")}^2/{b("n_lighter")})', test_result["standard_error"], stat_fmt, "Unequal-variance standard error."),
        ("Welch t-statistic", "t_statistic", f'={b("mean_difference")}/{b("standard_error")}', test_result["t_statistic"], stat_fmt, "Mean difference divided by Welch standard error."),
        ("Welch degrees of freedom", "degrees_of_freedom", f'=({b("sd_time_lighter")}^2/{b("n_lighter")}+{b("sd_time_heavier")}^2/{b("n_heavier")})^2/(({b("sd_time_lighter")}^2/{b("n_lighter")})^2/({b("n_lighter")}-1)+({b("sd_time_heavier")}^2/{b("n_heavier")})^2/({b("n_heavier")}-1))', test_result["degrees_of_freedom"], stat_fmt, "Welch-Satterthwaite degrees of freedom."),
        ("Two-sided p-value", "p_value", f'=T.DIST.2T(ABS({b("t_statistic")}),{b("degrees_of_freedom")})', test_result["p_value"], stat_p_fmt, "Excel T.DIST.2T."),
        ("Cohen's d", "cohens_d", f'={b("mean_difference")}/SQRT((({b("n_heavier")}-1)*{b("sd_time_heavier")}^2+({b("n_lighter")}-1)*{b("sd_time_lighter")}^2)/({b("n_heavier")}+{b("n_lighter")}-2))', test_result["cohens_d"], stat_fmt, "Pooled-standard-deviation Cohen's d."),
        ("95% CI lower bound (s)", "ci_lower", f'={b("mean_difference")}-T.INV.2T(Decision_Log!$B$8,{b("degrees_of_freedom")})*{b("standard_error")}', test_result["confidence_interval"][0], stat_fmt, "Excel T.INV.2T with alpha = 0.05."),
        ("95% CI upper bound (s)", "ci_upper", f'={b("mean_difference")}+T.INV.2T(Decision_Log!$B$8,{b("degrees_of_freedom")})*{b("standard_error")}', test_result["confidence_interval"][1], stat_fmt, "Excel T.INV.2T with alpha = 0.05."),
        ("Significant at alpha = 0.05", "significance", f'=IF({b("p_value")}<Decision_Log!$B$8,"Yes","No")', "Yes" if test_result["p_value"] < test_result["alpha"] else "No", stat_text_fmt, "Statistical significance only; practical significance is interpreted separately."),
    ]
    for row_idx, (label, key, formula, expected, value_fmt, notes) in enumerate(expected_stat_rows, start=stats_data_start):
        excel_row = row_idx + 1
        checks_ws.write(row_idx, 0, label, text_fmt)
        checks_ws.write_formula(row_idx, 1, formula, value_fmt, expected)
        if isinstance(expected, str):
            checks_ws.write(row_idx, 2, expected, text_fmt)
            checks_ws.write_formula(row_idx, 3, f'=IF(B{excel_row}=C{excel_row},"PASS","REVIEW")', status_fmt, "PASS")
        else:
            checks_ws.write_number(row_idx, 2, expected, value_fmt)
            checks_ws.write_formula(row_idx, 3, f'=IF(ABS(B{excel_row}-C{excel_row})<0.000001,"PASS","REVIEW")', status_fmt, "PASS")
        checks_ws.write(row_idx, 4, notes, text_wrap_fmt)

    diagnostic_section_row = 46
    diagnostic_header_row = 47
    checks_ws.write(diagnostic_section_row, 0, "Assumption diagnostics from run_tests.py", section_fmt)
    checks_ws.write_row(diagnostic_header_row, 0, ["Diagnostic", "Observed result", "", "Status", "Notes"], header_fmt)
    diagnostic_rows = [
        ("Source duplicate nfl_id count", results["independence"]["source_duplicate_nfl_ids"], "DOCUMENTED", "No duplicate IDs; supports one row per player."),
        ("Lighter Shapiro-Wilk p-value", lighter_diag["shapiro_p"], "DOCUMENTED", "Departure from normality diagnostic; observations retained."),
        ("Heavier Shapiro-Wilk p-value", heavier_diag["shapiro_p"], "DOCUMENTED", "No strong departure in this diagnostic."),
        ("Lighter Tukey IQR outlier count", len(lighter_diag["outliers"]), "DOCUMENTED", "Potential values retained; no outlier removal."),
        ("Heavier Tukey IQR outlier count", len(heavier_diag["outliers"]), "DOCUMENTED", "No Tukey IQR outliers identified."),
    ]
    for row_idx, (label, value, status, notes) in enumerate(diagnostic_rows, start=48):
        checks_ws.write(row_idx, 0, label, text_fmt)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            checks_ws.write_number(row_idx, 1, value, stat_fmt)
        else:
            checks_ws.write(row_idx, 1, value, text_fmt)
        checks_ws.write(row_idx, 3, status, note_fmt)
        checks_ws.write(row_idx, 4, notes, text_wrap_fmt)

    independent_header_row = 57
    checks_ws.write(independent_header_row, 0, "Independent Excel checks: completed student verification", section_fmt)
    checks_ws.write_row(independent_header_row + 1, 0, ["Student-entered formula", "Observed result", "Python result", "Comparison", "Notes"], header_fmt)
    student_checks = [
        ('=COUNTIF(C2:C511,"WR")', 107, 107, "MATCH", "Counts all WR rows in the original source."),
        ('=COUNTIFS(C2:C511,"WR",E2:E511,"<=199")', 54, 54, "MATCH", "Counts WR rows at or below 199 lb before excluding missing forty values."),
        ('=COUNTIFS(C2:C511,"WR",E2:E511,"<=199",J2:J511,">0")', 49, 49, "MATCH", "Matches the approved lighter complete-case count."),
        ('=COUNTIFS(C2:C511,"WR",E2:E511,">0",E2:E511,"<=199",J2:J511,">0")', 49, 49, "MATCH", "Redundant positive-weight condition also returns the approved lighter count."),
        ('=COUNTIFS(A2:A511,">=2023",A2:A511,"<=2025")', 510, 510, "MATCH", "Confirms all original source rows have draft_year values in the approved range."),
        ('=COUNTIFS(A2:A511,">=2023",A2:A511,"<=2025",C2:C511,"WR",E2:E511,">0",E2:E511,"<=199",J2:J511,">0")', 49, 49, "MATCH after reentry", "Initial full formula result was 0; criteria were troubleshot individually and the formula was reentered successfully. Exact cause of the initial zero was not established."),
    ]
    for row_idx, (formula, observed, python_result, comparison, notes) in enumerate(student_checks, start=independent_header_row + 2):
        checks_ws.write_string(row_idx, 0, formula, text_wrap_fmt)
        checks_ws.write_number(row_idx, 1, observed, integer_fmt)
        checks_ws.write_number(row_idx, 2, python_result, integer_fmt)
        checks_ws.write(row_idx, 3, comparison, status_fmt)
        checks_ws.write(row_idx, 4, notes, text_wrap_fmt)
        checks_ws.set_row(row_idx, 42)

    report_header_row = 67
    checks_ws.write(report_header_row, 0, "Eventual HTML report-number verification: reserved and not completed", section_fmt)
    checks_ws.write_row(report_header_row + 1, 0, ["Report metric", "Checks-sheet source", "Student verification"], header_fmt)
    for row_idx in range(report_header_row + 2, report_header_row + 6):
        checks_ws.write(row_idx, 0, "", reserved_fmt)
        checks_ws.write(row_idx, 1, "", reserved_fmt)
        checks_ws.write(row_idx, 2, "", reserved_fmt)

    checks_ws.set_column("A:A", 70, text_fmt)
    checks_ws.set_column("B:C", 16, formula_fmt)
    checks_ws.set_column("D:D", 22, status_fmt)
    checks_ws.set_column("E:E", 56, text_wrap_fmt)
    checks_ws.freeze_panes(4, 0)

    workbook.close()
    return profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()
    source_path = resolve_source_path(args.source)
    profile = build_workbook(source_path, args.output)
    print(f"Source: {source_path}")
    print(f"Built {args.output}")
    print(f"Validated profile: {profile}")
    print("Statistical analysis: included via run_tests.py")
    print("HTML report: not created")


if __name__ == "__main__":
    main()

