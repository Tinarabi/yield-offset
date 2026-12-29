# The straight line that lost its beginning

Simulated study. Can a tensile record show that its straight part is the first elastic branch?

**The setting.** A simulated material starts at 200 GPa, bends at 0.005% strain and continues at 40 GPa. The offset yield stress is read with a line of the modulus shifted by 0.2% of strain, so a wrong first slope moves the reading. For this material it is 110 MPa. A record that lost its beginning gives 121 MPa, measured from its own zero.

**The test.** The first sample was moved through one sampling step in 40 positions, at four sampling rates, with the zero kept or reset: 320 records. The design named the expected failure in advance, according to the study.

**The result.** In 305 records the program did not accept 40 GPa. It accepted the other 15 without a warning. All of them began at or past the bend and were set to zero, and all use the 101 point grid. No rule that reads the file alone can separate them from an honest 40 GPa material.

![Grid of 320 records, the 15 accepted ones in orange](figures/a08-moved.svg)

*Each cell is one simulated record. Orange: accepted at 40 GPa. Blue: conditional. Grey: no modulus named.*

**It reaches further.** With stress rounded to 2 MPa, 23 of 40 records that began in the second half of the steep piece were accepted too. A first piece far shorter than a sampling step passed on 119 of 150 noiseless curves.

**The price.** On random records, not this material, 92 of 200 good ones were accepted with stress rounded to 1 to 5 MPa, and 189 of 200 with 0.1 to 0.5 MPa. None of 600 records with a steeper start was accepted.

**What to do.** Keep the raw points from before zeroing, or note the stress at which the zero was set and declare it.

**Limits.** No specimen was tested for these counts. The curves have sharp bends and no drift, slip or compliance.
