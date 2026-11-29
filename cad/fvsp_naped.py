"""FVSP 3000 - naped osi Y i X: silniki, kola, rolki zwrotne, paski w rowkach profili (CadQuery).

Paski biegna dookola profili, w petlach pionowych: pasek Y w gornym i dolnym rowku belki bocznej
2040 i przez jej srodkowa komore (silniki leza poziomo na przodzie ramy, w poprzek, po jednym na strone),
pasek X w gornym i dolnym rowku belki X (silnik za lewym koncem belki). Wsporniki drukowane sa w fvsp_wsporniki.py.

Podglad:  otworz ten plik w CQ-editor (F5) - pokazuje tylko naped, w ukladzie ramy.
          Calosc: fvsp_rama.py (rama + wszystkie zespoly) albo fvsp_obudowa.py (z obudowa).
"""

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
POZYCJA_Y = "srodek"      # "przod" | "srodek" | "tyl" | "magazynek" | liczba (os pisaka, mm)
POZYCJA_X = "srodek"      # "lewo" | "srodek" | "prawo" | "pasek" | "gniazdo" | liczba (os pisaka, mm)


def _pozycja(pisak_y, pisak_x):
    return (P.pozycja_y(POZYCJA_Y if pisak_y is None else pisak_y),
            P.pozycja_x(POZYCJA_X if pisak_x is None else pisak_x))


def walec_x(x0, yc, zc, d, h) -> cq.Shape:
    """Walec o osi rownoleglej do X."""
    return cq.Workplane("YZ").circle(d / 2).extrude(h).translate((x0, yc, zc)).val()


def zbuduj(pisak_y=None, pisak_x=None) -> list:
    """Czesci napedu dla polozenia pisaka (pisak_y, pisak_x); silnik X jedzie z brama."""
    py, _px = _pozycja(pisak_y, pisak_x)
    c = []
    W, m, r, t = P.rama_x, P.prof, P.kolo_podz / 2, P.pasek_t

    # --- os Y: petla pionowa w belce bocznej 2040. Gorny bieg w gornym rowku, dolny wraca srodkowa komora
    #     profilu. Silniki leza poziomo na przodzie ramy, w poprzek, do srodka; kolo napedowe przed poczatkiem
    #     belki, z tylu rolka zwrotna w napinaczu.
    zp, yf, yt = P.z_pas_y, P.kolo_y_przod, P.kolo_y_tyl
    wal = 2 + P.silnik_wal
    for strona, xb in (("lewa", 0.0), ("prawa", W - m)):
        lewa = strona == "lewa"
        xo = xb + m / 2
        x_cz = m + P.silnik_y_sciana if lewa else W - m - P.silnik_y_sciana         # czolo silnika
        sil = w.nema17(wal_l=0.0).rotate((0, 0, 0), (0, 1, 0), -90 if lewa else 90).translate((x_cz, yf, zp))
        c.append(Czesc(f"silnik Y {strona} NEMA17", sil, "silnik", styk=("wspornik silnika Y", "wal silnika Y")))
        c.append(Czesc(f"wal silnika Y {strona}", walec_x(x_cz - wal if lewa else x_cz, yf, zp, 5.0, wal), "kolo",
                       styk=("silnik Y", "kolo napedowe Y", "pasek Y", "wspornik silnika Y")))
        c.append(Czesc(f"kolo napedowe Y {strona}", walec_x(xo - P.kolo_h / 2, yf, zp, P.kolo_d, P.kolo_h), "kolo",
                       styk=("pasek Y", "wspornik silnika Y")))
        c.append(Czesc(f"rolka zwrotna Y {strona}", walec_x(xo - P.rolka_h / 2, yt, zp, P.kolo_d, P.rolka_h), "kolo",
                       styk=("pasek Y", "napinacz rolki Y", "sanki rolki Y")))
        for k, dz in enumerate((r, -r), 1):                # 1 - bieg gorny (w nim zacisk paska Y), 2 - dolny, w komorze profilu
            c.append(Czesc(f"pasek Y {strona} {k}", box(xo - 3, yf, zp + dz - t / 2, xo + 3, yt, zp + dz + t / 2), "pasek",
                           styk=("kolo napedowe Y", "rolka zwrotna Y", "wal silnika Y", "belka boczna", "wspornik",
                                 "napinacz", "sanki", "zacisk paska Y")))

    # --- os X: petla pionowa wokol belki X. Gorny bieg w gornym rowku, dolny w dolnym; kola w osi belki
    #     na jej koncach. Silnik za kolem, nad lewa belka boczna.
    zx, yo = P.z_silnik_x, P.belka_os(py)
    xl, xp = P.kolo_x_os, W - P.kolo_x_os_p
    sil_x = (w.nema17(wal_l=P.silnik_wal).rotate((0, 0, 0), (1, 0, 0), 90)
             .translate((xl, P.silnik_x_czolo(py), zx)))                               # wal w strone -Y
    c.append(Czesc("silnik X NEMA17", sil_x, "silnik", ruch="brama", styk=("kolo napedowe X", "pasek X")))
    c.append(Czesc("kolo napedowe X", walec_y(xl, yo - P.kolo_h / 2, zx, P.kolo_d, P.kolo_h), "kolo", ruch="brama"))
    c.append(Czesc("rolka zwrotna X", walec_y(xp, yo - P.rolka_h / 2, zx, P.kolo_d, P.rolka_h), "kolo", ruch="brama"))
    for k, dz in enumerate((r, -r), 1):                  # 1 - bieg gorny (lapie go zabierak glowicy), 2 - dolny
        c.append(Czesc(f"pasek X {k}", box(xl, yo - 3, zx + dz - t / 2, xp, yo + 3, zx + dz + t / 2), "pasek", ruch="brama"))
    return c


if "show_object" in globals():                      # CQ-editor: same czesci tego pliku
    w.pokaz(show_object, zbuduj())                  # noqa: F821
