# Wide Receiver Weight and 40-Yard Dash Speed

Do heavier wide receivers record slower 40-yard dash times than lighter wide receivers? This project is intended for an NFL scouting director.

## Findings

The heavier group averaged 4.497 seconds in the 40-yard dash, compared with 4.448 seconds for the lighter group. The estimated mean difference was 0.049 seconds, with a two-sided p-value of 0.005493 and a 95% confidence interval from 0.015 to 0.084 seconds.

The comparison included 49 lighter and 48 heavier wide receivers with valid dash times, and Cohen's d was 0.58. These results describe an association in the sampled Combine players; they do not establish causation or make 199 pounds a universal scouting threshold.

![Average 40-yard dash times by weight group](images/average-dash-time-by-weight-group.png)

## Full report

- [Read the published HTML report](https://torables18.github.io/wide-receiver-weight-speed/Ables_FINAL.html)
- [Open the published Kaggle notebook](https://www.kaggle.com/code/toroobey/wide-receiver-weight-and-40-yard-dash-speed-m310)

## Private reproduction

The analysis uses the NFL Big Data Bowl 2027 competition data, specifically `combine_results.csv`. Readers must obtain the data through the [Kaggle competition data page](https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data) using an authorized Kaggle account. The competition data must remain private and must not be committed to GitHub or included in a public repository.

In a Kaggle notebook, place the authorized source file at either:

```text
/kaggle/input/nfl-big-data-bowl-2027/combine_results.csv
/kaggle/input/nfl-big-data-bowl-2027/data/combine_results.csv
```

The adapted scripts also search recursively under `/kaggle/input` for a unique `combine_results.csv`. Place `run_tests.py`, `build_workbook.py`, and, if the report is needed, `build_report.py` in `/kaggle/working`.

Install the required Python packages in a private Kaggle session:

```python
%pip install -q numpy scipy xlsxwriter openpyxl
```

Run the analysis first:

```python
!python /kaggle/working/run_tests.py
```

Build the workbook privately:

```python
!python /kaggle/working/build_workbook.py \
    --output /kaggle/working/Ables_FINAL.xlsx
```

The builder reads the source from `/kaggle/input` and writes the workbook to `/kaggle/working`. The generated workbook contains player-level records and must remain private; do not commit, publish, or share it through GitHub.

To build the self-contained report from the private workbook:

```python
!python /kaggle/working/build_report.py \
    --workbook /kaggle/working/Ables_FINAL.xlsx \
    --output /kaggle/working/Ables_FINAL.html
```

The public-safe folder intentionally excludes the competition CSV, Excel workbook, ZIP archives, `.git` history, caches, and temporary files.
