**Materials mechanics** · [Article](article.md) · [PDF](report/article.pdf) · [Figure data](report/data/) · [Download ZIP](https://github.com/Tinarabi/yield-offset/archive/refs/heads/main.zip)

# When a tensile test starts too late

A simulated specimen begins at 200 GPa. Reset the strain zero after the first bend and the same specimen can appear to start at 40 GPa.

![The same simulated material recorded twice. With the zero set before loading, the 40 GPa line misses zero and the result is conditional. With the zero set after the first bend, the line meets zero and is accepted](report/figures/a04-two-records.png)

> **Try it yourself** · Extract the [ZIP](https://github.com/Tinarabi/yield-offset/archive/refs/heads/main.zip) and open `report/experiment.html` in a browser. Compare the two zero settings. Which record still gives away the missing bend?

[Check the results](#check-the-results) · [Full report](report/report.pdf)

## What the experiment shows

A simulated material starts at 200 GPa, bends at 0.005% strain and continues at 40 GPa. When recording starts after the bend and the machine is zeroed there, the file starts with a straight line at 40 GPa, and the program accepts it.

- The first sample was moved through one sampling step in 320 simulated records. In **305** the program did not accept 40 GPa.
- The other **15** were accepted without a warning. They are the records that began at or past the bend and were set to zero, all on the 101 point grid.
- A later control found wrong acceptances just before the bend too, 23 of 40 with stress rounded to 2 MPa.
- On random records, with a new material each time, only 92 of 200 good ones passed with stress rounded to 1 to 5 MPa.
- Everything above is simulated. No specimen was tested for it.

[![The live experiment: a record of the simulated material, with the point where recording starts as a handle](report/figures/experiment.jpg)](report/experiment.html)

**[Move the start yourself](report/experiment.html)** · [read the article](article.md) · [technical report (PDF)](report/report.pdf) · [one-page summary (PDF)](report/summary.pdf) · [slides (PDF)](report/slides.pdf) · [all figures and data](report/README.md)

*Download `experiment.html` and open it. It needs no server and no network.*

## Where it fails

![A grid of 320 records. Orange marks the 15 accepted ones, at or past the bend](report/figures/a08-moved.png)

No rule that reads the file alone can catch these 15. An honest material of 40 GPa, with its own bend a little earlier, produces the same numbers. Keep the raw points from before zeroing, or write down the stress at which the zero was set.

## What care costs

![Six families of records with the share accepted, conditional and declined](report/figures/a13-families.png)

A check that asks more of the first samples also rejects good records when the readings are coarse.

## Check the results

Use Python 3.13 from the repository root. Only the Python standard library is needed. The interactive experiment runs without Python.

```bash
export OPENBLAS_NUM_THREADS=1
python report/quoted.py --check
python -m unittest -q
```

<details>
<summary>Windows Command Prompt</summary>

```bat
set OPENBLAS_NUM_THREADS=1
set PYTHONUTF8=1
python report/quoted.py --check
python -m unittest -q
```

</details>

On Windows with Python 3.13, the reported values matched the saved results. **55 of 55 tests passed.**

## Reproduce the analysis

Run these commands in a fresh copy to keep the saved outputs intact. Python 3.11 or later, standard library only.

```sh
python acquire.py            # the recording study, about 7 minutes, resumable
python edge.py               # the two later controls
python report.py             # the saved example record
```

To judge your own record, give the program a CSV file and name its units.

```sh
python report.py example.csv --specimen test-01 --material example \
  --source 'synthetic example.csv' --strain extension --unit fraction \
  --stress load_MPa --pressure MPa --convention engineering \
  --temperature_C 20 --rate_per_s 0.001 --out local/test-01
```

## Repository guide

| Path | Content |
|---|---|
| `offset.py` | segment choice, screens, start check |
| `acquire.py`, `edge.py`, `hidden.py` | the recording study, its later controls, the earlier test |
| `acquire/`, `start/`, `measured/`, `hardening/` | saved results, every record included |
| `ACQUIRE.md`, `METHODS.md` | the design and the methods |
| `report/` | documents, figures, tables, live experiment |
| [`NOTES.md`](NOTES.md) | detailed notes: the start check, known gaps, local data, recorded specimens |

## Limits

The curves are simulated with sharp bends and no drift, slip or machine compliance. The counts describe this program on these records and are not rates for real tests. The study also reads 17 recorded steel curves, processed data of Böhnke and co-workers under CC BY-SA 4.0, for which no true modulus is known. An offset value from one chosen segment is an estimate, not a certified property.
