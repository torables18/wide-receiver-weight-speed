---
name: nfl-scout-results
description: Translate verified NFL Scouting Combine wide receiver results into concise, decision-focused reporting for an NFL scouting director using plain language, measurable differences, practical effect sizes, and explicit limitations.
---

# NFL Scout Results

## Origin and adaptation

This skill was recovered on December 7, 2026 from the previous local Lab 5 adaptation at:

`/Users/toriables/Documents/M310_Lab4/.agents/skills/scout-results/SKILL.md`

It preserves that skill's general reporting principles while adapting its NBA-specific outcome, years, positions, and audience to the approved M310 NFL wide receiver project. It was unavailable during earlier project stages and must not be represented as having been used before this recovery and adaptation.

## Purpose and audience

Translate verified NFL Scouting Combine results into a concise report for an NFL scouting director. Focus on recorded 40-yard dash performance, measurable group differences, statistical evidence, practical effect size, and limitations.

Use only results verified in `run_tests.py` and the workbook's `Checks` sheet. Do not invent values, infer unsupported conclusions, or expand a 40-yard dash comparison into a claim about overall player quality or NFL performance.

## Approved analytical boundaries

- Population: wide receivers with `combine_position = WR` and `draft_year` values 2023, 2024, or 2025.
- Outcome: `forty`, recorded 40-yard dash time in seconds. Lower times indicate faster performance.
- Groups: lighter is `combine_weight <= 199`; heavier is `combine_weight > 199`.
- Missing values: preserve all 107 wide receiver records on `Data`; use the 97 valid `forty` cases for statistical reporting. Do not impute.
- Test: two-sided Welch independent-samples t-test with alpha = 0.05.
- Difference: heavier mean minus lighter mean. A positive difference indicates slower times among heavier players.
- Cohen's d: pooled within-group standard deviation.
- Confidence interval: 95% Welch-based interval for the mean difference.
- Outliers: retain valid observations. Disclose the lighter group's right skew and four potential Tukey IQR outliers.

## Reporting rules

1. Lead with a one-sentence conclusion that directly answers the approved research question: “Do heavier wide receivers record slower 40-yard dash times than lighter wide receivers?”
2. Report both group sample sizes, mean weights, mean dash times, standard deviations, and the mean difference in seconds.
3. Explain the p-value once in plain language after stating the observed difference.
4. Report Welch's t-statistic, degrees of freedom, p-value, Cohen's d, and the 95% confidence interval when needed for auditability.
5. Round sprint times and mean differences to three decimals, sample sizes to whole numbers, and Cohen's d to two decimals. Do not round a nonzero p-value to zero; use `p < .001` only when appropriate.
6. Distinguish statistical significance from practical importance. Do not automatically claim that the effect changes scouting decisions.
7. Use association language such as “the heavier group recorded a slower average time.” Do not use causal language such as “causes,” “drives,” or “leads to.”
8. Do not generalize beyond the sampled 2023–2025 Combine wide receivers or claim the data measures game speed, overall athleticism, draft success, or individual scouting value.
9. State that the comparison is player-weighted and limited to players with valid recorded dash times.
10. Disclose the lighter group's right-skewed distribution and potential outliers. State that valid observations were retained.
11. Make every numerical report finding traceable to the workbook's `Checks` sheet. Use `Decision_Log` for method and context, not as the report's numerical source of truth.
12. End with a specific limitation, such as missing measurements, testing-procedure differences, participant selection, draft-year differences, or the absence of game-performance outcomes.

## Recommended report structure

1. **Conclusion.** Answer the research question and state the direction of the observed difference without implying causation.
2. **Observed comparison.** Give each group's sample size, mean dash time, and the difference in seconds. Explain that lower times are faster.
3. **Statistical evidence.** Report the Welch test, p-value, confidence interval, and significance interpretation.
4. **Practical magnitude.** Report pooled-SD Cohen's d and describe its magnitude as context, not as an automatic scouting recommendation.
5. **Assumptions and limitations.** Disclose the lighter-group skew, four potential IQR outliers, missing dash times, player-weighted scope, and limited generalizability.

## Verification checklist

- [ ] The research question and group definitions match the approved project plan.
- [ ] The outcome is `forty`, described as recorded 40-yard dash time in seconds.
- [ ] The year field is `draft_year`, with 2023–2025 included.
- [ ] Only `combine_position = WR` is included.
- [ ] The 199-pound cutoff and heavier-minus-lighter direction are preserved.
- [ ] Missing dash times are excluded from statistical calculations but retained in `Data`.
- [ ] No valid outliers are removed.
- [ ] Sample sizes and descriptive statistics come from verified `Checks` results.
- [ ] Welch's t-statistic, degrees of freedom, p-value, pooled-SD Cohen's d, and Welch confidence interval are reported accurately.
- [ ] Statistical significance is distinguished from practical importance.
- [ ] The report does not claim causation or generalize beyond the sampled players.
- [ ] The lighter group's right skew and potential outliers are disclosed.
- [ ] Every numerical finding is traceable to `Checks`.
- [ ] A specific limitation appears in the final report.

## Attribution

This skill is an NFL adaptation of the previous local `scout-results` skill, which itself documented its origin as an NBA scouting adaptation of the `q-results` skill from TyrealQ's `q-skills` repository. The local source file was preserved in `M310_Lab4`; this NFL adaptation does not claim that the original `q-results` file was recovered.

MIT License

Copyright (c) 2025

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

