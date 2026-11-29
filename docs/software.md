# Software: from a PDF to the plotter

Part of the [FVSP 3000 design notes](design.md). Tags: **[DECIDED]** · **[PROPOSAL]** · **[OPEN]** · **[DONE]**.

```
plan.pdf ──► desktop exporter ──► job.fvsp ──► Raspberry Pi service ──► Pico firmware ──► motors
             (desktop/)           (or SVG)      (controller/pi/)         (to be written)
```

## Decisions

- **[DECIDED]** The plans are PDFs. The files checked so far (CAD exports, A0) are vector drawings at 1:1, confirmed by measuring a dimension line.
- **[DECIDED]** Instead of cutting the plan into a grid automatically: an **export window**. A frame the size of the drawing area is moved over the plan and rotated by any angle; what is inside the window goes to the plotter.
- **[DECIDED]** A desktop application built on wxPython.
- **[DECIDED]** Geometry: PyMuPDF for reading, Shapely for clipping and joining.

## Desktop exporter — `desktop/`

| File | Description | Verification |
|---|---|---|
| `fvsp_core.py` | logic without a window: PDF, magazine, line map, joining and ordering of paths, SVG and `.fvsp` export, sending to the plotter, settings | `test_fvsp_core.py` passes (20 tests) |
| `fvsp_okno_wx.py` | wxPython window with the pens panel | run headless under Linux; not yet tried under Windows |
| `fvsp_i18n.py` | interface strings: English (default) and Polish | translation completeness test |

Run it with:

```
pip install pymupdf shapely Hershey-Fonts wxPython keyring
python desktop/fvsp_okno_wx.py examples/demo_plan.pdf
```

![Exporter window](images/exporter_window.png)

The window screenshots on this page are made by `python tools/make_screenshots.py`.

What works:

- preview to scale, a frame with a margin, rotation by any angle, SVG export at 1:1,
- **text as strokes**: the single-stroke Hershey font `futural`, height and width matched to the original, a text line goes "all or nothing"; Polish letters and Ø, °, ± are drawn onto the font letters,
- **dockable "Pens" panel**: left or right side, a separate window, hiding (F9); the layout is remembered,
- **magazine**: 14 slots, as in the frame model, each with a pen width (or empty), ink colour and a note,
- **line-to-pen map**: a line group is a width and a colour; the automatic choice takes the pen closest in width (text by letter height / 10), and every group can be assigned by hand or skipped,
- **joining into polylines**: ends closer than the tolerance (0.05 mm by default) become one node, at branches the straightest continuation is joined, duplicate lines are removed,
- **drawing order**: always the nearest free end, separately for each pen,
- **[DECIDED] minimum number of pen changes**: a job is laid out pen by pen – all lines assigned to a pen (from different width and colour groups, with text and converted dashed lines) go in one pass, then the next pen. The number of changes equals the number of pens used. The export does this (`przygotuj_zadanie`), and the service on the Raspberry Pi executes the job in the stored order without rearranging anything; a test guards this rule,
- **dashed lines**: detection of dashes in a row and three modes: as drawn, longer dashes, solid line (optionally with a different pen),
- **dense hatching** (e.g. string windings: thousands of strokes about 1 mm long): detection of rows of parallel strokes and four modes: as drawn, zigzag without lifting the pen, every n-th stroke, skip,
- **sheet preview before saving** (Ctrl+P) with estimated time and travel moves,
- plan preview in the colours of the assigned pens,
- **[DECIDED] two languages**: English (default) and Polish, chosen in the Settings window and remembered; after a change the window reopens with the same plan,
- **job export** to `.fvsp` (format in [`controller/common/JOB_FORMAT.md`](../controller/common/JOB_FORMAT.md)) next to SVG, and a **"Send to plotter"** button (optionally starting the drawing right away),
- **Settings window**: language, plotter address, login, password (kept in the system credential store through `keyring`, separately for each address + login pair), start after sending, speed profiles (Standard, Draft, Fine and custom) sent in the job header; profile choice on the toolbar,
- PDF pages with rotation (/Rotate) and dashed or dotted lines written as a PDF dash pattern are exported the way they look in the preview,
- **[DECIDED]** after a plan is opened the window is maximised and the plan fitted to the view (`maksymalizuj` in the settings file),
- settings are stored in `desktop/fvsp_pisaki.json` (created on first run, not tracked in git).

![Sheet preview before saving](images/exporter_preview.png)

![Settings](images/exporter_settings.png)

Result on a real A0 guitar plan (A2 window, rotated 37.5°, with text): 9333 paths and about 144 min as drawn; 3647 paths and about 90 min with zigzag hatching and dashed lines drawn solid. About 2700 of the remaining paths are text.

To do:

- hatching of filled areas,
- saved, named windows for each plan,
- registration marks in the overlap of windows,
- pen change and priming sequence (after the head and magazine are designed; for now the plotter asks for a manual pen change),
- progress view in the exporter (it exists on the plotter web page).

### What real plans showed

- An acoustic guitar back at about 520 × 400 mm and a block of brace details at about 400 × 380 mm each fit on one A2 sheet.
- A neck with the whole fingerboard (about 666 mm) does not fit on A2 even diagonally; it is about 15 mm short. Split: neck up to the 14th fret straight, the soundboard with the end of the fingerboard separately.
- Line widths in the plans follow the drafting series, 0.13–0.7 mm.

## Controller software — `controller/`

A Raspberry Pi 4B (Python) plans the motion and feeds it in 2 ms segments over USB to a Pico (RP2040, firmware in C), which only plays back the queue, watches the endstops, homes and stops.

The dividing line: everything that has to be on time to the microsecond lives in the Pico; everything else is Python on the Pi.

| Path | Contents |
|---|---|
| `controller/common/` | job format and Pi–Pico protocol (documents and code), a single source of constants for both sides |
| `controller/pi/` | the service in Python: planner, streaming, HTTP API, web page |
| `controller/tests/` | tests without hardware: planner, protocol, Pico simulator |

| Stage | State |
|---|---|
| 1 `.fvsp` job format | done |
| 2 motion planner: speeds, accelerations, corners, conversion to step segments | done |
| 3 COBS + CRC16 protocol, `Pico` class, Pico simulator, 0.5 s watchdog | done |
| 5 service: homing, drawing, pause, abort, manual pen change, motion limits, error handling | done |
| 6 HTTP API, web page, login (factory `fvsp` / `fvsp` with a forced change), network protection, speed profiles, sending from the exporter | done |
| 7 OLED 2.42" (SSD1309) | **next** |
| 8 Wi-Fi (own access point) | to do |
| 9 installation on the Pi (service, `fvsp.local`, read-only system) | to do |
| 4 Pico firmware | after the frame is assembled (the core can be written earlier) |
| 10 commissioning on hardware: pins, directions, steps per millimetre, currents, speeds | to do |

Everything done so far runs against the Pico simulator, which speaks the same protocol as the real Pico will. Run the tests with:

```
python desktop/test_fvsp_core.py
python controller/tests/test_format.py
python controller/tests/test_planer.py
python controller/tests/test_protokol.py
python controller/tests/test_ploter.py
python controller/tests/test_http.py
```

`test_fvsp_core.py` also accepts the path of a plan PDF as an argument. That extra test is tuned to a large real guitar plan that is not part of this repository, and it does not pass with the demo plan.

Design decisions:

- Motion planning on the Pi in Python; the Pico only plays back.
- Firmware in C (Pico SDK), as small as possible, written so that it also builds for the Pico 2.
- Pico–Pi over USB.
- Motion segment: 2 ms (200 ticks of a 100 kHz clock); for every axis an increment of a 32-bit counter per tick, and a counter overflow is a step. The counter runs continuously, so steps come out evenly at low speeds as well. Constants in `common/fvsp_stale.py`.
- Protocol: COBS frames with CRC16; every command is answered with the full Pico state ([`PROTOCOL.md`](../controller/common/PROTOCOL.md)).
- Pen change is manual for now: the plotter stops with the pen up, shows which pen to fit and waits for confirmation. That makes the machine usable before the magazine exists.
- Pause acts at a path boundary (pen up), at the latest after 1.2 s of look-ahead; abort and emergency stop act immediately. After a Pico error, homing is required again.
- The head and magazine are not designed yet, so pen lift and pen change are high-level commands in the job, and their expansion into moves is a parameter of the service on the Pi.
- Job format: JSON lines, sheet coordinates in mm, no speeds and no pen-change moves. There is one implementation of the format, in `common/fvsp_format.py`; the exporter imports it.
- Link to the Pico: the port is reopened after the cable is unplugged, writes have a time limit, and the Pico has a 0.5 s watchdog.
- Network: the service keeps its settings (login, salted password hash) in `controller/pi/fvsp_ustawienia.json`, which is created on the plotter and not tracked in git.

Open: the pen-lift mechanism in the head and the fifth channel (rotating the caps in the magazine) – after a technical pen has been measured; the firmware is to keep a fifth stepper channel and a second UART line in reserve.

Identifiers, comments and the service's log messages are in Polish; see the [glossary](glossary.md).
