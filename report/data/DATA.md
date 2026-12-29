# Data behind the figures

Each file holds the values drawn in the figure with the same number. A calm article figure, named aNN, shares the table or the drawing of report figure NN. All tables are simulated except `18-specimens.csv`, which holds decisions of the program on recorded curves. Strain is in percent and stress in MPa. `report/figures.py` writes all files from the saved results.

| File | One row is | Columns |
|---|---|---|
| `03-law.csv` | one point | kind (`law` or `sample`), strain, stress |
| `04-two-records.csv` | one sample of one record | record, recorded strain and stress, slope (GPa) and intercept of the chosen segment, decision |
| `06-offset.csv` | one sample or one reading | kind (`record` or `reading`), name, strain, stress |
| `08-moved.csv` | one moved record | samples, zero kept or reset, first sample in sampling steps and in strain, whether the first branch is in the record (1 or 0), decision |
| `09-twins.csv` | one point | panel of the article diagram, strain, stress |
| `10-margin.csv` | one reset record of 101 samples | kind (`design` or `later control`), first sample, steep strain left, rise of the second sample above the 40 GPa line, allowance, decision |
| `11-rounded.csv` | one record of the later control | stress rounding (0 is none), first sample, decision, accepted and wrong (1 or 0) |
| `13-families.csv` | one family | records, accepted, accepted and wrong, conditional, without a modulus |
| `14-ratio.csv` | one range of the ratio | bounds of rounding step over stress gained per sample, records and decisions. The upper bound 99 stands for no bound |
| `15-speed.csv` | one sampling rate | steps recorded, steps used, records, accepted, accepted and wrong |
| `16-earlier.csv` | one group of the earlier test | records, wrong moduli accepted without and with the start check |
| `17-short.csv` | one noiseless curve | curve number, length of the steep piece in sampling steps, ratio of the two slopes, decision, error of the fitted modulus in percent |
| `18-specimens.csv` | one specimen at one stiffness-loss ratio | decision of the earlier rule and with the start check, first stress of the record |

**Made for this report.** `04-two-records`, `06-offset` and `09-twins` run the study's program or law on two records of the simulated material. `10-margin` judges the 40 design positions and the 100 unrounded positions of the later control again to get the rise of the second sample. `17-short` judges the 150 curves of `test_very_short_first_branch` and recovers the length of each steep piece from the same random draws. The other tables are copied or summed from the saved results.

`01-story`, `02-idea`, `05-check`, `07-design`, `09-twins`, `12-blind`, `19-keep` and `20-closing` are drawings. Their `.excalidraw` files open at excalidraw.com. The drawn curves in them are sketches and are not data.

The full results of the study are in [`acquire/`](../../acquire/), [`start/`](../../start/) and [`measured/`](../../measured/). The recorded curves come from Böhnke and co-workers, Zenodo record 21993433, CC BY-SA 4.0.
