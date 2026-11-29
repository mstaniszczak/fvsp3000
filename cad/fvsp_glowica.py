"""FVSP 3000 - glowica: wozek X, plyta, zabierak paska, uchwyt pisaka, pisak (CadQuery).

Podglad:  otworz ten plik w CQ-editor (F5) - pokazuje tylko glowice, w ukladzie ramy.
          Calosc: fvsp_rama.py (rama + wszystkie zespoly) albo fvsp_obudowa.py (z obudowa).
Glowica jest za belka bramy. Czesci maja na razie ksztalt uproszczony; "REZERWA obwiednia"
to miejsce zarezerwowane na wlasciwy mechanizm (podnoszenie, widelki, zmiana pisaka).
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
    """Czesci glowicy dla polozenia pisaka (pisak_y, pisak_x)."""
    py, px = _pozycja(pisak_y, pisak_x)
    c = []
    bt = P.belka_tyl(py)
    bp, yo = P.belka_przod(py), P.belka_os(py)
    zg = P.z_belka + P.belka_h
    c.append(Czesc("wozek X MGN12C", box(px - P.wozek_x_l / 2, bt + P.wozek_h1, P.z_szyna_x - P.wozek_w / 2,
                                         px + P.wozek_x_l / 2, bt + P.wozek_H, P.z_szyna_x + P.wozek_w / 2),
                   "wozek", ruch="glowica", styk=("prowadnica X",)))
    c.append(Czesc("plyta glowicy", box(px - 22, bt + P.wozek_H, P.z_belka, px + 22, bt + P.wozek_H + 5, zg + 7),
                   "alu", ruch="glowica"))
    # zabierak siega nad belke; od spodu przykrecony jest do niego zacisk paska X (fvsp_wsporniki.py)
    c.append(Czesc("zabierak paska X (druk)", box(px - 19, yo - 6, zg + 7, px + 19, bt + P.wozek_H, zg + 12),
                   "druk", ruch="glowica"))
    c.append(Czesc("uchwyt pisaka (druk)", box(px - P.uchwyt_pol_w, bt + P.wozek_H + 5, P.z_belka + 4,
                                               px + P.uchwyt_pol_w, py + 10, P.z_belka + 44), "druk", ruch="glowica",
                   styk=("pisak w glowicy",)))
    c.append(Czesc("pisak w glowicy", walec(px, py, P.z_stol, P.pisak_d, P.pisak_l), "pisak", rodzaj="odniesienie",
                   ruch="glowica", styk=("uchwyt pisaka", "arkusz A2", "REZERWA")))
    # obwiednia glowicy: czesc wozkowa (szeroka, obejmuje belke) i czesc przy pisaku (waska)
    c.append(Czesc("REZERWA obwiednia glowicy - wozek",
                   box(px - P.glowica_pol_w, bp, P.z_belka, px + P.glowica_pol_w, bt + P.wozek_H + 5,
                       zg + 14), "rez_glowica", rodzaj="rezerwa", ruch="glowica"))
    c.append(Czesc("REZERWA obwiednia glowicy - pisak",
                   box(px - P.uchwyt_pol_w, bt + P.wozek_H + 5, P.z_stol + 3, px + P.uchwyt_pol_w, py + 15,
                       P.gabaryt_z), "rez_glowica", rodzaj="rezerwa", ruch="glowica"))
    return c


if "show_object" in globals():                      # CQ-editor: same czesci tego pliku
    w.pokaz(show_object, zbuduj())                  # noqa: F821
