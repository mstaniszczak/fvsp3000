"""FVSP 3000 - zbiornik wody pod plyta stolu i wlew (CadQuery), wszystko do druku.

Podglad:  otworz ten plik w CQ-editor (F5) - pokazuje tylko zbiornik i wlew, w ukladzie ramy.
          ROZSUNIECIE unosi pokrywke i korek. Calosc: fvsp_rama.py albo fvsp_obudowa.py.
Eksport:  python fvsp_zbiornik.py  -> zbiornik_stl\\wanienka.stl, pokrywka.stl (rowkiem do gory),
          wlew.stl, korek.stl

Zbiornik lezy pod sklejka stolu w prawym tylnym narozniku ramy i nie wystaje ponizej profili.
  wanienka  slupki pod wkrety pokrywki, ucho do poprzeczki tylnej i ucho do prawej belki
            bocznej (sruby M5 w rowki profili), dwa krocce w lewej sciance: dolny (woda)
            i gorny (odpowietrzenie)
  pokrywka  plaska, od spodu rowek na uszczelke z filamentu TPU 1,75 mm, wkrety M3 x 8
            z lbem stozkowym
Uzupelnianie: wlew to otwarty kubek z korkiem, przykrecony za poprzeczka tylna, na prawo od
magazynku pisakow, z gora na poziomie stolu. Wezyk laczy dolny krociec zbiornika z kroccem
pod kubkiem (przechodzi pod poprzeczka tylna) - to naczynia polaczone, wiec woda dolana
do kubka splywa do zbiornika, a poziom w kubku pokazuje poziom w zbiorniku. Drugi wezyk
laczy gorny krociec zbiornika z rurka w kubku (odpowietrzenie ponad lustrem wody).
Wypustka w kubku oznacza poziom maksymalny.
"""

import functools

import importlib
import os
import sys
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
P, Czesc, box, walec, walec_y = w.P, w.Czesc, w.box, w.walec, w.walec_y

# ---------------------------------------------------------------- podglad
ROZSUNIECIE = 0.0         # mm; np. 20 unosi pokrywke i korek
POZYCJA_Y = "srodek"      # "przod" | "srodek" | "tyl" | "magazynek" | liczba (os pisaka, mm)
POZYCJA_X = "srodek"      # "lewo" | "srodek" | "prawo" | "pasek" | "gniazdo" | liczba (os pisaka, mm)


def _pozycja(pisak_y, pisak_x):
    return (P.pozycja_y(POZYCJA_Y if pisak_y is None else pisak_y),
            P.pozycja_x(POZYCJA_X if pisak_x is None else pisak_x))


@functools.lru_cache(maxsize=1)
def bryly():
    """Zwraca (wanienka, pokrywka, wlew, korek) w ukladzie ramy."""
    x0, x1, y0, y1 = P.zb_x0, P.zb_x1, P.zb_y0, P.zb_y1
    z0, zt, z1 = P.zb_z0, P.zb_zt, P.zb_z1
    sc, zs = P.zb_scianka, P.z_rama + P.prof / 2          # zs: os rowkow profili
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    wan = cq.Workplane("XY").box(x1 - x0, y1 - y0, zt - z0, centered=False).translate((x0, y0, z0))
    wneka = (cq.Workplane("XY").box(x1 - x0 - 2 * sc, y1 - y0 - 2 * sc, zt - z0, centered=False)
             .translate((x0 + sc, y0 + sc, z0 + P.zb_dno)).edges("|Z").fillet(3.0))
    wan = wan.cut(wneka)
    for x, y in P.zb_sruby:                                # slupki pod wkrety pokrywki (otwor slepy 2,6 mm)
        wan = wan.union(cq.Workplane("XY").circle(4.0).extrude(zt - z0 - P.zb_dno).translate((x, y, z0 + P.zb_dno)))
    for x, y in P.zb_sruby:
        wan = wan.cut(cq.Workplane("XY").circle(1.3).extrude(9.0).translate((x, y, zt - 9.0)))
    u, ut = P.zb_ucho, P.zb_ucho_t
    wan = wan.union(cq.Workplane("XY").box(u, ut, zt - z0, centered=False).translate((x0 - u, y1 - ut, z0)))      # ucho do poprzeczki tylnej
    wan = wan.cut(cq.Workplane("XZ").circle(2.65).extrude(-(ut + 2)).translate((x0 - u / 2, y1 - ut - 1, zs)))
    wan = wan.union(cq.Workplane("XY").box(ut, u, zt - z0, centered=False).translate((x1 - ut, y0 - u, z0)))      # ucho do belki bocznej
    wan = wan.cut(cq.Workplane("YZ").circle(2.65).extrude(ut + 2).translate((x1 - ut - 1, y0 - u / 2, zs)))
    d, dl = P.zb_krociec_d, P.zb_krociec_l
    for y, z, otwor in ((y1 - 32.0, z0 + P.zb_dno + d / 2 + 0.5, P.zb_krociec_otwor),      # dolny: woda
                        (y1 - 44.0, zt - d / 2 - 1.0, 3.0)):                               # gorny: odpowietrzenie
        wan = wan.union(cq.Workplane("YZ").circle(d / 2).extrude(dl).translate((x0 - dl, y, z)))
        wan = wan.cut(cq.Workplane("YZ").circle(otwor / 2).extrude(dl + sc + 2).translate((x0 - dl - 1, y, z)))

    pk = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - zt, centered=False).translate((x0, y0, zt))
    a, b, rw = x1 - x0 - sc, y1 - y0 - sc, P.zb_rowek_w   # uszczelka biegnie srodkiem grubosci scianki
    zewn = cq.Workplane("XY").box(a + rw, b + rw, P.zb_rowek_g, centered=(True, True, False)).edges("|Z").fillet(3.0)
    wewn = cq.Workplane("XY").box(a - rw, b - rw, P.zb_rowek_g, centered=(True, True, False)).edges("|Z").fillet(2.0)
    pk = pk.cut(zewn.cut(wewn).translate((xc, yc, zt)))
    for x, y in P.zb_sruby:                                # wkrety M3 z lbem stozkowym, na rowno z pokrywka
        pk = pk.cut(cq.Workplane("XY").circle(1.7).extrude(z1 - zt + 2).translate((x, y, zt - 1)))
        pk = pk.cut(cq.Workplane("XY").circle(3.2).workplane(offset=-1.7).circle(1.7).loft().translate((x, y, z1)))

    # --- wlew: kubek za poprzeczka tylna
    kx0, kx1, ky0, ky1, kz0, kz1 = P.wl_x0, P.wl_x1, P.wl_y0, P.wl_y1, P.wl_z0, P.wl_z1
    ks = P.wl_scianka
    kyc = (ky0 + ky1) / 2
    kub = cq.Workplane("XY").box(kx1 - kx0, ky1 - ky0, kz1 - kz0, centered=False).translate((kx0, ky0, kz0))
    kub = kub.cut(cq.Workplane("XY").box(kx1 - kx0 - 2 * ks, ky1 - ky0 - 2 * ks, kz1 - kz0, centered=False)
                  .translate((kx0 + ks, ky0 + ks, kz0 + ks)).edges("|Z").fillet(2.0))
    zu = P.magazynek_z0 - 0.5                              # ucho miesci sie pod magazynkiem pisakow
    kub = kub.union(cq.Workplane("XY").box(u, ut, zu - kz0, centered=False).translate((kx0 - u, ky0, kz0)))       # ucho do poprzeczki tylnej
    kub = kub.cut(cq.Workplane("XZ").circle(2.65).extrude(-(ut + 2)).translate((kx0 - u / 2, ky0 - 1, zs)))
    kxc = (kx0 + kx1) / 2
    yw, yo = ky0 + ks + 6.5, ky1 - ks - 6.5                # krociec wody i rurka odpowietrzenia (jeden za drugim)
    kub = kub.union(cq.Workplane("XY").circle(d / 2).extrude(dl).translate((kxc, yw, kz0 - dl)))
    kub = kub.cut(cq.Workplane("XY").circle(P.zb_krociec_otwor / 2).extrude(dl + ks + 2).translate((kxc, yw, kz0 - dl - 1)))
    kub = kub.union(cq.Workplane("XY").circle(d / 2).extrude(kz1 - 3.0 - (kz0 - dl)).translate((kxc, yo, kz0 - dl)))
    kub = kub.cut(cq.Workplane("XY").circle(1.5).extrude(kz1 - kz0 + dl).translate((kxc, yo, kz0 - dl - 1)))
    kub = kub.union(cq.Workplane("XY").box(8.0, 1.2, 1.0, centered=False)                                          # znacznik MAX
                    .translate((kx0 + ks, ky1 - ks - 1.2, P.zb_z_max - 0.5)))
    kor = cq.Workplane("XY").box(kx1 - kx0, ky1 - ky0, P.wl_korek, centered=False).translate((kx0, ky0, kz1))
    luz = 0.25
    kolnierz = (cq.Workplane("XY").box(kx1 - kx0 - 2 * ks - 2 * luz, ky1 - ky0 - 2 * ks - 2 * luz, 2.0, centered=False)
                .translate((kx0 + ks + luz, ky0 + ks + luz, kz1 - 2.0)).edges("|Z").fillet(1.7))
    kolnierz = kolnierz.cut(cq.Workplane("XY").box(kx1 - kx0 - 2 * ks - 2 * luz - 3, ky1 - ky0 - 2 * ks - 2 * luz - 3, 2.0,
                                                   centered=False)
                            .translate((kx0 + ks + luz + 1.5, ky0 + ks + luz + 1.5, kz1 - 2.0)))
    kor = kor.union(kolnierz)
    return wan.val(), pk.val(), kub.val(), kor.val()


def zbuduj(pisak_y=None, pisak_x=None, rozsuniecie=0.0) -> list:
    """Czesci zbiornika i wlewu (nieruchome)."""
    wan, pk, kub, kor = bryly()
    if rozsuniecie:
        pk, kor = pk.translate((0, 0, rozsuniecie)), kor.translate((0, 0, rozsuniecie))
    return [
        Czesc("zbiornik wody - wanienka (druk)", wan, "zbiornik",
              styk=("zbiornik wody", "poprzeczka tylna", "belka boczna prawa")),
        Czesc("zbiornik wody - pokrywka (druk)", pk, "pokrywka", styk=("zbiornik wody", "plyta stolu")),
        Czesc("wlew wody - kubek (druk)", kub, "wlew", styk=("wlew wody", "poprzeczka tylna", "plyta stolu")),
        Czesc("wlew wody - korek (druk)", kor, "pokrywka", styk=("wlew wody", "plyta stolu")),
    ]


if "show_object" in globals():                      # CQ-editor: same czesci tego pliku
    w.pokaz(show_object, zbuduj(rozsuniecie=ROZSUNIECIE))      # noqa: F821

if __name__ == "__main__" and "show_object" not in globals():
    stl = _TU / "zbiornik_stl"
    stl.mkdir(exist_ok=True)
    wan, pk, kub, kor = bryly()
    do_druku = {"wanienka": wan,
                "pokrywka": pk.rotate((0, P.zb_y0, P.zb_z1), (1, P.zb_y0, P.zb_z1), 180),      # rowek do gory
                "wlew": kub,
                "korek": kor.rotate((0, P.wl_y0, P.z_stol), (1, P.wl_y0, P.z_stol), 180)}      # plaska strona do stolu
    for nazwa, b in do_druku.items():
        cq.exporters.export(cq.Workplane("XY").add(b), str(stl / (nazwa + ".stl")), tolerance=0.02, angularTolerance=0.2)
        bb = b.BoundingBox()
        print(f"{nazwa}: {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.1f} mm, {b.Volume() / 1000:.0f} cm3, bryl: {len(b.Solids())}")
    print(f"Pojemnosc do poziomu MAX ok. {P.zb_pojemnosc_ml:.0f} ml; zapisano zbiornik_stl\\")
