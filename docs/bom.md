# FVSP 3000 — bill of materials

The editable version with formulas and a summary sheet is [`bom/FVSP_3000_BOM.xlsx`](../bom/FVSP_3000_BOM.xlsx). This page is generated from it.

As of 27 Nov 2026 (frame 0.16, enclosure 0.19). **Status** records the state of the first build (have / ordered / to buy / to print / TBD). Prices are net, in PLN, and entered only where they were checked (TME).


## Frame

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 1 | 2040 V-slot profile | 500 mm, side beams; M5 thread in the end faces | 2 pcs | to buy | V-slot shop |  | Must be V-slot with a hollow centre chamber (the Y belt returns through it). 1000 mm in total. |
| 2 | 2020 V-slot profile | 646 mm, gantry X beam; slot at least 6.2 mm wide | 1 pcs | to buy | V-slot shop |  |  |
| 3 | 2020 profile (type B, 6 mm slot) | 640 mm, crossbars under the table; thread in the end faces | 3 pcs | to buy | Fleximo, 20x20 FB series |  | Check the hole in the end face: M5 or M6 (with M6, swap the M5 × 35 screws for M6). |
| 4 | 2020 corner bracket with M5 T-nuts | corner type, joins the crossbars to the side beams | 6 pcs | to buy |  |  |  |
| 5 | M5 × 35 screw | through the side beam into the end face of a crossbar | 6 pcs | to buy |  |  | The same screws hold the enclosure sides. |
| 6 | M5 screws and T-nuts | mounting of brackets, corner brackets, tank, enclosure | 40 pcs | to buy |  |  | Estimated quantity; not counted in the model. |
| 7 | Foot, 12 mm | under the ends of the side beams | 4 pcs | TBD |  |  | Only the height is in the model; bought or printed – to be decided. |

## Linear rails

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 8 | MGN12 rail with MGN12H carriage | 500 mm, Y axis | 2 set | to buy |  |  | Inexpensive ones are good enough. |
| 9 | MGN12 rail with MGN12C carriage | 630 mm, X axis (short carriage) | 1 set | to buy |  |  | 630 mm is not a stock length: buy a longer rail and cut it. |
| 10 | M3 screws and T-nuts | mounting the MGN12 rails to the profiles | 60 pcs | to buy |  |  | Estimated quantity (rail holes every 25 mm). |

## Drive

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 11 | NEMA17 motor 17HM19-1684S | 0.9°, 1.68 A; X, Y-left and Y-right axes | 3 pcs | have |  |  |  |
| 12 | GT2 30T pulley | 5 mm bore, 6 mm belt | 3 pcs | to buy |  |  | 20T pulleys do not fit this design. |
| 13 | GT2 30T idler | 5 mm bore, up to 10 mm wide, same diameter as the 30T pulley | 3 pcs | to buy |  |  |  |
| 14 | Dowel pin 5 × 16 mm | idler axles | 3 pcs | to buy |  |  |  |
| 15 | M4 × 25 screw with nut | idler tensioners | 3 set | to buy |  |  |  |
| 16 | GT2 belt, 6 mm | 2 × approx. 1.15 m (Y) + approx. 1.4 m (X) | 4 m | to buy |  |  | About 3.7 m needed; buy some spare. |
| 17 | Optical endstop Vishay TCST2103 | 3.1 mm slot; X, Y-left, Y-right, pen lift + 2 spare | 6 pcs | to buy | TME: TCST2103 | 4.42 | Price from tme.eu, 23 Nov 2026, price break at 5 pcs. |
| 18 | Resistor 150 Ω 0.25 W | endstop LED | 4 pcs | TBD |  |  | Common part, likely already on hand. |
| 19 | Resistor 10 kΩ 0.25 W | endstop output pull-up | 4 pcs | TBD |  |  | Common part, likely already on hand. |

## Electrostatic table

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 20 | Plywood 12 mm | 636 × 507 mm (with the tab), milled 1.6 mm pocket | 1 pcs | to buy |  |  |  |
| 21 | PCB tile fvsp_esc_kafel_stol_v3 | 302 × 216 mm, FR-4 1.6 mm; 4 needed | 5 pcs | to buy | JLCPCB |  | Minimum order 5 pcs; order after the sample tests. Not quoted yet. |
| 22 | PCB fvsp_esc_pasek | 204 × 27 mm, under the pen test strip; 1 needed | 5 pcs | to buy | JLCPCB |  | Order together with the tiles. |
| 23 | Table PCB samples | 4 designs 100 × 100 mm (pitch 2, 4, 6, 8 mm) | 4 designs | to buy | JLCPCB |  |  |
| 24 | Polyester film | 75–125 µm for the whole table; approx. 50 µm as well for the tests | 1 set | to buy |  |  |  |

## HV supply

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 25 | HV supply PCB v0.3 | 72 × 56 mm | 5 pcs | to buy | JLCPCB |  | Order together with the table samples. |
| 26 | HV diode 2CL71A (D1, D2) | 8 kV, 5 mA; 2 needed | 4 pcs | to buy | TME: 2CL71A-DIO | 1.91 | TME prices from 22 Nov 2026. |
| 27 | Capacitor 2.2 nF / 3 kV (C1, C2) | ceramic Y5P; 2 needed | 10 pcs | to buy | TME: CCH-2N2/3000V | 0.86 | Sold in multiples of 10. |
| 28 | HV resistor VR37 10 MΩ (R1, R2) | 0.5 W; 2 needed | 4 pcs | to buy | TME: VR37000001005JA100 | 1.09 |  |
| 29 | HV resistor VR37 22 MΩ (R3, R4, R6, R7 + table) | 0.5 W; 4 on the board, 4 in series between the table combs (bleeder), 2 spare | 10 pcs | to buy | TME: VR37000002205JA100 | 1.67 | Bleeder resistor at the table decided on 27 Nov 2026. |
| 30 | Resistor 22 kΩ 1 % (R5A/B, R8A/B) | 0.25 W; 4 needed | 10 pcs | to buy | TME: MF0S4FF2202A50 | 0.16 | Sold in multiples of 10. |
| 31 | CCFL inverter 12 V | simple module without "lamp missing" protection | 1 pcs | to buy | not at TME |  |  |
| 32 | Step-down converter with EN input | adjustable, e.g. LM2596 | 1 pcs | to buy |  |  |  |
| 33 | Silicone HV wire ≥ 5 kV |  | 1 m | to buy |  |  |  |
| 34 | Nylon standoff M3 | HV board mounting | 4 pcs | to buy |  |  |  |

## Electronics

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 35 | Raspberry Pi 4B | with heatsink and fan | 1 pcs | have |  |  |  |
| 36 | microSD card | Raspberry Pi OS Lite | 1 pcs | have |  |  |  |
| 37 | Raspberry Pi Pico (RP2040) | plain Pico | 1 pcs | have |  |  |  |
| 38 | TMC2209 driver (module) | 5 needed: X, 2 × Y, pen lift, magazine | 8 pcs | have |  |  |  |
| 39 | OLED display 2.42" SSD1309 | 128 × 64, SPI (default) or I2C, MSALAMON module | 1 pcs | to buy |  |  |  |
| 40 | Power supply Mean Well LRS-150-24 | 24 V; an LRS-100-24 would also do | 1 pcs | to buy |  |  |  |
| 41 | 24 V → 5 V converter | Raspberry Pi supply, at least 3 A | 1 pcs | have |  |  |  |
| 42 | IEC C14 inlet | with switch and fuse | 1 pcs | to buy |  |  |  |
| 43 | Rocker switch | 11 × 31 mm cut-out, 24 V side | 1 pcs | to buy |  |  | A 12 V backlight needs a series resistor or a 24 V version. |
| 44 | RJ45 keystone coupler | coupler + short patch cord to the Pi | 1 set | have |  |  |  |
| 45 | Emergency stop button (mushroom) | 22 mm, latching, 2 NC contacts: relay coil and Pico input | 1 pcs | to buy |  |  | Decided on 27 Nov 2026; position in the enclosure still to be drawn. |
| 46 | 24 V DC power relay with socket | 24 V DC coil, two contact pairs (self-holding; 24 V of the motor drivers and of the HV supply), contacts at least 10 A DC | 1 pcs | to buy |  |  | The first pair bridges the "arm" button (self-holding), the second cuts 24 V to the drives and the HV supply. |
| 47 | "Arm" button | 22 mm, momentary, 1 NO contact | 1 pcs | to buy |  |  | Decided on 27 Nov 2026: without it the e-stop relay does not pull in (self-holding). Position in the enclosure still to be drawn. |
| 48 | Diode 1N4007 | flyback diode on the relay coil | 1 pcs | TBD |  |  | Common part, likely already on hand. |
| 49 | Wires, connectors, mains cable | gantry harness, 3-wire endstop leads | 1 set | TBD |  |  | Cable routing not designed yet. |

## Head and magazine (on hold until a technical pen is measured)

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 50 | Technical pen 0.35 mm | Rotring Isograph or Staedtler Mars matic 700 | 1 pcs | to buy |  |  | One first, for measurements; up to 14 pens eventually. |
| 51 | Fineliner Sakura Pigma Micron 03 | commissioning and calibration | 1 pcs | to buy |  |  |  |
| 52 | NEMA8 motor 8HS12-0494H | pen lift; the second one is a spare | 2 pcs | have |  |  |  |
| 53 | NEMA8 motor JK20HS30-0604 | earlier candidate for the pen lift | 1 pcs | have |  |  |  |
| 54 | Servo MG90S | opens the gripper jaw | 1 pcs | have |  |  |  |
| 55 | Stepper motor from a Voron extruder | rotates the caps in the magazine | 1 pcs | have |  |  | Type to be confirmed. |
| 56 | MGN7 rail with MGN7C carriage | approx. 110 mm, head Z axis | 1 set | TBD |  |  | Proposal; carriage without preload. |
| 57 | GT2 16T pulley, idler, belt | pen-lift loop on the NEMA8 | 1 set | TBD |  |  | NEMA8 shaft diameter to be measured. |
| 58 | Cap drive: GT2 belt, 14 pulleys, pressure rollers, bearings | 14-slot magazine | 1 set | TBD |  |  | Depends on the cap (threaded or push-fit). |

## Water tank

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 59 | Countersunk M3 screw | tank lid | 12 pcs | to buy |  |  |  |
| 60 | TPU filament 1.75 mm | gasket in the lid groove, approx. 0.6 m | 1 pcs | TBD |  |  | A short length is enough. |
| 61 | Silicone hose 5–6 mm (inner) | tank – filler, vent | 1 m | to buy |  |  | Estimated length. |

## Enclosure

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 62 | M3 heat-set insert + M3 screw | electronics bay covers | 3 set | to buy |  |  |  |
| 63 | Glue for the enclosure segments | 12 segments glued into 4 sub-assemblies | 1 pcs | TBD |  |  |  |
| 64 | Filament PETG / ASA / ABS | enclosure, brackets, tank; not PLA | 1 set | TBD |  |  | Total print mass not calculated. |

## 3D printing

| No. | Item | Specification | Qty | Status | Source / part no. | Unit price | Notes |
|---:|---|---|---:|---|---|---:|---|
| 65 | Y motor bracket | left and right; wsporniki_stl | 2 pcs | to print | fvsp_wsporniki.py |  |  |
| 66 | Y idler tensioner | left and right | 2 pcs | to print | fvsp_wsporniki.py |  |  |
| 67 | Idler slide | two for Y, one for X | 3 pcs | to print | fvsp_wsporniki.py |  |  |
| 68 | Gantry bracket | left and right | 2 pcs | to print | fvsp_wsporniki.py |  |  |
| 69 | Y belt clamp | left and right | 2 pcs | to print | fvsp_wsporniki.py |  |  |
| 70 | X belt clamp |  | 1 pcs | to print | fvsp_wsporniki.py |  |  |
| 71 | Enclosure segment | sides 2 × 3, front 3, rear 3; obudowa_stl | 12 pcs | to print | fvsp_obudowa.py |  | Print after reviewing the 0.19 model. |
| 72 | Electronics bay cover |  | 3 pcs | to print | fvsp_obudowa.py |  |  |
| 73 | Tank: tub, lid, filler, plug | zbiornik_stl | 4 pcs | to print | fvsp_zbiornik.py |  |  |
| 74 | Endstop mounts and flags | X, Y-left, Y-right | 1 set | TBD |  |  | Not designed yet. |
| 75 | Pen head and magazine |  | 1 set | TBD |  |  | Waiting for the technical pen measurements. |

## Summary

| Status | Items |
|---|---:|
| have | 11 |
| ordered | 0 |
| to buy | 42 |
| to print | 9 |
| TBD | 13 |
| **Total** | **75** |
