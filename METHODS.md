# Elastic choice and the crossing

The fixture samples engineering strain every 0.00005 through 0.008. Stress in MPa follows the smaller of 200000ε and 400 + 10000(ε − 0.002), plus a slack term −20(1 − exp(−ε/0.0002)) and deterministic ripple 2 cos(1.7i) at zero-based index i. There is one synthetic specimen.

Each log entry gives original CSV record or worksheet row, fractional strain, MPa and decision. Retain the first continuous loading branch. Stop before missing or nonfinite values, nonincreasing strain, skipped sheet rows, steps over five median positive increments, absolute strains above 2 or absolute stresses above 100000 MPa. Inspect the first break before proceeding. A first-five-point slope below 80% of the early stiffness reference flags possible slack. These heuristics assume increasing tensile strain and metal-like scales.

Fit ordinary least squares σ = Eε + b on each inclusive interval with five or more samples and positive E. Count residual sign runs to expose correlated structure. Rank by residual RMS divided by E times the nominal strain width of the window, plus absolute fractional change in E after removing both endpoints. Ties use grid order. The score ignores downstream yield. A straight hardening branch can still win, so set the grid using independent knowledge of elasticity. Machine compliance adds extension and can reduce apparent E. Slack can bias b.

For each adjacent pair after fitting, evaluate d = σ − E(ε − δ) − b. When d changes from positive to nonpositive, interpolate both coordinates at fraction d₀/(d₀ − d₁). Require strain at least the larger of δ and the fit endpoint. Keep the first crossing and count alternatives. Exclude absent or multiple crossings from the range. On the fixture the original score-only interval spans 0.03–0.20%, giving 35 samples, E = 198.458 GPa, b = −17.663 MPa, residual RMS = 1.563 MPa, 19 runs and a −0.027% trim change. Rows 84 and 85 bracket the 401.293 MPa estimate. All 81 windows have one crossing. Their range describes sensitivity to window choice alone.

For a continuous bilinear law with yield strain εy and hardening slope h, equating the post-yield line to the offset gives (E − h)(ε − εy) = Eδ. The intercept cancels. Tests recover the exact 421.05263158 MPa benchmark within 1e−8 MPa, allowing floating-point roundoff on linear segments. A short trace loses the crossing. An inserted stress rebound creates a second one.

## Is the first branch in the record?

The stiffness screen below fits five rows at a time. If the first elastic branch is shorter than that, every five-row fit can begin after it, and a later straight branch then looks like the first. The start check compares the first five samples with the chosen segment. It can only downgrade `accepted` to `conditional`. It never moves the window. No threshold is a modulus.

Let E and b be the segment's slope and intercept, s the sample noise in MPa, taken as the scaled median distance of each fitted sample from the chord of its neighbours, and L the strain span of the first five samples.

| Finding | Condition | Reason |
|---|---|---|
| steeper start | an early sample gains more than 0.05 E Δε + 3√2 s over the segment, or the segment extended to zero strain starts above 0.05 E L plus three standard errors | 5% is the modulus error allowed here. At 200 GPa and 0.01% strain it is 1 MPa |
| unseen start | the first sample carries more than 0.05 E L + 3 s, unless it lies within one step of zero strain on the segment. A declared preload also counts | load that arrived before the record may have come from another branch |
| start not testable | the noise allowance over the first five samples exceeds E L | a branch twice as steep could not be seen |
| softer start | an early sample falls short by the same allowance | visible, so it warns without changing the decision. Reading it as slack is an assumption |

A conditional result gives two things. The first is the segment's own offset stress, valid if the segment is the first branch. The second is a stress range for every first modulus from the steepest early slope the samples support up to a vertical line, valid if the first sample lies on the first branch and stress rises with strain. For the figure's curve the range is 84.00–128.15 MPa. The law's own 0.2% offset stress is 110 MPa. The segment alone would give 131.12 MPa.

**Frozen test.** The rule, 16 groups of 200 simulated laws, seed 9102611 and the targets were fixed before this run. First moduli run from 30 to 250 GPa, sampling steps from 0.002% to 0.01% strain, with a random sampling phase. Development used other seeds. Wrong means a modulus error above 5% against the first branch, or against the stiff branch after a softer start.

| Group | Accepted before (wrong) | Accepted now (wrong) | Conditional | Abstained |
|---|---:|---:|---:|---:|
| resolved: bilinear, first knee after 20 or more steps | 200 (0) | 200 (0) | 0 | 0 |
| resolved, two knees: trilinear, first knee after 20 or more steps | 200 (0) | 200 (0) | 0 | 0 |
| resolved, noise: bilinear with 0.5 to 3 MPa Gaussian noise | 115 (1) | 114 (1) | 1 | 85 |
| under 1 step: first knee at 0.1 to 1 step, 2 to 8 times as steep | 200 (200) | 1 (1) | 199 | 0 |
| straddle: first knee 0.01 step before, on or after a sample | 53 (53) | 0 (0) | 53 | 147 |
| 1 to 5 steps: first knee at 1 to 5 steps, 2 to 8 times as steep | 51 (51) | 0 (0) | 51 | 149 |
| 5 to 12 steps: first knee at 5 to 12 steps, 2 to 8 times as steep | 0 (0) | 0 (0) | 0 | 200 |
| mild: first knee at 0.1 to 12 steps, 1.05 to 1.4 times as steep | 175 (173) | 11 (11) | 164 | 25 |
| under 1 step, noise: as under 1 step, with 0.5 to 3 MPa Gaussian noise | 33 (33) | 11 (11) | 22 | 167 |
| 1 to 5 steps, noise: as 1 to 5 steps, with 0.5 to 3 MPa Gaussian noise | 11 (11) | 0 (0) | 11 | 189 |
| late start: first samples dropped, original zero kept | 200 (200) | 0 (0) | 200 | 0 |
| rezeroed: first samples dropped, then strain and stress set to zero | 200 (200) | 200 (200) | 0 | 0 |
| under load: zero strain set after 2 to 40 MPa on the first branch | 29 (29) | 0 (0) | 29 | 171 |
| under load, resolved: the same missing load, then 20 or more steps of that branch | 200 (0) | 0 (0) | 200 | 0 |
| softer start: first 1 to 8 steps at 0.2 to 0.8 of the modulus | 200 (0) | 200 (0) | 0 | 0 |
| gradual: Ramberg-Osgood curve, exponent 5 to 20 | 195 (5) | 181 (0) | 14 | 5 |

- At least 90% acceptance and at most 5% error were required in the first two groups. Both reached 200 of 200, with errors at rounding level. Shifting the samples by half a step gave the same counts.
- An accepted result still needs a start that can be tested. Among hidden branches under one step with noise, 11 of 200 were accepted, with modulus errors up to 73%. In the mild group, 11 of 200 were accepted, with errors up to 27%. Their extra load is below the allowance.
- Records that begin late or under load were never accepted in this grid, even in the group `under load, resolved`, where the segment really is the first branch. That is the cost: 200 of 200 correct moduli became conditional.
- The conditional range held the law's offset stress in 943 of 944 conditional curves of this grid.
- In 100 pairs, two laws agree at every sample and differ between the first two. In another 100, one law loses a steep branch before the record is set to zero. Samples in a pair differ by less than 10⁻¹² MPa. All 200 pairs got the same decision and label. All were accepted, so the steeper law of each pair is wrongly accepted. Only finer sampling or knowledge of the unloaded state can separate them.

These shares describe the simulated groups. They do not say how common a hidden branch is in real tests. The reference offset comes from intersecting the law's straight pieces, without samples or a fit. The `gradual` group uses a Ramberg–Osgood curve, whose offset stress is an input.

**Outside the frozen groups.** An automated review made these two checks after the frozen run. Neither changed the rule, and criterion 9 of the frozen protocol, no accepted estimate with percent and fraction swapped, is therefore only met in a limited sense.

- *Very short first branch.* 150 noiseless curves had a first knee at 0.005 to 0.1 sampling step, 2 to 8 times as steep as the next branch (5 to 120 GPa), with steps of 0.002% to 0.01% strain. 119 were accepted, all with the wrong modulus, by up to 87.5%, and without any warning. The other 31 were conditional. A half-step shift gave the same counts. `test_very_short_first_branch` regenerates them.
- *Percent read as fraction.* The law has 200 GPa to 0.2% strain, then 2 GPa, recorded to 0.4%. Read as fraction, its modulus is 100 times too small, 2 GPa, which is above the 1 GPa unit warning. At true strain steps of 8×10⁻⁶ and 1×10⁻⁵ nothing was accepted. At 1, 2, 4, 5 and 6×10⁻⁶ the noiseless record was accepted each time. With 0.05 MPa noise, 12 to 18 of 20 draws were accepted at each of these steps. With 0.2 MPa, 8 to 11 of 20 at 2 to 6×10⁻⁶ and none at 1×10⁻⁶. At 0.5 and 1 MPa, the first check accepted none of 20 draws per step and noise level. A repeat with seed 991224 used 40 draws per level at each of four steps (2, 4, 5 and 6×10⁻⁶). At 0.5 MPa it accepted two at 4×10⁻⁶ and three at 5×10⁻⁶. At 1 MPa it accepted two at 5×10⁻⁶. Those seven of 320 records gave apparent moduli of 1.88 to 2.65 GPa. None of the accepted results carried a unit warning. The test in the frozen run used one coarser record and did not see this.

**Measured specimens.** The same 17 curves were judged again. No specimen was dropped and none has a known true modulus.

| Ratio | Accepted before | Accepted now | Conditional | Ambiguous | Insufficient |
|---|---:|---:|---:|---:|---:|
| 0.6 | 11 | 7 | 4 | 3 | 3 |
| 0.7 | 7 | 5 | 2 | 7 | 3 |
| 0.8 | 4 | 4 | 0 | 10 | 3 |

At 0.7, TS08-2 starts at 38.3 MPa and TS13-3 at 22.2 MPa. Both became conditional. At 0.6, TS05-2 and TS13-2 did too. Each fit uses only five or six rows, so the noise estimate is rough and can hide a real load. TS05-1 starts at 16.0 MPa and stays accepted because its allowance is 23.4 MPa. TS13-1 starts at 20.42 MPa and stays accepted, with a softer-start warning, because its allowance is 25.6 MPa. TS12-3 has an allowance of 37.2 MPa. Without the noise term, TS05-1 and TS13-1 would also be held at 0.7, leaving three. This last count was made after seeing the results and is not part of the rule.

## Screening before assignment

A smooth, stable line can describe plastic hardening. The stress fit measures residuals within a window. A separate screen asks whether that line is consistent with the earlier branch. This is a conservative heuristic for a rising tensile curve with a resolvable loss of stiffness. There is no material-independent modulus cutoff.

1. Fit consecutive five-sample lines on the retained branch. Smooth slopes with the median of three adjacent estimates. Track the highest smoothed positive slope before the first fall below 70% of that running peak. Use the first row in the central five-sample window at that fall as a conservative eligibility limit. A 30% decline exceeds the allowed 20% slope disagreement. It is an operational screen, with no claim that the flagged row is the true yield point.
2. Require the last observed fit row at or before that limit, and slope within 20% of the running peak. With no resolved loss, abstain. Require five samples, a positive slope and a measured span covering at least 60% of the nominal interval and at least three median within-window increments. These criteria discourage inferring a slope from a narrow cluster.
3. Reject an endpoint trim changing the slope by more than 12% or RMS residual greater than 5% of E times the observed span. These exploratory limits penalize fits dominated by a few points or large deviations. Choose the lowest score among survivors before checking the intersection. No fallback search uses the desired yield.
4. Save the original grid rank as `score_only` and the screened choice as `proposal`. Set `auto` only for `accepted` with a unique crossing. Otherwise report `no_crossing`, `multiple_crossings`, `ambiguous` (fits exist, none eligible) or `insufficient` (no numerical fit). The report preserves all row decisions. Exported selections include the chosen fit and its reasons, including when a diagnostic window fails.

On the metal fixture, 44/81 windows pass. Screened index 39 uses 0.03–0.18%, gives E = 198.034 GPa and crosses rows 84–85 at 401.192 MPa. The screen places the early limit at row 40. Index 48, the old score winner, extends to row 42.

## Constructed counterexample

Use ε = 0 to 0.01 in 201 equal samples numbered from zero. Below 0.001 use σ = 200000ε + sin(20000ε) MPa. From 0.001 onward use σ = 200 + 3000(ε−0.001) MPa. Vary lower bounds from 0 to 0.0012 and upper bounds from 0.0015 to 0.0025. The early limit at row 18 is below every grid upper bound. The score-only fit is 3 GPa, gives no crossing and was previously returned without a warning. Numerically tied windows can swap order. With NumPy scalars the interval was 0.105–0.2125% and with Python floats it was 0.105–0.25%. Both are rejected.

The off-grid reference 0.005–0.09% yields an independently specified early comparison. Equating the offset to σ = 197 + 3000ε gives ε* = (197 − b + Eδ)/(E − 3000). Its interpolated stress is 206.095583 MPa. The original noisy elastic samples make this a conditional estimate. The explicit test tolerance is 10⁻⁸ MPa on that linear crossing.

The [perturbation script](challenges.py) also checks an earlier 1 GPa hardening slope, later 45 GPa hardening, an exponential toe, sparse samples and reversal followed by resumed loading. A deterministic cosine ripple perturbs both branches in the noisy cases. Ratios 0.6, 0.7 and 0.8 retain the same decisions on these synthetic examples. The earlier case and reversal abstain. The sparse case lacks continuous data. The later case and toe retain early fits. A continuous straight line on its own cannot establish which deformation regime was sampled. Oversampling an initial noise excursion or missing the elastic region can defeat the reference.

## Measured curves

[Böhnke, Schlichter, Meschut, Bobbert, Gerritzen and Kupfer](https://doi.org/10.5281/zenodo.21390267), processed data [2026-08-18 release](https://doi.org/10.5281/zenodo.21993433), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The study reads the unmodified ZIP in memory after checking SHA-256. It extracts paired columns in each workbook, converts engineering strain from percent to fraction and retains MPa, worksheet rows and specimen labels. The measured plot zooms to the first 1% strain when all crossings fit. The full row record remains available.

Use HCT590X, 1.5 mm sheet, SEP 1230 geometry, 0° orientation. Lock the bounds at index 31 and require at least five samples and one admissible crossing. TS05 specimens 3–5 have small reversals at very low initial stress, so the strict loading branch ends too soon. TS11-3 and TS13-2 lack five points in the locked window. These exclusions could bias the contrast. The secondary analysis beginning at the first sample at or above 20 MPa also retained 12 of 17 and moved the 150 °C difference by −0.12 MPa. The slower series includes substantial stress at zero reported strain. An intercept absorbs an offset, yet cannot establish correct zeroing or remove machine compliance.

In TS05 block one, fitting worksheet rows 6–11 gives E = 165522.028 MPa, b = 16.50492 MPa. D15 and D16 read 367.024733 and 383.605933 MPa. E15 and E16 give 0.370795% and 0.442125%. Subtraction of the 0.2% offset line yields +67.816465 and −33.669197 MPa. The fraction along that segment is 67.816465 / (67.816465 + 33.669197), giving **378.104903 MPa**. The unfiltered windows with one crossing span 375.10–389.22 MPa on this specimen.

| Series | °C | Nominal s⁻¹ | Included | Mean difference from TS05 (MPa) | 95% resampling limits (MPa) |
|---|---:|---:|---:|---:|---:|
| TS05 | 23 | 0.01 | 2/5 | Reference | — |
| TS08 | 23 | 0.001 | 3/3 | +15.98 | +13.53 to +18.43 |
| TS11 | 100 | 0.01 | 2/3 | −3.98 | −6.87 to −1.09 |
| TS12 | 150 | 0.01 | 3/3 | −23.94 | −26.51 to −21.38 |
| TS13 | 200 | 0.01 | 2/3 | −24.12 | −26.92 to −21.32 |

Resample whole accepted specimens independently within each group 4,000 times, seed 609. With only two eligible reference specimens these percentile limits describe a small empirical distribution. They omit window selection, common test-frame errors and missing specimens. Treat temperature and nominal rate effects as exploratory.


## Automatic eligibility in the measured sample

The [decision flow](measured/flow.json) includes the loading rows and first break, stiffness limit, fitted and eligible counts, candidate and guarded fit rows, bracket, locked-window rows and reasons. Five specimens lack a locked crossing. The other twelve stay in the historical replicate comparison regardless of their new screen outcomes. The new screen rejects 11 of those twelve locked windows. Only TS12-1 passes. For instance, TS05-1 has six eligible windows. The guarded choice fits rows 4–9 and crosses rows 15–16 at 376.335 MPa. The locked fit extends to row 11, beyond the screen's row 9 limit. TS11-3 lacks five samples in the locked interval yet another window passes. A manual selection is a sensitivity test whose scientific rationale must be supplied separately.

The counts in this table are from the earlier rule, without the start check.

| First-loss ratio | Automatic estimates, strict | Automatic estimates, 20 MPa start |
| --- | ---: | ---: |
| 0.6 | 11/17 | 11/17 |
| 0.7 | 7/17 | 6/17 |
| 0.8 | 4/17 | 1/17 |

The ratio is the retained fraction of peak stiffness. A larger fraction causes earlier rejection. At 0.7, seven strict fits are ambiguous and three are insufficient. Changing the ratio and starting row shifts eligibility substantially. This uncertainty is outside the replicate bootstrap. The rule also has known blind spots. Hardening that keeps more than about 70% of the first stiffness looks elastic to it. With no early samples a single hardening branch can pass. The five-sample slopes get noisy when samples are dense, so good curves can be rejected. In a separate check, 40 of 40 curves with 1 MPa noise and 0.001% spacing were rejected, against 1 of 40 at 0.002%. Neither the old nor the revised rule can validate itself by agreement with a preferred modulus or yield.
