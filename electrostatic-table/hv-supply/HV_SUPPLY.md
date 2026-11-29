# HV supply for the electrostatic table — schematic v0.1, board v0.3 (FVSP 3000)

**Status:** a concept design, not built and not measured. The values come from calculations, not from tests.
PCB: `kicad/fvsp_hv.kicad_pcb` (KiCad 7+), Gerbers in `kicad/fvsp_hv_gerber.zip`. Parts: [`PARTS.md`](PARTS.md).

> **High voltage.** This circuit produces up to about 3 kV. Building and testing it is at your own risk and calls for experience with high voltage. Read the whole document, in particular "Commissioning" and "Rules", first.

## Assumptions

- symmetric output: +V and −V relative to ground, adjustable together over roughly 0.5–3 kV
- short-circuit current limited by resistors to about 0.1–0.25 mA
- stored energy of the order of millijoules
- self-discharge after switch-off: below 60 V after about 2 s, practically zero after 5 s (for a 5 nF table; see the calculations)
- voltage measured with an ordinary multimeter at low-voltage test points

## Block diagram

    24 V ──► step-down converter (adjustable 3–12 V, with an EN input)
                 │
                 ▼
          CCFL inverter (ready-made module, AC output ~30–60 kHz)
                 │ AC                      RET ─── GND
                 ▼
          HV board (this design) ──► HV+ / HV− ──► table electrodes

## HV board schematic

                 D1                       R1 10M
    AC ──┬──────►|──────┬────────┬───────/\/\/──── HV+  (comb A)
         │              │        │
         │          C1 ===      R3 22M
         │        2n2/3kV│        │
         │              GND     R4 22M
         │                        ├──── TP+   (approx. +1 V per 1 kV)
         │                      R5 44k  (2 × 22k in series)
         │                        │
         │                       GND
         │
         │       D2                       R2 10M
         └──────|◄──────┬────────┬───────/\/\/──── HV−  (comb B)
                        │        │
                    C2 ===      R6 22M
                         │        │
                        GND     R7 22M
                                  ├──── TP−   (approx. −1 V per 1 kV)
                                R8 44k  (2 × 22k in series)
                                  │
                                 GND

    inverter RET ─── GND ─── 24 V supply ground

Two half-wave rectifiers of opposite polarity charge C1 to +Vpeak and C2 to −Vpeak.
The voltage between HV+ and HV− is therefore the peak-to-peak voltage of the inverter.

## Parts list

| Ref. | Part | Requirements |
|---|---|---|
| D1, D2 | fast high-voltage diode | reverse voltage ≥ 6 kV, trr ≤ 100 ns (e.g. type 2CL71A — confirm the parameters in the datasheet) or 6 × UF4007 in series per branch |
| C1, C2 | 2.2 nF | ceramic or film, ≥ 3 kV DC |
| R1, R2 | 10 MΩ | high-voltage, ≥ 3.5 kV, 0.5 W (e.g. VR37 series) |
| R3, R4, R6, R7 | 22 MΩ | high-voltage, ≥ 3.5 kV (e.g. VR37 series) |
| R5, R8 | 2 × 22 kΩ in series | ordinary 0.25 W, 1 % |
| — | CCFL inverter 12 V | a simple module without "lamp missing" protection; output voltage to be measured |
| — | step-down converter | adjustable, with an EN input (switched from the controller) |
| — | HV wire | silicone, ≥ 5 kV |

## Calculations (for rails of ±1.25 kV, i.e. 2.5 kV rail to rail)

- short-circuit current of one electrode to ground: 1250 V / 10 MΩ = 125 µA
- short-circuit current between the electrodes: 2500 V / 20 MΩ = 125 µA
- power in R1 on a short circuit: (125 µA)² × 10 MΩ = 0.16 W
- divider current: 1250 V / 44 MΩ = 28 µA per branch
- ripple at 40 kHz: I / (f·C) = 28 µA / (40 kHz × 2.2 nF) ≈ 0.3 V
- energy in C1 + C2: 2 × ½ × 2.2 nF × (1250 V)² ≈ 3.4 mJ
- energy in the table (assuming 5 nF): ½ × 5 nF × (2500 V)² ≈ 16 mJ — the table capacitance has to be measured
- discharge of C1, C2: τ = 2.2 nF × 44 MΩ ≈ 0.1 s
- discharge of the table (5 nF): τ = 5 nF × 108 MΩ ≈ 0.54 s. From 2.5 kV, about 390 V is left after 1 s, about 60 V after 2 s, about 0.2 V after 5 s. For a different table capacitance the times scale in proportion – the capacitance has to be measured.
- this discharge only works when both HV wires are connected to the board; with a broken wire the electrodes keep their charge while TP+ and TP− read 0 V
- divider: (44 MΩ + 44 kΩ) / 44 kΩ ≈ 1001, i.e. 1 V at TP = 1 kV on the rail

### With the 88 MΩ bleeder resistor at the table

A 4 × 22 MΩ resistor between the combs forms a divider with the output resistors R1 + R2 (20 MΩ), so the voltage
on the table is lower than rail to rail:

- voltage on the table = 88 / (88 + 20) = 81.5 % of the rail-to-rail voltage
- rails ±1.25 kV → about 2.04 kV on the table; rail limit ±1.5 kV → at most about 2.44 kV on the table
- reading: voltage on the table [kV] ≈ 0.815 × (TP+ − TP−) [V]; this value is calculated from the divider and is wrong with a broken wire
  or resistor – a direct measurement only with an HV probe
- current in the bleeder at rails of ±1.25 kV: 2500 V / 108 MΩ ≈ 23 µA; a single 22 MΩ resistor sees
  at most about 610 V (3.5 kV permitted)
- short-circuit current between the electrodes unchanged: 125 µA
- discharge of the table (5 nF) with the wires connected: 88 MΩ ∥ 108 MΩ ≈ 48.5 MΩ, τ ≈ 0.24 s; from 2.04 kV below 60 V
  after about 0.9 s, below 1 V after 2 s
- discharge with a broken HV wire (only the resistor at the table is left): τ = 5 nF × 88 MΩ ≈ 0.44 s; below 60 V
  after about 1.6 s, practically zero after 5 s
- the earlier values in this document ("2.5 kV between the electrodes", τ ≈ 0.54 s) refer to the circuit without this resistor

Working requirement: the voltage on the table adjustable up to about 2.4 kV; the sample tests will show how much is needed
(a few hundred volts should be enough for the 2 mm pitch sample). If it turns out to be too little, change the divider
(a larger resistor at the table or smaller R1, R2) rather than raising the rails above ±1.5 kV.

## Known unknowns

1. The no-load output voltage of a CCFL inverter can be much higher than its working voltage. That is why the diodes have margin and the inverter supply voltage is raised from the minimum.
2. Some inverters shut down without lamp current. Such a module is unsuitable.
3. The inverter output ground is usually tied to its input ground; check with an ohmmeter before connecting.

## Commissioning

1. Assemble the board; connect nothing to the HV+ and HV− outputs.
2. Set the step-down converter to its minimum (about 3 V), multimeter on TP+ against GND.
3. Switch on, read TP+ and TP−. Raise the inverter supply voltage in small steps.
4. Note the relationship: supply voltage → rail voltage. Do not exceed ±1.5 kV on the rails (that gives at most about 2.44 kV on the table with the bleeder resistor).
5. Switch off, wait 5 s, check that TP+ and TP− read 0 V. This confirms that C1 and C2 on the board are discharged, not the table electrodes: the test points sit before the output resistors R1 and R2.
6. Only now connect a table sample (under film) and repeat the measurements.
7. Before every touch of the electrodes, pads or table connectors: switch off, wait 5 s, and then short both table leads to ground with a discharge stick (insulated handle, a wire to GND through a high-voltage resistor of the order of 1 MΩ). The TP reading alone is not enough.
8. The discharge time of the real table has to be measured once directly on the electrodes with a high-voltage probe (a 1000:1 divider with a resistance of ≥ 100 MΩ; the measurement lowers the voltage and speeds up the discharge – allow for that). This is a measurement for someone with high-voltage experience and equipment.

## Rules

- Do not measure the HV rails directly with an ordinary multimeter (its range is typically 600–1000 V). TP+ and TP− are there for that.
- The whole supply goes into a closed, insulated enclosure; only the two HV wires to the table come out.
- On the board, clearances between HV+ and HV− and from HV to ground are at least 8 mm, with no copper under the HV parts. The rules are written into the generator (which ends with an error if a clearance is too small) and into `kicad/fvsp_hv.kicad_dru` for the KiCad DRC: high nets (AC, rails, outputs) to ground and to each other 8 mm, divider midpoint to ground 4 mm. The smallest high-voltage clearance in v0.3: 8.75 mm.
- **Fitting C1, C2:** spread the capacitor leads (7.5 mm pitch) to the 11 mm pad spacing.
- **[DECIDED]** A bleeder resistor right at the table (4 × VR37 22 MΩ in series between the combs, soldered to the table pads): it discharges the electrodes even with a broken wire. Cost: the voltage on the table drops to about 80 % (88 MΩ loads the 20 MΩ output), to be made up with the potentiometer. The inverter is fed through the emergency-stop relay, so a stop switches the HV off as well.
- Current limiting is no excuse for carelessness: a capacitor discharging through a finger is unpleasant, and the reflex can end in an injury.

## Board v0.3

Changes from v0.2: outline 72 × 56 mm (was 72 × 50), the pads of C1 and C2
spaced at 11 mm and reduced to 2.0 mm, rows of parts moved away from the axis, the GND pad moved 1 mm away from the AC track
(v0.2 had only 5.1 mm between the capacitor pads).
Checks: the generator – all net pairs meet the clearance rules; KiCad 7.0.11 DRC with the rules from `.kicad_dru` –
0 clearance violations, 0 unconnected pads, only cosmetic warnings left (silkscreen over pads, missing footprint
libraries); the report is in `kicad/fvsp_hv_drc.rpt`.
The circuit has still not been built or measured.
