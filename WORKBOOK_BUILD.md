# Workbook build guide

## Purpose

`run_tests.py` reproducibly calculates the approved Welch comparison and non-destructive assumption diagnostics from the unchanged local `combine_results.csv`. `build_workbook.py` imports those results, independently reproduces the core statistics with Excel formulas on `Checks`, and builds `Ables_FINAL.xlsx`. The builder does not create the HTML report.

## Run

From the project folder:

```text
python3 build_workbook.py
```

To run the statistical analysis directly:

```text
python3 run_tests.py
```

Optional paths are available with `--source` and `--output`.

## Workbook structure

The generated workbook contains exactly four sheets:

- `Data`: all 107 in-scope wide receivers and the relevant source columns.
- `Clean`: the 97 complete cases with formula-driven lighter/heavier group assignments.
- `Decision_Log`: approved decisions, actual profile findings, statistical method and results, assumption diagnostics, source-column documentation, and blank future-review placeholders.
- `Checks`: formula-based validation for row counts, IDs, missing values, group assignments, group counts, and the core statistical results, plus blank areas for independent Excel checks and eventual report-number verification.

The source CSV and generated workbook are excluded from Git by `.gitignore`. Competition data remains local and private.

## Skills availability

No `.agents/skills/` directory or course skill files were present in the repository, so no course skills were available to preserve and no replacements were invented. This build used the installed spreadsheet workflow and the bundled Python runtime with `xlsxwriter` for reproducible workbook generation.

