"""FVSP 3000 - rama plotera A2 z profili V-slot 2040 / 2020 i zlozenie calosci (CadQuery).

Dwie belki boczne 2040 V-slot na sztorc, miedzy nimi trzy poprzeczki 2020 polaczone z belkami wprost,
w ich dolnych rowkach bocznych (sruba M5 w czolo poprzeczki + katowniki). Na poprzeczkach lezy sklejka
stolu. Prowadnice Y na zewnetrznych scianach belek. Pasek Y: gorny rowek belki i powrot jej srodkowa
komora (fvsp_naped.py). Czesci drukowane sa w fvsp_wsporniki.py.

Podglad:  otworz ten plik w CQ-editor i uruchom (F5): rama ze wszystkimi zespolami.
          Pozycje bramy i glowicy ustawia sie stalymi POZYCJA_Y / POZYCJA_X ponizej.
          POKAZ_ZESPOLY = False pokazuje sama rame (profile, stol, prowadnice, brama).
Eksport:  python fvsp_rama.py   -> fvsp_rama.step, CUT_LIST.md, wynik kontroli

Zespoly sa w osobnych plikach, kazdy da sie otworzyc w CQ-editor samodzielnie:
  fvsp_wsporniki.py  czesci drukowane: wsporniki silnikow i rolek Y, podpory belek, wsporniki bramy
  fvsp_naped.py      silniki, kola, rolki, paski
  fvsp_glowica.py    glowica z pisakiem
  fvsp_magazynek.py  pasek do rozpisywania, magazynek pisakow
  fvsp_zbiornik.py   zbiornik wody pod stolem i wlew
Parametry (`P`), kolory i proste bryly sa w fvsp_wspolne.py. Obudowa: fvsp_obudowa.py.
Nowy zespol: plik z funkcja zbuduj(pisak_y, pisak_x) zwracajaca liste Czesc i dopisanie
jego nazwy do ZESPOLY.

Uklad wspolrzednych [mm]: X - szerokosc (w prawo), Y - glebokosc (od operatora
w tyl), Z - w gore. Poczatek: lewy przedni naroznik ramy na blacie biurka.
Elementy typu "rezerwa" to zarezerwowane objetosci, a nie gotowe czesci.
"""

import importlib
import math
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

w = importlib.reload(w)                # CQ-editor trzyma moduly w pamieci; bierzemy aktualne pliki
ZESPOLY = ("fvsp_wsporniki", "fvsp_naped", "fvsp_glowica", "fvsp_magazynek", "fvsp_zbiornik")
MODULY = [w.modul(n) for n in ZESPOLY]

# nazwy uzywane przez inne skrypty (fvsp_obudowa.py)
P, KOLORY, Czesc = w.P, w.KOLORY, w.Czesc
ustaw, box, walec, walec_y, nema17 = w.ustaw, w.box, w.walec, w.walec_y, w.nema17
_nakladanie, _odstep = w.nakladanie, w.odstep

WERSJA = "0.16"

# ---------------------------------------------------------------- podglad
POZYCJA_Y = "srodek"      # "przod" | "srodek" | "tyl" | "magazynek" | liczba (os pisaka, mm)
POZYCJA_X = "srodek"      # "lewo" | "srodek" | "prawo" | "pasek" | "gniazdo" | liczba (os pisaka, mm)
POKAZ_ZESPOLY = True      # False = sama rama, bez napedu, glowicy, magazynku i zbiornika
PROFILE_Z_ROWKAMI = True  # False = profile jako gladkie prostopadlosciany (mniej krawedzi w podgladzie)


# ------------------------------------------------------------------ bryly
def profil(komorki: int, dlugosc: float, os: str) -> cq.Shape:
    """Profil 2020 (komorki=1) lub 2040 (komorki=2) z rowkami T i otworami osiowymi.

    os = "X": przekroj 20 (Y) x 20*komorki (Z);  os = "Y": przekroj 20 (X) x 20*komorki (Z).
    os = "Xp" / "Yp": to samo na plasko, czyli 20*komorki w poziomie i 20 w pionie.
    """
    m, h = P.prof, P.prof * komorki
    w = cq.Workplane("XY").rect(m, h).extrude(dlugosc)
    if not PROFILE_Z_ROWKAMI:
        return _obroc_profil(w.val(), os)
    rowek_w, rowek_g = 6.2, 6.0
    srodki = [(-h / 2 + m / 2 + i * m) for i in range(komorki)]
    ciecia = cq.Workplane("XY")
    for ys in srodki:                                   # rowki na dlugich scianach
        for sx in (-1, 1):
            ciecia = ciecia.add(cq.Workplane("XY").rect(rowek_g, rowek_w).extrude(dlugosc)
                                .translate((sx * (m / 2 - rowek_g / 2), ys, 0)))
    for sy in (-1, 1):                                  # rowki na krotkich scianach
        ciecia = ciecia.add(cq.Workplane("XY").rect(rowek_w, rowek_g).extrude(dlugosc)
                            .translate((0, sy * (h / 2 - rowek_g / 2), 0)))
    for ys in srodki:                                   # otwory osiowe
        ciecia = ciecia.add(cq.Workplane("XY").circle(2.1).extrude(dlugosc).translate((0, ys, 0)))
    w = w.cut(ciecia.combine())
    return _obroc_profil(w.val(), os)


def _obroc_profil(s: cq.Shape, os: str) -> cq.Shape:
    if os == "X":
        return s.rotate((0, 0, 0), (0, 1, 0), 90).rotate((0, 0, 0), (1, 0, 0), 90)
    if os == "Xp":
        return s.rotate((0, 0, 0), (0, 1, 0), 90)
    if os == "Y":
        return s.rotate((0, 0, 0), (1, 0, 0), -90)
    if os == "Yp":
        return s.rotate((0, 0, 0), (0, 0, 1), 90).rotate((0, 0, 0), (1, 0, 0), -90)
    raise ValueError(os)


# --------------------------------------------------------------- zlozenie
def zbuduj_rame(pisak_y=None, pisak_x=None) -> list:
    """Sama rama: profile, stopki, stol, prowadnice, wozki i belka bramy."""
    py = P.pozycja_y(POZYCJA_Y if pisak_y is None else pisak_y)
    c = []
    L, W, m = P.belki_boczne_l, P.rama_x, P.prof

    # --- rama: belki boczne 2040 na sztorc, poprzeczki 2020 miedzy nimi (w dolnych rowkach bocznych belek)
    for nazwa, x0 in (("belka boczna lewa 2040", 0.0), ("belka boczna prawa 2040", W - m)):
        c.append(Czesc(nazwa, ustaw(profil(2, L, "Y"), x0, P.szyna_y0, P.z_rama), "profil", styk=("pasek Y",)))
    for nazwa, x0, y0, x1, y1 in P.podpory:
        c.append(Czesc(nazwa, ustaw(profil(1, x1 - x0, "X"), x0, y0, P.z_rama), "profil"))
    # katowniki 2020 na plasko pod stolem, w naroznikach poprzeczka / belka boczna (tam, gdzie jest miejsce);
    # kazdy koniec poprzeczki trzyma dodatkowo sruba M5 x 35 przez belke w gwint w czole poprzeczki
    kat = 20.0
    pf, ps, pt = P.podpory
    miejsca = [("przedni lewy", m, pf[4], 1), ("przedni prawy", W - m - kat, pf[4], 1),
               ("srodkowy lewy przod", m, ps[2], -1), ("srodkowy prawy przod", W - m - kat, ps[2], -1),
               ("srodkowy lewy tyl", m, ps[4], 1), ("tylny lewy", m, pt[2], -1)]     # z prawej z tylu jest zbiornik wody
    for nazwa, x0, y, kier in miejsca:
        y0 = y if kier > 0 else y - kat
        c.append(Czesc(f"katownik 2020 {nazwa}", box(x0, y0, P.z_rama + 1, x0 + kat, y0 + kat, P.z_rama + 19), "alu"))
    for i, (x, y) in enumerate(((x, y) for x in (m / 2, W - m / 2) for y in (P.plyta_y0 + m / 2, P.plyta_y1 - m / 2)), 1):
        c.append(Czesc(f"stopka {i}", walec(x, y, 0, 18, P.stopka_h), "guma"))

    # --- stol: sklejka z gniazdem, kafle wklejone na rowno z jej powierzchnia;
    #     z tylu po lewej wypust pod pasek do rozpisywania (za poprzeczka tylna, do magazynku)
    zp = P.z_poprzeczki
    plyta = (cq.Workplane("XY").box(W - 2 * m - 2 * P.plyta_x_luz, P.plyta_y1 - P.plyta_y0, P.plyta_t, centered=False)
             .translate((m + P.plyta_x_luz, P.plyta_y0, zp)))
    plyta = plyta.union(cq.Workplane("XY").box(P.wypust_x1 - P.wypust_x0, P.wypust_y1 - P.plyta_y1, P.plyta_t, centered=False)
                        .translate((P.wypust_x0, P.plyta_y1, zp)))
    gniazdo = (cq.Workplane("XY").box(2 * P.kafel_x, 2 * P.kafel_y, P.kafel_t + 1, centered=False)
               .translate((P.stol_x0, P.stol_y0, P.z_stol - P.kafel_t)))
    plyta = plyta.cut(gniazdo)
    for x in (P.stol_x0, P.stol_x1):                   # wybrania w naroznikach gniazda
        for y in (P.stol_y0, P.stol_y1):
            plyta = plyta.cut(cq.Workplane("XY").circle(P.wybranie_d / 2).extrude(P.kafel_t + 1)
                              .translate((x, y, P.z_stol - P.kafel_t)))
    for px, py_ in P.pady_hv:                          # przelotowe otwory pod pady i przewody HV
        plyta = plyta.cut(cq.Workplane("XY").circle(P.otwor_pad_d / 2).extrude(P.plyta_t + 2)
                          .translate((px, py_, zp - 1)))
    # gniazdo i otwory pod plytke elektrod paska do rozpisywania (gniazdo otwarte od tylu)
    plyta = plyta.cut(cq.Workplane("XY").box(P.pasek_pcb_x, P.pasek_pcb_y + 1, P.kafel_t + 1, centered=False)
                      .translate((P.pasek_pcb_x0, P.pasek_pcb_y0, P.z_stol - P.kafel_t)))
    for px, py_ in P.pasek_pcb_pady_rama:
        plyta = plyta.cut(cq.Workplane("XY").circle(P.otwor_pad_pasek_d / 2).extrude(P.plyta_t + 2)
                          .translate((px, py_, zp - 1)))
    c.append(Czesc("plyta stolu - sklejka z gniazdem", plyta.clean().val(), "plyta",
                   styk=("kafel elektrod", "REZERWA pasek")))
    zk = P.z_stol - P.kafel_t
    for j, rzad in enumerate(("przod", "tyl")):
        for i, bok in enumerate(("lewy", "prawy")):
            x0, y0 = P.stol_x0 + i * P.kafel_x, P.stol_y0 + j * P.kafel_y
            c.append(Czesc(f"kafel elektrod {rzad} {bok}",
                           box(x0, y0, zk, x0 + P.kafel_x, y0 + P.kafel_y, zk + P.kafel_t), "kafel",
                           styk=("plyta stolu",)))
    c.append(Czesc("kafel elektrod pasek do rozpisywania",
                   box(P.pasek_pcb_x0, P.pasek_pcb_y0, zk, P.pasek_pcb_x0 + P.pasek_pcb_x, P.pasek_pcb_y0 + P.pasek_pcb_y,
                       zk + P.kafel_t), "kafel", styk=("plyta stolu", "REZERWA pasek")))
    c.append(Czesc("arkusz A2", box(P.papier_x0, P.papier_y0, P.z_stol, P.papier_x1, P.papier_y1, P.z_stol + 0.1),
                   "papier", rodzaj="odniesienie", styk=("plyta stolu",)))

    # --- os Y: prowadnice na ZEWNETRZNYCH scianach belek bocznych, wozki (wsporniki bramy sa w fvsp_wsporniki.py)
    zc = P.z_szyna_y
    yc = P.wozek_y_os(py)
    bt, bp = P.belka_tyl(py), P.belka_przod(py)
    for strona, xb, kier in (("lewa", 0.0, -1), ("prawa", W, 1)):
        xa, xbb = sorted((xb, xb + kier * P.szyna_h))
        c.append(Czesc(f"prowadnica Y {strona} MGN12", box(xa, P.szyna_y0, zc - P.szyna_w / 2, xbb, P.szyna_y0 + P.szyna_y_l,
                                                          zc + P.szyna_w / 2), "szyna"))
        xa, xbb = sorted((xb + kier * P.wozek_h1, xb + kier * P.wozek_H))
        c.append(Czesc(f"wozek Y {strona} MGN12H", box(xa, yc - P.wozek_l / 2, zc - P.wozek_w / 2, xbb, yc + P.wozek_l / 2,
                                                      zc + P.wozek_w / 2), "wozek", ruch="brama", styk=("prowadnica Y",)))

    # --- brama: belka X 2020, prowadnica na tylnej scianie; pasek X w gornym i dolnym rowku belki
    c.append(Czesc("belka X 2020", ustaw(profil(1, P.belka_x1 - P.belka_x0, "X"), P.belka_x0, bp, P.z_belka), "profil",
                   ruch="brama"))
    sx0 = (W - P.szyna_x_l) / 2
    c.append(Czesc("prowadnica X MGN12", box(sx0, bt, P.z_szyna_x - P.szyna_w / 2, sx0 + P.szyna_x_l, bt + P.szyna_h,
                                            P.z_szyna_x + P.szyna_w / 2), "szyna", ruch="brama"))
    return c


def zbuduj(pisak_y=None, pisak_x=None) -> list:
    """Calosc: rama i wszystkie zespoly z ZESPOLY, dla polozenia pisaka (pisak_y, pisak_x)."""
    py = P.pozycja_y(POZYCJA_Y if pisak_y is None else pisak_y)
    px = P.pozycja_x(POZYCJA_X if pisak_x is None else pisak_x)
    c = zbuduj_rame(py, px)
    for mod in MODULY:
        c += mod.zbuduj(py, px)
    return c


def zlozenie(czesci: list) -> cq.Assembly:
    a = cq.Assembly(name="FVSP_3000_rama")
    for cz in czesci:
        a.add(cz.bryla, name=cz.nazwa.replace(" ", "_"), color=cq.Color(*KOLORY[cz.kolor]))
    return a


# ---------------------------------------------------------------- kontrola
def _dozwolone(x: Czesc, y: Czesc):
    return any(y.nazwa.startswith(s) for s in x.styk) or any(x.nazwa.startswith(s) for s in y.styk)


def kontrola() -> list[tuple[bool, str]]:
    w: list[tuple[bool, str]] = []

    def sprawdz(ok, tekst):
        w.append((bool(ok), tekst))

    pole_x, pole_y = P.pisak_x_max - P.pisak_x_min, P.pisak_y_max - P.pisak_y_min
    sprawdz(pole_x >= 584 and pole_y >= 410, f"Pole kreslenia {pole_x:.0f} x {pole_y:.0f} mm (wymagane min. 584 x 410)")
    sprawdz(P.gabaryt_y <= P.cel_glebokosci, f"Glebokosc {P.gabaryt_y:.0f} mm miesci sie w celu {P.cel_glebokosci:.0f} mm")
    sprawdz(P.gabaryt_y <= P.limit_glebokosci - 20,
            f"Glebokosc {P.gabaryt_y:.0f} mm zostawia min. 20 mm zapasu do limitu biurka {P.limit_glebokosci:.0f} mm")
    # prowadnice obejmuja caly ruch wozkow
    y_min = P.wozek_y_os(P.pisak_y_min) - P.wozek_l / 2
    y_max = P.wozek_y_os(P.gniazda_y) + P.wozek_l / 2
    sprawdz(P.szyna_y0 <= y_min and y_max <= P.szyna_y0 + P.szyna_y_l,
            f"Prowadnice Y {P.szyna_y_l:.0f} mm obejmuja ruch wozkow ({y_min:.0f}..{y_max:.0f} mm)")
    sx0 = (P.rama_x - P.szyna_x_l) / 2
    x_min, x_max = P.pisak_x_min - P.wozek_x_l / 2, P.pisak_x_max + P.wozek_x_l / 2
    sprawdz(sx0 <= x_min and x_max <= sx0 + P.szyna_x_l and P.belka_x0 <= sx0 and sx0 + P.szyna_x_l <= P.belka_x1,
            f"Prowadnica X {P.szyna_x_l:.0f} mm obejmuje ruch wozka ({x_min:.0f}..{x_max:.0f} mm)")
    # belka jedzie przed pisakiem, wiec nigdy nie dojezdza do pisakow zaparkowanych za arkuszem
    zapas = (P.gniazda_y - P.pisak_r_zajety) - P.belka_tyl(P.gniazda_y)
    sprawdz(zapas >= 5, f"Belka w skrajnym tylnym polozeniu jest {zapas:.0f} mm przed zaparkowanymi pisakami (min. 5)")
    zapas_g = (P.gniazda_y - P.pisak_r_zajety) - (P.pisak_y_max + 15)
    sprawdz(zapas_g >= 5, f"Glowica przy tylnej krawedzi arkusza jest {zapas_g:.0f} mm przed zaparkowanymi pisakami (min. 5)")
    sprawdz(P.gniazda_podzialka - P.pisak_r_zajety - P.uchwyt_pol_w >= 3,
            "Uchwyt pisaka miesci sie miedzy sasiednimi zaparkowanymi pisakami (min. 3 mm luzu)")
    # stol z kafli PCB
    ex0, ex1 = P.stol_x0 + P.kafel_brzeg, P.stol_x1 - P.kafel_brzeg
    ey0, ey1 = P.stol_y0 + P.kafel_pas, P.stol_y1 - P.kafel_pas
    zap_x = min(P.papier_x0 - ex0, ex1 - P.papier_x1)
    zap_y = min(P.papier_y0 - ey0, ey1 - P.papier_y1)
    sprawdz(zap_x >= 3 and zap_y >= 3,
            f"Elektrody wystaja poza arkusz A2 o {zap_x:.0f} mm w X i {zap_y:.0f} mm w Y (min. 3)")
    sprawdz(P.stol_x0 >= P.x_wewn_l + P.plyta_x_luz + 6 and P.stol_x1 <= P.x_wewn_p - P.plyta_x_luz - 6 and P.plyta_y0 >= 0,
            f"Gniazdo {P.stol_x1 - P.stol_x0:.0f} x {P.stol_y1 - P.stol_y0:.0f} x {P.kafel_t} mm miesci sie w plycie "
            f"z obrzezem min. 6 mm po bokach")
    odl = min(max(max(x0 - px, px - x1, 0.0), max(y0 - py, py - y1, 0.0))
              for px, py in P.pady_hv for _, x0, y0, x1, y1 in P.podpory)
    sprawdz(odl >= 15, f"Otwory pod pady wysokiego napiecia sa min. {odl:.0f} mm od poprzeczek (min. 15)")
    sprawdz(P.gniazda_y - P.pas_g / 2 >= P.plyta_y1 + 0.99, "Pas serwisowy zaczyna sie za tylna krawedzia plyty stolu")
    sprawdz(P.gniazda_x[-1] <= P.pisak_x_max, f"Ostatnie gniazdo (X {P.gniazda_x[-1]:.0f}) jest w zasiegu glowicy (X do {P.pisak_x_max:.0f})")
    sprawdz(P.zb_z0 >= P.z_rama and P.zb_z1 <= P.z_poprzeczki,
            f"Zbiornik wody (Z {P.zb_z0:.1f}..{P.zb_z1:.1f}) nie wystaje ponizej profili ani ponad poprzeczki")
    sprawdz(P.zb_y0 - P.zb_ucho >= P.szew_y + P.prof / 2 and P.zb_x0 - P.zb_ucho >= P.x_wewn_l,
            "Zbiornik z uchami miesci sie miedzy poprzeczka srodkowa a tylna")
    odl_hv = min(max(max(P.zb_x0 - px, px - P.zb_x1, 0.0), max(P.zb_y0 - py, py - P.zb_y1, 0.0)) for px, py in P.pady_hv)
    sprawdz(odl_hv - P.otwor_pad_d / 2 >= 8, f"Zbiornik jest {odl_hv - P.otwor_pad_d / 2:.0f} mm od najblizszego otworu "
            f"z przewodem wysokiego napiecia (min. 8)")
    sprawdz(P.zb_pojemnosc_ml >= 150 and max(P.zb_dl, P.zb_g) + P.zb_ucho <= 250,
            f"Zbiornik: {P.zb_pojemnosc_ml:.0f} ml do poziomu MAX, najwiekszy wymiar z uchem "
            f"{max(P.zb_dl, P.zb_g) + P.zb_ucho:.0f} mm (druk do 250 mm)")
    sprawdz(P.wl_x0 >= P.gniazda_x[-1] + 13.0 and P.wl_y1 <= P.gniazda_y + P.pas_g / 2 + 0.01 and P.wl_z1 + P.wl_korek <= P.z_stol,
            f"Wlew miesci sie w pasie serwisowym na prawo od magazynku i nie wystaje ponad stol")
    sprawdz(P.wl_z1 - 3.0 > P.zb_z_max + 5 and P.wl_z0 + P.wl_scianka < P.zb_z_max - 5,
            f"Poziom MAX ({P.zb_z_max:.1f} mm) wypada w kubku wlewu, {P.wl_z1 - 3.0 - P.zb_z_max:.0f} mm pod wylotem odpowietrzenia")
    sprawdz(P.pasek_pcb_x0 >= P.wypust_x0 + 5 and P.pasek_pcb_x0 + P.pasek_pcb_x <= P.wypust_x1 - 5
            and P.pasek_pcb_y0 >= P.plyta_y1 + 1
            and all(py - P.otwor_pad_pasek_d / 2 >= P.plyta_y1 - 0.01 for _, py in P.pasek_pcb_pady_rama),
            f"Plytka elektrod paska {P.pasek_pcb_x:.0f} x {P.pasek_pcb_y:.0f} mm miesci sie w wypuscie, "
            f"a otwory pod jej pady omijaja poprzeczke tylna")
    sprawdz(P.wypust_x1 <= P.gniazda_x[0] - 13.0 and P.wypust_x1 >= P.pasek_x0 + P.pasek_l,
            f"Wypust sklejki (X {P.wypust_x0:.0f}..{P.wypust_x1:.0f}, do Y {P.wypust_y1:.0f}) podpiera caly pasek do rozpisywania "
            f"i konczy sie przed magazynkiem")
    sprawdz(P.przeswit_pod_belka >= 15, f"Przeswit pod belka nad stolem: {P.przeswit_pod_belka:.1f} mm (min. 15)")
    sprawdz(P.z_pas_y - P.silnik / 2 >= P.z_rama, f"Silniki Y nie schodza ponizej ramy "
            f"(spod {P.z_pas_y - P.silnik / 2 - P.z_rama:.1f} mm nad dolem profili, {P.z_pas_y - P.silnik / 2:.1f} mm nad blatem)")
    sprawdz(P.plyta_y0 - 5.0 >= P.silnik + 0.5, f"Silniki Y leza przed poprzeczka przednia "
            f"({P.plyta_y0 - 5.0 - P.silnik:.1f} mm do fartucha wspornika)")
    sprawdz(P.belka_przod(P.pisak_y_min) - P.wspornik_bramy_t >= P.strefa_silnikow_y + 3.0 - 0.01,
            f"Brama w skrajnym przednim polozeniu jest {P.belka_przod(P.pisak_y_min) - P.wspornik_bramy_t - P.strefa_silnikow_y:.1f} mm "
            f"za oslona silnikow Y (min. 3)")
    # paski: gorny bieg Y w rowku, dolny w srodkowej komorze profilu 2040 (ok. 12 mm wysokosci wokol osi profilu)
    od_srodka = abs(P.z_pas_y2 - (P.z_rama + P.prof))
    sprawdz(od_srodka + P.pasek_t / 2 <= 4.0, f"Dolny bieg paska Y wraca srodkowa komora belki 2040, {od_srodka:.1f} mm od jej osi "
            f"(komora ma ok. +/- 6 mm - zmierzyc na kupionym profilu)")
    wystaje = P.kolo_podz / 2 + P.pasek_t / 2 - P.prof / 2
    sprawdz(-3.0 <= wystaje <= 0.5, f"Pasek X (kolo GT2 {P.kolo_zeby}T): grzbiet {abs(wystaje):.1f} mm "
            f"{'nad' if wystaje > 0 else 'pod'} powierzchnia belki X")
    sprawdz(P.kolo_x_os_p - P.napinacz_zasieg >= -P.wystaje_bok - 0.01 and
            P.rama_x - P.kolo_x_os_p - P.kolo_d / 2 - 1.0 >= P.belka_x1,
            f"Napinacz rolki X miesci sie w obrysie ({P.napinacz_zasieg - P.kolo_x_os_p:.1f} mm poza rame, silnik X {P.wystaje_bok:.1f} mm)")
    # silnik X jedzie nad lewa belka boczna i nad wspornikiem rolki Y
    dol_sx = P.z_silnik_x - P.silnik / 2
    sprawdz(dol_sx - (P.z_boczne + 1.0) >= 1.5,
            f"Silnik X przechodzi {dol_sx - P.z_boczne - 1.0:.1f} mm nad napinaczem rolki Y (min. 1,5)")
    sprawdz(P.kolo_x_os + P.silnik / 2 <= (P.rama_x - P.szyna_x_l) / 2 - 0.5
            and P.kolo_x_os + P.silnik / 2 <= P.pisak_x_min - P.glowica_pol_w - 0.2,
            f"Silnik X (do X {P.kolo_x_os + P.silnik / 2:.1f}) nie zachodzi na prowadnice X ani na glowice w skrajnym lewym polozeniu")
    sprawdz(P.z_silnik_x + P.silnik / 2 <= P.z_belka + P.belka_h + 12,
            f"Silnik X wystaje {P.z_silnik_x + P.silnik / 2 - P.z_belka - P.belka_h:.1f} mm ponad belke (dopuszczalne 12)")
    sprawdz(P.pisak_x_min - P.glowica_pol_w >= P.x_wewn_l + P.luz_glowicy - 0.01,
            "Glowica ma pelny zasieg w X (pasek do rozpisywania i gniazda w zasiegu)")

    # kolizje: przeglad polozen bramy i glowicy
    ys = sorted({P.pisak_y_min, (P.pisak_y_min + P.pisak_y_max) / 2, P.pisak_y_max})
    xs = [P.pisak_x_min, (P.pisak_x_min + P.pisak_x_max) / 2, P.pisak_x_max]
    pozy = [(y, x) for y in ys for x in xs]
    pozy += [(P.gniazda_y, x) for x in (P.pasek_x0 + 5, P.pasek_x0 + P.pasek_l - 5, P.gniazda_x[0], P.pisak_x_max)]
    kolizje = set()
    for y, x in pozy:
        cz = zbuduj(y, x)
        for i, a in enumerate(cz):
            for b in cz[i + 1:]:
                if a.ruch == b.ruch and a.ruch != "stale":
                    continue                              # elementy tego samego zespolu ruchomego
                if a.ruch == "stale" and b.ruch == "stale" and "REZERWA" in (a.nazwa[:7], b.nazwa[:7]):
                    continue
                if {a.ruch, b.ruch} == {"brama", "glowica"}:
                    continue                              # glowica jedzie po belce
                if "REZERWA obwiednia" in a.nazwa and b.rodzaj == "rezerwa" or \
                   "REZERWA obwiednia" in b.nazwa and a.rodzaj == "rezerwa":
                    continue                              # glowica ma wjezdzac nad pas serwisowy
                if _nakladanie(a.bb, b.bb) and not _dozwolone(a, b):
                    if (a.dokladnie or b.dokladnie) and a.bryla.intersect(b.bryla).Volume() < 0.5:
                        continue                          # czesci drukowane: liczy sie prawdziwe przeciecie bryl
                    kolizje.add((a.nazwa, b.nazwa, f"Y={y:.0f} X={x:.0f}"))
    sprawdz(not kolizje, f"Brak kolizji w {len(pozy)} polozeniach bramy i glowicy"
            + ("" if not kolizje else ": " + "; ".join(f"{a} / {b} ({p})" for a, b, p in sorted(kolizje)[:8])))

    # brak elementow wiszacych w powietrzu
    cz = [c for c in zbuduj() if c.rodzaj == "czesc"]
    luzne = [a.nazwa for a in cz if not any(a is not b and _odstep(a.bb, b.bb) <= 0.05 for b in cz)]
    sprawdz(not luzne, "Kazda czesc styka sie z inna" + ("" if not luzne else ": luzne -> " + ", ".join(luzne)))
    return w



def lista_ciec() -> str:
    L, W, m = P.belki_boczne_l, P.rama_x, P.prof
    wiersze = [
        ("2040 V-slot profile", "side beams (on edge)", 2, L),
        ("2020 V-slot profile", "gantry X beam", 1, P.belka_x1 - P.belka_x0),
        ("2020 profile", "crossbars under the table board, between the side beams", 3, W - 2 * m),
        ("MGN12 rail + MGN12H carriage", "Y axis", 2, P.szyna_y_l),
        ("MGN12 rail + MGN12C carriage (short)", "X axis", 1, P.szyna_x_l),
        (f"Plywood {P.plyta_t:.0f} mm, {W - 2 * m - 2 * P.plyta_x_luz:.0f} x {P.wypust_y1 - P.plyta_y0:.0f} mm "
         f"(with the tab for the pen test strip)", "table board", 1, W - 2 * m - 2 * P.plyta_x_luz),
        ("PCB tile fvsp_esc_kafel_stol_v3, 1.6 mm", "table", 4, P.kafel_x),
    ]
    t = ["# FVSP 3000 — frame: cut list and overall dimensions", "",
         "Generated by `fvsp_rama.py`. All dimensions follow from the parameters in the script.", "",
         "| Material | Use | Qty | Length [mm] |", "|---|---|---:|---:|"]
    t += [f"| {a} | {b} | {n} | {l:.0f} |" for a, b, n, l in wiersze]
    s2020 = sum(n * l for a, _, n, l in wiersze if a.startswith("2020"))
    s2040 = sum(n * l for a, _, n, l in wiersze if a.startswith("2040"))
    t += ["", f"Total 2040 V-slot profile: {s2040:.0f} mm, 2020 profile: {s2020:.0f} mm. The side beams must be V-slot "
          "(hollow centre chamber, where the Y belt returns); the X beam needs a slot at least 6.2 mm wide. All profiles "
          "have an M5 thread in the end faces (axial holes).", "",
          "Drive: 3 GT2 30T pulleys (5 mm bore) for the motors and 3 idlers of the same diameter (5 mm bore, up to "
          "10 mm wide), 3 dowel pins 5 x 16 mm (idler axles), 3 M4 x 25 screws with nuts (tensioners), "
          "GT2 6 mm belt: 2 x approx. 1.15 m (Y) and approx. 1.4 m (X).", "",
          "Frame joints: 6 x M5 x 35 screw through the side beam into the end face of a crossbar (the same screws hold "
          "the enclosure sides), 6 x 2020 corner brackets with M5 T-nuts. Printed parts: `python fvsp_wsporniki.py` "
          "writes `wsporniki_stl/`.", "",
          "## Overall dimensions", "", "| Dimension | Value [mm] |", "|---|---:|",
          f"| Frame width | {W:.0f} |", f"| Width with the X motor | {P.gabaryt_x:.0f} |",
          f"| Depth | {P.gabaryt_y:.0f} |", f"| Height with a pen | {P.gabaryt_z:.0f} |",
          f"| Drawing area | {P.pisak_x_max - P.pisak_x_min:.0f} × {P.pisak_y_max - P.pisak_y_min:.0f} |",
          f"| Table surface above the desk | {P.z_stol:.1f} |",
          f"| Pocket for the tiles (4 pcs) | {P.stol_x1 - P.stol_x0:.0f} × {P.stol_y1 - P.stol_y0:.0f} × {P.kafel_t} |",
          f"| Clearance under the beam | {P.przeswit_pod_belka:.1f} |", "",
          "## Service strip (behind the sheet, along the width)", "",
          f"- Strip axis: Y = {P.gniazda_y:.0f} mm, strip depth {P.pas_g:.0f} mm.",
          f"- Pen test strip: {P.pasek_l:.0f} × {P.pasek_w:.0f} mm, X from {P.pasek_x0:.0f} mm.",
          f"- Pen slots: {P.gniazda_n} pcs, X axes = " + ", ".join(f"{x:.0f}" for x in P.gniazda_x)
          + f" mm, pitch {P.gniazda_podzialka:.0f} mm.",
          f"- Table plywood: rectangle {W - 2 * m - 2 * P.plyta_x_luz:.0f} × {P.plyta_y1 - P.plyta_y0:.0f} mm plus a tab at the rear left, "
          f"X from {P.wypust_x0:.0f} to {P.wypust_x1:.0f} mm, up to Y = {P.wypust_y1:.0f} mm "
          f"({P.wypust_x1 - P.wypust_x0:.0f} × {P.wypust_y1 - P.plyta_y1:.0f} mm); the pen test strip lies on it.",
          f"- Under the pen test strip: electrode board `fvsp_esc_pasek` {P.pasek_pcb_x:.0f} × {P.pasek_pcb_y:.0f} mm "
          f"in a {P.kafel_t} mm pocket (open to the rear), X from {P.pasek_pcb_x0:.0f} mm, Y from {P.pasek_pcb_y0:.0f} mm; "
          f"Ø{P.otwor_pad_pasek_d:.0f} mm holes for the pads at "
          + ", ".join(f"({x:.0f}; {y:.0f})" for x, y in P.pasek_pcb_pady_rama) + " mm.",
          "", "## Water tank and filler (printed)", "",
          f"- Tub {P.zb_dl:.0f} × {P.zb_g:.0f} × {P.zb_zt - P.zb_z0:.1f} mm with a {P.zb_pokrywka:.0f} mm lid, "
          f"approx. {P.zb_pojemnosc_ml:.0f} ml up to the MAX level; under the table board, X from {P.zb_x0:.0f} to {P.zb_x1:.0f} mm, "
          f"Y from {P.zb_y0:.0f} to {P.zb_y1:.0f} mm, Z from {P.zb_z0:.0f} to {P.zb_z1:.1f} mm.",
          "- Mounting: one lug to the rear crossbar and one to the right side beam, M5 screws with T-nuts in the profile slots.",
          f"- Lid: {len(P.zb_sruby)} countersunk M3 screws, gasket of 1.75 mm TPU filament in a {P.zb_rowek_w} × {P.zb_rowek_g} mm "
          "groove.",
          f"- Filler: cup {P.wl_x:.0f} × {P.wl_y:.0f} mm with a plug behind the rear crossbar, X from {P.wl_x0:.0f} to {P.wl_x1:.0f} mm, "
          "top flush with the table. One hose from the lower tank spigot to the spigot under the cup (under the rear "
          "crossbar), a second one from the upper spigot to the vent tube in the cup.",
          "- Print files: `python fvsp_zbiornik.py` writes `zbiornik_stl/`.", ""]
    return "\n".join(t)


# ---------------------------------------------------------------- podglad
def pokaz(show, czesci=None):
    """Pokazuje czesci w CQ-editor, kazda jako osobny obiekt (domyslnie calosc w polozeniu POZYCJA_*)."""
    return w.pokaz(show, zbuduj() if czesci is None else czesci)


# ------------------------------------------------------------ uruchomienie
# Przy imporcie (np. z fvsp_obudowa.py) nic sie nie buduje: CZESCI i ZLOZENIE powstaja
# tylko wtedy, gdy ten plik jest uruchomiony w CQ-editor albo z wiersza polecen.
CZESCI = None
ZLOZENIE = None

if "show_object" in globals():                      # CQ-editor
    print(f"FVSP 3000 rama, wersja skryptu {WERSJA}")
    CZESCI = pokaz(show_object, zbuduj() if POKAZ_ZESPOLY else zbuduj_rame())      # noqa: F821

if __name__ == "__main__" and "show_object" not in globals():
    wyniki = kontrola()
    for ok, tekst in wyniki:
        print(("OK   " if ok else "BLAD ") + tekst)
    CZESCI = zbuduj()
    ZLOZENIE = zlozenie(CZESCI)
    ZLOZENIE.export(str(_TU / "fvsp_rama.step"))
    (_TU / "CUT_LIST.md").write_text(lista_ciec(), encoding="utf-8")
    print(f"Gabaryty: {P.gabaryt_x:.0f} x {P.gabaryt_y:.0f} x {P.gabaryt_z:.0f} mm; zapisano fvsp_rama.step i CUT_LIST.md")
    raise SystemExit(0 if all(ok for ok, _ in wyniki) else 1)
