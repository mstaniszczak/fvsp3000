#!/usr/bin/env python3
"""FVSP 3000 - plytka HV zasilacza stolu elektrostatycznego, generowana do KiCada.

Tworzy fvsp_hv.kicad_pcb (KiCad 7+) na podstawie listy elementow i wspolrzednych.
Uruchomienie wymaga modulu pcbnew (Python dostarczany z KiCadem):
    python gen_zasilacz_hv_kicad.py
Elementy dobrane z oferty TME - patrz ../PARTS.md.
"""
import math
import sys
from pathlib import Path

import pcbnew

MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))

W, H = 72.0, 56.0       # obrys plytki [mm] (v0.3: wyzsza o 6 mm, zeby zmiescic odstepy 8 mm)
CY = H / 2              # os symetrii: gora = galaz dodatnia, dol = ujemna
TRACK = 1.0             # szerokosc sciezek [mm]

board = pcbnew.BOARD()
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


pads_xy = []            # (x, y, srednica, siec) - do kontroli odstepow
tracks_xy = []          # (x1, y1, x2, y2, szer, siec)


def part(ref, value, p1, p2, n1, n2, pad=2.4, drill=1.0, body=None, text_dy=-3.0, tsize=0.9, side=3.2, show_value=True):
    """Element dwukoncowkowy THT miedzy punktami p1 i p2."""
    cx, cy = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(V(0, 0))                    # budowa w ukladzie lokalnym, przesuniecie na koncu
    for num, (x, y), nn in (("1", p1, n1), ("2", p2, n2)):
        p = pcbnew.PAD(fp)
        p.SetNumber(num)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetSize(V(pad, pad))
        p.SetDrillSize(V(drill, drill))
        p.SetPos0(V(x - cx, y - cy)); p.SetPosition(V(x - cx, y - cy))
        p.SetNet(net(nn))
        fp.Add(p)
        pads_xy.append((x, y, pad, nn))
    if body:                                   # obrys korpusu na opisie
        length, dia = body
        ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ux, uy = math.cos(ang), math.sin(ang)
        nx, ny = -uy, ux
        c = [(ux * sx * length / 2 + nx * sy * dia / 2, uy * sx * length / 2 + ny * sy * dia / 2)
             for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        segs = list(zip(c, c[1:] + c[:1]))
        if ref.startswith("D"):                # kreska katody (pad 2)
            k = length / 2 - 1.2
            segs.append(((ux * k + nx * dia / 2, uy * k + ny * dia / 2), (ux * k - nx * dia / 2, uy * k - ny * dia / 2)))
        for a, b in segs:
            s = pcbnew.FP_SHAPE(fp)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetLayer(pcbnew.F_SilkS)
            s.SetStart0(V(*a)); s.SetEnd0(V(*b)); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(MM(0.15))
            fp.Add(s)
    vertical = abs(p2[0] - p1[0]) < 0.01
    cw = 0.45 * tsize / 1.0
    if not show_value:
        value_txt, value = value, ''
    half = cw * (len(ref) + len(value) + (1 if value else 0))   # przyblizona polowa dlugosci napisu [mm]
    for t, s_txt, off in ((fp.Reference(), ref, -half + cw * len(ref)),
                          (fp.Value(), value, half - cw * len(value))):
        pos = (side, -off) if vertical else (off, text_dy)
        t.SetText(s_txt)
        t.SetPos0(V(*pos)); t.SetPosition(V(*pos)); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(V(tsize, tsize)); t.SetTextThickness(MM(0.13)); t.SetVisible(bool(s_txt))
        if not s_txt:
            t.SetText(value_txt); t.SetLayer(pcbnew.F_Fab)
        if vertical:
            t.SetTextAngle(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    fp.SetPosition(V(cx, cy))
    board.Add(fp)


def wirepad(ref, label, x, y, nn, pad=3.4, drill=1.5, lx=0.0, ly=-3.4):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref); fp.SetValue(label); fp.SetPosition(V(0, 0))
    p = pcbnew.PAD(fp)
    p.SetNumber("1"); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetLayerSet(pcbnew.PAD.PTHMask()); p.SetSize(V(pad, pad)); p.SetDrillSize(V(drill, drill))
    p.SetPos0(V(0, 0)); p.SetPosition(V(0, 0)); p.SetNet(net(nn)); fp.Add(p)
    pads_xy.append((x, y, pad, nn))
    r = fp.Value()                              # na opisie widac nazwe sygnalu, nie oznaczenie
    r.SetText(label); r.SetPos0(V(lx, ly)); r.SetPosition(V(lx, ly)); r.SetLayer(pcbnew.F_SilkS)
    r.SetTextSize(V(1.1, 1.1)); r.SetTextThickness(MM(0.18)); r.SetVisible(True)
    fp.Reference().SetVisible(False); fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.SetPosition(V(x, y))
    board.Add(fp)


def hole(x, y, d=3.2):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(f"H{len([1 for f in board.GetFootprints() if f.GetReference().startswith('H')]) + 1}")
    fp.SetPosition(V(0, 0))
    p = pcbnew.PAD(fp)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask()); p.SetSize(V(d, d)); p.SetDrillSize(V(d, d))
    p.SetPos0(V(0, 0)); p.SetPosition(V(0, 0)); fp.Add(p)
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetPosition(V(x, y))
    board.Add(fp)


def track(nn, *pts, width=TRACK):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(width))
        t.SetLayer(pcbnew.B_Cu); t.SetNet(net(nn))
        board.Add(t)
        tracks_xy.append((*a, *b, width, nn))


def text(s, x, y, size=1.3, layer=pcbnew.F_SilkS, thick=0.2):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(V(size, size)); t.SetTextThickness(MM(thick))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


# ------------------------------------------------------------------ obrys
for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(MM(0.1))
    board.Add(s)
for x, y in ((3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)):
    hole(x, y)

# ---------------------------------------------------------------- elementy
# rastry: diody 2CL71A - 12,7 mm; rezystory VR37 - 15,24 mm; kondensatory - 7,5 mm; rezystory 22k - 5,08 mm
VR = (10.0, 4.0)        # korpus VR37
DI = (6.5, 2.5)         # korpus 2CL71A
MF = (3.5, 1.85)        # korpus MF0S4 (miniaturowy 0,25 W)
C_RASTER = 11.0         # rozstaw padow kondensatorow C1, C2 (wyprowadzenia rozgiete)

wirepad("J1", "AC", 5, CY, "AC", lx=0, ly=-3.4)
wirepad("J2", "GND", 21, CY, "GND", lx=0, ly=3.6)

for sign, rail, tp in ((+1, "P", "TP+"), (-1, "N", "TP-")):
    dy = -1 if sign > 0 else 1                       # kierunek "od osi"
    y_main, y_out, y_low, y_tp = CY + dy * 13, CY + dy * 23, CY + dy * 5, CY + dy * 18
    raw, out, mid, tpn, low = f"{rail}_RAW", f"HV{'+' if sign > 0 else '-'}", f"{rail}_MID", tp, f"{rail}_LOW"
    k = 1 if sign > 0 else 2
    # dioda: pad 2 = katoda. Galaz dodatnia - anoda na AC; ujemna - katoda na AC
    if sign > 0:
        part("D1", "2CL71A", (10, y_main), (22.7, y_main), "AC", raw, body=DI, text_dy=dy * 3.0)
    else:
        part("D2", "2CL71A", (22.7, y_main), (10, y_main), raw, "AC", body=DI, text_dy=dy * 3.0)
    # kondensator zbiorczy do masy: wyprowadzenia rozgiete z rastra 7,5 na 11 mm i pady 2,0 mm,
    # zeby miedzy miedzia szyny HV a masa bylo ponad 8 mm (przy rastrze 7,5 mm i padach 2,4 mm bylo 5,1 mm)
    part(f"C{k}", "2n2", (28, y_main), (28, y_main - dy * C_RASTER), raw, "GND", pad=2.0, body=(9.0, 4.5), side=-3.1,
         tsize=0.8)
    # rezystor ograniczajacy i wyjscie
    part(f"R{k}", "10M", (22.7, y_out), (37.94, y_out), raw, out, body=VR, text_dy=-dy * 3.1)
    wirepad(f"J{2 + k}", out, 45, y_out, out, lx=5.5, ly=0)
    # dzielnik / rozladowanie: 22M + 22M + 22k + 22k
    a, b = (3, 4) if sign > 0 else (6, 7)
    part(f"R{a}", "22M", (33, y_main), (48.24, y_main), raw, mid, body=VR, text_dy=dy * 3.1)
    part(f"R{b}", "22M", (52, y_main), (67.24, y_main), mid, tpn, body=VR, text_dy=dy * 3.1)
    la, lb = ("R5A", "R5B") if sign > 0 else ("R8A", "R8B")
    xb = 55.5 if sign > 0 else 58.5
    part(la, "22k", (67.24, y_low), (62.16, y_low), tpn, low, pad=2.0, drill=0.8, body=MF,
         text_dy=-dy * 2.2, tsize=0.8, show_value=False)
    part(lb, "22k", (xb, CY + dy * 5.08), (xb, CY), low, "GND", pad=2.0, drill=0.8, body=MF,
         side=-2.3 if sign > 0 else 2.3, tsize=0.8, show_value=False)
    wirepad(f"TP{k}", tp, 58, y_tp, tpn, pad=2.6, drill=1.0, lx=-4.5, ly=0)

    # sciezki (warstwa dolna)
    track("AC", (5, CY), (10, CY), (10, y_main))
    track(raw, (22.7, y_main), (28, y_main), (33, y_main))
    track(raw, (22.7, y_main), (22.7, y_out))
    track(out, (37.94, y_out), (45, y_out))
    track("GND", (28, y_main - dy * C_RASTER), (28, CY))
    track(mid, (48.24, y_main), (52, y_main))
    track(tpn, (67.24, y_low), (67.24, y_main), (67.24, y_main + dy * 3), (64.24, y_tp), (58, y_tp), width=0.6)
    track(low, (62.16, y_low), (xb, CY + dy * 5.08), width=0.6)

track("GND", (21, CY), (66, CY), width=1.6)
wirepad("TP3", "GND", 66, CY, "GND", pad=2.6, drill=1.0, lx=3.6, ly=0)

# ------------------------------------------------------------------ opisy
text("FVSP 3000 HV v0.3", 42, CY - 4.2, size=1.0, thick=0.15)
text("WYSOKIE NAPIECIE", 42, CY + 4.2, size=1.0, thick=0.15)
text("FVSP 3000 HV v0.3   TP: 1 V = 1 kV", W / 2, CY + 8, size=1.0, layer=pcbnew.B_SilkS, thick=0.15)

out = Path(__file__).resolve().parent / "fvsp_hv.kicad_pcb"
pcbnew.SaveBoard(str(out), board)

# ------------------------------------------------------- reguly odstepow
# Napiecia robocze do +-1,5 kV wzgledem masy. Grupy sieci i wymagane odstepy miedzi [mm]:
#   wysokie (AC, szyny przed i za rezystorem wyjsciowym) - do masy i sieci pomiarowych 8 mm, miedzy soba 8 mm
#   srodek dzielnika (polowa napiecia szyny)             - do masy i sieci pomiarowych 4 mm, do wysokich tej samej
#                                                          galezi 4 mm, do drugiej galezi 8 mm
#   niskie (masa, punkty pomiarowe)                      - miedzy soba 0,5 mm
WYSOKIE = {"AC": 0, "P_RAW": 1, "HV+": 1, "N_RAW": -1, "HV-": -1}      # znak galezi (AC nalezy do obu)
SRODEK = {"P_MID": 1, "N_MID": -1}
ODSTEP_HV, ODSTEP_SRODEK, ODSTEP_NISKI = 8.0, 4.0, 0.5


def wymagany_odstep(a, b):
    if a in SRODEK and b in WYSOKIE:
        a, b = b, a
    if a in WYSOKIE and b in WYSOKIE:
        return ODSTEP_HV
    if a in WYSOKIE and b in SRODEK:
        return ODSTEP_SRODEK if WYSOKIE[a] == SRODEK[b] else ODSTEP_HV
    if a in SRODEK and b in SRODEK:
        return ODSTEP_HV
    if a in WYSOKIE or b in WYSOKIE:
        return ODSTEP_HV
    if a in SRODEK or b in SRODEK:
        return ODSTEP_SRODEK
    return ODSTEP_NISKI


nazwy = sorted(nets)
with open(out.with_suffix(".kicad_dru"), "w", encoding="utf-8", newline="\n") as f:      # te same reguly dla DRC KiCada
    f.write("(version 1)\n# Wygenerowane przez gen_zasilacz_hv_kicad.py - odstepy wysokiego napiecia\n")
    for i, a in enumerate(nazwy):
        for b in nazwy[i + 1:]:
            if wymagany_odstep(a, b) > ODSTEP_NISKI:
                f.write(f'(rule "{a} do {b}" (constraint clearance (min {wymagany_odstep(a, b):g}mm)) '
                        f'(condition "A.NetName == \'{a}\' && B.NetName == \'{b}\'"))\n')

# ------------------------------------------------------- kontrola odstepow
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

shp = {}
for x, y, d, nn in pads_xy:
    shp.setdefault(nn, []).append(Point(x, y).buffer(d / 2, 64))
for x1, y1, x2, y2, w, nn in tracks_xy:
    shp.setdefault(nn, []).append(LineString([(x1, y1), (x2, y2)]).buffer(w / 2, 32))
shp = {k: unary_union(v) for k, v in shp.items()}
zle = []
print("Odstepy miedzy sieciami [mm] (jest / wymagane):")
rows = sorted((shp[a].distance(shp[b]) - wymagany_odstep(a, b), shp[a].distance(shp[b]), a, b)
              for i, a in enumerate(nazwy) for b in nazwy[i + 1:])
for zapas, d, a, b in rows:
    if zapas < 3.0:
        print(f"  {d:6.2f} / {wymagany_odstep(a, b):4.1f}  {a} - {b}" + ("   ZA MALO" if zapas < 0 else ""))
    if zapas < 0:
        zle.append((a, b))
edge = min(min(g.bounds[0], g.bounds[1], W - g.bounds[2], H - g.bounds[3]) for g in shp.values())
print(f"Najmniejszy odstep miedzi od krawedzi: {edge:.2f} mm")
print("Zapisano", out)
if zle:
    sys.exit(f"BLAD: {len(zle)} par sieci ma za maly odstep - plytki nie zamawiac")
