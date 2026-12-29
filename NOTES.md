# Notes: the start check, the hardening trap and the recorded curves

Is the straight part of a tensile curve its first elastic branch, or only a later one?

![One simulated material recorded twice. Set to zero after its first bend, the record looks perfectly straight at 40 GPa and is accepted, although the material starts at 200 GPa](figures/lost.svg)

**If the first branch was removed before zeroing, the record cannot show it.** The first sample of an archived trap was moved through one sampling step, in 320 simulated records. In 305 the program did not accept the later slope. In the other 15 the record began after the first branch and was then set to zero, and all 15 were accepted at 40 GPa without a warning. A later control found the same failure when, with 101 samples, less than 0.0001% strain of the first branch is left, and at some rounding steps over a longer stretch. In 600 further records with a start 2 to 6 times as steep, 1 to 5 sampling steps long and rounded readings, none was accepted. The price is that only 92 of 200 good records passed when stress was rounded to 1 to 5 MPa.

[Read the article](article.md) · [lose the first branch yourself](acquire-demo/index.html) · [design and results](ACQUIRE.md) · [moved records](acquire/phases.csv) · [rounded records](acquire/records.csv) · [later controls](ACQUIRE.md#two-controls-added-after-the-result)

```sh
python acquire.py          # about 7 minutes on one slow core, resumable
python edge.py             # two later controls, 30 s
python acquire_page.py     # figures and page, 20 s
```

## The start check

![Simulated stress in MPa against strain up to 0.03 percent. The law rises at 200 GPa and bends inside the first sampling step. The 40 GPa fit passes through every later sample but starts 8 MPa above zero.](start/figure.svg)

A straight segment alone cannot answer that. In a noiseless simulation with slopes of 200, 40 and 1.5 GPa and knees at 0.005% and 0.3% strain, the earlier rule accepted 40 GPa without a warning at 101 and 201 samples. The program now also checks the first five samples. It calls both results **conditional**. At 401 and 801 samples it abstains, as before.

On 1000 new noiseless curves with a steeper first branch of 0.1 to 12 sampling steps, wrong accepted moduli fell from **477 to 12**. On the 800 where that branch is 2 to 8 times as steep, they fell from **304 to 1**. On the 200 where it is only 1.05 to 1.4 times as steep, they fell from 173 to 11. All 400 noiseless curves with a complete start and a first branch of 20 steps or more were still accepted. With 0.5 to 3 MPa noise the check is weaker. Of 400 such hidden branches, 44 were accepted before and 11 still are, all wrong. When the first branch ends before the record is set to zero, no rule can see it. All 200 of those were accepted with the wrong modulus.

Two gaps lie outside those groups. An automated review found both after the frozen run, on simulated curves.

- A first branch of only 0.005 to 0.1 sampling step, 2 to 8 times as steep, was accepted on 119 of 150 noiseless curves. All 119 were wrong, by up to 87.5%, with no warning.
- **Percent strain declared as fraction can pass without a unit warning.** On a 200 GPa law with a knee at 0.2% strain, true strain steps of 6×10⁻⁶ or finer gave an accepted 2 GPa. This happened on every noiseless record down to the finest step tried, 1×10⁻⁶, and often with 0.05 to 0.2 MPa noise. Noiseless records at steps of 8×10⁻⁶ and 1×10⁻⁵ were rejected. At 0.5 and 1 MPa noise the error was rarer. The first 20 draws per step had no acceptances at either level, but a second check accepted 7 of 320 records without a unit warning. Check the declared unit yourself.

Open [the hidden knee](start/knee/index.html), [a clean start](start/clean/index.html) or [the hardening trap](start/hardening/index.html). Each shows the first samples up close, the strain that is not resolved, and whether the window is manual or automatic. The export carries the same fields. [All counts](start/summary.json), [every curve](start/grid.csv) and [the rule and its limits](METHODS.md#is-the-first-branch-in-the-record) are saved.

```sh
python hidden.py
python show.py
```

`hidden.py` took about 8 minutes with one process on slow cores of a Linux ARM64 laptop. An interrupted run resumes.

| Decision | Meaning |
|---|---|
| accepted | A stable segment, and no steeper or missing start was found. A warning remains if the start is softer |
| conditional | A stable segment. Its offset stress holds only if it is the first elastic branch. A second range covers an unknown, steeper first modulus |
| ambiguous, insufficient | No window passes, or none can be fitted |

## The earlier hardening trap

The numerical score selects a **3 GPa** hardening branch and finds no crossing. The automatic screen abstains because every proposed grid interval fails its eligibility checks. A separately specified, earlier fit gives **206.10 MPa** on rows 60–61. The [saved page](hardening/index.html) predates the start check. Choose **Show score winner**, then **Reset** to return to the manual comparison. The grid sliders move only among the 81 preset windows.

## Try it offline

Open [the saved experiment](demo/index.html) locally. Drag both bounds or select a tile, then export the locked selection. Reset restores the automatic choice, or the rejected score winner when there is none. A rejected window is always labelled as rejected. Use the same commands to regenerate the earlier study with Python 3.11+ and its standard library. The example took 0.26 s on a Linux ARM64 laptop with Python 3.14.10.

```sh
python -m venv .venv
.venv/bin/python -m unittest
.venv/bin/python report.py
.venv/bin/python challenges.py
.venv/bin/python report.py --delta .003 --out local/changed
```

| Offset | Score only | Screened automatic | Range over all 81 | Range over 44 screened |
|---|---:|---:|---:|---:|
| 0.2% | 401.29 MPa | 401.19 MPa | 399.58–404.65 MPa | 399.58–403.56 MPa |
| 0.3% | 413.03 MPa | 413.05 MPa | 411.36–414.83 MPa | 411.36–413.26 MPa |

The table uses the [synthetic metal fixture](example.csv). On a different set of six stress tests, [all 18 runs](hardening/cases.json) include automatic decisions, candidate windows, first stiffness changes and warnings. For an optional direct scalar comparison with NumPy 2.5.5 installed, run `python challenges.py --numpy`. The unguarded candidate index can differ under floating-point ties. The manual estimate and decision agree.

These saved files use the earlier rule, `study(..., first=False)`, so they stay reproducible. Your own data always gets the start check.

The [methods and results](METHODS.md) explain the slope fit, the crossing rule and an exact bilinear validation. The [full record](demo/report.json) contains the fit diagnostics and loading decisions. This is exploratory analysis without standards certification.

## Use local data

Supply UTF-8 comma-separated CSV or plain XLSX with a single header row. For XLSX add `--sheet 'Sheet1'` and export formulas as values first. Files are limited to 10 MB and workbooks to 25 MB expanded. Supply fractions or percent and Pa or MPa. Declare the convention for both columns. The program performs no engineering-to-true conversion.

```sh
python report.py example.csv --specimen test-01 --material example \
  --source 'synthetic example.csv' --strain extension --unit fraction \
  --stress load_MPa --pressure MPa --convention engineering \
  --temperature_C 20 --rate_per_s 0.001 --out local/test-01
```

Open `local/test-01/index.html`. Use a separate output directory per run. Capture record version, attribution, processing and terms in `--source`. The report records the input SHA-256. Reports contain specimen metadata and curve values, so keep private files local.

Pass lower and upper search ranges as fractional strain, e.g. `--low 0 .0006 --high .0012 .002`. Use `--manual .00005 .0009` to add an off-grid reference. Its reported status, screening reasons and bracket remain separate from the automatic result. If load was removed before the record was set to zero, declare it with `--preload_MPa 20`. The result is then conditional. Preselect one common zero-based row-major window index for replicate comparisons. Run `python compare.py 48 local/*/report.json` on a directory containing only the intended reports. Group order follows first appearance. Require two temperatures or rates with at least two independent specimens each, matching conventions, material, window and offset. Review flags and verify independence before interpreting the 4,000 within-group specimen bootstrap draws. Few replicates give fragile percentile intervals.

## Measured HCT590X specimens

For a fixed 0.04–0.16% elastic interval, the first reference specimen gave **378.10 MPa**. The old score alone gave 375.75 MPa. The guarded rule gives 376.33 MPa. It also flags the locked interval for extending past the early stiffness limit. The same screen rejects **11 of the 12** locked intervals, so the comparison between temperatures rests on windows that the new rule would not choose. The locked result remains a reproducible historical comparison. See the [original-row check and resampling results](METHODS.md#measured-curves).

Download only `TRR285-processed_data.zip` from [Böhnke et al., version 2](https://zenodo.org/records/21993433). From this directory run

```sh
mkdir -p local
curl -fL --max-filesize 10000000 'https://zenodo.org/records/21993433/files/TRR285-processed_data.zip?download=1' -o local/curves.zip
python measured.py local/curves.zip
python recheck.py local/curves.zip
```

`recheck.py` writes [all 17 decisions before and after the start check](measured/start.json) at three ratios, and one page per specimen under `local/start/`.

Open `local/measured/TS05-1/index.html`. The fourth row and fifth column of tiles selects the locked interval. Inspect `local/measured/comparison.json` for all 17 specimens and the separate `preload` folder for a sensitivity check. [All 17 decisions](measured/flow.json) and the [20 MPa sensitivity](measured/preload.json) regenerate with the same command. Twelve curves qualify for the locked comparison. The guarded automatic analysis accepts seven, flags seven ambiguous and lacks enough data on three. These sets differ. Changing the stiffness-loss ratio from 0.7 to 0.6 or 0.8 changes seven accepted curves to 11 or 4. With the start check, the accepted counts at 0.6, 0.7 and 0.8 are 7, 5 and 4. Four, two and none became conditional. The five accepted at 0.7 are not verified. Three start softer than their segment. The other two have so much scatter that 23 and 37 MPa of missing early load would go unflagged, and one of them, TS05-1, does start at 16 MPa. TS13-1, one of the three softer starts, also stays accepted, with its first sample at 20.42 MPa under a 25.6 MPa allowance. The measurements alone cannot identify the correct elastic interval. The source data and adaptations are subject to [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
