# FVSP 3000 — job format (`.fvsp`), version 1

The file the desktop exporter writes and the plotter draws. Writing, reading and validation are implemented in
`fvsp_format.py` in this folder (used by both the exporter and the service on the Raspberry Pi).

Key names in the file are Polish; the tables below give their meaning.

## Rules

- UTF-8 text, **one JSON object per line**. The file can be read and sent as a stream.
- Coordinates in millimetres, to 0.01 mm, **in sheet coordinates**: origin in the top left corner,
  X to the right, Y down (the way the drawing appears on screen). Where the sheet lies on the table is known only to the plotter.
- A job is laid out pen by pen. Every pen appears once, so there are as many pen changes as pens.
- The file holds no speeds, no pen lifts and no pen-change moves. Those are plotter settings, not part of the drawing.

## Lines

| Line | Form | Meaning |
|---|---|---|
| header (first) | `{"fvsp": 1, "arkusz": [594, 420], "margines": 5, "pisaki": [...], ...}` | version, sheet, pen descriptions |
| pen selection | `{"pisak": 3}` | the following polylines are drawn by the pen from slot 3 |
| polyline | `{"l": [x0, y0, x1, y1, ...]}` | pen down at the first point, up after the last |
| footer (last) | `{"koniec": true, "sciezek": N, "punktow": M}` | guards against a truncated file |

Header fields: `fvsp` (version), `nazwa` (name), `zrodlo` (source PDF file), `utworzono` (created), `jednostka` (unit),
`uklad` (coordinate system), `arkusz` (sheet size), `margines` (margin), `czas_s` (the exporter's time estimate, informative),
`pisaki` (pens). Every pen in the header: `gniazdo` (slot), `grubosc` (width), `kolor` (colour), `opis` (note),
`sciezek` (number of paths), `kreska_mm` (drawn length), `dojazd_mm` (pen-up travel).

Footer fields: `koniec` (end), `sciezek` (number of paths), `punktow` (number of points).

## Speed profile in the header

The header may carry a `ruch` (motion) key, for example
`"ruch": {"profil": "Draft", "v_rys": 40, "v_jazda": 200, "a_rys": 1500, "a_jazda": 2500, "odchylenie": 0.1, "postoj": 0.03}`.
`profil` is a name to display; `v_rys` and `v_jazda` are in mm/s (pen on the paper and pen up), `a_rys` and `a_jazda` in mm/s²,
`odchylenie` in mm (permitted corner rounding), `postoj` in seconds (dwell after the pen goes down).
Every key is optional: what is missing the plotter takes from its own settings, and what is present it clips to its own limits.
A file without `ruch` is still valid; the format version stays at 1.

## Validation when reading

Reading ends with an error that names the line number when: the version is unknown, a line is not JSON, a polyline has fewer than
two points or an odd number of coordinates, a point lies outside the sheet, a pen is not described in the header
or appears twice, the footer is missing or its counters do not match the content.

## Example

```
{"fvsp": 1, "nazwa": "proba", "zrodlo": "plan.pdf", "arkusz": [594, 420], "margines": 5, "czas_s": 123, "pisaki": [{"gniazdo": 3, "grubosc": 0.35, "kolor": "#000000", "opis": "", "sciezek": 2, "kreska_mm": 131.5, "dojazd_mm": 121.4}]}
{"pisak": 3}
{"l":[10,10,100,10,100,50.13]}
{"l":[5,5,6,6]}
{"koniec": true, "sciezek": 2, "punktow": 5}
```

## Size

A test window from a real A0 guitar plan: 9333 paths, 51 997 points, 0.76 MB.
