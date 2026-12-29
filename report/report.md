# The straight line that lost its beginning

Is the straight part of a tensile curve its first elastic branch, or only a later one? A study on simulated records, with a second look at recorded steel curves.

## Summary

![Drawing of the whole story. A bar whose curve starts very steeply and then bends, a person pressing zero after the bend, and a record that is one straight line from zero. Below, 305 records held back, 15 accepted, and what helps](figures/01-story.svg)

*Figure 1. The whole story. The curves are sketches.*

A tensile test pulls a bar and records stress against strain. The slope of the first straight part is the elastic modulus, and the yield stress is read from it. A program can only look for a straight part in the samples it is given. If a short first piece is missing from them, a later piece looks like the first one.

The study builds that case on purpose. A simulated material starts at 200 GPa, bends at 0.005% strain and continues at 40 GPa. The first sample was moved through one sampling step in 320 records. **In 305 records the program did not accept 40 GPa. In the other 15 it did, without a warning.** Those 15 are the records that began at or past the bend and were then set to zero. All use the 101 point grid.

The failure reaches a little further than that. A control added after the result found wrong acceptances with the first sample still just before the bend. With stress rounded to 2 MPa, 23 of 40 such records passed. Caution also has a price. On random records, with a random material each time, only 92 of 200 good ones were accepted when stress was rounded to 1 to 5 MPa.

No specimen was tested for any of these numbers. They describe this program on simulated curves.

## The question

A testing machine is often zeroed after the specimen has settled in its grips. Whatever the bar did before that moment is subtracted, or never stored. The file that reaches the analysis starts at zero stress and zero strain by construction.

Stress $\sigma$ is force over cross-section, here in MPa. Strain $\varepsilon$ is the change of length over the length, a fraction. In the elastic range the two are proportional and the factor is the modulus $E$. Many metals have no sharp yield point, so a conventional one is used. A line of slope $E$ is shifted along the strain axis by 0.2%, and the *offset yield stress* is read where the curve meets it:

$$
\sigma=E\,(\varepsilon-0.002).
$$

The reading therefore needs the right $E$. The question of this report comes before it. Can a record show that its straight segment is the first one?

## The picture

![Drawing of a road with a short steep start hidden in fog. A car sets its odometer to zero after the bend. The driver draws one straight road](figures/02-idea.svg)

*Figure 2. A road seen only after its first bend.*

A driver who sets the odometer to zero after the first bend can draw the rest of the road exactly. Every later reading fits that drawing. The steep start is not wrong in the drawing. It is absent from it. A stress-strain record that begins late is in the same position.

## The material and the record

The material is invented to mislead. Its curve has three straight pieces: 200 GPa up to 0.005% strain, 40 GPa up to 0.3%, then 1.5 GPa. A record samples it evenly over 0.8% strain. With 101 samples the points are 0.008% apart, so the first piece ends before the second sample.

![Two panels of stress against strain. The whole record looks like a 40 GPa line that yields. The zoom shows a 200 GPa piece shorter than one sampling step](figures/03-law.svg)

*Figure 3. The simulated material and one record of 101 samples. Left, the whole record. Right, the first 0.03% of strain. Only the sample at zero lies on the steep piece. Data: `data/03-law.csv`.*

Figure 4 shows the same material recorded twice. In the first record the zero was set before loading. The sample at zero is there, the next one lies 8 MPa above a 40 GPa line through zero, and the check allows 0.16 MPa. In the second record the first sample falls after the bend and becomes the new zero. Every point shown then lies on one straight line. The full record bends again at higher strain.

![Two panels. Left, the 40 GPa line starts 8 MPa above zero and the result is conditional. Right, the record starts after the bend, was set to zero, and the line meets zero](figures/04-two-records.svg)

*Figure 4. The same material recorded twice on the 101 point grid. Blue: samples. Orange: the segment chosen by the program, carried back to zero strain. Left the first sample is at zero strain, right at 0.0056%. Data: `data/04-two-records.csv`.*

## What the program does

### Choosing a segment

The program fits a least-squares line $\sigma=E\varepsilon+b$ on each of 81 preset strain windows. A window needs five samples or more and a rising slope. Lower bounds run from 0 to 0.08% strain and upper bounds from 0.1 to 0.26%.

A small residual is not enough, because a later hardening branch is also straight. A screen therefore follows the slope of five-sample fits along the curve and marks where it first falls below 70% of its highest value. An eligible window ends before that mark and agrees with the early slope within 20%. It must also span enough strain, not depend on its two end points and have a small residual. Among the eligible windows the one with the smallest score is chosen. The score never looks at the yield stress.

In the material above, the five-sample screen cannot see the first piece at 101 samples. The next five samples lie on the 40 GPa branch.

### The start check

The check asks one question of the first five samples. Do they rise along the chosen line, back to the recorded zero?

![Drawing of the question. A line that misses zero by 8 MPa gives conditional. A line that meets zero gives accepted. Three steps: find a stretch, carry it back, look at five samples](figures/05-check.svg)

*Figure 5. The start check.*

With $s$ the sample noise in MPa, estimated from how far each sample lies from the chord of its neighbours, and $L$ the strain span of the first five samples, the findings are these.

| Finding | When it is raised | Effect |
|:------------------|:---------------------------------------------|:-------------|
| steeper start | an early sample gains more than $0.05E\,\Delta\varepsilon+3\sqrt2\,s$ over the segment, or the segment reaches zero strain above $0.05EL$ plus three standard errors | conditional |
| unseen start | the first sample carries more than $0.05EL+3s$ and does not join zero within one step, or a preload is declared | conditional |
| start not testable | the noise allowance over five samples exceeds $EL$ | conditional |
| softer start | an early sample falls short by the same allowance | warning only |

Here $\Delta\varepsilon$ is the strain since the first sample. The 5% in these limits is the modulus error that the study allows. A *softer* start is visible in the record, so it does not change the answer. Reading it as slack is an assumption.

The program then gives one of four answers. *Accepted* means a stable segment and no steeper or missing start. *Conditional* means a stable segment whose offset stress holds only if it is the first elastic branch. *Ambiguous* and *insufficient* name no modulus: no window passes the screen, or none can be fitted. The check can only turn accepted into conditional. It never moves the window.

A conditional result also carries a second range, for every steeper first modulus up to a vertical line. For the simulated curve with its zero kept at 101 samples this range is 84.00 to 128.15 MPa. The law's own offset stress is 110 MPa. The 40 GPa segment alone would give 131.12 MPa.

## What a lost start does to the reading

The modulus feeds the offset reading. For this material the true slope gives 110 MPa. The record that lost its beginning gives 121 MPa, measured from its own zero in the simulation. The error has two parts that partly cancel: the softer slope moves the crossing outwards along the curve, and the reset removes the stress that was already there.

![Two panels. With the whole record, the 200 GPa offset line crosses at 110 MPa. With the cut record, the 40 GPa offset line crosses far along the curve at 121 MPa](figures/06-offset.svg)

*Figure 6. Offset readings from the two records of Figure 4. Orange: the offset line at the slope each analysis uses. Green ring: the crossing. A value read this way is an estimate from one record and one chosen segment. Data: `data/06-offset.csv`.*

## The test

A testing machine does not know where the pieces of a curve end. Its first sample falls wherever it falls. The test moves the first sample through one sampling step in 40 equal parts, on grids of 101, 201, 401 and 801 points. These counts name the grids. Moving the start drops the last point because it falls beyond 0.8% strain. Each record is judged twice, once with its original zero and once with strain and stress set to zero at its first sample.

![Drawing of the design. One sampling step cut into 40 positions, 25 before the bend and 15 at or past it on the 101 grid. Four sampling rates and two zero settings give 320 records](figures/07-design.svg)

*Figure 7. The design of the test.*

The [design file](../ACQUIRE.md) fixed the following before the study records were made. It was committed together with the results, so the order rests on the statement of the study.

- **No wrong acceptance** in moved records that keep their zero, nor in reset records whose first sample still lies on the first branch. Wrong means a modulus more than 5% from the true one.
- **Random records with a steeper start:** at most 5% of each family accepted with a wrong modulus.
- **Complete random records:** at least 90% accepted when stress is rounded finely, none of them wrong. For coarse rounding the share accepted is reported without a target, and at most 5% may be wrong.
- **An expected failure:** a first sample after the bend, then reset. The record holds no trace of the first branch, so acceptance of 40 GPa is expected. These records are counted apart and never dropped.

A second set of 1200 random records tests rounded readings. It is described with the price of caution below.

## Results

### The moved records

| Grid | Zero | First sample | Records | Accepted, wrong | Conditional | No modulus |
|--------:|:--------|:----------------|--------:|----------:|------------:|-----------:|
| 101 | kept | before the bend | 25 | 0 | 25 | 0 |
| 101 | reset | before the bend | 25 | 0 | 25 | 0 |
| 101 | kept | at or past it | 15 | 0 | 15 | 0 |
| 101 | reset | at or past it | 15 | 15 | 0 | 0 |
| 201 | either | before the bend | 80 | 0 | 80 | 0 |
| 401 | either | before the bend | 80 | 0 | 0 | 80 |
| 801 | either | before the bend | 80 | 0 | 0 | 80 |

Altogether 145 records were conditional, 160 got no modulus and 15 were accepted. On the 101 and 201 grids the start check speaks. On the 401 and 801 grids two or more points lie on the steep piece, the screen sees the slope change, and no window passes. No record that kept its zero was accepted. The first decision of the design was met on these records.

The count of 15 is not a rate. It follows from where the bend was put: for this material 15 of the 40 positions fall at or past it on the 101 grid.

![Grid of 320 small cells in eight rows of 40. Only the row for the 101 grid with reset zero has orange cells, the 15 at or past the bend](figures/08-moved.svg)

*Figure 8. Every moved record. Each cell is one record. Orange: accepted at 40 GPa. Blue: conditional. Grey: no modulus named. Green line: the position of the bend on the 101 grid. Data: `data/08-moved.csv`.*

### Why those 15 cannot be caught

The missing piece leaves no mark. Take the steep material, start its record after the bend and reset it. Now take an honest material of 40 GPa whose own bend comes a little earlier. Both files hold the same numbers.

![Drawing of two materials, one with a steep first piece and one without, that lead to the same record](figures/09-twins.svg)

*Figure 9. Two materials, one record. A rule that reads the record alone must answer both alike.*

The earlier part of the study built 200 pairs of this kind, some hiding the steep piece between two samples and some before the zero. All 200 pairs got the same decision. All were accepted, so the steeper material of each pair was accepted wrongly.

### How much steep piece must be left

A first sample shortly before the bend still lies on the first branch. The check sees it only if the remaining steep strain is large enough. After a reset the second sample rises above the 40 GPa line by the difference of the two slopes, 160 GPa, times the steep strain that was left. The allowance over the first step is 0.16 MPa. So less than 0.0001% of strain goes unseen.

![Two panels. The excess of the second sample over the 40 GPa line falls linearly to zero at the bend. Below the allowance of 0.16 MPa the records are accepted](figures/10-margin.svg)

*Figure 10. What the check has to work with, 101 grid, zero reset, no rounding. Left, the 40 positions of the design. Right, 100 more positions in the last tenth of the steep piece, added after the result. Data: `data/10-margin.csv`.*

The design moved the first sample in steps of 0.0002% of strain and stepped over this stretch. A control that scans the last tenth of the steep piece found 19 of 100 records accepted at the wrong slope, all without a warning.

## Where it fails

### Rounded readings before the bend

A machine stores stress in steps. Records on the 101 grid were made with the stress rounded and then reset, with the first sample in the upper half of the steep piece.

![Five rows of records by first-sample strain. Orange cells show wrong acceptances before the bend. There are 23 of 40 at 2 MPa and none at 1 MPa](figures/11-rounded.svg)

*Figure 11. Wrong acceptances before the bend with rounded stress. Each cell is one record. A control added after the first result. Data: `data/11-rounded.csv`.*

| Stress rounding | First sample | Records | Accepted at the wrong slope |
|---|---|---:|---:|
| none | last tenth of the branch | 100 | 19 |
| 0.1 MPa | upper half | 40 | 1 |
| 0.5 MPa | upper half | 40 | 10 |
| 1 MPa | upper half | 40 | 0 |
| 2 MPa | upper half | 40 | 23 |

The counts do not rise evenly with the rounding step. At 1 MPa there is none and at 2 MPa more than half. What happens depends on how the readings of this one material fall between the steps. None of these acceptances came with a warning.

![Drawing of a magnified bend with a first sample just before it, and of readings stored as steps](figures/12-blind.svg)

*Figure 12. The blind stretch, sketched.*

### A first piece far shorter than one step

The start check compares samples. A piece that begins and ends far inside one step leaves at most a small excess. 150 noiseless curves had a first knee at 0.005 to 0.1 of a sampling step and a first branch 2 to 8 times as steep as the next. The program accepted 119 of them with the later slope, all without a warning, with modulus errors up to 87.5%. The other 31 were conditional. This gap was found by an automated review after the frozen run and is pinned by a test.

![Scatter of modulus error against the length of the steep piece in sampling steps. Orange points, accepted, fill the short side](figures/17-short.svg)

*Figure 13. The 150 curves with a very short first piece. Made for this report from the study's own test curves. Data: `data/17-short.csv`.*

### Percent read as fraction

A wrong unit can pass too. A simulated law with 200 GPa to 0.2% strain, then 2 GPa, was recorded to 0.4% and its percent values were declared as fractions. Its apparent modulus is then 2 GPa, above the program's warning threshold of 1 GPa. At true strain steps of 6×10⁻⁶, 5×10⁻⁶ and 1×10⁻⁶ the noiseless record was accepted with 2 GPa and no unit warning. At 8×10⁻⁶ and 1×10⁻⁵ it was not. The declared unit has to be checked by the person who declares it.

## The price of caution

A strict check also turns good records away. The second set of the design has six families of 200 records, each record with its own random material: a main modulus of 60 to 210 GPa, a knee at 0.28 to 0.38% strain, 150 to 1000 steps. Stress is rounded to 0.1 to 0.5 MPa (fine) or 1 to 5 MPa (coarse). In a third kind the strain is rounded instead, to 5 to 50% of a sampling step. Half of the families add a start 2 to 6 times as steep, 1 to 5 steps long.

These records are not the material of Figures 3 to 12. The price below is a property of this random set.

![Stacked bars for six families of 200 records. Good records with coarse stress are accepted 92 times of 200. No record with a steeper start is accepted](figures/13-families.svg)

*Figure 14. What the program answered. Data: `data/13-families.csv`.*

| 200 records each | Accepted | Accepted and wrong | Conditional | No modulus |
|:----------------------------------|----------:|--------------:|-----------:|-----------:|
| Complete, fine stress | 189 | 0 | 11 | 0 |
| Complete, coarse stress | 92 | 0 | 37 | 71 |
| Complete, coarse strain | 195 | 2 | 5 | 0 |
| Hidden steep start, fine stress | 0 | 0 | 31 | 169 |
| Hidden steep start, coarse stress | 0 | 0 | 24 | 176 |
| Hidden steep start, coarse strain | 0 | 0 | 25 | 175 |

None of the 600 records with a steeper start was accepted: 520 got no modulus and 80 were conditional. The two wrong acceptances are complete records with rounded strain. Their moduli are 6.2% and 9.8% too high, and one came without a warning. The three decisions of the design on these records were met.

### What makes a reading coarse

The loss depends on the size of one rounding step compared with the stress gained from one sample to the next.

![Stacked shares of accepted, conditional and declined records against the ratio of rounding step to stress gained per sample](figures/14-ratio.svg)

*Figure 15. The 400 complete records with rounded stress, grouped by that ratio. The grouping was chosen after the results were seen. Data: `data/14-ratio.csv`.*

Below a ratio of 0.8 the program accepted 265 of 284 good records. Above 2 it accepted none of 47, since most steps of the stored curve are then zero or one unit high. The ratio uses the true modulus, which a user does not know.

Sampling faster raises the ratio, because each sample gains less stress. In a later control, 60 good records were rounded to 3 MPa and sampled at four rates.

![Bars of accepted records out of 60: 49 at 100 steps, 45 at 200, 23 at 400, 1 at 800, and 45 again when every fourth sample of the fastest is used](figures/15-speed.svg)

*Figure 16. A faster recording of the same curves is accepted less often. Data: `data/15-speed.csv`.*

For this program, thinning the 800-step record to every fourth sample restores the 200-step record, sample for sample. Keep the full file all the same. A short steep start may show only there, and that was not tested.

## The earlier test of the check

Before the recording study, the check had been tested on 16 groups of 200 simulated laws, with first moduli from 30 to 250 GPa. The rule, the seed and the targets were fixed in advance according to the study. Wrong means a modulus error above 5%.

![Dot plot of wrong acceptances before and after the start check for ten groups. Most fall close to zero. The reset group stays at 200](figures/16-earlier.svg)

*Figure 17. Wrong moduli accepted by the earlier rule (rings) and with the start check (dots). Data: `data/16-earlier.csv`.*

On 1,000 noiseless curves with a steeper first branch of 0.1 to 12 sampling steps, wrong accepted moduli fell from 477 to 12. With noise of 0.5 to 3 MPa the check is weaker: of 400 hidden branches, 44 were accepted before and 11 still are. A first piece only 1.05 to 1.4 times as steep slips through 11 times in 200. When the start is cut off and the record reset, nothing changes: 200 of 200 were accepted with the wrong modulus.

The cost side showed here too. All 400 noiseless curves with a complete start and a first branch of 20 steps or more stayed accepted. Records that began late or under load were never accepted, even in a group where the segment really was the first branch: 200 correct moduli became conditional. Of 944 conditional curves, 943 had the law's offset stress inside the conditional range.

## On recorded curves

The study also runs on 17 recorded tensile curves of HCT590X steel sheet, from the processed data of Böhnke and co-workers, licence CC BY-SA 4.0 [1]. They have no known true modulus, so nothing here can be called right or wrong.

![Grid of 17 specimens by three stiffness-loss ratios, before and after the start check](figures/18-specimens.svg)

*Figure 18. Recorded specimens. Each column is one specimen. The ratio is the share of the early stiffness below which the screen marks a loss. Data: `data/18-specimens.csv`.*

With the start check the number accepted at ratios 0.6, 0.7 and 0.8 is 7, 5 and 4. Without it, it was 11, 7 and 4. The choice of the ratio moves these counts more than the check does. The five accepted at 0.7 are not verified. Three of them start softer than their segment. The other two have so much scatter that 23 and 37 MPa of missing early load would go unflagged, and one of them, TS05-1, does start at 16 MPa.

## What was checked

| Check | Outcome |
|---|---|
| The design's four decisions on its own records | met |
| Saved tables rebuilt from the saved rows | equal |
| Sample records judged again from a law written out by hand | same decisions |
| The live experiment against the saved table of moved records | all 320 equal |
| Automated tests of the study and of this report | 55, all pass |

The live experiment in [experiment.html](experiment.html) slides the first sample along the material of Figure 3 and shows the answer of the program.

## Limits

- **The curves are simulated.** They have sharp bends and no drift, slip, bedding in or machine compliance. A comparison of modulus methods by the National Physical Laboratory lists such disturbances at the start of real tests [2].
- **The moved records use one material.** It was chosen so that the failure can happen.
- **Rounding is the only disturbance** of the random set. Noise, very short pieces and mildly steeper pieces were tested separately, and some of each pass.
- **Frequencies are not rates.** None of the counts says how often a hidden first branch occurs in real tests.
- **The range and the offset value are estimates.** They are not certified material properties, and nothing here follows a testing standard.

A record from a real machine, with the raw points from before zeroing, would be the next test. A recorded steeper start that the program still accepts would overturn the result on the random records.

## Run it again

```sh
python -m unittest                 # the tests
python acquire.py                  # the recording study, about 7 minutes, resumable
python edge.py                     # the two later controls
python hidden.py                   # the earlier test, about 8 minutes
python report/figures.py           # the charts of this report
python report/quoted.py            # the list of quoted numbers
```

The study needs Python 3.11 or later and its standard library. The charts also need NumPy and Matplotlib.

## Symbols

| Symbol | Meaning |
|---|---|
| $\sigma$ | stress, MPa |
| $\varepsilon$ | strain, a fraction |
| $E$, $b$ | slope and intercept of the fitted segment |
| $s$ | estimated sample noise, MPa |
| $L$ | strain span of the first five samples |
| $\Delta\varepsilon$ | strain since the first sample |

## What to take from it

**Keep the raw points from before zeroing**, or write down the stress at which the zero was set. The program takes a declared preload and then answers conditional. For the material here either habit is enough, apart from a first piece shorter than the blind stretch.

![Drawing of two recordings, one that keeps only the zeroed file and one that keeps the raw points](figures/19-keep.svg)

*Figure 19. What to keep.*

![Closing map with the trap, the check, what held, what failed, the price and what stays open](figures/20-closing.svg)

*Figure 20. The whole study on one page.*

\newpage

## References

1. D. Böhnke, M. Schlichter, G. Meschut, M. Bobbert, D. Gerritzen and M. Kupfer, processed tensile data, Zenodo record 21993433, version 2, CC BY-SA 4.0. <https://zenodo.org/records/21993433>
2. J. Lord, M. Rides and M. Loveday, *TENSTAND WP3 Final Report: Modulus Measurement Methods*, NPL Report DEPC MPE 016, National Physical Laboratory, 2005. <https://www.npl.co.uk/getattachment/2626b8f4-4a4f-4bd5-b5c9-d64c383e1d9e/Modulus-measurement.pdf?lang=en-US>
