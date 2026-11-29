"""FVSP 3000 - czesci drukowane ramy i napedu (CadQuery).

Podglad:  otworz ten plik w CQ-editor (F5) - pokazuje same czesci drukowane, w ukladzie ramy.
          Calosc: fvsp_rama.py (rama + wszystkie zespoly) albo fvsp_obudowa.py (z obudowa).
Eksport:  python fvsp_wsporniki.py  -> wsporniki_stl\\*.stl

Czesci (lewa i prawa sa lustrzane, chyba ze napisano inaczej):
  wspornik silnika Y   scianka z otworem pod kolnierz NEMA17, przykrecona do wewnetrznych rowkow belki
                       bocznej (2 x M5) i fartuchem do przedniej sciany poprzeczki przedniej (2 x M5);
                       dno pod kolem zamyka ja w katownik. Silnik lezy poziomo, w poprzek, do srodka ramy.
  napinacz rolki Y     przykrecony do czola belki bocznej (2 x M5 w gwintowane otwory osiowe profilu),
                       z oknami na oba biegi paska. W kanale jezdza sanki z rolka; sruba M4 przez tylna
                       scianke ciagnie sanki do tylu. Naciag paska dociska napinacz do czola belki.
  sanki rolki          widelki z osia (kolek 5 x 16) i gniazdem na nakretke M4; te same dla osi Y i X.
  wspornik bramy       laczy wozek Y (na zewnetrznej scianie belki bocznej) z belka X: scianka przy wozku
                       (4 x M3), polka nad belka boczna, listwa przed belka X (2 x M5 do jej przedniego
                       rowka). Lewy ma scianke silnika X z zebrem, prawy kanal napinacza rolki X.
  zacisk paska Y / X   grzebien: w rowek profilu wchodzi srodkowy zab, a od niego w obie strony ida
                       zebate palce POD oba konce paska; listwa nad paskiem dociska go do zebow.
                       Tu pasek sie laczy - konce wsuwa sie w grzebien z boku, przed zalozeniem na profil;
                       w rowku scianki nie pozwalaja im wypasc. Zacisk Y przykrecony 2 x M3 przez slupek
                       wspornika bramy, zacisk X 2 x M3 od gory (do glowicy). Drukowac na boku.
Gwinty w druku: tulejki wtapiane M3 (otwor 4,0 mm).
"""

import importlib
import os
import sys
from functools import lru_cache
from pathlib import Path

import cadquery as cq

try:
    _TU = Path(__file__).resolve().parent
except NameError:                      # starsze wersje CQ-editor nie ustawiaja __file__
    _TU = Path(os.getcwd())
if str(_TU) not in sys.path:
    sys.path.insert(0, str(_TU))
import fvsp_wspolne as w

if "show_object" in globals():         # plik uruchomiony wprost w CQ-editor: wez aktualne parametry
    w = importlib.reload(w)
P, Czesc = w.P, w.Czesc

# ---------------------------------------------------------------- podglad
POZYCJA_Y = "srodek"      # "przod" | "srodek" | "tyl" | "magazynek" | liczba (os pisaka, mm)
POZYCJA_X = "srodek"

FARTUCH = 5.0             # grubosc fartucha przy poprzeczce
ZEBRO = 6.0               # grubosc zeber, den i scianek usztywniajacych
M5, M4, M3, OS, TULEJKA = 5.3, 4.3, 3.4, 5.1, 4.0    # otwory: przelotowe, os rolki, tulejka wtapiana M3
PALEC = 2.3               # grubosc palca grzebienia pod paskiem
GRZEBIEN_L = 38.0         # dlugosc grzebienia: zab srodkowy 6 mm + 2 palce po 16 mm (8 zebow)


def _box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _otwor_x(d, x0, x1, y, z):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def _otwor_y(d, y0, y1, x, z):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def _suma(bryly):
    out = bryly[0]
    for b in bryly[1:]:
        out = out.union(b)
    return out


def _lustro(s: cq.Shape) -> cq.Shape:
    return s.mirror("YZ", (P.rama_x / 2, 0, 0))


def _nema_x(bryla, x0, x1, y, z):
    """Otwor pod kolnierz silnika NEMA17 i 4 sruby M3 w sciance prostopadlej do X."""
    bryla = bryla.cut(_otwor_x(22.5, x0, x1, y, z))
    for dy in (-15.5, 15.5):
        for dz in (-15.5, 15.5):
            bryla = bryla.cut(_otwor_x(M3, x0, x1, y + dy, z + dz))
    return bryla


def _sanki():
    """Sanki rolki w ukladzie lokalnym: os rolki wzdluz X w punkcie 0, naciag w strone +Y."""
    r, a0, a1 = P.kolo_d / 2, P.rolka_h / 2 + 0.25, P.rolka_h / 2 + 3.25
    s1, h = r + P.napinacz_tyl, r + 0.5
    b = _suma([_box(-a1, -P.napinacz_przod, -h, -a0, s1, h), _box(a0, -P.napinacz_przod, -h, a1, s1, h),
               _box(-a1, s1 - 5.0, -h, a1, s1, h)])
    b = b.cut(_otwor_x(OS, -a1 - 1, a1 + 1, 0, 0)).cut(_otwor_y(M4, s1 - 6, s1 + 1, 0, 0))
    nakretka = cq.Workplane("XZ").polygon(6, 8.1).extrude(-3.4).translate((0, s1 - 5.0, 0))     # M4, klucz 7
    return b.cut(nakretka)


def _grzebien(nad):
    """Zebata czesc zacisku paska w ukladzie lokalnym: pasek wzdluz X, W = 0 na powierzchni profilu.
    nad - polozenie grzbietu paska wzgledem powierzchni profilu. Bez listwy mocujacej (dodaje ja wywolujacy)."""
    L, v = GRZEBIEN_L / 2, 2.8
    czubki, korzen = nad - 1.38, nad - 0.63                    # wierzcholki i podstawy zebow paska
    b = _suma([_box(-L, -v, nad, L, v, 1.0),                    # listwa dociskajaca grzbiet paska
               _box(-3.0, -v, czubki - PALEC, 3.0, v, 1.0),     # zab srodkowy: miedzy koncami paska
               _box(-L, -v, czubki - PALEC, L, v, czubki)])     # palce pod paskiem
    for k in range(8):                                          # zeby co 2 mm wchodza miedzy zeby paska
        for znak in (1, -1):
            u = znak * (3.5 + 2.0 * k + 0.45)
            b = b.union(_box(u - 0.45, -v, czubki, u + 0.45, v, korzen - 0.05))
    return b


@lru_cache(maxsize=None)
def stale():
    """Nieruchome czesci lewej strony w ukladzie ramy: (wspornik silnika Y, napinacz rolki Y, sanki rolki Y)."""
    m, sc, zr, zp, zc = P.prof, P.silnik_y_sciana, P.z_rama, P.z_poprzeczki, P.z_pas_y
    xs, xo = m + sc, m / 2
    # --- wspornik silnika Y (przod)
    k0, yb0, yf = P.plyta_y0, P.szyna_y0, P.kolo_y_przod
    s = _suma([_box(m, 0, zr, xs, k0, zc + P.silnik / 2 + 0.5),               # scianka silnika, dalej przy belce
               _box(m, k0 - FARTUCH, zr, m + 30.0, k0, zp),                   # fartuch na poprzeczce przedniej
               _box(0, 0, zr, xs, yb0 - 0.5, zr + ZEBRO)])                    # dno pod kolem: ze scianka tworzy katownik
    s = _nema_x(s, m - 1, xs + 1, yf, zc)
    for z in (zr + m / 2, zr + 1.5 * m):                                      # do rowkow wewnetrznych belki 2040
        s = s.cut(_otwor_x(M5, m - 1, xs + 1, (yb0 + k0 - FARTUCH) / 2, z))
    for x in (m + 12.0, m + 24.0):
        s = s.cut(_otwor_y(M5, k0 - FARTUCH - 1, k0 + 1, x, zr + m / 2))
    # --- napinacz rolki Y (tyl): przykrecony do czola belki
    yb1, yr, cz = P.szyna_y0 + P.szyna_y_l, P.kolo_y_tyl, P.napinacz_czolo
    ye, zt = yr + P.napinacz_zasieg, P.z_boczne + 1.0
    pol = P.rolka_h / 2 + 3.25 + 0.25                                         # polowa szerokosci kanalu
    x0, x1 = xo - pol - 4.0, xo + pol + 4.0
    zd = zc - P.kolo_d / 2 - 1.0 - 3.7                                        # spod dna kanalu (pod nim dostep do dolnej sruby)
    r = _suma([_box(x0, yb1, zr, x1, yb1 + cz, zt),                           # plyta czolowa
               _box(x0, yb1 + cz, zd, x1, ye, zd + 3.7),                      # dno kanalu
               _box(x0, yb1 + cz, zd, xo - pol, ye, zt), _box(xo + pol, yb1 + cz, zd, x1, ye, zt),   # scianki kanalu
               _box(x0, ye - P.napinacz_sciana, zd, x1, ye, zt)])             # scianka ze sruba napinajaca
    for z in (zr + m / 2, zr + 1.5 * m):                                      # sruby M5 w czolo belki, lby zaglebione
        r = r.cut(_otwor_y(M5, yb1 - 1, yb1 + cz + 1, xo, z)).cut(_otwor_y(9.8, yb1 + cz - 3.2, yb1 + cz + 1, xo, z))
    r = r.cut(_box(xo - 4.0, yb1 - 1, P.z_pas_y2 - 4.0, xo + 4.0, yb1 + cz + 1, P.z_pas_y2 + 4.5))     # okno: bieg dolny (komora profilu)
    r = r.cut(_box(xo - 3.6, yb1 - 1, P.z_pas_y1 - 2.5, xo + 3.6, yb1 + cz + 1, zt + 1))               # okno: bieg gorny (rowek)
    r = r.cut(_otwor_y(M4, ye - P.napinacz_sciana - 1, ye + 1, xo, zc))
    r = r.cut(_otwor_y(5.5, ye - P.napinacz_sciana - 1, ye + 1, xo, zr + 1.5 * m))                     # dostep klucza do gornej sruby
    sanki = _sanki().translate((xo, yr, zc))
    return s.val(), r.val(), sanki.val()


@lru_cache(maxsize=None)
def brama():
    """Czesci jadace z brama, w ukladzie: X jak w ramie (lewa strona), Y = 0 w osi belki X.
    Zwraca (wspornik lewy, wspornik prawy, sanki rolki X, zacisk paska Y); prawy i sanki sa tu jeszcze
    w ukladzie lewej strony (do odbicia)."""
    t, l = P.wspornik_bramy_t, P.wspornik_bramy_l
    xs1 = -P.wozek_H
    xs0 = xs1 - t
    zsz, zb0, zpol, zb, zx = P.z_szyna_y, P.z_boczne, P.z_polka_bramy, P.z_belka, P.z_silnik_x
    bp, bt = -P.belka_t / 2, P.belka_t / 2
    ysc0, ysc1 = bt - 1.0, bt - 1.0 + P.silnik_x_sciana                       # scianka za belka X
    xz = -P.wystaje_bok                                                        # zewnetrzna krawedz polki
    zg = zb + P.belka_h
    z_wozek = zsz + P.wozek_w / 2                                              # gora wozka Y (wystaje ponad belke boczna)
    z_m3 = (z_wozek + 1.0 + zpol) / 2                                          # sruby zacisku paska Y: w polowie jego wysokosci nad wozkiem
    ob, ol = P.wozek_otwory[0] / 2, P.wozek_otwory[1] / 2

    def wspolne(xb):
        xe = xb + 35.0
        s = _suma([_box(xs0, -l / 2, zsz - ob - 4.0, xs1, l / 2, z_wozek + 0.5),       # scianka przy wozku Y
                   _box(xs0, bp - t, z_wozek + 0.5, xs1, ysc0, zpol),          # slupek do polki (do niego zacisk paska Y)
                   _box(xz, bp - t, zpol, xe, ysc0, zb)])                      # polka nad belka boczna
        for dy in (-ol, ol):                                                   # wozek MGN12H: 4 x M3, rozstaw 20 x 20
            for dz in (-ob, ob):
                s = s.cut(_otwor_x(M3, xs0 - 1, xs1 + 1, dy, zsz + dz)).cut(_otwor_x(6.2, xs0 - 1, xs0 + 3.0, dy, zsz + dz))
        for y in (-10.0, 3.0):                                                 # zacisk paska Y: 2 x M3 przez slupek
            s = s.cut(_otwor_x(M3, xs0 - 1, xs1 + 1, y, z_m3)).cut(_otwor_x(6.2, xs0 - 1, xs0 + 2.5, y, z_m3))
        s = s.cut(_box(xb, -4.0, zb - 1.0, xe + 1, 4.0, zb + 1))               # rowek pod dolny bieg paska X
        return s, xe

    def listwa(x0, xb, xe):
        s = _box(x0, bp - t, zb, xe, bp, zg)
        for x in (xb + 10.0, xb + 28.0):
            s = s.cut(_otwor_y(M5, bp - t - 1, bp + 1, x, zx))
        return s

    # --- lewy: scianka silnika X za belka, zamknieta zebrem bocznym w katownik
    xb, xk = P.belka_x0, P.kolo_x_os
    s, xe = wspolne(xb)
    s = s.cut(_box(xk - P.kolo_d / 2 - 2, -P.kolo_h / 2 - 1.5, zx - P.kolo_d / 2 - 1, xb, P.kolo_h / 2 + 1.5, zb + 1))   # kieszen pod kolo X
    sc = _box(xz, ysc0, zpol, xb - 0.5, ysc1, zx + P.silnik / 2 + 0.5)
    sc = sc.cut(_otwor_y(22.5, ysc0 - 1, ysc1 + 1, xk, zx))
    for dx in (-15.5, 15.5):
        for dz in (-15.5, 15.5):
            sc = sc.cut(_otwor_y(M3, ysc0 - 1, ysc1 + 1, xk + dx, zx + dz))
    lewy = s.union(listwa(xb, xb, xe)).union(sc).union(_box(xz, bp - t, zb, xz + ZEBRO, ysc1, zx + P.silnik / 2 + 0.5))
    # --- prawy: kanal napinacza rolki X (sanki jada wzdluz X, sruba M4 przez scianke zewnetrzna)
    xb, xk = P.belka_x_odstep_p, P.kolo_x_os_p
    pol = P.rolka_h / 2 + 3.25 + 0.25
    xw = xk - P.napinacz_zasieg                                                # zewnetrzna powierzchnia scianki ze sruba
    s, xe = wspolne(xb)
    s = s.union(listwa(xb, xb, xe))
    s = s.union(_suma([_box(xw, bp - t, zb, xb - 0.5, -pol, zg),               # policzek przedni kanalu
                       _box(xw, pol, zb, xb - 0.5, ysc1, zg),                  # policzek tylny
                       _box(xw, ysc0, zpol, xb - 0.5, ysc1, zg),               # i jego polaczenie z polka
                       _box(xw, bp - t, zpol, xw + P.napinacz_sciana, ysc1, zg)]))      # scianka ze sruba
    s = s.cut(_box(xw + P.napinacz_sciana, -pol, zx - P.kolo_d / 2 - 1.0, xb, pol, zg + 1))      # kanal sanek
    s = s.cut(_otwor_x(M4, xw - 1, xw + P.napinacz_sciana + 1, 0, zx))
    sanki = _sanki().rotate((0, 0, 0), (0, 0, 1), 90).translate((xk, 0, zx))   # naciag w strone -X (na zewnatrz)
    # --- zacisk paska Y: grzebien wzdluz Y, listwa siega do slupka wspornika (tam tulejki M3)
    g = _grzebien(-P.pasek_y_wglab).union(_box(-16.0, -4.0, 1.0, 9.0, P.prof / 2 + 1.0, P.polka_bramy_od))   # czesc pod polka, nad belka
    g = g.union(_box(-16.0, P.prof / 2, z_wozek + 1.0 - zb0, 9.0, P.prof / 2 - xs1, P.polka_bramy_od))       # i nad wozkiem Y, do slupka
    g = g.union(_box(-GRZEBIEN_L / 2, -4.0, 1.0, GRZEBIEN_L / 2, 6.0, 5.0))                                   # konce nizsze (nad nimi silnik X)
    for u in (-10.0, 3.0):
        g = g.cut(cq.Workplane("XZ").circle(TULEJKA / 2).extrude(6.5).translate((u, P.prof / 2 - xs1, z_m3 - zb0)))
    g = g.rotate((0, 0, 0), (0, 0, 1), 90).translate((P.prof / 2, 0, zb0))
    return lewy.val(), s.val(), sanki.val(), g.val()


@lru_cache(maxsize=None)
def zacisk_x():
    """Zacisk paska X w ukladzie: X = 0 w osi pisaka, Y = 0 w osi belki X, Z jak w ramie."""
    g = _grzebien(P.kolo_podz / 2 + 0.75 - P.prof / 2).union(_box(-GRZEBIEN_L / 2, -6.0, 1.0, GRZEBIEN_L / 2, 6.0, 7.0))
    for u in (-13.0, 13.0):
        g = g.cut(cq.Workplane("XY").circle(TULEJKA / 2).extrude(-6.0).translate((u, 0, 7.0)))
    return g.translate((0, 0, P.z_belka + P.belka_h)).val()


def _pozycja(pisak_y, pisak_x):
    return (P.pozycja_y(POZYCJA_Y if pisak_y is None else pisak_y),
            P.pozycja_x(POZYCJA_X if pisak_x is None else pisak_x))


STYK_STALE = ("belka boczna", "poprzeczka", "pasek Y", "silnik Y", "wal silnika Y", "kolo napedowe Y", "rolka zwrotna Y",
              "sanki rolki Y", "napinacz rolki Y")
STYK_BRAMA = ("pasek Y", "belka boczna")


def zbuduj(pisak_y=None, pisak_x=None) -> list:
    """Czesci drukowane dla polozenia pisaka (pisak_y, pisak_x); wsporniki bramy i zaciski jada z brama / glowica."""
    py, px = _pozycja(pisak_y, pisak_x)
    sil, nap, san = stale()
    bl, bpr, sanx, gy = brama()
    yo = P.belka_os(py)
    c = []
    for strona, f in (("lewy", lambda s: s), ("prawy", _lustro)):
        c.append(Czesc(f"wspornik silnika Y {strona} (druk)", f(sil), "druk", styk=STYK_STALE, dokladnie=True))
        c.append(Czesc(f"napinacz rolki Y {strona} (druk)", f(nap), "druk", styk=STYK_STALE, dokladnie=True))
        c.append(Czesc(f"sanki rolki Y {strona} (druk)", f(san), "druk2", styk=STYK_STALE, dokladnie=True))
        c.append(Czesc(f"zacisk paska Y {strona} (druk)", f(gy.translate((0, yo, 0))), "druk", ruch="brama",
                       styk=STYK_BRAMA, dokladnie=True))
    c.append(Czesc("wspornik bramy lewy (druk)", bl.translate((0, yo, 0)), "druk2", ruch="brama", styk=STYK_BRAMA,
                   dokladnie=True))
    c.append(Czesc("wspornik bramy prawy (druk)", _lustro(bpr.translate((0, yo, 0))), "druk2", ruch="brama",
                   styk=STYK_BRAMA, dokladnie=True))
    c.append(Czesc("sanki rolki X (druk)", _lustro(sanx.translate((0, yo, 0))), "druk", ruch="brama", dokladnie=True))
    c.append(Czesc("zacisk paska X (druk)", zacisk_x().translate((px, yo, 0)), "druk", ruch="glowica", dokladnie=True))
    return c


if "show_object" in globals():                      # CQ-editor: same czesci tego pliku
    w.pokaz(show_object, zbuduj())                  # noqa: F821

if __name__ == "__main__" and "show_object" not in globals():
    sil, nap, san = stale()
    bl, bpr, sanx, gy = brama()
    stl = _TU / "wsporniki_stl"
    stl.mkdir(exist_ok=True)
    for nazwa, s in (("wspornik_silnika_Y_lewy", sil), ("wspornik_silnika_Y_prawy", _lustro(sil)),
                     ("napinacz_rolki_Y_lewy", nap), ("napinacz_rolki_Y_prawy", _lustro(nap)),
                     ("sanki_rolki_3szt", san),
                     ("wspornik_bramy_lewy", bl), ("wspornik_bramy_prawy", _lustro(bpr)),
                     ("zacisk_paska_Y_lewy", gy), ("zacisk_paska_Y_prawy", _lustro(gy)),
                     ("zacisk_paska_X", zacisk_x())):
        cq.exporters.export(cq.Workplane("XY").add(s), str(stl / (nazwa + ".stl")), tolerance=0.01, angularTolerance=0.1)
        b = s.BoundingBox()
        print(f"{nazwa}: {b.xlen:.0f} x {b.ylen:.0f} x {b.zlen:.0f} mm, {s.Volume() / 1000:.1f} cm3, bryl: {len(s.Solids())}")
    print("zapisano wsporniki_stl\\")
