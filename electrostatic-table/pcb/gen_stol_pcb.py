#!/usr/bin/env python3
"""FVSP 3000 - generator plytek elektrod stolu elektrostatycznego (Gerber + Excellon).

Uklad: dwa zazebione grzebienie na warstwie gornej (F.Cu), w calosci pod
soldermaska. Podlaczenie od spodu: pad SMD + przelotki w szynie zbiorczej,
dzieki czemu gora plytki jest idealnie plaska pod folie dielektryczna.

Uzycie:  python gen_stol_pcb.py            # generuje aktualne plytki do ./gerber
         python gen_stol_pcb.py --odrzucone   # dodatkowo warianty odrzucone do ./gerber/_odrzucone
Wymaga:  pip install shapely   (tylko do kontroli odstepow)
"""
from __future__ import annotations

import math
import zipfile
from dataclasses import dataclass
from pathlib import Path

from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union


@dataclass
class Board:
    name: str
    w: float            # szerokosc plytki [mm]
    h: float            # wysokosc plytki [mm]
    finger: float       # szerokosc palca [mm]
    gap: float          # przerwa miedzy palcami [mm]
    dots: int           # znacznik wariantu na opisie spodu (liczba kropek)
    edge: float = 2.5   # odstep miedzi od krawedzi plytki [mm]
    bus: float = 4.0    # szerokosc szyny zbiorczej [mm]
    tip_factor: float = 1.5   # odstep czubka palca od przeciwnej szyny = tip_factor * gap
    via_drill: float = 0.5
    pad_w: float = 8.0  # pad lutowniczy na spodzie [mm]
    pad_h: float = 3.6
    kafel: bool = False  # True = kafel stolu (uklad symetryczny, pas montazowy, cienka szyna B)
    strip: float = 16.0  # pas montazowy bez miedzi przy zewnetrznej krawedzi [mm]
    bus_b: float = 2.0   # szyna B przy szwie [mm]
    hole_y: float = 10.0 # otwory montazowe: odleglosc od zewnetrznej krawedzi [mm]
    hole_d: float = 3.2


def layout(b: Board):
    """Zwraca geometrie: odcinki (x1,y1,x2,y2,szer) dla biegunow A i B, pady i przelotki."""
    y_top = b.h - b.edge - b.bus / 2          # os szyny A (gorna)
    y_bot = b.edge + b.bus / 2                # os szyny B (dolna)
    x0 = b.edge + b.bus / 2
    x1 = b.w - b.edge - b.bus / 2
    A = [(x0, y_top, x1, y_top, b.bus)]
    B = [(x0, y_bot, x1, y_bot, b.bus)]

    pitch = b.finger + b.gap
    span = b.w - 2 * b.edge - b.finger
    n = int(span // pitch) + 1
    start = b.edge + b.finger / 2 + (span - (n - 1) * pitch) / 2
    tip = b.tip_factor * b.gap + b.finger / 2
    a_tip_y = (y_bot + b.bus / 2) + tip       # srodek zaokraglenia czubka palca A
    b_tip_y = (y_top - b.bus / 2) - tip
    inset = max(0.0, (b.finger - b.bus) / 2)  # zaokraglenie palca nie wychodzi poza szyne
    for i in range(n):
        x = start + i * pitch
        if i % 2 == 0:
            A.append((x, y_top - inset, x, a_tip_y, b.finger))
        else:
            B.append((x, y_bot + inset, x, b_tip_y, b.finger))

    pad_a = (x0 + b.pad_w / 2, y_top)                 # lewy gorny rog
    pad_b = (x1 - b.pad_w / 2, y_bot)                 # prawy dolny rog
    vias = [(px + dx, py) for px, py in (pad_a, pad_b) for dx in (-2.5, 0.0, 2.5)]
    return A, B, pad_a, pad_b, vias, n


def layout_kafel(b: "Board"):
    """Kafel stolu: wzor lustrzanie symetryczny w X, wiec jeden projekt obsluguje caly stol 2 x 2.

    Gorna krawedz (Y = h) to zewnetrzna krawedz stolu: pas montazowy bez miedzi z otworami M3,
    pod nim szyna A. Dolna krawedz (Y = 0) to szew z sasiednim kaflem: cienka szyna B.
    Skrajne palce maja polowe szerokosci i biegun B, wiec na szwach spotyka sie zawsze
    ten sam biegun, a dwa polpalce sasiednich kafli tworza razem jeden zwykly palec.
    Dolny rzad kafli montuje sie obrocony o 180 stopni.
    """
    e, f, g = b.edge, b.finger, b.gap
    pol = f / 2
    y_a = b.h - b.strip - b.bus / 2                     # os szyny A
    y_b = e + b.bus_b / 2                               # os szyny B
    pitch = f + g
    x_pierwszy = e + pol + g + f / 2                    # os pierwszego pelnego palca
    n = round((b.w - 2 * x_pierwszy) / pitch) + 1
    assert n % 2 == 1, f"{b.name}: liczba pelnych palcow musi byc nieparzysta (jest {n})"
    assert abs((b.w - 2 * x_pierwszy) - (n - 1) * pitch) < 1e-6, f"{b.name}: szerokosc nie pasuje do podzialki"
    tip = b.tip_factor * g
    a_tip = (y_b + b.bus_b / 2) + tip + f / 2           # srodek zaokraglenia czubka palca A
    b_tip = (y_a - b.bus / 2) - tip - f / 2
    A = [(x_pierwszy, y_a, b.w - x_pierwszy, y_a, b.bus)]
    B = [(e + b.bus_b / 2, y_b, b.w - e - b.bus_b / 2, y_b, b.bus_b)]
    xs = [x_pierwszy + i * pitch for i in range(n)]
    for i, x in enumerate(xs):
        if i % 2 == 0:
            A.append((x, y_a - max(0.0, (f - b.bus) / 2), x, a_tip, f))
        else:
            B.append((x, e + f / 2, x, b_tip, f))
    for x in (e + pol / 2, b.w - e - pol / 2):          # polpalce przy bocznych krawedziach
        B.append((x, e + pol / 2, x, (y_a - b.bus / 2) - tip - pol / 2, pol))
    # pady od spodu: blisko srodka kafla, na palcach, z dala od profili ramy
    ia = (n // 2) - ((n // 2) % 2)                      # palec A najblizej srodka
    ib = ia + 3                                         # palec B, 3 podzialki dalej
    pad_a = (xs[ia], b.h * 0.64)
    pad_b = (xs[ib], b.h * 0.32)
    vias = [(px, py + dy) for px, py in (pad_a, pad_b) for dy in (-2.5, 0.0, 2.5)]
    # otwory montazowe tylko wtedy, gdy kafel ma pas montazowy (wersja przykrecana do profili)
    otwory = [(x, b.h - b.hole_y) for x in (15.0, b.w / 2, b.w - 15.0)] if b.strip >= 12 else []
    return A, B, pad_a, pad_b, vias, n, otwory


def shapes(segs):
    return unary_union([LineString([(x1, y1), (x2, y2)]).buffer(w / 2, 32) for x1, y1, x2, y2, w in segs])


# ------------------------------------------------------------------ Gerber

def _c(v: float) -> str:
    return str(int(round(v * 1_000_000)))     # format 4.6, mm


class Gerber:
    def __init__(self, function: str, polarity_attr: str | None = None):
        self.head = ["%TF.GenerationSoftware,FVSP3000,gen_stol_pcb,1.0*%",
                     f"%TF.FileFunction,{function}*%"]
        if polarity_attr:
            self.head.append(f"%TF.FilePolarity,{polarity_attr}*%")
        self.head += ["%FSLAX46Y46*%", "%MOMM*%", "%LPD*%", "G01*"]
        self.apertures: dict[float, int] = {}
        self.body: list[str] = []
        self._cur = None

    def _ap(self, d: float) -> int:
        d = round(d, 4)
        if d not in self.apertures:
            self.apertures[d] = 10 + len(self.apertures)
        code = self.apertures[d]
        if self._cur != code:
            self.body.append(f"D{code}*")
            self._cur = code
        return code

    def line(self, x1, y1, x2, y2, width):
        self._ap(width)
        self.body.append(f"X{_c(x1)}Y{_c(y1)}D02*")
        self.body.append(f"X{_c(x2)}Y{_c(y2)}D01*")

    def flash(self, x, y, d):
        self._ap(d)
        self.body.append(f"X{_c(x)}Y{_c(y)}D03*")

    def rect(self, cx, cy, w, h):
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        self.body += ["G36*", f"X{_c(x0)}Y{_c(y0)}D02*", f"X{_c(x1)}Y{_c(y0)}D01*",
                      f"X{_c(x1)}Y{_c(y1)}D01*", f"X{_c(x0)}Y{_c(y1)}D01*",
                      f"X{_c(x0)}Y{_c(y0)}D01*", "G37*"]

    def text(self) -> str:
        aps = [f"%ADD{code}C,{d:.4f}*%" for d, code in self.apertures.items()]
        return "\n".join(self.head + aps + self.body + ["M02*"]) + "\n"


def build(b: Board, out: Path) -> dict:
    otwory = []
    if b.kafel:
        A, B, pad_a, pad_b, vias, n, otwory = layout_kafel(b)
        pad_wh = (b.pad_h, b.pad_w)                       # pad pionowy, miesci sie na palcu
    else:
        A, B, pad_a, pad_b, vias, n = layout(b)
        pad_wh = (b.pad_w, b.pad_h)

    # kontrola geometrii
    sa, sb = shapes(A), shapes(B)
    clearance = sa.distance(sb)
    copper = unary_union([sa, sb])
    outline = box(0, 0, b.w, b.h)
    edge_clear = outline.exterior.distance(copper)
    assert clearance >= b.gap - 1e-6, f"{b.name}: odstep {clearance:.3f} < {b.gap}"
    assert edge_clear >= b.edge - 1e-6, f"{b.name}: miedz {edge_clear:.3f} mm od krawedzi (min. {b.edge})"
    if b.kafel:
        from shapely import affinity
        lustro = affinity.scale(copper, xfact=-1, yfact=1, origin=(b.w / 2, 0))
        assert copper.symmetric_difference(lustro).area < 1e-3, f"{b.name}: wzor nie jest symetryczny w X"
        for hx, hy in otwory:
            assert Point(hx, hy).distance(copper) >= b.hole_d / 2 + 3.0, f"{b.name}: otwor za blisko miedzi"
        for (px, py), biegun in ((pad_a, sa), (pad_b, sb)):
            assert box(px - pad_wh[0] / 2, py - pad_wh[1] / 2, px + pad_wh[0] / 2, py + pad_wh[1] / 2).within(biegun), \
                f"{b.name}: pad wystaje poza palec"

    files = {}
    g = Gerber("Copper,L1,Top", "Positive")
    for seg in A + B:
        g.line(*seg)
    files["F_Cu.gtl"] = g.text()

    g = Gerber("Copper,L2,Bot", "Positive")
    for px, py in (pad_a, pad_b):
        g.rect(px, py, *pad_wh)
    files["B_Cu.gbl"] = g.text()

    g = Gerber("Soldermask,Top", "Negative")          # pusta = cala gora pod maska
    files["F_Mask.gts"] = g.text()

    g = Gerber("Soldermask,Bot", "Negative")
    for px, py in (pad_a, pad_b):
        g.rect(px, py, pad_wh[0] + 0.2, pad_wh[1] + 0.2)
    files["B_Mask.gbs"] = g.text()

    g = Gerber("Legend,Bot", "Positive")              # opis na spodzie
    ax, ay = pad_a
    s = 2.0                                           # znak "+" przy padzie A
    g.line(ax + b.pad_w / 2 + 3 - s, ay - 5, ax + b.pad_w / 2 + 3 + s, ay - 5, 0.4)
    g.line(ax + b.pad_w / 2 + 3, ay - 5 - s, ax + b.pad_w / 2 + 3, ay - 5 + s, 0.4)
    bx, by = pad_b                                    # znak "-" przy padzie B
    g.line(bx - b.pad_w / 2 - 3 - s, by + 5, bx - b.pad_w / 2 - 3 + s, by + 5, 0.4)
    kropki_y = b.h - max(b.strip / 2, 8.0) if b.kafel else b.h / 2   # kropki = numer wariantu
    kropki_x = b.w * 0.25 if b.kafel else b.w / 2
    for i in range(b.dots):
        g.flash(kropki_x + (i - (b.dots - 1) / 2) * 4, kropki_y, 2.0)
    files["B_SilkS.gbo"] = g.text()

    g = Gerber("Profile,NP")
    for x1, y1, x2, y2 in ((0, 0, b.w, 0), (b.w, 0, b.w, b.h), (b.w, b.h, 0, b.h), (0, b.h, 0, 0)):
        g.line(x1, y1, x2, y2, 0.1)
    files["Edge_Cuts.gm1"] = g.text()

    drl = ["M48", "; FVSP 3000 - przelotki metalizowane", "METRIC", f"T1C{b.via_drill:.3f}", "%", "G90", "G05", "T1"]
    drl += [f"X{x:.3f}Y{y:.3f}" for x, y in vias]
    drl += ["M30"]
    files["PTH.drl"] = "\n".join(drl) + "\n"
    if otwory:
        npth = ["M48", "; FVSP 3000 - otwory montazowe niemetalizowane", "METRIC", f"T1C{b.hole_d:.3f}", "%", "G90",
                "G05", "T1"] + [f"X{x:.3f}Y{y:.3f}" for x, y in otwory] + ["M30"]
        files["NPTH.drl"] = "\n".join(npth) + "\n"

    d = out / b.name
    d.mkdir(parents=True, exist_ok=True)
    for fn, txt in files.items():
        (d / f"{b.name}-{fn}").write_text(txt, encoding="ascii")
    with zipfile.ZipFile(out / f"{b.name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for fn in files:
            z.write(d / f"{b.name}-{fn}", f"{b.name}-{fn}")

    return {"name": b.name, "size": f"{b.w:.0f} x {b.h:.0f}", "fingers": n,
            "finger": b.finger, "gap": b.gap, "pitch": b.finger + b.gap,
            "clearance": round(clearance, 3), "edge": round(edge_clear, 3),
            "copper_pct": round(100 * copper.area / outline.area, 1), "pads": (pad_a, pad_b), "holes": otwory,
            "boundary_m": round(sa.boundary.intersection(box(0, b.edge + b.bus, b.w, b.h - b.edge - b.bus)).length / 1000, 2)}


BOARDS = [
    # probki 100 x 100 mm - rozne podzialki przy tym samym stosunku palec/przerwa = 3
    Board("fvsp_esc_test_1_p4",  100, 100, finger=3.0, gap=1.0, dots=1),
    Board("fvsp_esc_test_2_p6",  100, 100, finger=4.5, gap=1.5, dots=2),
    Board("fvsp_esc_test_3_p8",  100, 100, finger=6.0, gap=2.0, dots=3),
    # probka o drobnej podzialce: przy malej przerwie to samo pole jest przy nizszym napieciu
    # (ploter HP 7225A pracowal na kilkuset woltach). TESTOWAC TYLKO DO ok. 1200 V miedzy biegunami.
    Board("fvsp_esc_test_4_p2",  100, 100, finger=1.5, gap=0.5, dots=4),
    # kafel stolu v3 (DOCELOWY): 4 szt. = stol 604 x 432 mm, wklejane w gniazdo frezowane w sklejce.
    # Jeden projekt na caly stol; przedni rzad obrocony o 180 stopni. Elektrody 4-5 mm poza arkusz A2.
    Board("fvsp_esc_kafel_stol_v3", 302, 216, finger=4.5, gap=1.5, dots=7, edge=1.0, kafel=True, strip=1.0),
    # plytka pod pasek do rozpisywania (200 x 25 mm), wklejana w gniazdo w wypuscie sklejki za poprzeczka tylna;
    # geometria grzebienia jak w kaflu - do potwierdzenia po testach probek
    Board("fvsp_esc_pasek", 204, 27, finger=4.5, gap=1.5, dots=8, edge=1.5, bus=3.0),
]

# warianty odrzucone albo tylko do wyceny; powstaja w gerber/_odrzucone po uruchomieniu z --odrzucone
ODRZUCONE = [
    Board("fvsp_esc_kafel_A4_wycena", 297, 210, finger=4.5, gap=1.5, dots=4),
    # kafel stolu v2: plytka jako stol przykrecany wprost do profili, z pasem montazowym
    Board("fvsp_esc_kafel_stol_v2", 314, 239, finger=4.5, gap=1.5, dots=6, edge=1.0, kafel=True),
    # caly stol A2 w jednym kawalku (wiele fabryk ma limit wymiaru plytki ponizej 594 mm)
    Board("fvsp_esc_stol_A2_wycena", 594, 420, finger=4.5, gap=1.5, dots=5),
]

if __name__ == "__main__":
    import sys
    out = Path(__file__).resolve().parent / "gerber"
    for brd in BOARDS:
        print(build(brd, out))
    if "--odrzucone" in sys.argv:
        for brd in ODRZUCONE:
            print(build(brd, out / "_odrzucone"))
