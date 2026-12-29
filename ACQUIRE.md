# How the record is taken

## Design, fixed before the study records were made

24 December 2026 UTC. Every curve is simulated from a law with a known first branch. The program and its limits are unchanged. A pilot used 15 records per family from seed 7000000.

**Question.** The start check looks at the first five samples. A testing machine decides where those samples fall, when strain and stress are set to zero and how coarsely both are written down. Does the check still keep a later branch from passing as the first?

**Moving the first sample.** The archived trap has slopes of 200, 40 and 1.5 GPa with knees at 0.005% and 0.3% strain. It is sampled with 101, 201, 401 or 801 points over 0.8% strain. The first sample moves through one sampling step in 40 equal parts. Each record is judged twice, with its original zero and after its first sample has been set to zero. That makes 320 records.

**Rounding.** Six families of 200 records, from seed 7100000 + 10000 × family. A record has 150 to 1000 steps, a main modulus of 60 to 210 GPa and a knee at 0.28 to 0.38% strain. *Complete* records start on that modulus. *Hidden* ones start 2 to 6 times as steep for 1 to 5 steps. Load is rounded to 0.1 to 0.5 MPa (fine) or 1 to 5 MPa (coarse). Coarse strain is rounded to 5 to 50% of a sampling step.

**Scoring.** The law gives the true first modulus. An accepted modulus more than 5% away is wrong. It is silent if no warning about the start came with it.

**Decisions.**

1. No wrong acceptance in the moved records that keep their original zero, nor in the zeroed ones whose first sample still lies on the first branch.
2. At most 5% of hidden records in each family accepted with a wrong modulus.
3. At least 90% of complete records with fine load accepted, none of them wrong.
4. For complete records with coarse load or strain, the share accepted is reported without a target. At most 5% may be wrong.

**Expected failure.** If the first sample falls after the first knee and is then set to zero, the record holds no trace of the first branch. Acceptance of 40 GPa is expected there. Those records are counted separately and never dropped.

## Result

| Samples | Zero | First sample | Records | Accepted, wrong | Conditional | No modulus |
|---|---|---|---:|---:|---:|---:|
| 101 | kept | on the first branch | 25 | 0 | 25 | 0 |
| 101 | reset | on the first branch | 25 | 0 | 25 | 0 |
| 101 | kept | after it | 15 | 0 | 15 | 0 |
| 101 | reset | after it | 15 | 15 | 0 | 0 |
| 201 | either | on the first branch | 80 | 0 | 80 | 0 |
| 401 | either | on the first branch | 80 | 0 | 0 | 80 |
| 801 | either | on the first branch | 80 | 0 | 0 | 80 |

| Family | Accepted | Wrong | Silent | Conditional | No modulus |
|---|---:|---:|---:|---:|---:|
| complete, fine load | 189 | 0 | 0 | 11 | 0 |
| complete, coarse load | 92 | 0 | 0 | 37 | 71 |
| complete, coarse strain | 195 | 2 | 1 | 5 | 0 |
| hidden, fine load | 0 | 0 | 0 | 31 | 169 |
| hidden, coarse load | 0 | 0 | 0 | 24 | 176 |
| hidden, coarse strain | 0 | 0 | 0 | 25 | 175 |

All four decisions were met on these records. The first one holds for the 40 positions of the design and not for every position, see below. Only the 101-sample grid has a step long enough to jump the first branch. The two wrong acceptances are 9.8% and 6.2% too high.

The table by load ratio ([rounding.csv](acquire/rounding.csv)) was made after the results were seen. It describes these records and was not a planned test.

*Load* in the family names means the stress computed from the load.

### Two controls added after the result

Neither was planned. Both were added after a check of the first result. [edge.py](edge.py) computes them.

**Just before the bend.** Records of 101 samples, set to zero at a first sample that still lies on the 200 GPa branch.

| Stress rounding | First sample | Records | Accepted at the wrong slope |
|---|---|---:|---:|
| none | last tenth of the branch | 100 | 19 |
| 0.1 MPa | upper half | 40 | 1 |
| 0.5 MPa | upper half | 40 | 10 |
| 1 MPa | upper half | 40 | 0 |
| 2 MPa | upper half | 40 | 23 |

All of these acceptances are silent. Without rounding they begin where less than 0.0001% strain of the branch is left. That is the allowance of the check, 0.16 MPa over the first step, divided by the difference of the two slopes, 160 GPa. The design moved the first sample in steps of 0.0002% and missed this stretch. With rounding the result depends on how the readings fall. [Every record](acquire/left_over.csv).

**Sampling speed.** 60 complete records from seed 7300000, stress rounded to 3 MPa.

| Steps recorded | Steps used | Accepted | Wrong |
|---:|---:|---:|---:|
| 100 | 100 | 49 | 1 |
| 200 | 200 | 45 | 0 |
| 400 | 400 | 23 | 0 |
| 800 | 800 | 1 | 0 |
| 800 | 200 | 45 | 0 |

[Every record](acquire/speed.csv).
