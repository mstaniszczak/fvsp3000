# Electrostatic table and its high-voltage supply

Part of the [FVSP 3000 design notes](design.md). Tags: **[DECIDED]** · **[PROPOSAL]** · **[OPEN]** · **[DONE]**.

> **High voltage.** The supply described here produces up to about 3 kV. It is current-limited by design, but it has not been built or measured yet. Read [`HV_SUPPLY.md`](../electrostatic-table/hv-supply/HV_SUPPLY.md) in full, including the commissioning procedure and the rules, before building anything from it.

## Principle and construction

- **[DECIDED]** Two interdigitated electrode combs under a thin dielectric, fed with high DC voltage at negligible current.
- **[DECIDED]** The electrodes are PCBs. The table is made of four tiles, not one board.
- **[DECIDED]** The table board is 12 mm plywood with a milled pocket 1.6 mm deep; the tiles are glued into the pocket, flush with the plywood surface.
- **[DECIDED]** Tiles larger than A4: 302 × 216 mm. The electrodes extend 4–5 mm beyond the sheet to hold the edges of the paper. The sheet has to be placed accurately anyway, because the drawing area has only a 5 mm margin.
- **[DECIDED]** The sheet outline is drawn on the film by the plotter itself, with a waterproof pen. The line then lies exactly where the machine sees the sheet.
- **[PROPOSAL]** Dielectric: one polyester film, 75–125 µm, stuck over all four tiles. Solder mask alone is not working insulation.
- **[DECIDED]** The table is powered only while drawing (it attracts dust).

## Reference: the electrostatic table of the HP 7225A plotter (HP Journal, February 1979)

The article by A. J. Babiarz on the table of the HP 7225A plotter (finite-element field analysis) and the description of its supply in the same issue. Its conclusions, compared with this design:

| HP conclusion | Here |
|---|---|
| Force grows with the square of the voltage | no change; the samples will show how much voltage is really needed |
| A thinner coating over the electrodes = more force; HP calculated for 0.05 mm | the 75–125 µm polyester film is thicker – **add a film of about 50 µm to the tests** |
| Higher coating permittivity = more force | polyester about 3.2, similar to HP's coating (3.0) |
| Conductor width to gap ratio above 2; beyond 2–3 the curves flatten | all samples and the tile have 3 : 1 – consistent |
| Insulating substrate at least 2.5 mm from a ground plane | 1.6 mm laminate on 12 mm plywood, no ground underneath – consistent; do not put ground copper on the back of the tiles |
| Conductors may be very thin and highly resistive | copper thickness does not matter |
| Paper holds best at 40–50 % humidity, poorly in very dry air, not at all at 90 % | record the humidity during tests |
| Mylar (polyester) sheets hold poorly | polyester drafting film may not hold – check it separately from paper and tracing paper |

HP's supply: instead of a transformer, a coil in a resonant circuit switched by a transistor (about 15.6 kHz), pulses of about 700 V rectified, the voltage regulated, switching by gating the drive waveform. That is a simpler alternative to a CCFL inverter, worth considering if the samples show that a few hundred volts are enough.

## Milling the pocket

Plan: the assembled frame with rails and carriages, but without motors and belts; a router in a printed holder on the X carriage, guided by hand.

1. Lay the tiles on the plywood as a pattern and fix plywood strips along their edges. The strips mark the boundary of the pocket.
2. Remove the tiles and rout the pocket to a depth of 1.6 mm, guiding the router by hand along the rails.
3. Run the cutter a little further out at the corners. That leaves room for the cutter radius and for fingers to lift a tile.
4. Drill eight Ø12 mm holes in the plywood for the high-voltage pads (positions in the frame model and in [`ORDERING.md`](../electrostatic-table/pcb/ORDERING.md)).

Notes on this plan:

- **Reach.** A tool on the pen axis reaches X 48–632 mm and Y from 65 mm, while the pocket occupies X 38–642 mm and Y 54–486 mm. A router body is wider than the head, so near the side beams the reach is smaller still. A margin 10–25 mm wide at the sides and the front has to be finished by hand along the strips, or the holder needs an offset tool axis.
- **Carriage load.** A single MGN12C carriage carries the router on an arm. Use a light router or a die grinder, in 0.5 mm passes; a second carriage on the X rail under the holder reduces rocking (it will later help the head as well).
- **Chips.** Cover the rails while routing and vacuum before removing the covers.
- **Depth.** The tiles must end up flush with or a hair above the plywood, never below, because a step down creases the paper at the edge. Count the depth together with the glue or tape.

A pen pressed down by its own weight tolerates table unevenness of the order of tenths of a millimetre, so a pocket floor parallel to the rails is a bonus, not a condition for it to work.

## Boards — `electrostatic-table/pcb/`

| File in `gerber/` | Finger / gap | Size | Purpose |
|---|---|---|---|
| `fvsp_esc_test_1_p4.zip` | 3.0 / 1.0 mm | 100 × 100 | sample |
| `fvsp_esc_test_2_p6.zip` | 4.5 / 1.5 mm | 100 × 100 | sample |
| `fvsp_esc_test_3_p8.zip` | 6.0 / 2.0 mm | 100 × 100 | sample |
| `fvsp_esc_test_4_p2.zip` | 1.5 / 0.5 mm | 100 × 100 | fine-pitch sample: checks whether a few hundred volts are enough with a small gap; test only up to about 1200 V between the poles |
| `fvsp_esc_kafel_stol_v3.zip` | 4.5 / 1.5 mm | 302 × 216 | **the table tile**, 4 pcs, 1.6 mm laminate |
| `fvsp_esc_pasek.zip` | 4.5 / 1.5 mm | 204 × 27 | board under the pen test strip, glued into the pocket in the plywood tab; order together with the tiles, after the sample tests |

Construction of the samples: combs on top under the solder mask, connection from the back through pads and vias, copper 2.5 mm from the edge. Tile v3: a mirror-symmetric pattern (one design for the whole table, the front row turned by 180°), the same pole on both sides of every seam, half-fingers at the edges, copper 1 mm from the edge, no mounting holes. Earlier variants (an A4 tile, a one-piece A2 board, a v2 tile screwed to the profiles) were dropped; the generator recreates them with the `--odrzucone` option. Generator: `gen_stol_pcb.py`. Ordering parameters: [`ORDERING.md`](../electrostatic-table/pcb/ORDERING.md).

## Tests

The samples answer local questions: voltage, film, pitch, insulation, releasing the paper. They do not answer questions about the flatness of a large sheet, the air under it or the seams between tiles. That needs a test on a full tile.

Tests to run on the samples:

- sliding force of a paper strip (pocket scale) as a function of voltage,
- a sheet larger than the sample,
- a deliberately curled strip: from what height the field pulls it down,
- two samples side by side: paper over the seam,
- tracing paper and drafting paper,
- the effect of humidity (record the humidity with every measurement),
- a film of about 50 µm next to 75–125 µm,
- polyester drafting film separately from paper.

## Ordering the boards

- **[DECIDED]** JLCPCB. A 100 × 100 mm sample: 4 USD for 5 pieces. An A4 tile: 30 USD for 5 pieces. For comparison, another fab quoted 125 EUR for an A4 tile.
- **[DECIDED]** A table of four tiles, not one board. The quote for a single A2 board (594 × 420 mm) was 330 USD for the mandatory 5 pieces, 11 times more than a set of A4 tiles for 30 USD.
- Settings: FR-4, 2 layers, 1.6 mm, 1 oz, tented vias, no fab mark (Remove Mark), 5 pieces.
- **[OPEN]** Whether to order the v3 tiles right away with the samples (a risk of about 30 USD if the pitch is wrong, a gain of a few weeks). The v3 tile has not been quoted yet; it is 5 % larger than A4.

## High-voltage supply — `electrostatic-table/hv-supply/`

- **[DECIDED]** No 3 kV mains transformer. The source has to be current-limited by nature.
- **[DECIDED]** Ready-made HV modules exist but are expensive, so the supply is built in-house.

### Circuit

24 V → step-down converter (adjustable, with an EN input) → 12 V CCFL inverter → HV board → electrodes.

HV board: two half-wave rectifiers of opposite polarity, 2.2 nF / 3 kV capacitors, 10 MΩ resistors in the outputs, 44 MΩ dividers as bleeders and as 1 V per 1 kV test points.

| Parameter (rails ±1.25 kV, with the 88 MΩ bleeder resistor at the table) | Calculated value |
|---|---|
| Voltage between the electrodes | approx. 2.04 kV (81.5 % of the rail-to-rail voltage); at most approx. 2.44 kV at the rail limit of ±1.5 kV |
| Short-circuit current | approx. 125 µA |
| Discharge after switch-off (5 nF table) | τ ≈ 0.24 s, below 60 V after approx. 0.9 s; with a broken HV wire τ ≈ 0.44 s, below 60 V after approx. 1.6 s |
| Energy in the board capacitors | approx. 3.4 mJ |

- **[DECIDED]** The voltage is set with the potentiometer of the step-down converter, without feedback. Control from software possibly later.
- Unknowns: the no-load voltage of the inverter, the lower limit of adjustment, a possible "lamp missing" protection in the inverter.

### Files

| File | Description |
|---|---|
| [`HV_SUPPLY.md`](../electrostatic-table/hv-supply/HV_SUPPLY.md) | schematic, calculations, commissioning procedure |
| [`PARTS.md`](../electrostatic-table/hv-supply/PARTS.md) | parts with distributor part numbers and prices |
| `kicad/fvsp_hv.kicad_pcb` | board **v0.3**, 72 × 56 mm (HV clearances at least 8 mm, rules in `fvsp_hv.kicad_dru`) |
| `kicad/fvsp_hv_gerber.zip` | fabrication files |
| `kicad/gen_zasilacz_hv_kicad.py` | board generator |

The board was checked in KiCad: no unconnected pads, connections as in the schematic. The circuit has not been built or measured.
