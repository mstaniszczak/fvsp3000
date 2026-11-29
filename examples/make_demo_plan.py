#!/usr/bin/env python3
"""FVSP 3000 - demo plan generator.

Writes examples/demo_plan.pdf: a vector drawing at 1:1 on an A1 sheet (841 x 594 mm),
made up for this project so that the exporter has something to chew on:
line weights from the drafting series, grey construction lines, dashed lines,
a densely hatched part, a filled part, dimension text and a title block.

It is a test pattern shaped like a small guitar, not a plan to build from.

Requirements:  pip install pymupdf
Usage:         python make_demo_plan.py
"""
import math
from pathlib import Path

import pymupdf

MM = 72.0 / 25.4            # PDF points per millimetre
W, H = 841.0, 594.0         # A1 landscape [mm]
BLACK, GREY = (0, 0, 0), (0.5, 0.5, 0.5)
BODY, SCALE, FRETS = 420.0, 540.0, 18     # body length, scale length [mm], number of frets


def P(x, y):
    return pymupdf.Point(x * MM, y * MM)


def mirror_y(points, cy):
    return [(x, 2 * cy - y) for x, y in points]


def body_half(x0, cy):
    """Upper half of the body outline as cubic Bezier segments (list of 4-point tuples), tail at x0."""
    k = [(x0, cy), (x0, cy - 70), (x0 + 30, cy - 148), (x0 + 110, cy - 150),          # lower bout
         (x0 + 190, cy - 152), (x0 + 210, cy - 108), (x0 + 255, cy - 106),            # waist
         (x0 + 292, cy - 104), (x0 + 322, cy - 118), (x0 + 362, cy - 112),            # upper bout
         (x0 + 408, cy - 105), (x0 + BODY, cy - 60), (x0 + BODY, cy - 28)]            # shoulder
    return [tuple(k[i:i + 4]) for i in range(0, len(k) - 1, 3)]


def draw(page):
    sh = page.new_shape()
    cy, x0 = 250.0, 35.0                 # centre line and tail of the body
    neck_x, scale = x0 + BODY, SCALE     # body/neck joint, scale length
    nut_x = neck_x + scale / 2           # the 12th fret sits at the joint
    saddle_x = nut_x - scale

    # --- sheet frame and title block ------------------------------------------------ 0.7 / 0.35
    sh.draw_rect(pymupdf.Rect(P(10, 10), P(W - 10, H - 10)))
    sh.finish(width=0.7 * MM, color=BLACK)
    sh.draw_rect(pymupdf.Rect(P(W - 190, H - 60), P(W - 10, H - 10)))
    sh.draw_line(P(W - 190, H - 35), P(W - 10, H - 35))
    sh.draw_line(P(W - 80, H - 35), P(W - 80, H - 10))
    sh.finish(width=0.35 * MM, color=BLACK)

    # --- centre line: dash-dot, written as a PDF dash pattern ------------------------ 0.13
    sh.draw_line(P(x0 - 20, cy), P(nut_x + 95, cy))
    sh.finish(width=0.13 * MM, color=BLACK, dashes="[12 3 2 3] 0")

    # --- body outline ---------------------------------------------------------------- 0.5
    upper = body_half(x0, cy)
    lower = [tuple(mirror_y(seg, cy)) for seg in upper]
    for half in (upper, lower):
        for a, b, c, d in half:
            sh.draw_bezier(P(*a), P(*b), P(*c), P(*d))
    sh.draw_line(P(neck_x, cy - 28), P(neck_x, cy + 28))
    sh.finish(width=0.5 * MM, color=BLACK, closePath=False)

    # --- sound hole and rosette rings ------------------------------------------------- 0.35 / 0.18
    hole = (x0 + 268, cy)
    sh.draw_circle(P(*hole), 43 * MM)
    sh.finish(width=0.35 * MM, color=BLACK)
    for r in (49, 51, 57, 59):
        sh.draw_circle(P(*hole), r * MM)
    sh.finish(width=0.18 * MM, color=BLACK)

    # --- bracing under the top: grey, dashed as separate short strokes --------------- 0.25
    def dashed(a, b, dash=6.0, gap=3.0):
        length = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        t = 0.0
        while t < length:
            e = min(t + dash, length)
            sh.draw_line(P(a[0] + ux * t, a[1] + uy * t), P(a[0] + ux * e, a[1] + uy * e))
            t += dash + gap

    for a, b in (((x0 + 70, cy - 120), (x0 + 330, cy + 92)), ((x0 + 70, cy + 120), (x0 + 330, cy - 92)),
                 ((x0 + 30, cy - 75), (x0 + 120, cy - 25)), ((x0 + 30, cy + 75), (x0 + 120, cy + 25)),
                 ((x0 + 372, cy - 100), (x0 + 372, cy + 100))):
        dashed(a, b)
    sh.finish(width=0.25 * MM, color=GREY)

    # --- bridge: outline plus dense hatching ----------------------------------------- 0.35 / 0.13
    bx, bw, bh = saddle_x - 14, 28.0, 150.0
    sh.draw_rect(pymupdf.Rect(P(bx, cy - bh / 2), P(bx + bw, cy + bh / 2)))
    sh.draw_line(P(saddle_x, cy - 38), P(saddle_x + 3, cy + 38))            # saddle, compensated
    sh.finish(width=0.35 * MM, color=BLACK)
    y = cy - bh / 2 + 1.0
    while y < cy + bh / 2 - 0.5:
        sh.draw_line(P(bx + 2, y), P(bx + 9, y))
        y += 1.0
    sh.finish(width=0.13 * MM, color=BLACK)

    # --- neck, fingerboard, frets ---------------------------------------------------- 0.5 / 0.35 / 0.25
    w_nut, w_joint = 21.5, 28.0
    sh.draw_line(P(neck_x, cy - w_joint), P(nut_x, cy - w_nut))
    sh.draw_line(P(neck_x, cy + w_joint), P(nut_x, cy + w_nut))
    sh.finish(width=0.5 * MM, color=BLACK)
    sh.draw_rect(pymupdf.Rect(P(nut_x, cy - w_nut), P(nut_x + 5, cy + w_nut)))          # nut
    sh.finish(width=0.35 * MM, color=BLACK, fill=GREY)
    half_at = lambda x: w_nut + (w_joint - w_nut) * (nut_x - x) / (nut_x - neck_x)
    end_x = hole[0] + 45                                                      # fingerboard end, at the sound hole
    for s in (-1, 1):                                                         # fingerboard edges over the body
        sh.draw_line(P(neck_x, cy + s * w_joint), P(end_x, cy + s * half_at(end_x)))
    sh.draw_line(P(end_x, cy - half_at(end_x)), P(end_x, cy + half_at(end_x)))
    sh.finish(width=0.35 * MM, color=BLACK)
    for n in range(1, FRETS + 1):
        fx = nut_x - (scale - scale / 2 ** (n / 12))
        sh.draw_line(P(fx, cy - half_at(fx)), P(fx, cy + half_at(fx)))
    sh.finish(width=0.25 * MM, color=BLACK)
    head = [(nut_x + 5, cy - w_nut), (nut_x + 26, cy - 36), (nut_x + 76, cy - 30), (nut_x + 82, cy),
            (nut_x + 76, cy + 30), (nut_x + 26, cy + 36), (nut_x + 5, cy + w_nut)]
    sh.draw_polyline([P(*p) for p in head])
    sh.finish(width=0.5 * MM, color=BLACK, closePath=False)
    for i in range(3):
        for s in (-1, 1):
            sh.draw_circle(P(nut_x + 25 + i * 20, cy + s * 22), 4 * MM)
    sh.finish(width=0.25 * MM, color=BLACK)

    # --- dimensions ------------------------------------------------------------------- 0.13
    def dim(xa, xb, yd, text):
        sh.draw_line(P(xa, yd), P(xb, yd))
        for x in (xa, xb):
            sh.draw_line(P(x, yd - 4), P(x, yd + 4))
        page.insert_text(P((xa + xb) / 2 - len(text) * 1.6, yd - 2.5), text, fontsize=3.5 * MM, fontname="helv")

    dim(saddle_x, nut_x, cy + 185, f"scale {scale:.0f} mm")
    dim(x0, neck_x, cy + 205, f"body {BODY:.0f} mm")
    dim(x0, x0 + 110, cy - 175, "110")
    sh.draw_line(P(x0 + 110, cy - 150), P(x0 + 110, cy - 179))
    sh.draw_line(P(saddle_x, cy + 40), P(saddle_x, cy + 189))
    sh.draw_line(P(nut_x, cy + 24), P(nut_x, cy + 189))
    sh.draw_line(P(x0, cy + 6), P(x0, cy + 209))
    sh.draw_line(P(neck_x, cy + 30), P(neck_x, cy + 209))
    sh.finish(width=0.13 * MM, color=BLACK)
    sh.commit()

    # --- text ------------------------------------------------------------------------
    t = lambda x, y, s, size: page.insert_text(P(x, y), s, fontsize=size * MM, fontname="helv")
    t(W - 186, H - 43, "FVSP 3000 demo plan", 7.0)
    t(W - 186, H - 22, "Test pattern, scale 1:1, A1", 4.0)
    t(W - 76, H - 22, "sheet 1 / 1", 4.0)
    t(hole[0] - 16, cy - 64, "sound hole Ø86", 3.5)
    t(x0 + 190, cy - 86, "X bracing (under the top)", 3.5)
    t(bx - 8, cy - bh / 2 - 6, "bridge", 3.5)
    t(nut_x - 190, cy - 34, f"fingerboard, {FRETS} frets", 3.5)
    t(60, H - 40, "Not a building plan. Generated by examples/make_demo_plan.py to exercise the exporter:", 4.0)
    t(60, H - 32, "line weights 0.13-0.7 mm, grey and dashed lines, dense hatching, fills and text.", 4.0)


def main():
    doc = pymupdf.open()
    page = doc.new_page(width=W * MM, height=H * MM)
    draw(page)
    out = Path(__file__).resolve().with_name("demo_plan.pdf")
    doc.set_metadata({"title": "FVSP 3000 demo plan", "subject": "Test pattern for the FVSP 3000 exporter"})
    doc.save(str(out), garbage=3, deflate=True)
    print(f"written {out.name}: {W:.0f} x {H:.0f} mm")


if __name__ == "__main__":
    main()
