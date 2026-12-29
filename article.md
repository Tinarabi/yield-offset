# The straight line that lost its beginning

A technician clamps a strip of metal, waits until the reading stops wandering, and presses the button marked zero. Then the pull begins to be recorded. Stress against strain comes out as a clean straight line that bends over into yield. The slope of that line goes into a report as the elastic modulus of the metal, and nothing about the file suggests that anything is missing.

This article is about one way in which that slope can be wrong while the line stays perfect. The material in it is simulated, and it was invented to mislead. Its curve starts at 200 GPa, bends at 0.005% strain and continues at 40 GPa. A record reset after missing the first piece shows a straight line at 40 GPa. The points lie on it exactly, the fit has no residual, and no check raises a warning.

![The same simulated material recorded twice. With the zero set before loading, the 40 GPa line misses zero by 8 MPa. With the zero set after the bend, the line meets zero](report/figures/a04-two-records.svg)

*One material, recorded twice on the 101 point grid over 0.8% strain. Blue points are samples, the orange line is the segment the program chose. Left, conditional. Right, accepted at 40 GPa. Simulated. Data: [values drawn](report/data/04-two-records.csv).*

## Why the first stretch matters

The modulus is the factor between stress and strain while the metal is still elastic. It matters for itself, because it says how far a part gives under load. It also feeds the next number. Many metals have no sharp yield point, so the yield stress is taken where the curve meets a line of slope $E$ shifted by 0.2% of strain,

$$
\sigma=E\,(\varepsilon-0.002),
$$

with $E$ in MPa and strain $\varepsilon$ as a fraction. A wrong $E$ tilts the line and moves the crossing. For this material the true slope gives 110 MPa. The record that lost its beginning gives 121 MPa. A value read this way is an estimate from one record and one chosen segment, not a material property certified by an independent experiment.

A program that fits this curve looks for a long straight stretch before the metal softens. The obvious guard is a high quality of fit, and it is useless here, because the later stretch is just as straight as the first. So the question comes before the fit: can the record show that its straight stretch is the first one?

![Stress against strain for the first 0.03% of the simulated material, with a short steep piece and samples on the gentler one](report/figures/a03-law.svg)

*The first piece of the material ends before the second sample. Simulated.*

## What the program asks

The [program](offset.py) takes the first five samples and asks whether they follow the chosen line back to the point the machine calls zero strain and zero stress. An earlier version did not ask, and it accepted the 40 GPa piece.

On the left of the figure at the top, the samples do not follow the line. The second sample lies 8 MPa above a 40 GPa line through zero, and the check allows 0.16 MPa. The program answers *conditional*. It reports a segment and says that its slope is the modulus only if no steeper piece came before.

On the right of that figure they do. The first sample fell after the bend and was declared to be zero. Every sample shown after it is consistent with that declaration.

## Moving the first sample

A testing machine does not know where the pieces of a curve end. Its first sample falls wherever it falls. So the first sample was moved through one sampling step in 40 equal parts, on grids of 101, 201, 401 and 801 points. These counts name the grids. Moving the start drops the last point because it falls beyond 0.8% strain. Each record was judged twice, once with its original zero and once after strain and stress were set to zero at its first sample. The [design](ACQUIRE.md) was fixed before the records were made, according to the study, and it named in advance the case that was expected to fail.

![A grid of 320 cells. Only one row has orange cells, at or past the bend](report/figures/a08-moved.svg)

*All 320 records. Each cell is one record. Orange cells were accepted at 40 GPa. Simulated. Data: [values drawn](report/data/08-moved.csv).*

**In 305 of 320 records the program did not accept 40 GPa.** On the 101 and 201 grids these answers were *conditional*. On the 401 and 801 grids, two or more points lie on the steep piece, and it named no modulus.

In the other 15 it accepted 40 GPa without a warning. All use the 101 point grid, begin at or past the bend and are then set to zero. Records that began at or past the bend but kept their zero were held back, because they carry stress that a line from zero cannot explain. At these positions it takes both losses together, the start and the old zero, to deceive the check.

For those 15 files the ambiguity is exact. Some honest material of 40 GPa, with its own bend a little earlier, gives exactly the same file. A rule that sees only the file has to treat both alike.

![Two different materials and the single record that either of them produces](report/figures/a09-twins.svg)

*Two materials, one record. Simulated.*

## Just before the bend

A later control, added after the first result, showed that the danger starts sooner. A first sample just *before* the bend fails too, when too little of the steep piece is left to see. On the 101 grid the check allows 0.16 MPa over the first step, and the steep piece gains 160 GPa more than the later one, so the last 0.0001% strain of it is invisible. A finer scan confirms this limit. The 40 positions of the design had stepped over the gap.

![The excess of the second sample over the 40 GPa line falls to zero at the bend, and records below the allowance are accepted](report/figures/a10-margin.svg)

*How far the second sample rises above the 40 GPa line after the record is set to zero. Below the dashed allowance the record is accepted. Simulated. Data: [values drawn](report/data/10-margin.csv).*

More samples shorten this blind stretch but do not remove it. Rounded readings can make it much longer, or remove it, depending on how they fall. With stress rounded to 2 MPa, 23 of 40 records that began in the second half of the steep piece were accepted at the wrong slope.

Keep the samples from before loading, or note the stress at which the zero was set. For this material either one is enough. With the original zero the program did not accept 40 GPa, and a stress at zeroing that is declared to it (`--preload_MPa`) makes the result conditional. A first branch as short as the blind stretch still passes.

## The price of a coarse reading

A strict check also rejects good records. A second set of 1200 records measured that cost on simulated data, with random materials, random numbers of samples and rounded readings. Stress is computed from the measured load, so a coarse load reading means coarse stress.

| 200 records each | Accepted | Accepted and wrong | Conditional | No modulus |
|:----------------------------------|----------:|--------------:|-----------:|-----------:|
| Complete, fine stress | 189 | 0 | 11 | 0 |
| Complete, coarse stress | 92 | 0 | 37 | 71 |
| Complete, coarse strain | 195 | 2 | 5 | 0 |
| Hidden steep start, fine stress | 0 | 0 | 31 | 169 |
| Hidden steep start, coarse stress | 0 | 0 | 24 | 176 |
| Hidden steep start, coarse strain | 0 | 0 | 25 | 175 |

*Wrong means more than 5% from the true first modulus. Fine stress is rounded to 0.1 to 0.5 MPa, coarse stress to 1 to 5 MPa. Coarse strain is rounded to 5 to 50% of a sampling step. Complete records have no hidden start. Hidden starts are 2 to 6 times as steep and last 1 to 5 sampling steps.*

None of the 600 records with a hidden start was accepted. For 520 of them the program named no modulus, and 80 were conditional. The two wrong acceptances have coarse strain and are 6% and 10% too high. One of them came without a warning.

![Accepted, conditional and declined records in six families of 200](report/figures/a13-families.svg)

*The answers for the six families. Simulated. Data: [values drawn](report/data/13-families.csv).*

The cost shows in the second row. Only 92 of 200 good records with coarse stress were accepted. These are random materials, not the material of the figures above. What matters is the size of one rounding unit compared with the rise in stress between two samples. Below a ratio of 0.8 the program accepted 265 of 284 good records. Above 2 it accepted none of 47, since most steps in the recorded curve are then zero or one unit high. That grouping was chosen after the results were seen.

Sampling faster raises the ratio, because each sample gains less stress. In a control added later, 60 good records were rounded to 3 MPa and sampled at four speeds. The program accepted 49 with 100 steps, 45 with 200, 23 with 400 and 1 with 800. Keeping only every fourth sample of the fastest records brought it back to 45. Here the thinned record is the slower recording, sample for sample, so the extra samples can be set aside for this check. Keep the full record all the same: a short steep start may show only there. That was not tested.

## What this does not show

All curves are simulated, with sharp bends and no drift, slip or machine compliance. Real records begin less cleanly. A comparison of modulus methods by the UK National Physical Laboratory lists bedding in, straightening of the specimen and slack in the load train among the disturbances at the start. It also reports that files with offsets and preloading tended to show more scatter in the modulus [1]. Rounding is the only disturbance in the second set. An earlier part of this project found three more ways through the start check. [Its results](NOTES.md#the-start-check) count hidden pieces far shorter than a sampling step, records with random noise, and first pieces only 1.05 to 1.4 times as steep. Some of each kind were accepted at the wrong slope.

The ratio of 0.8 describes this program and these curves. It uses the true modulus, which a user does not know. It is not a limit from a testing standard.

A steeper start several sampling steps long that is recorded and still accepted would overturn the result of the second set. The best place to look is a record from a real machine with the zeroing step written down.

## Try it

[Open the experiment](report/experiment.html) and slide the start of the recording along the curve. Set the record to zero and watch the verdict. The [smaller page](acquire-demo/index.html) lets you fit your own line through the first few samples and try to do better.

To rebuild the results, run

```sh
python acquire.py
python acquire_page.py
```

[Methods](METHODS.md) describes the segment choice, the screens and the start check. The [technical report](report/report.md) goes through every count.

## References

1. J. Lord, M. Rides and M. Loveday, *TENSTAND WP3 Final Report: Modulus Measurement Methods*, NPL Report DEPC MPE 016 (National Physical Laboratory, 2005). [PDF](https://www.npl.co.uk/getattachment/2626b8f4-4a4f-4bd5-b5c9-d64c383e1d9e/Modulus-measurement.pdf?lang=en-US)
