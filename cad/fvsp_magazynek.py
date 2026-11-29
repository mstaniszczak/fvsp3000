"""FVSP 3000 - pas serwisowy za arkuszem: pasek do rozpisywania i magazynek pisakow (CadQuery).

Podglad:  otworz ten plik w CQ-editor (F5) - pokazuje tylko pas serwisowy, w ukladzie ramy.
          Calosc: fvsp_rama.py (rama + wszystkie zespoly) albo fvsp_obudowa.py (z obudowa).
Na razie sa to zarezerwowane objetosci ("REZERWA") i pisaki w gniazdach; wlasciwe gniazda
(skuwki, gabka, uszczelnienie) beda projektowane po zmierzeniu rapidografow.
Pasek do rozpisywania lezy na wypuscie sklejki stolu; magazynek siega od powierzchni stolu
w dol do P.magazynek_z0 (nizej jest miejsce na mocowania obudowy).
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


def zbuduj(pisak_y=None, pisak_x=None) -> list:
    """Czesci pasa serwisowego (nieruchome, polozenie pisaka nie ma znaczenia)."""
    c = []
    gx, gy = P.gniazda_x, P.gniazda_y
    y0p, y1p = gy - P.pas_g / 2, gy + P.pas_g / 2
    c.append(Czesc("REZERWA pasek do rozpisywania",
                   box(P.pasek_x0, gy - P.pasek_w / 2, P.z_stol, P.pasek_x0 + P.pasek_l, gy + P.pasek_w / 2,
                       P.z_stol + 1.0), "rez_pasek", rodzaj="rezerwa"))
    c.append(Czesc("REZERWA magazynek pisakow", box(gx[0] - 13, y0p, P.magazynek_z0, gx[-1] + 13, y1p, P.z_stol),
                   "rez_mag", rodzaj="rezerwa"))
    for i, x in enumerate(gx[1:], 2):                   # gniazdo 1 puste: jego pisak jest w glowicy
        c.append(Czesc(f"pisak zaparkowany {i}", walec(x, gy, P.z_stol + 5, P.pisak_d, P.pisak_l),
                       "pisak", rodzaj="odniesienie"))
    return c


if "show_object" in globals():                      # CQ-editor: same czesci tego pliku
    w.pokaz(show_object, zbuduj())                  # noqa: F821
