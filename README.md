<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="logo/FVSP_3000_logo_light.svg">
    <img src="logo/FVSP_3000_logo.svg" alt="FVSP 3000 — Flat Vintage Sand Plotter" width="620">
  </picture>
</p>

# FVSP 3000

**Flat Vintage Sand Plotter** — a DIY flatbed A2 pen plotter for drawing guitar plans at 1:1 with technical pens, with the paper held down by an electrostatic table. It is a present-day take on the flatbed drafting plotters of the 1970s and 80s: a moving gantry, Rapidograph-type pens, a magazine of 14 of them.

> **Work in progress.** Nothing has been assembled yet. This repository holds the design: a parametric CAD model, the PCB files, the desktop software that turns a PDF plan into a plot job, and the controller software running against a simulator. The Pico firmware, the pen head and the pen magazine do not exist yet. Expect things to change.

## What is here

| Part | State |
|---|---|
| **Frame and enclosure** (CadQuery) | modelled: 719 × 581 × 179 mm, drawing area 584 × 410 mm; printable drive parts and a 12-segment enclosure exported as STL/STEP |
| **Desktop exporter** (Python, wxPython) | working: opens a vector PDF, lets you place an A2 window on the plan, maps lines to pens, exports a plot job or SVG, sends it to the plotter |
| **Controller service** (Python, Raspberry Pi) | working against a Pico simulator: motion planner, Pi–Pico protocol, drawing, pause/abort, web page, login |
| **Pico firmware** (C) | not started; the protocol it has to speak is specified and simulated |
| **Electrostatic table** | electrode PCBs generated (test samples and the final tile); not ordered or tested |
| **High-voltage supply** for the table | schematic, calculations and a KiCad board; not built |
| **Pen head and magazine** | concept only, waiting for measurements of a real technical pen |

## The exporter

Plans come as large vector PDFs (A1, A0). Instead of tiling them automatically, you move a frame the size of the plotter's drawing area over the plan, rotate it as needed, and export what is inside.

![Exporter: the A2 window placed on a plan, lines mapped to pens](docs/images/exporter_window.png)

- lines are grouped by width and colour and assigned to the pens loaded in the 14-slot magazine, automatically or by hand
- short segments are joined into polylines and ordered to minimise pen-up travel; each pen is used once per job
- text is converted to single-stroke lettering (Hershey font)
- dashed lines and dense hatching can be redrawn in ways that are kinder to a pen plotter
- the sheet preview shows exactly what will be drawn, with an estimate of the drawing time

![Sheet preview before saving](docs/images/exporter_preview.png)

<p align="center"><img src="docs/images/exporter_settings.png" alt="Settings: plotter address, login, speed profiles" width="420"></p>

What comes out is a plot job (`.fvsp`) or an SVG at 1:1 holding the same paths. This is the window above as exported, with the text already turned into pen strokes:

![The exported A2 window of the demo plan](docs/images/exporter_output.png)

The pictures show the demo plan from [`examples/`](examples/). The window screenshots are made by `python tools/make_screenshots.py`; the export above by `python desktop/fvsp_core.py examples/demo_plan.pdf 322 262 10`.

## The machine

![Frame model, front view](docs/images/cad_frame_front.png)

- Cartesian gantry on 2040 and 2020 V-slot profiles, MGN12 rails, GT2 belts hidden in the profile slots
- three NEMA17 motors (X and two for Y, homed independently to square the gantry)
- Raspberry Pi 4B plans the motion in Python; a Raspberry Pi Pico plays it back and watches the endstops; TMC2209 drivers
- hardware emergency stop with a self-holding relay, independent of both computers
- electrostatic paper hold-down: interdigitated electrodes on PCB tiles under a polyester film
- 2.42" OLED status display, web page for operation, jobs sent over the network

## Repository layout

```
cad/                   CadQuery scripts, STEP and STL exports, cut list, enclosure print list
desktop/               the exporter (PDF → plot job) and its tests
controller/
  common/              job format and Pi–Pico protocol: documents and shared code
  pi/                  the service for the Raspberry Pi (planner, HTTP API, web page)
  tests/               tests and the Pico simulator
electrostatic-table/
  pcb/                 electrode board generator, Gerbers, ordering notes
  hv-supply/           high-voltage supply: design document, parts, KiCad board
bom/                   bill of materials (spreadsheet)
docs/                  design notes
examples/              demo plan and its generator
logo/                  logo (SVG, DXF) and its generator
tools/                 helper scripts
```

## Documentation

Start with the [design notes](docs/design.md). They link to:

- [Mechanics](docs/mechanics.md) — frame, printed parts, enclosure
- [Electronics and motion control](docs/electronics.md) — controller, emergency stop, display
- [Software](docs/software.md) — exporter and controller
- [Pens and head](docs/pens-and-head.md)
- [Electrostatic table and HV supply](docs/electrostatic-table.md)
- [Bill of materials](docs/bom.md)
- [Job format](controller/common/JOB_FORMAT.md) and [Pi–Pico protocol](controller/common/PROTOCOL.md)

The documentation is in English. The source code (file names, identifiers, comments) is in Polish; the [glossary](docs/glossary.md) helps with reading it. The exporter's interface is in English and Polish.

## Trying it out

Python 3.10 or newer.

**Exporter**

```
pip install -r desktop/requirements.txt
python desktop/fvsp_okno_wx.py examples/demo_plan.pdf
```

**Controller service with the simulated Pico**

```
python controller/pi/fvsp_usluga.py --symulator
```

Then open `http://localhost:8080` (factory login `fvsp` / `fvsp`; the page makes you set your own password first) and send a job from the exporter to `localhost`.

**Tests**

```
python desktop/test_fvsp_core.py
python controller/tests/test_format.py
python controller/tests/test_planer.py
python controller/tests/test_protokol.py
python controller/tests/test_ploter.py
python controller/tests/test_http.py
```

**CAD**

Open `cad/fvsp_obudowa.py` in [CQ-editor](https://github.com/CadQuery/CQ-editor) to see the whole machine, or run the scripts from the command line (`pip install cadquery`) to repeat the built-in checks and re-export the STEP, STL and list files:

```
python cad/fvsp_rama.py
python cad/fvsp_wsporniki.py
python cad/fvsp_zbiornik.py
python cad/fvsp_obudowa.py
```

## Safety

The enclosure contains mains voltage, and the electrostatic table runs on a supply of up to about 3 kV. Neither has been built or tested. Treat every circuit in this repository as an unverified design and read [`HV_SUPPLY.md`](electrostatic-table/hv-supply/HV_SUPPLY.md) before going anywhere near the high-voltage part.

## License

- **Software** — `desktop/`, `controller/`, `tools/`, `examples/`: [MIT](LICENSE).
- **Hardware design** and its documentation — everything else (`cad/`, `electrostatic-table/`, `bom/`, `docs/`, `logo/`, including the scripts that generate the design files): [CERN-OHL-P v2](LICENSE-HARDWARE.txt).

Copyright © 2026 Marcin Staniszczak.

This source describes Open Hardware and is licensed under the CERN-OHL-P v2. You may redistribute and modify it under the terms of the CERN-OHL-P v2 (https://cern.ch/cern-ohl). It is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2 for applicable conditions.
