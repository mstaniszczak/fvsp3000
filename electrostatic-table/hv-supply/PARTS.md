# HV supply — parts (stock and prices from tme.eu, 22 Nov 2026)

Net prices per piece at the smallest quantity, in PLN. Larger quantities have lower price breaks.

| Ref. on the board | TME part no. | Description | Needed | Buy | Price/pc | Total net | TME stock |
|---|---|---|---:|---:|---:|---:|---:|
| D1, D2 | 2CL71A-DIO | HV diode Diotec, 8 kV, 5 mA, 80 ns, Ø2.5 × 6.5 mm | 2 | 4 | 1.91 PLN | 7.64 PLN | 18 175 |
| C1, C2 | CCH-2N2/3000V | ceramic capacitor 2.2 nF, 3 kV, Y5P, 7.5 mm pitch | 2 | 10 (multiple) | 0.86 PLN | 8.60 PLN | 5 120 |
| R1, R2 | VR37000001005JA100 | HV resistor Vishay VR37, 10 MΩ, 0.5 W, 5 %, Ø4 × 10 mm | 2 | 4 | 1.09 PLN | 4.37 PLN | 12 165 |
| R3, R4, R6, R7 + bleeder at the table | VR37000002205JA100 | HV resistor Vishay VR37, 22 MΩ, 0.5 W, 5 %, Ø4 × 10 mm | 8 | 10 | 1.67 PLN | 16.72 PLN | 1 653 |
| R5A, R5B, R8A, R8B | MF0S4FF2202A50 | resistor 22 kΩ, 0.25 W, 1 %, Ø1.85 × 3.5 mm | 4 | 10 (multiple) | 0.16 PLN | 1.56 PLN | 2 540 |
| | | | | | **Total net** | **38.89 PLN** | |
| | | | | | **Total gross (23 % VAT)** | **approx. 47.83 PLN** | |

## Optical endstops of the plotter (same order; price and stock from tme.eu, 23 Nov 2026)

| Use | TME part no. | Description | Needed | Buy | Price/pc | Total net | TME stock |
|---|---|---|---:|---:|---:|---:|---:|
| endstops X, Y-left, Y-right, pen lift | TCST2103 | slotted optocoupler Vishay, 3.1 mm slot, 1 mm aperture, transistor output, 24.5 × 6.3 × 10.8 mm, lugs for M3 screws | 4 | 6 | 4.42 PLN (price break at 5 pcs) | 26.52 PLN | 6 456 |
| | | | | | **Total net** | **26.52 PLN** | |

Every endstop needs two ordinary 0.25 W resistors at the Pico: 150 Ω (LED) and 10 kΩ (output pull-up), 4 + 4 in total.
Their part numbers were not checked.

**Whole order: 65.41 PLN net, approx. 80.45 PLN gross**, plus shipping. (The four 22 MΩ bleeder resistors were added on 27 Nov 2026 at the unit price from 22 Nov; at 10 pcs it may be lower.)

## Not available from TME (prices not checked)

- CCFL inverter 12 V — a simple module without "lamp missing" protection
- adjustable step-down converter with an EN input (e.g. an LM2596 module)
- high-voltage silicone wire ≥ 5 kV, about 1 m
- 4 nylon M3 standoffs for mounting the board

## Notes on the parts

- 2CL71A: the 8 kV reverse voltage gives margin for the no-load voltage of the inverter. Cathode (the bar on the board silkscreen): D1 towards capacitor C1, D2 towards the AC input.
- VR37: limiting voltage 3.5 kV per element. A 5 % tolerance means the TP reading is accurate to a few percent.
- The surplus in the "Buy" column covers parts damaged during commissioning.
