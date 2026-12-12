# q-eda review record

Date: December 7, 2026

## Skill recovery and execution

The `q-eda` skill and its complete supporting files were recovered from the previous local Lab 4 project after the earlier M310 project stages. The provided `run_eda.py` script was run after its preview and classification step against the unchanged `combine_results.csv`. Outputs were written to a private temporary directory and were not used to alter the source CSV or approved analytical decisions.

Classification used for this review:

- `nfl_id`: ID
- `draft_year`, `combine_position`: nominal grouping fields
- Measurement fields: continuous, except `bench_reps` as discrete

## Findings

- The source profile is 510 rows by 18 columns with the approved schema.
- Grouped profiling identifies 107 wide receivers and 97 wide receivers with valid `forty` values, matching the approved profile.
- Full-source missingness is substantial for non-target measurements: `three_cone` 64.71%, `short_shuttle` 60.59%, and `bench_reps` 62.35%. These fields are outside the approved test and did not change the methodology.
- Full-source `forty` missingness is 16.86%, while the approved WR-specific profile has 10 missing values out of 107. The WR-specific result remains the relevant one for the project.
- Full-source correlations, including the relationship between weight and `forty`, combine multiple positions and are position-confounded. They are not interpreted as evidence for the WR group comparison.
- The grouped WR descriptive results are consistent with the approved analysis: 97 valid dash times with mean 4.4722 seconds and sample standard deviation 0.0885 seconds before the approved weight split.

## Review outcome

The q-eda review identified no issue requiring a change to the approved cutoff, inclusion criteria, missing-value handling, outlier policy, or Welch test. Its broader full-dataset findings will not be presented as WR-specific results.

## OfficeCLI status

The recovered `officecli-xlsx` skill was not executable because the `officecli` dependency was unavailable. Its uninspected remote installer was not run. The workbook was reviewed structurally with the available local read-only workbook reader instead. No claim of OfficeCLI execution is made.

