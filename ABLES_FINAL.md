# Final Project Report: ABLES

## Session record

- Model: GPT-6.2
- Started: December 8, 2026, 4:24 PM ET
- Ended: December 8, 2026, 8:11 PM ET
- Time source: student-reported
- Main questions asked: 5
- File delivery: downloadable file

## The question and its shape

I asked whether heavier wide receivers record slower 40-yard dash times than lighter wide receivers. NFL scouting directors could use this information when deciding which athletic characteristics to prioritize. I chose the two-group problem shape because I wanted to see whether there was a difference between lighter and heavier receivers.

## The data

I chose the NFL Big Data Bowl 2027 `combine_results.csv` because the Combine provides timed measurements relevant to my question. I kept wide receivers from the 2023–2025 draft classes, using draft year, player ID, position, weight and 40-yard dash time. My analysis focused on Combine speed rather than game performance.

## Checking

I used COUNTIFS in the original CSV in Excel to independently verify the lighter-group count. My first formula did not work, so I reworked it and obtained 49, matching Codex's 49. I also completed three local source-to-Data record comparisons; all matched. Individual identifiers and measurements are intentionally omitted from this public-safe copy. The Data sheet retains source measurements without calculating a new per-player metric.

## Directing the agent

I required Codex to obtain my approval before changing or deleting files. I denied permission when I was not ready for its output. I rejected a complicated approach to organizing the data because I wanted it to be understandable. The project used q-eda and the adapted nfl-scout-results skill; officecli-xlsx was recovered but its executable was unavailable. I learned that Codex can take a more complicated route than necessary.

## The page and other AI use

I approved revising the research question to avoid implying causation. Combine speed does not necessarily reflect in-game performance. Other physical characteristics, including height and muscle mass, also deserve consideration. I used ChatGPT to understand the project requirements and help write my final summary.

## AGENTS.md

```
# M310 Analytics in Sport Final Project

Status: Approved project plan

## Project question

Do heavier wide receivers record slower 40-yard dash times than lighter wide receivers?

## Stakeholder

The intended stakeholder is an NFL scouting director.

## Approved analysis plan

- Scope: wide receivers with `draft_year` values 2023, 2024, or 2025.
- Outcome: 40-yard dash time from the `forty` source column.
- Weight variable: `combine_weight`.
- Approved cutoff: 199 pounds, the median weight of the 107 wide receivers, established before hypothesis testing.
- Lighter group: `combine_weight <= 199`.
- Heavier group: `combine_weight > 199`.
- Missing 40-yard dash handling: exclude the 10 wide receivers with missing `forty` values from statistical analysis, while preserving all 107 wide receiver records on the workbook's `Data` sheet.
- Missing-value policy: do not impute missing values.
- Outlier policy: do not remove valid outliers or change source measurements.
- Statistical test: two-sided Welch's independent-samples t-test.
- Significance level: 0.05.
- Mean difference: heavier group mean minus lighter group mean. A positive value indicates slower times among heavier players.
- Cohen's d: calculated using the pooled standard deviation.
- Confidence interval: 95% Welch-based confidence interval for the mean difference.
- Required results: group sample sizes, means, standard deviations, mean difference, t-statistic, degrees of freedom, p-value, Cohen's d, and a 95% confidence interval for the mean difference.
- Interpretation: findings describe an association in the sampled Combine players and must not be presented as causal evidence.

The workbook and analysis have been reviewed and approved. The HTML report may be created for local review after the student's explicit approval. Do not fabricate independent student verification or second-session review entries.

## Exact source columns

The unchanged `combine_results.csv` source has these exact columns, in order:

1. `draft_year`
2. `nfl_id`
3. `combine_position`
4. `combine_height`
5. `combine_weight`
6. `hand_size`
7. `arm_length`
8. `wing_span`
9. `ten_yd_split`
10. `forty`
11. `vertical`
12. `broad_jump`
13. `three_cone`
14. `short_shuttle`
15. `bench_reps`
16. `ngs_athleticism_score`
17. `ngs_college_production_score`
18. `ngs_final_score`

The analysis uses `draft_year` for the year scope. Do not assume that the source contains a separate Combine-year field.

## Approved profiling findings

- The source contains 510 player rows, excluding the header.
- It contains 107 wide receivers: 39 from 2023, 31 from 2024, and 37 from 2025.
- Wide receiver weight has no missing values. The minimum is 154 lb, Q1 is 186 lb, median is 199 lb, mean is 197.17 lb, Q3 is 208 lb, and maximum is 235 lb.
- Ten wide receivers have missing `forty` values. The remaining 97 have valid `forty` values ranging from 4.30 to 4.70 seconds.
- No duplicate `nfl_id` values or obvious nonnumeric/nonpositive weight or `forty` measurements were identified.
- The approved complete-case group counts are 49 lighter and 48 heavier wide receivers.

## Data note

- Source: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data
- File: `combine_results.csv`
- Expected original row count: 510 players.
- Download date: December 7, 2026.
- Competition data must remain private and local. Do not publish or share restricted data with unauthorized recipients, including through GitHub.
- The original CSV is a read-only source artifact for this project. Do not modify it.

## Independent review status

The independent second-session review reproduced all reported statistical results and found no computational errors. The student accepted these review recommendations:

- Use the revised research question above and avoid causal wording.
- Retain the approved 199-pound cutoff and Welch's t-test.
- Retain all valid observations, including the four potential lighter-group IQR outliers, because no measurement errors were identified.
- Disclose the lighter group's right-skewed distribution and potential outliers.
- Use `draft_year` terminology accurately.
- Distinguish builder-level source validations from independently calculated Excel checks.
- State the pooled-standard-deviation Cohen's d convention and Welch confidence-interval method.

## Course skill recovery and use

The course skills were recovered on December 7, 2026 from the previous local Lab 4 folder. They were unavailable during the earlier project stages and must not be described as having been used before recovery.

- `officecli-xlsx` was copied to `.agents/skills/officecli-xlsx/`, but its `officecli` executable was unavailable. Its uninspected remote installer was not executed. The workbook received a read-only structural review with the available local workbook reader as a fallback; this is not represented as OfficeCLI execution, and visual OfficeCLI QA remains unavailable.
- `q-eda` was copied with its references and script to `.agents/skills/q-eda/` and used after the provided preview/classification step. Its review outputs were written to a private temporary directory. The review confirmed the source schema and population counts, while broader full-dataset findings were kept separate from the approved WR analysis.
- The previous `scout-results` skill was copied and adapted to `.agents/skills/nfl-scout-results/` for the approved NFL wide receiver question. It is used for the approved local HTML report and does not authorize publishing the report or restricted data.
- No files in the previous Lab 4 or Lab 5 materials were modified.

## Working rules

1. Preserve the original CSV unchanged. Derived workbook data must be generated separately.
2. Do not drop rows, change source values, impute values, recode values, or remove valid outliers without explicit student approval.
3. The 199-pound cutoff, group definitions, missing-value handling, test, alpha, effect-size convention, and confidence interval convention are approved decisions. Do not change them without explicit approval.
4. Keep all competition data and project artifacts local. Do not publish to GitHub or another external service.
5. The workbook must contain exactly these sheets: `Data`, `Clean`, `Decision_Log`, and `Checks`.
6. The `Data` sheet must preserve all 107 wide receiver records. The `Clean` sheet may contain only the 97 approved complete analytic cases and may add the approved weight-group assignment.
7. Checks must be formula-based for source/profile row counts, unique player IDs, missing values, complete cases, group assignments, and group counts.
8. Reserve clearly labeled blank areas on `Checks` for independent Excel checks and eventual report-number verification. Do not fabricate student verification or second-session review entries.
9. Every numerical finding in the eventual HTML report must be traceable to a specific calculation or displayed result on the workbook's `Checks` sheet. Use `Checks` as the numerical source of truth; use `Decision_Log` for method and context.
10. Create the HTML report only after the student's explicit approval. Do not publish it, describe the association as causal, or generalize beyond the sampled Combine players.
11. Distinguish builder-level source validations, Excel-formula checks, q-eda exploratory findings, and any future report verification. Do not present q-eda full-dataset correlations or missingness as WR-specific results.

## Validation rules

Before analysis, the workbook builder and `Checks` sheet must validate:

- The source row count is 510, excluding the header.
- The exact source columns are present and unchanged.
- `draft_year` is restricted to 2023–2025 for this project, and `combine_position` equals `WR` for the included population.
- `nfl_id` is present and unique in the 107-row `Data` population.
- `combine_weight` is numeric and nonmissing for all 107 included wide receivers.
- `forty` has 10 missing values in `Data` and 97 valid values in `Clean`.
- No missing values are present in the complete-case weight or `forty` fields.
- Every `Clean` group assignment follows the approved rule: weight less than or equal to 199 is `Lighter`; weight greater than 199 is `Heavier`.
- `Clean` contains 97 rows, with 49 `Lighter` and 48 `Heavier` cases.
- No valid measurement is removed as an outlier, and no source measurement is changed.
- Builder-level checks must be identified separately from Excel-formula checks. Source row counts and exact source-column validation are performed by the builder; workbook formulas independently validate the populated workbook and statistical results.

```
