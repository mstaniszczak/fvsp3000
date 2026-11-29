# FVSP 3000 — design notes

**FVSP 3000** stands for *Flat Vintage Sand Plotter*: a flatbed A2 pen plotter. The inspiration is the MERA flatbed drafting plotter: a moving gantry, technical pens, paper held down electrostatically. The goal is a present-day version for drawing guitar plans at 1:1.

These notes hold the current state of the design. As of 27 November 2026.

Legend: **[DECIDED]** decision taken · **[PROPOSAL]** direction to be confirmed · **[OPEN]** waiting for a decision or a measurement · **[DONE]** exists in the repository

| Topic | Document |
|---|---|
| Frame, printed parts, enclosure, service strip, motors | [mechanics.md](mechanics.md) |
| Controller hardware, emergency stop, display | [electronics.md](electronics.md) |
| Desktop exporter and controller software | [software.md](software.md) |
| Technical pens, gripper, magazine, parking | [pens-and-head.md](pens-and-head.md) |
| Electrostatic table and its HV supply | [electrostatic-table.md](electrostatic-table.md) |
| Bill of materials | [bom.md](bom.md) |
| Polish identifiers used in the code | [glossary.md](glossary.md) |

## 1. Project status at a glance

| Area | Status |
|---|---|
| Format and architecture | **[DECIDED]** flatbed A2, Cartesian gantry |
| Mechanics, CAD | **[DONE]** frame 0.16 in CadQuery (719 × 581 × 179 mm, drawing area 584 × 410 mm) with the printed drive parts; enclosure 0.19 (791 × 633 × 110 mm, 12 segments + 3 covers). Not designed yet: endstop mounts, cable routing to the gantry, mounts in the electronics bay, emergency stop position, head and magazine |
| Motion control | **[DECIDED]** Raspberry Pi 4B + Pico with own firmware, Adafruit TMC2209 drivers, hardware emergency stop with a self-holding relay |
| Desktop exporter (PDF → A2 window → job) | **[DONE]** wxPython, `.fvsp` and SVG export, sending to the plotter; tests pass; not yet run under Windows |
| Controller software | **[DONE]** service on the Raspberry Pi (planner, protocol, drawing, web page, login) against a Pico simulator; **to do:** OLED, Wi-Fi, installation on the Pi, Pico firmware |
| Electrostatic table — boards | **[DONE]** Gerbers of 4 samples, the v3 tile and the board under the pen test strip; to be ordered |
| HV supply | **[DONE]** schematic, parts list, board v0.3 in KiCad (DRC without clearance errors); not built |
| Pens and head | **[DECIDED]** technical pens, commissioning with a fineliner; the head is on hold until a purchased technical pen is measured |

Nothing has been assembled yet. Everything in this repository is design work, verified by the checks built into the CAD scripts and by software tests against a simulator.

## 2. Requirements

- **[DECIDED]** A flatbed plotter: stationary paper, moving beam. Not a roll plotter, not an inkjet.
- **[DECIDED]** A2 sheet, 594 × 420 mm, landscape. Larger plans are drawn in parts.
- **[DECIDED]** It has to stand on a desk 640 mm deep.
- **[DECIDED]** A drawing area of at least **584 × 410 mm**, i.e. a margin of at most 5 mm. This follows from the plans: a neck with headstock up to the 14th fret is 574 mm long, a dreadnought body outline is 513 × 399 mm.
- **[PROPOSAL]** Accuracy target to start with: ±0.2 mm over 500 mm.
- **[OPEN]** Where it will work: a room or a workshop. In a workshop the depth limit disappears, but a dust cover is needed.
- **[OPEN]** Desk width and the clearance above it — to be measured.

### Estimated outer dimensions by format

| Format | Width | Depth |
|---|---|---|
| A2 | 800–850 mm | 560–600 mm |
| A1 | 1050–1100 mm | 730–770 mm |
| A0 | 1400–1450 mm | 980–1020 mm |

These are estimates (the sheet plus 200–260 mm in width and 140–180 mm in depth), not CAD results.

## 3. Purchases and orders

| Item | State |
|---|---|
| Table samples (JLCPCB) | being ordered |
| HV supply board v0.3 (JLCPCB) | to be ordered with the samples |
| Table tiles v3 × 5 (JLCPCB, 1.6 mm) | decision open, to be quoted |
| Plywood 12 mm, 636 × 507 mm (with the tab for the pen test strip) | to buy |
| HV parts | to be ordered |
| CCFL inverter, step-down converter, HV wire | to be found |
| Polyester film 75–125 µm | to buy |
| 24 V power supply | to buy |
| V-slot profiles: 2040 (1000 mm) and 2020 (2566 mm), MGN12 rails 2 × 500 mm (MGN12H carriages) and 1 × 630 mm (MGN12C carriage), 3 GT2 30T pulleys and 3 idlers, 6 × 2020 corner brackets | per [`cad/CUT_LIST.md`](../cad/CUT_LIST.md), once the model is accepted |
| Optical endstops TCST2103 × 6 | to be ordered |
| Technical pen 0.35 mm (Rotring Isograph or Staedtler Mars matic 700, one for measurements), Micron 03 fineliner | to buy |
| Raspberry Pi 4B, Pico, 8 × TMC2209, NEMA17 and NEMA8 motors | on hand |
| Emergency stop: latching mushroom button (2 × NC), "arm" button (NO, momentary), 24 V relay with two contact pairs | to buy |
| OLED display 2.42" SSD1309 | to buy |
| Full list with statuses | [bom.md](bom.md), [`bom/FVSP_3000_BOM.xlsx`](../bom/FVSP_3000_BOM.xlsx) |

## 4. Open decisions

1. Where it will work: a room or a workshop.
2. Desk width and clearance — measurements.
3. Status display: screen layout (the type is decided: 2.42" OLED).
4. Table tiles v3 right away or after the sample tests.
5. Type of dielectric film and how to bond it.
6. Technical pen brand and head mechanism (variant A decided; lift on an MGN7 rail and belt as a proposal) – after one pen is measured.
7. Thread in the end faces of the 2020 crossbars: M5 or M6 (with M6, change the screws and holes in the model and the BOM).
8. Position of the emergency stop mushroom button and the "arm" button in the enclosure (proposal: right side of the front console), relay type.

## 5. Next steps

1. Run `desktop/fvsp_okno_wx.py` under Windows (including the Settings window and sending to the service started with `--symulator`).
2. Review frame 0.16 and enclosure 0.19 in CQ-editor (`cad/fvsp_obudowa.py`).
3. Order the boards and the parts; find a CCFL inverter without "lamp missing" protection.
4. Buy one technical pen and measure it (diameter and grip position, length, cap height and seating depth, thread or push fit, mass).
5. Check the thread in the end faces of the crossbar profiles; measure the desk.
6. Mechanics without the head: endstop mounts with flags, mushroom button and relay in the enclosure, mounts in the electronics bay, wiring to the gantry.
7. Controller: OLED (stage 7), Wi-Fi (8), installation on the Pi (9); Pico firmware (4) – its core can be written and tested before the frame is assembled.
8. After delivery: commission the HV supply following the procedure, then test the samples. First motion test: a calibration square with one pen, paper clamped mechanically, HV off.
