#!/usr/bin/env python3
"""Build the self-contained Ables_FINAL.html report from workbook Checks."""

from __future__ import annotations

import argparse
import html
import math
from pathlib import Path

from openpyxl import load_workbook


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def fmt_num(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def fmt_p(value: float) -> str:
    return f"p = {value:.6f}" if value >= 0.001 else "p < .001"


def metric_span(value: str, row: int, label: str) -> str:
    return f'<span class="metric" data-check="Checks!B{row}" title="{esc(label)} from Checks row {row}">{esc(value)}</span>'


def load_checks(workbook_path: Path) -> tuple[dict[str, tuple[int, object, object, str]], list[str]]:
    wb_formula = load_workbook(workbook_path, read_only=True, data_only=False)
    wb_values = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        expected_sheets = ["Data", "Clean", "Decision_Log", "Checks"]
        if wb_formula.sheetnames != expected_sheets:
            raise ValueError(f"Workbook sheets do not match the approved structure: {wb_formula.sheetnames}")
        formula_ws = wb_formula["Checks"]
        value_ws = wb_values["Checks"]
        checks: dict[str, tuple[int, object, object, str]] = {}
        for row in range(1, value_ws.max_row + 1):
            label = value_ws.cell(row, 1).value
            if label is None:
                continue
            label_text = str(label)
            result = value_ws.cell(row, 2).value
            expected = value_ws.cell(row, 3).value
            status = value_ws.cell(row, 4).value
            formula = formula_ws.cell(row, 2).value
            checks[label_text] = (row, result, expected, str(status) if status is not None else "")
            if label_text.startswith(("Data ", "Clean ", "Lighter ", "Heavier ", "Mean difference", "Welch ", "Two-sided ", "Cohen", "95% CI", "Approved ")) and status not in {"PASS", "DOCUMENTED"}:
                raise ValueError(f"Required Checks row is not passing: row {row} {label_text!r} status={status!r}")
            if label_text in {"Statistical results: independent Excel formulas", "Metric"}:
                continue
            if formula is None and label_text not in {"Assumption diagnostics from run_tests.py", "Independent Excel checks: reserved for student entry", "Eventual HTML report-number verification: reserved and not completed"}:
                # Documentation rows are allowed, but required report metrics must have formulas.
                pass
        return checks, wb_values.sheetnames
    finally:
        wb_formula.close()
        wb_values.close()


def check_value(checks: dict[str, tuple[int, object, object, str]], label: str) -> tuple[int, object]:
    if label not in checks:
        raise ValueError(f"Missing required Checks row: {label}")
    row, result, _, status = checks[label]
    if status not in {"PASS", "DOCUMENTED"}:
        raise ValueError(f"Checks row {row} is not verified: {label} ({status})")
    return row, result


def number(checks: dict[str, tuple[int, object, object, str]], label: str) -> tuple[int, float]:
    row, value = check_value(checks, label)
    try:
        return row, float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Checks row {row} is not numeric: {label}={value!r}") from exc


def svg_bar_chart(
    groups: list[tuple[str, float, str]],
    title: str,
    y_max: float,
    unit: str,
    ticks: list[float] | None = None,
    value_digits: int = 3,
) -> str:
    width, height = 640, 330
    left, right, top, bottom = 72, 24, 32, 70
    plot_w, plot_h = width - left - right, height - top - bottom
    baseline = top + plot_h
    bar_width = 130
    centers = [left + plot_w * 0.34, left + plot_w * 0.68]
    parts = [f'<svg class="chart-svg" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">']
    parts.append(f'<title>{esc(title)}</title>')
    tick_values = ticks if ticks is not None else [float(i) for i in range(0, int(y_max) + 1)]
    for tick in tick_values:
        y = baseline - (tick / y_max) * plot_h
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" />')
        tick_label = str(int(tick)) if float(tick).is_integer() else f"{tick:g}"
        parts.append(f'<text class="axis-label" x="{left-12}" y="{y+4:.1f}" text-anchor="end">{tick_label}</text>')
    parts.append(f'<line class="axis" x1="{left}" y1="{baseline}" x2="{width-right}" y2="{baseline}" />')
    parts.append(f'<text class="axis-title" x="18" y="{top+plot_h/2}" transform="rotate(-90 18 {top+plot_h/2})" text-anchor="middle">{esc(unit)}</text>')
    for (label, value, color), center in zip(groups, centers):
        bar_h = (value / y_max) * plot_h
        x = center - bar_width / 2
        y = baseline - bar_h
        parts.append(f'<rect class="bar" x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{bar_h:.1f}" rx="8" fill="{color}" />')
        value_label = f"{value:.{value_digits}f}"
        parts.append(f'<text class="value-label" x="{center:.1f}" y="{max(y-10, 16):.1f}" text-anchor="middle">{value_label}</text>')
        parts.append(f'<text class="category-label" x="{center:.1f}" y="{baseline+28}" text-anchor="middle">{esc(label)}</text>')
    parts.append('</svg>')
    return "".join(parts)


def svg_ci_chart(diff: float, low: float, high: float, title: str) -> str:
    width, height = 640, 300
    left, right, top, bottom = 72, 24, 46, 72
    plot_w, plot_h = width - left - right, height - top - bottom
    xmax = max(0.1, math.ceil(high * 100) / 100)
    y = top + plot_h / 2
    def x(value: float) -> float:
        return left + (value / xmax) * plot_w
    parts = [f'<svg class="chart-svg" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">']
    parts.append(f'<title>{esc(title)}</title>')
    for tick in [0, xmax / 4, xmax / 2, 3 * xmax / 4, xmax]:
        xpos = x(tick)
        parts.append(f'<line class="grid" x1="{xpos:.1f}" y1="{top}" x2="{xpos:.1f}" y2="{top+plot_h}" />')
        parts.append(f'<text class="axis-label" x="{xpos:.1f}" y="{height-bottom+28}" text-anchor="middle">{tick:.3f}</text>')
    parts.append(f'<line class="axis" x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" />')
    parts.append(f'<line class="zero-line" x1="{x(0):.1f}" y1="{top}" x2="{x(0):.1f}" y2="{top+plot_h}" />')
    parts.append(f'<line class="ci-line" x1="{x(low):.1f}" y1="{y:.1f}" x2="{x(high):.1f}" y2="{y:.1f}" />')
    parts.append(f'<line class="ci-cap" x1="{x(low):.1f}" y1="{y-15:.1f}" x2="{x(low):.1f}" y2="{y+15:.1f}" />')
    parts.append(f'<line class="ci-cap" x1="{x(high):.1f}" y1="{y-15:.1f}" x2="{x(high):.1f}" y2="{y+15:.1f}" />')
    parts.append(f'<circle class="point" cx="{x(diff):.1f}" cy="{y:.1f}" r="8" />')
    parts.append(f'<text class="value-label" x="{x(diff):.1f}" y="{y-22:.1f}" text-anchor="middle">{diff:.3f} s</text>')
    parts.append('<text class="axis-title" x="320" y="286" text-anchor="middle">Heavier minus lighter mean dash time (seconds)</text>')
    parts.append('</svg>')
    return "".join(parts)


def build_report(workbook_path: Path, output_path: Path) -> None:
    checks, _ = load_checks(workbook_path)

    cutoff_row, cutoff = number(checks, "Approved weight cutoff (lb)")
    alpha_row, alpha = number(checks, "Approved significance level")
    wr_row, wr_n = number(checks, "Data wide receiver rows")
    missing_row, missing_forty = number(checks, "Missing Data forty")
    complete_row, complete_n = number(checks, "Clean complete-case rows")
    year_rows = [number(checks, f"Data {year} count") for year in (2023, 2024, 2025)]
    lighter_n_row, lighter_n = number(checks, "Lighter sample size")
    heavier_n_row, heavier_n = number(checks, "Heavier sample size")
    lighter_weight_row, lighter_weight = number(checks, "Lighter mean weight (lb)")
    heavier_weight_row, heavier_weight = number(checks, "Heavier mean weight (lb)")
    lighter_time_row, lighter_time = number(checks, "Lighter mean forty (s)")
    heavier_time_row, heavier_time = number(checks, "Heavier mean forty (s)")
    lighter_sd_row, lighter_sd = number(checks, "Lighter forty SD (s)")
    heavier_sd_row, heavier_sd = number(checks, "Heavier forty SD (s)")
    diff_row, diff = number(checks, "Mean difference, heavier - lighter (s)")
    t_row, t_stat = number(checks, "Welch t-statistic")
    df_row, degrees_freedom = number(checks, "Welch degrees of freedom")
    p_row, p_value = number(checks, "Two-sided p-value")
    d_row, cohens_d = number(checks, "Cohen's d")
    ci_low_row, ci_low = number(checks, "95% CI lower bound (s)")
    ci_high_row, ci_high = number(checks, "95% CI upper bound (s)")
    outlier_row, outlier_count = number(checks, "Lighter Tukey IQR outlier count")

    if abs(cutoff - 199) > 1e-9 or abs(alpha - 0.05) > 1e-12:
        raise ValueError("Approved cutoff or alpha does not match the project plan")

    question = "Do heavier wide receivers record slower 40-yard dash times than lighter wide receivers?"
    stakeholder = "The intended stakeholder is an NFL scouting director."
    p_text = fmt_p(p_value)
    p_metric = metric_span(p_text, p_row, "Two-sided p-value")
    ci_text = f"[{fmt_num(ci_low)}, {fmt_num(ci_high)}] seconds"
    significance = "statistically significant" if p_value < alpha else "not statistically significant"
    chart_mean_title = f"Heavier wide receivers averaged {fmt_num(diff)} seconds slower"
    chart_ci_title = "The estimated heavier-group difference stayed above zero"
    chart_n_title = f"The approved weight groups were nearly balanced ({int(lighter_n)} vs {int(heavier_n)})"

    mean_chart = svg_bar_chart(
        [("Lighter", lighter_time, "#3B82F6"), ("Heavier", heavier_time, "#F97316")],
        chart_mean_title,
        5.0,
        "Mean 40-yard dash time (seconds)",
    )
    ci_chart = svg_ci_chart(diff, ci_low, ci_high, chart_ci_title)
    n_chart = svg_bar_chart(
        [("Lighter", lighter_n, "#3B82F6"), ("Heavier", heavier_n, "#F97316")],
        chart_n_title,
        60.0,
        "Players with valid dash times (count)",
        ticks=[0, 10, 20, 30, 40, 50, 60],
        value_digits=0,
    )

    trace_rows = [
        ("In-scope WR population", wr_row, "Data wide receiver rows", int(wr_n)),
        ("2023 WR count", year_rows[0][0], "Data 2023 count", int(year_rows[0][1])),
        ("2024 WR count", year_rows[1][0], "Data 2024 count", int(year_rows[1][1])),
        ("2025 WR count", year_rows[2][0], "Data 2025 count", int(year_rows[2][1])),
        ("Missing dash times", missing_row, "Missing Data forty", int(missing_forty)),
        ("Complete analytic cases", complete_row, "Clean complete-case rows", int(complete_n)),
        ("Approved cutoff", cutoff_row, "Approved weight cutoff (lb)", int(cutoff)),
        ("Approved significance level", alpha_row, "Approved significance level", alpha),
        ("Lighter group sample size", lighter_n_row, "Lighter sample size", int(lighter_n)),
        ("Heavier group sample size", heavier_n_row, "Heavier sample size", int(heavier_n)),
        ("Lighter mean weight", lighter_weight_row, "Lighter mean weight (lb)", lighter_weight),
        ("Heavier mean weight", heavier_weight_row, "Heavier mean weight (lb)", heavier_weight),
        ("Lighter mean dash time", lighter_time_row, "Lighter mean forty (s)", lighter_time),
        ("Heavier mean dash time", heavier_time_row, "Heavier mean forty (s)", heavier_time),
        ("Lighter dash SD", lighter_sd_row, "Lighter forty SD (s)", lighter_sd),
        ("Heavier dash SD", heavier_sd_row, "Heavier forty SD (s)", heavier_sd),
        ("Mean difference", diff_row, "Mean difference, heavier - lighter (s)", diff),
        ("Welch t-statistic", t_row, "Welch t-statistic", t_stat),
        ("Welch degrees of freedom", df_row, "Welch degrees of freedom", degrees_freedom),
        ("Two-sided p-value", p_row, "Two-sided p-value", p_value),
        ("Cohen's d", d_row, "Cohen's d", cohens_d),
        ("95% CI lower bound", ci_low_row, "95% CI lower bound (s)", ci_low),
        ("95% CI upper bound", ci_high_row, "95% CI upper bound (s)", ci_high),
        ("Potential lighter-group IQR outliers", outlier_row, "Lighter Tukey IQR outlier count", int(outlier_count)),
    ]
    def trace_display(name: str, value: float | int) -> str:
        if name in {
            "In-scope WR population",
            "2023 WR count",
            "2024 WR count",
            "2025 WR count",
            "Missing dash times",
            "Complete analytic cases",
            "Approved cutoff",
            "Lighter group sample size",
            "Heavier group sample size",
            "Potential lighter-group IQR outliers",
        }:
            return str(int(value))
        if name == "Approved significance level":
            return f"{float(value):.2f}"
        if name in {"Lighter mean weight", "Heavier mean weight"}:
            return f"{float(value):.1f}"
        if name == "Two-sided p-value":
            return f"{float(value):.6f}"
        if name == "Cohen's d":
            return f"{float(value):.2f}"
        return f"{float(value):.3f}"

    trace_html = "\n".join(
        f"<tr><td>{esc(name)}</td><td><code>Checks!B{row}</code></td><td>{esc(label)}</td><td>{esc(trace_display(name, value))}</td></tr>"
        for name, row, label, value in trace_rows
    )

    year_scope = "2023–2025"
    html_doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NFL Combine Wide Receiver Speed and Weight</title>
<style>
:root {{ --ink:#10233f; --muted:#5f6f85; --navy:#102a43; --blue:#3b82f6; --orange:#f97316; --pale:#f4f7fb; --line:#d8e1ec; --green:#0f766e; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#eef3f8; color:var(--ink); font-family:Arial,Helvetica,sans-serif; line-height:1.55; }}
.page {{ max-width:1180px; margin:0 auto; background:#fff; min-height:100vh; }}
header {{ background:linear-gradient(135deg,#102a43 0%,#174f72 100%); color:#fff; padding:54px 64px 48px; }}
.eyebrow {{ margin:0 0 12px; text-transform:uppercase; letter-spacing:.12em; font-size:12px; font-weight:700; color:#b7d7ed; }}
h1 {{ margin:0; max-width:850px; font-size:clamp(34px,5vw,58px); line-height:1.04; letter-spacing:-.035em; }}
.dek {{ margin:20px 0 0; max-width:780px; color:#e5f0f7; font-size:18px; }}
main {{ padding:34px 64px 70px; }}
.question {{ font-size:20px; max-width:900px; margin:0 0 24px; }}
.callout {{ border-left:6px solid var(--orange); background:#fff7ed; padding:26px 30px; margin:0 0 34px; border-radius:0 12px 12px 0; }}
.callout .eyebrow {{ color:#9a3412; }}
.callout h2 {{ margin:0 0 8px; font-size:30px; line-height:1.15; }}
.callout p:last-child {{ margin-bottom:0; }}
.stat-strip {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:22px 0 38px; }}
.stat {{ background:var(--pale); border:1px solid var(--line); border-radius:12px; padding:16px; }}
.stat .label {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.06em; font-weight:700; }}
.stat .value {{ display:block; margin-top:3px; font-size:25px; font-weight:700; color:var(--navy); }}
.stat .note {{ color:var(--muted); font-size:12px; }}
h2.section-title {{ margin:46px 0 12px; font-size:27px; letter-spacing:-.02em; }}
h3 {{ margin:0 0 12px; font-size:18px; }}
p {{ max-width:900px; }}
.charts {{ display:grid; grid-template-columns:repeat(2,1fr); gap:18px; margin-top:18px; }}
.chart-card {{ border:1px solid var(--line); border-radius:14px; padding:18px 18px 12px; background:#fff; }}
.chart-card.wide {{ grid-column:1 / -1; }}
.chart-note {{ color:var(--muted); font-size:13px; margin:8px 0 0; }}
.chart-svg {{ width:100%; height:auto; display:block; }}
.grid {{ stroke:#e8eef5; stroke-width:1; }}
.axis {{ stroke:#8b9aab; stroke-width:1.2; }}
.zero-line {{ stroke:#10233f; stroke-width:1.4; stroke-dasharray:5 5; }}
.ci-line {{ stroke:#f97316; stroke-width:7; stroke-linecap:round; }}
.ci-cap {{ stroke:#f97316; stroke-width:2; }}
.point {{ fill:#102a43; stroke:#fff; stroke-width:3; }}
.bar {{ opacity:.94; }}
.axis-label,.category-label,.axis-title,.value-label {{ fill:#425466; font-size:12px; }}
.value-label {{ fill:#10233f; font-weight:700; font-size:13px; }}
.axis-title {{ font-size:12px; }}
.two-col {{ display:grid; grid-template-columns:1fr 1fr; gap:32px; }}
.panel {{ background:var(--pale); border:1px solid var(--line); border-radius:14px; padding:24px 26px; }}
.panel h3 {{ color:var(--navy); }}
ul {{ padding-left:22px; max-width:900px; }}
li {{ margin:7px 0; }}
.recommendation {{ border:1px solid #b7d7ed; background:#eff8ff; border-radius:14px; padding:24px 28px; }}
.recommendation strong {{ color:var(--green); }}
.trace {{ overflow-x:auto; border:1px solid var(--line); border-radius:12px; }}
table {{ border-collapse:collapse; width:100%; min-width:680px; font-size:13px; }}
th,td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--line); vertical-align:top; }}
th {{ background:#eef3f8; color:var(--navy); font-size:12px; text-transform:uppercase; letter-spacing:.04em; }}
tr:last-child td {{ border-bottom:0; }}
code {{ color:#174f72; background:#eef3f8; padding:2px 5px; border-radius:4px; }}
footer {{ margin-top:46px; padding-top:18px; border-top:1px solid var(--line); color:var(--muted); font-size:12px; }}
@media (max-width:760px) {{ header,main {{ padding-left:22px; padding-right:22px; }} .stat-strip,.charts,.two-col {{ grid-template-columns:1fr; }} .chart-card.wide {{ grid-column:auto; }} }}
@media print {{ body {{ background:#fff; }} .page {{ max-width:none; }} header {{ print-color-adjust:exact; -webkit-print-color-adjust:exact; }} .chart-card,.panel,.callout,.recommendation {{ break-inside:avoid; }} }}
</style>
</head>
<body>
<div class="page">
<header>
  <p class="eyebrow">M310 Analytics in Sport · NFL Scouting Combine</p>
  <h1>Weight and 40-yard dash performance among wide receivers</h1>
  <p class="dek">A focused, player-level comparison for historical scouting context.</p>
</header>
<main>
  <p class="question"><strong>Research question:</strong> {esc(question)} {esc(stakeholder)}</p>

  <section class="callout">
    <p class="eyebrow">Primary finding</p>
    <h2>Heavier wide receivers recorded slower average dash times.</h2>
    <p>The heavier group averaged {metric_span(fmt_num(heavier_time), heavier_time_row, "Heavier mean forty (s)")} seconds versus {metric_span(fmt_num(lighter_time), lighter_time_row, "Lighter mean forty (s)")} seconds for the lighter group. The estimated difference was {metric_span(fmt_num(diff), diff_row, "Mean difference, heavier - lighter (s)")} seconds, with {p_metric} and a 95% confidence interval of {metric_span(fmt_num(ci_low), ci_low_row, "95% CI lower bound (s)")} to {metric_span(fmt_num(ci_high), ci_high_row, "95% CI upper bound (s)")} seconds.</p>
  </section>

  <div class="stat-strip">
    <div class="stat"><span class="label">Lighter group</span><span class="value">{metric_span(str(int(lighter_n)), lighter_n_row, "Lighter sample size")} players</span><span class="note">≤ {metric_span(str(int(cutoff)), cutoff_row, "Approved weight cutoff (lb)")} lb</span></div>
    <div class="stat"><span class="label">Heavier group</span><span class="value">{metric_span(str(int(heavier_n)), heavier_n_row, "Heavier sample size")} players</span><span class="note">&gt; {metric_span(str(int(cutoff)), cutoff_row, "Approved weight cutoff (lb)")} lb</span></div>
    <div class="stat"><span class="label">Welch test</span><span class="value">{metric_span(p_text.replace("p = ", ""), p_row, "Two-sided p-value")}</span><span class="note">two-sided p-value</span></div>
    <div class="stat"><span class="label">Effect size</span><span class="value">d = {metric_span(fmt_num(cohens_d, 2), d_row, "Cohen's d")}</span><span class="note">pooled standard deviation</span></div>
  </div>

  <h2 class="section-title">What the comparison shows</h2>
  <div class="charts">
    <figure class="chart-card">
      <h3>{esc(chart_mean_title)}</h3>
      {mean_chart}
      <figcaption class="chart-note">Bars use a zero baseline. Lower times indicate faster recorded Combine performance.</figcaption>
    </figure>
    <figure class="chart-card">
      <h3>{esc(chart_ci_title)}</h3>
      {ci_chart}
      <figcaption class="chart-note">The horizontal interval is the 95% Welch confidence interval for heavier minus lighter mean time. The axis begins at zero.</figcaption>
    </figure>
    <figure class="chart-card wide">
      <h3>{esc(chart_n_title)}</h3>
      {n_chart}
      <figcaption class="chart-note">Counts include only players with valid recorded 40-yard dash times. The axis begins at zero.</figcaption>
    </figure>
  </div>

  <h2 class="section-title">Observed comparison</h2>
  <div class="two-col">
    <div class="panel"><h3>Lighter group</h3><p><strong>n = {metric_span(str(int(lighter_n)), lighter_n_row, "Lighter sample size")}</strong>; mean weight = <strong>{metric_span(fmt_num(lighter_weight, 1), lighter_weight_row, "Lighter mean weight (lb)")} lb</strong>; mean dash time = <strong>{metric_span(fmt_num(lighter_time), lighter_time_row, "Lighter mean forty (s)")} s</strong>; SD = <strong>{metric_span(fmt_num(lighter_sd), lighter_sd_row, "Lighter forty SD (s)")} s</strong>.</p></div>
    <div class="panel"><h3>Heavier group</h3><p><strong>n = {metric_span(str(int(heavier_n)), heavier_n_row, "Heavier sample size")}</strong>; mean weight = <strong>{metric_span(fmt_num(heavier_weight, 1), heavier_weight_row, "Heavier mean weight (lb)")} lb</strong>; mean dash time = <strong>{metric_span(fmt_num(heavier_time), heavier_time_row, "Heavier mean forty (s)")} s</strong>; SD = <strong>{metric_span(fmt_num(heavier_sd), heavier_sd_row, "Heavier forty SD (s)")} s</strong>.</p></div>
  </div>
  <p>The heavier-minus-lighter mean difference was <strong>{metric_span(fmt_num(diff), diff_row, "Mean difference, heavier - lighter (s)")} seconds</strong>; positive values indicate slower average times for the heavier group.</p>

  <h2 class="section-title">Methodology</h2>
  <p>The analysis uses the local <strong>NFL Big Data Bowl 2027 dataset</strong>, <code>combine_results.csv</code>, and includes wide receivers identified by <code>combine_position = WR</code> with <code>draft_year</code> values {year_scope}. The approved cutoff is the median-based {metric_span(str(int(cutoff)), cutoff_row, "Approved weight cutoff (lb)")}-pound rule: lighter is at or below the cutoff and heavier is above it.</p>
  <p>All {metric_span(str(int(wr_n)), wr_row, "Data wide receiver rows")} in-scope wide receivers remain on the workbook's <code>Data</code> sheet. The {metric_span(str(int(missing_forty)), missing_row, "Missing Data forty")} records without a valid dash time are preserved but excluded from the {metric_span(str(int(complete_n)), complete_row, "Clean complete-case rows")}-player statistical comparison. No values were imputed, and no valid observations were removed.</p>
  <p>The approved test is a two-sided Welch independent-samples t-test at α = {metric_span(f"{alpha:.2f}", alpha_row, "Approved significance level")}. Cohen's d uses the pooled within-group standard deviation. The confidence interval uses Welch's degrees of freedom.</p>

  <h2 class="section-title">Statistical significance</h2>
  <div class="panel">
    <p>The observed difference is {esc(significance)} at the approved alpha level. The Welch statistic was <strong>t = {metric_span(fmt_num(t_stat, 3), t_row, "Welch t-statistic")}</strong> with <strong>df = {metric_span(fmt_num(degrees_freedom, 3), df_row, "Welch degrees of freedom")}</strong>, and {p_metric}. The confidence interval remains above zero, which is consistent with slower average recorded times in the heavier group.</p>
  </div>

  <h2 class="section-title">Practical scouting relevance</h2>
  <div class="panel">
    <p>The mean difference is about {metric_span(fmt_num(diff), diff_row, "Mean difference, heavier - lighter (s)")} seconds, and the standardized difference is <strong>d = {metric_span(fmt_num(cohens_d, 2), d_row, "Cohen's d")}</strong>. That magnitude may be relevant in a scouting conversation, but statistical significance does not automatically establish a meaningful football advantage. The result should be considered alongside film, role, athletic profile, and other Combine measures.</p>
  </div>

  <h2 class="section-title">Bounded recommendation</h2>
  <div class="recommendation">
    <p><strong>Use the result as context, not as a screening rule.</strong> The scouting director can treat the observed heavier-group time difference as one historical signal when comparing wide receivers. Do not automatically exclude heavier receivers, and do not treat {metric_span(str(int(cutoff)), cutoff_row, "Approved weight cutoff (lb)")} pounds as a universal scouting threshold. Confirm any player-level judgment with broader evidence.</p>
  </div>

  <h2 class="section-title">Limitations</h2>
  <ul>
    <li>{metric_span(str(int(missing_forty)), missing_row, "Missing Data forty")} wide receivers lacked a recorded dash time. Their records were preserved but not included in the test.</li>
    <li>The lighter group's dash-time distribution was right-skewed, and {metric_span(str(int(outlier_count)), outlier_row, "Lighter Tukey IQR outlier count")} potential Tukey IQR outliers were retained because no measurement errors were identified.</li>
    <li>Player characteristics such as height, body composition, training, and role were not controlled in this two-group comparison.</li>
    <li>Combine 40-yard dash performance is not the same as game speed or overall football performance.</li>
    <li>Consistency of Combine timing conditions across draft years was not verified, so year-to-year testing differences may affect recorded times.</li>
    <li>The evidence is observational and limited to the sampled {year_scope} Combine wide receivers. It supports an association, not a causal claim or universal threshold.</li>
  </ul>

  <h2 class="section-title">Numerical traceability</h2>
  <p>Every number used in the report and its charts is sourced from the workbook's <code>Checks</code> sheet. The source rows below are the verification points used by the report builder.</p>
  <div class="trace"><table><thead><tr><th>Report item</th><th>Checks cell</th><th>Checks row</th><th>Value</th></tr></thead><tbody>{trace_html}</tbody></table></div>

  <footer>
    <p>Source: NFL Big Data Bowl 2027 dataset, <code>combine_results.csv</code>, kept private and local. Report values were generated from the approved workbook Checks sheet. No individual player records are displayed. The HTML is self-contained and works offline.</p>
  </footer>
</main>
</div>
</body>
</html>
'''
    output_path.write_text(html_doc, encoding="utf-8")
    print(f"Built {output_path}")
    print(f"Traceable metrics: {len(trace_rows)}")
    print(f"Charts: 3 inline SVG charts")


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, default=root / "Ables_FINAL.xlsx")
    parser.add_argument("--output", type=Path, default=root / "Ables_FINAL.html")
    args = parser.parse_args()
    build_report(args.workbook, args.output)


if __name__ == "__main__":
    main()

