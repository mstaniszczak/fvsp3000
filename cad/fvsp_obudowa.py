"""FVSP 3000 - obudowa drukowana wokol ramy (CadQuery).

Podglad:  otworz ten plik w CQ-editor i uruchom (F5). Kazdy segment obudowy i kazda
          czesc ramy to osobny obiekt na liscie - mozna je wylaczac pojedynczo.
          ROZSUNIECIE > 0 rozsuwa segmenty, zeby bylo widac zakladki.
Eksport:  python fvsp_obudowa.py  -> obudowa_stl\\*.stl (po jednym na segment),
          fvsp_obudowa.step, ENCLOSURE.md, wynik kontroli (wymiary druku, kolizje z rama)

Rama i jej parametry pochodza z fvsp_rama.py (ten sam folder). Uklad wspolrzednych
jak w ramie: X w prawo, Y od operatora w tyl, Z w gore, poczatek w lewym przednim
narozniku ramy na blacie.

Budowa: pierscien bez dna i bez wieka nad stolem.
  - boki: oslony w ksztalcie odwroconej litery L (sciana zewnetrzna + daszek) nad
    belkami bocznymi, torem silnika X i koncami bramy; od strony stolu otwarte, bo tamtedy
    przechodzi belka bramy,
  - front: pulpit ze skosna sciana (wyswietlacz w lewym narozniku, przed komora elektroniki),
    polka na cala szerokosc NAD silnikami Y (bez osobnych skrzynek), z progiem schodzacym do stolu,
  - komora elektroniki: lewa oslona jest poszerzona; za przegroda (dawna sciana zewnetrzna)
    jest miejsce na zasilacz 24 V, Raspberry Pi, Pico, sterowniki i zasilacz HV stolu.
    Zewnetrzna sciana komory to trzy zdejmowane pokrywy (po jednej na segment): u gory
    jezyczek wchodzi za scianke w rynienke pod daszkiem, u dolu jedna sruba M3 w tulejke
    wtapiana. W tylnej pokrywie szczeliny wentylacyjne.
    W tylnej scianie komory od dolu: przelotka RJ45 keystone (LAN), gniazdo sieciowe IEC, wlacznik (poziomo),
  - tyl: sciana z polka u gory i przepustem kablowym.
Segmenty lacza sie na zakladke: jeden ma od srodka kolnierz, sasiedni nasuwa sie
na niego scianka; klej idzie w szczeline `klej`.

Montaz: obudowa to cztery sklejone zespoly - bok lewy, bok prawy, front, tyl - ktorych
NIE klei sie ze soba (daszki bokow zachodza nad belke bramy, wiec caly pierscien nie
dalby sie zalozyc). Boki nasuwa sie na rame z lewej i z prawej, tyl od tylu, a front
zaklada od gory (jego polka i prog obejmuja silniki Y). Kazdy zespol ma wsporniki ze stopkami przykrecanymi sruba M5: boki do belek bocznych
tymi samymi srubami M5 x 35, ktore przez belke wchodza w gwint w czole poprzeczki (lacza rame),
front i tyl do rowkow poprzeczek (wpust).
Sruby sa poziome, dostep od spodu (ploter przechylony albo wysuniety za krawedz blatu).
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
try:
    import fvsp_rama as rama
except ImportError as e:               # pragma: no cover
    raise ImportError(f"Nie znaleziono fvsp_rama.py w {_TU}. Otworz fvsp_obudowa.py z folderu cad\\ "
                      f"(w CQ-editor: opcja zmiany katalogu roboczego na katalog skryptu).") from e
rama = importlib.reload(rama)          # CQ-editor trzyma moduly w pamieci; bierzemy aktualna rame
P = rama.P

WERSJA = "0.19"

# ---------------------------------------------------------------- podglad
POKAZ_RAME = True         # False = sama obudowa
ROZSUNIECIE = 0.0         # mm; np. 25 rozsuwa segmenty (widok zakladek)
POZYCJA_Y = "srodek"      # polozenie bramy i glowicy w podgladzie, jak w fvsp_rama.py
POZYCJA_X = "srodek"


# -------------------------------------------------------------- parametry
class O:
    """Parametry obudowy [mm]. Wszystko liczone od zewnetrznej powierzchni do srodka."""
    t = 3.0                   # grubosc scianki (do szlifowania i szpachli)
    luz = 4.0                 # odstep scianki od nieruchomych czesci ramy
    luz_ruch = 4.0            # odstep od czesci jadacych z brama (silnik X)
    faza = 6.0                # sciecie gornej zewnetrznej krawedzi oslon bocznych
    daszek_do_x = P.prof + 2.0    # wewnetrzna krawedz daszka (liczona od zewn. sciany belki bocznej)
    # front: prog, skos, polka
    front_kat = 65.0          # kat skosnej sciany do poziomu [st] (stromo, zeby wyzszy pulpit nie wydluzyl obudowy)
    front_prog = 4.0          # pionowy prog na dole (niski, zeby na skosie zmiescil sie wyswietlacz)
    front_polka = 8.0         # plaska polka przed sciana czolowa oslony bocznej
    polka_do_stolu = 2.0      # szczelina miedzy polka a plyta stolu
    # tyl
    tyl_polka = 12.0          # polka usztywniajaca u gory tylnej sciany
    przepust_x = P.rama_x / 2 + 80.0   # srodek przepustu kablowego w tylnej scianie
    przepust_w = 30.0
    przepust_h = 15.0
    # komora elektroniki: poszerzenie lewej oslony na zewnatrz od przegrody
    komora_w = 55.0           # szerokosc komory w swietle (zasilacz 30 mm na sztorc + przewody)
    przepust_komory_y = (80.0, 240.0, 450.0)   # wyciecia u dolu przegrody na przewody (ida pod belka boczna)
    przepust_komory_w = 20.0
    przepust_komory_h = 14.0
    # zasilacz Mean Well LRS-150-24 (159 x 97 x 30 mm - DO POTWIERDZENIA), na sztorc przy przegrodzie
    zasilacz = (159.0, 30.0, 97.0)     # wymiary wzdluz Y, X, Z
    zasilacz_y = 350.0                 # poczatek wzdluz Y (wklada sie od spodu, obudowa nie ma dna)
    went_n = 6                # pionowe szczeliny wentylacyjne w tylnej pokrywie, przy zasilaczu
    went_y0 = 392.0           # pierwsza szczelina
    went_w = 4.0
    went_z = (30.0, 90.0)
    went_podzialka = 18.0
    # gniazdo sieciowe IEC C14 z wylacznikiem i bezpiecznikiem w tylnej scianie komory
    # (otwor montazowy typowego modulu zatrzaskowego - DO ZMIERZENIA)
    iec_w = 27.5
    iec_h = 47.5
    iec_z = 62.0              # srodek nad blatem
    iec_glebokosc = 50.0
    # miejsce na plyte z elektronika (Pi, Pico, sterowniki, przetwornica) przy przegrodzie
    elektronika = (20.0, 200.0, 15.0, 100.0, 28.0)   # Y od, Y do, Z od, Z do, grubosc w X
    # miejsce na zasilacz HV stolu w izolowanej obudowie (plytka 72 x 56 mm na sztorc + inwerter CCFL)
    zasilacz_hv = (205.0, 270.0, 15.0, 100.0, 26.0)
    # okna serwisowe w zewnetrznej scianie komory (jedno na segment) i ich pokrywy
    okna_y = ((0.0, 137.0), (166.0, 337.0), (366.0, 551.0))   # otwory wzdluz Y: przod, srodek, tyl
    okna_z = (10.0, 95.0)
    okno_polka = 3.0          # pionowe listwy oporowe na koncach okna (pokrywa nie wpada do srodka)
    okno_luz = 0.3            # luz pokrywy w otworze i jezyczka w rynience
    jezyk_t = 2.5             # grubosc jezyczka u gory pokrywy
    jezyk_h = 5.5             # tyle jezyczek wchodzi za scianke nad oknem
    jezyk_od_konca = 12.0     # jezyczek i rynienka sa krotsze od okna o tyle z kazdej strony
    rynienka_t = 2.5          # listwa wiszaca pod daszkiem; jezyczek siedzi miedzy nia a scianka
    ucho_pokrywy_w = 14.0     # ucho u dolu pokrywy pod jedna srube M3 (siedzi w wycieciu scianki)
    ucho_gniazdo_w = 26.0     # klocek z tulejka za wycieciem
    ucho_gniazdo_t = 6.0
    tulejka_otwor = 4.0       # otwor pod tulejke wtapiana M3
    # wlacznik kolyskowy (otwor montazowy 11 x 31 mm) w tylnej scianie komory, poziomo, nad gniazdem IEC
    wlacznik_z = 95.0         # srodek nad blatem (w poziomie na srodku szerokosci komory)
    wlacznik_dl = 31.2        # wymiar otworu w poziomie (wzdluz X)
    wlacznik_wys = 11.2       # wymiar otworu w pionie
    wlacznik_panel = 1.6      # grubosc scianki zostawiona pod zatrzaski (wybranie od srodka)
    wlacznik_obrzeze = 3.0
    wlacznik_glebokosc = 35.0     # miejsce na korpus i konektory za scianka (rezerwa w kontroli kolizji)
    # gniazdo sieciowe LAN: przelotka RJ45 keystone ("beczka") w tylnej scianie komory, pod gniazdem IEC.
    # Otwor na wylot + wybrania od srodka u gory i u dolu, zeby zatrzaski mialy cienka krawedz - DO ZMIERZENIA na kupionej beczce
    rj45_w = 14.9
    rj45_h = 16.3
    rj45_z = 20.0             # srodek nad blatem
    rj45_panel = 1.8          # grubosc krawedzi pod zatrzaski
    rj45_wybranie = 2.6       # wybranie nad i pod otworem
    rj45_glebokosc = 45.0     # miejsce na beczke i wtyk za scianka (rezerwa w kontroli kolizji)
    # wyswietlacz OLED na skosie frontu, z lewej strony. Wymiary modulu PRZYBLIZONE - po wyborze
    # konkretnego wyswietlacza wpisac zmierzone. Gotowe zestawy: (okno w, okno h, plytka w, plytka h)
    OLED = {"0.91": (24.0, 7.0, 38.6, 12.6),      # 128 x 32, SSD1306
            "1.3": (31.0, 16.5, 36.0, 34.0),      # 128 x 64, SH1106 / SSD1306
            "2.42": (57.0, 29.5, 71.5, 44.0)}     # 128 x 64, SSD1309; modul MSALAMON 70,9 x 43,4 mm + luz
    oled_typ = "2.42"
    oled_x = -45.0            # srodek plytki, liczony od lewej belki bocznej (ujemny = lewy naroznik frontu)
    oled_okno_w, oled_okno_h, oled_pcb_w, oled_pcb_h = OLED[oled_typ]
    oled_lico = 1.0           # grubosc scianki zostawiona przed plytka
    oled_okno_dx = 0.0        # przesuniecie okna wzgledem srodka plytki (w poziomie)
    oled_okno_dy = 0.0        # i wzdluz skosu (w gore dodatnie) - DO ZMIERZENIA na module
    oled_glebokosc = 12.0     # miejsce na plytke i przewody za scianka (rezerwa w kontroli kolizji)
    # laczenie segmentow
    zakladka = 10.0           # tyle kolnierz wchodzi w sasiedni segment
    kotwa = 8.0               # tyle kolnierza siedzi we wlasnym segmencie
    kolnierz_t = 2.0
    klej = 0.2                # szczelina miedzy kolnierzem a nasuwana scianka
    # mocowanie do ramy: wspornik = stopka przy profilu (otwor pod M5) + pozioma polka NAD sruba,
    # od scianki do stopki. Pod polka nie ma nic, wiec klucz katowy obraca sie swobodnie od spodu.
    # Tam, gdzie nad polka jest miejsce (boki, front), usztywnia ja pionowe zebro na gorze.
    # Kazdy wspornik to (poczatek, szerokosc).
    # boki: po jednym wsporniku na czolo kazdej poprzeczki (belki boczne maja w rowku pasek Y)
    wsporniki_bok = tuple((y0, y1 - y0) for _, _, y0, _, y1 in P.podpory)
    wsporniki_front = ((100.0, 24.0), (170.0, 24.0), (278.0, 24.0), (378.0, 24.0), (486.0, 24.0), (556.0, 24.0))   # miedzy silnikami Y
    wsporniki_tyl = ((78.0, 30.0), (168.0, 30.0))   # z polka, pod wypustem sklejki (omijaja otwory pod pady plytki paska)
    wsporniki_tyl_niskie = (290.0, 382.0, 500.0, 560.0)   # pod magazynkiem pisakow: stopka + jedno pionowe zebro z boku
    wspornik_niski_w = 24.0                        # (polka sie tam nie miesci; klucz obraca sie po stronie bez zebra)
    stopka_t = 6.0            # grubosc stopki przy profilu
    polka_wsp_t = 5.0         # grubosc poziomej polki wspornika
    zebro_t = 5.0             # pionowe zebro nad polka
    sruba_z = P.z_rama + P.prof / 2               # os poprzeczek: ich rowki boczne i otwor osiowy
    sruba_otwor = 5.3
    wsp_z0 = P.z_rama                             # dol stopki = dol profilu
    wsp_z1 = P.z_rama + P.prof                    # gora polki = gora dolnej komory profilu (38 mm)
    # druk
    druk_max = 250.0          # Bambu P2S: pole 256 mm, z zapasem


W, L = P.rama_x, float(P.rama_y)
X_ZEWN = -(P.wystaje_bok + O.luz_ruch + O.t)       # sciana przy torze silnika X: z prawej zewnetrzna (lustro), z lewej przegroda komory
X_KOMORA = X_ZEWN - O.komora_w - O.t               # zewnetrzna powierzchnia lewej strony (sciana komory elektroniki)
X_PRAWA = W - X_ZEWN                               # zewnetrzna powierzchnia prawej strony
X_DASZEK = O.daszek_do_x                           # wewnetrzna krawedz lewego daszka
H = P.z_silnik_x + P.silnik / 2 + O.luz_ruch + O.t  # wysokosc oslon bocznych i tylu
Y_CZOLO = -O.luz - O.t                             # zewnetrzna powierzchnia scian czolowych oslon
Y_TYL = L + O.luz + O.t                            # zewnetrzna powierzchnia tylu
Z_POLKA = P.z_pas_y + P.silnik / 2 + O.luz + O.t    # gora polki frontu: nad silnikami Y, na cala szerokosc
Y_SKOS1 = Y_CZOLO - O.front_polka                  # gorna krawedz skosu
Y_SKOS0 = Y_SKOS1 - (Z_POLKA - O.front_prog) / math.tan(math.radians(O.front_kat))   # przod obudowy
Y_POLKA1 = P.plyta_y0 - O.polka_do_stolu           # tylna krawedz polki (miedzy oslonami)
# podzial na segmenty
X_CIECIA_NAROZNE = (O.daszek_do_x, W - O.daszek_do_x)   # granica bok / front i tyl: krawedz daszka
_dx = (X_CIECIA_NAROZNE[1] - X_CIECIA_NAROZNE[0]) / 3
X_CIECIA = (X_CIECIA_NAROZNE[0] + _dx, X_CIECIA_NAROZNE[0] + 2 * _dx)
Y_CIECIA = (150.0, 350.0)                          # miedzy wspornikami; tylny segment dluzszy (okno na zasilacz)
Y_PODZIAL = (Y_POLKA1 + L) / 2                     # granica miedzy segmentami frontu i tylu
DUZO = 2000.0


# ------------------------------------------------------------------ bryly
def _odsun(pts, d):
    """Lamana rownolegla, odsunieta o d w prawo od kierunku rysowania (narozniki na ostro)."""
    if abs(d) < 1e-9:
        return list(pts)
    odc = []
    for a, b in zip(pts, pts[1:]):
        dl = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = (b[1] - a[1]) / dl * d, -(b[0] - a[0]) / dl * d
        odc.append(((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)))
    out = [odc[0][0]]
    for (p1, p2), (p3, p4) in zip(odc, odc[1:]):
        x1, y1, x2, y2, x3, y3, x4, y4 = *p1, *p2, *p3, *p4
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12:
            out.append(p2)
            continue
        a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
        out.append(((a * (x3 - x4) - (x1 - x2) * b) / den, (a * (y3 - y4) - (y1 - y2) * b) / den))
    out.append(odc[-1][1])
    return out


def _pasmo(pts, d0, d1):
    """Wielokat: warstwa scianki miedzy odsunieciami d0 i d1 od lamanej zewnetrznej."""
    return _odsun(pts, d0) + _odsun(pts, d1)[::-1]


def _wyciag_xz(pts, y0, y1):
    """Wielokat (x, z) wyciagniety wzdluz Y."""
    return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)).val()


def _wyciag_yz(pts, x0, x1):
    """Wielokat (y, z) wyciagniety wzdluz X."""
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0)).val()


def _suma(bryly):
    out = None
    for b in bryly:
        out = b if out is None else out.fuse(b)
    return out.clean()


def _lustro(b):
    """Odbicie wzgledem pionowej plaszczyzny przez srodek szerokosci ramy."""
    return b.mirror("YZ", (W / 2, 0, 0))


box = rama.box
_Z0 = 0.0
# lamane zewnetrzne; material lezy po prawej stronie kierunku rysowania
_OSLONA = [(X_ZEWN, _Z0), (X_ZEWN, H - O.faza), (X_ZEWN + O.faza, H), (X_DASZEK, H)]        # (x, z) - prawa, po odbiciu
_OSLONA_L = [(X_KOMORA, _Z0), (X_KOMORA, H - O.faza), (X_KOMORA + O.faza, H), (X_DASZEK, H)]  # lewa, z komora
_PULPIT = [(Y_SKOS0, _Z0), (Y_SKOS0, O.front_prog), (Y_SKOS1, Z_POLKA), (Y_CZOLO + O.t, Z_POLKA)]   # (y, z)
_TYL = [(Y_TYL - O.tyl_polka, H), (Y_TYL, H), (Y_TYL, _Z0)]                                 # (y, z)


def warstwa(d0, d1):
    """Material obudowy lezacy miedzy glebokosciami d0 i d1 pod powierzchnia zewnetrzna.

    warstwa(0, t) to sama skorupa; glebsze warstwy sluza za kolnierze zakladek.
    """
    def bok(xz, oslona):                               # sciana + daszek, sciana czolowa, bok pulpitu
        return [
            _wyciag_xz(_pasmo(oslona, d0, d1), Y_CZOLO, Y_TYL),
            _wyciag_xz([(xz, Z_POLKA), (xz, H - O.faza), (xz + O.faza, H), (X_DASZEK, H), (X_DASZEK, Z_POLKA)],
                       Y_CZOLO + d0, Y_CZOLO + d1),
            _wyciag_yz([(Y_SKOS0, _Z0), (Y_SKOS0, O.front_prog), (Y_SKOS1, Z_POLKA), (Y_CZOLO, Z_POLKA),
                        (Y_CZOLO, _Z0)], xz + d0, xz + d1),
        ]

    b = bok(X_KOMORA, _OSLONA_L) + [_lustro(x) for x in bok(X_ZEWN, _OSLONA)]
    b.append(box(X_ZEWN + d0, Y_CZOLO + O.t, _Z0, X_ZEWN + d1, Y_TYL, H))                  # przegroda komory elektroniki (od sciany czolowej)
    b.append(_wyciag_yz(_pasmo(_PULPIT, d0, d1), X_KOMORA, X_PRAWA))                       # prog, skos, polka
    xn = X_CIECIA_NAROZNE[0]
    b.append(box(xn, Y_CZOLO + O.t, Z_POLKA - d1, W - xn, Y_POLKA1, Z_POLKA - d0))                 # polka nad silnikami Y, do stolu
    xp = P.prof + P.silnik_y_sciana + 1.0                                                          # prog omija scianki wspornikow silnikow Y
    b.append(box(xp, Y_POLKA1 - d1, P.z_stol - 6.0, W - xp, Y_POLKA1 - d0, Z_POLKA))              # prog od polki w dol do stolu
    b.append(_wyciag_yz(_pasmo(_TYL, d0, d1), X_KOMORA, X_PRAWA))                          # tyl z polka
    s = _suma(b)
    # faza gornych zewnetrznych krawedzi takze na scianach czolowych i tyle
    klin_l = _wyciag_xz([(X_KOMORA - 1, H - O.faza - 1), (X_KOMORA - 1, H + 1), (X_KOMORA + O.faza + 1, H + 1)],
                        Y_SKOS0 - 5, Y_TYL + 5)
    klin_p = _lustro(_wyciag_xz([(X_ZEWN - 1, H - O.faza - 1), (X_ZEWN - 1, H + 1), (X_ZEWN + O.faza + 1, H + 1)],
                                Y_SKOS0 - 5, Y_TYL + 5))
    return s.cut(klin_l).cut(klin_p)


def _na_skosie(bryla, xc):
    """Przenosi bryle z ukladu lokalnego (X w prawo, Y w gore po skosie, Z na zewnatrz, zero na
    powierzchni) na srodek skosnej sciany frontu w polozeniu xc."""
    ym, zm = (Y_SKOS0 + Y_SKOS1) / 2, (O.front_prog + Z_POLKA) / 2
    return bryla.rotate((0, 0, 0), (1, 0, 0), O.front_kat).translate((xc, ym, zm))


def _kostka(w, h, z0, z1):
    return cq.Workplane("XY").box(w, h, z1 - z0, centered=(True, True, False)).translate((0, 0, z0)).val()


def skorupa():
    """Cala obudowa w jednym kawalku: skorupa, zebra, ucha, otwory."""
    s = warstwa(0.0, O.t)
    dod, otw = [], []
    xw = X_ZEWN + O.t
    z0, z1, zp = O.wsp_z0, O.wsp_z1, O.wsp_z1 - O.polka_wsp_t
    st, zt = O.stopka_t, O.zebro_t
    for y0, w in O.wsporniki_bok:                       # boki: do czol poprzeczek, sruba wzdluz X
        yc = y0 + w / 2
        zs1 = P.z_szyna_y - P.wozek_w / 2 - 1.5                      # tuz pod wozkiem Y, ktory tedy jedzie
        b = [box(-st, y0, z0, 0, y0 + w, zs1),                      # stopka na belce bocznej, na wysokosci poprzeczki
             box(xw, y0, z0, -st, y0 + zt, zs1)]                    # jedno pionowe zebro z boku (klucz obraca sie po drugiej stronie)
        otwor = cq.Workplane("YZ").circle(O.sruba_otwor / 2).extrude(st + 2).translate((-st - 1, yc, O.sruba_z)).val()
        dod += b + [_lustro(x) for x in b]
        otw += [otwor, _lustro(otwor)]
    yp = P.plyta_y0                                     # przednia sciana poprzeczki przedniej
    wnetrze_pulpitu = _wyciag_yz([(Y_SKOS0, 0), (Y_SKOS0, O.front_prog), (Y_SKOS1, Z_POLKA), (yp, Z_POLKA), (yp, 0)],
                                 -DUZO, DUZO)
    for x0, w in O.wsporniki_front:                     # front: do poprzeczki przedniej, sruba wzdluz Y
        xc = x0 + w / 2
        dod.append(box(x0, yp - st, z0, x0 + w, yp, z1))
        dod.append(box(x0, Y_SKOS0, zp, x0 + w, yp - st, z1).intersect(wnetrze_pulpitu))
        dod.append(box(xc - zt / 2, Y_SKOS0, z1, xc + zt / 2, yp - st, Z_POLKA - O.t).intersect(wnetrze_pulpitu))   # zebro do polki frontu
        otw.append(rama.walec_y(xc, yp - st - 1, O.sruba_z, O.sruba_otwor, st + 2))
    yt = P.plyta_y1                                     # tylna sciana poprzeczki tylnej
    for x0, w in O.wsporniki_tyl:                       # tyl: do poprzeczki tylnej (nad polka nie ma miejsca na zebro)
        dod.append(box(x0, yt, z0, x0 + w, yt + st, z1))
        dod.append(box(x0, yt + st, zp, x0 + w, Y_TYL - O.t, z1))
        otw.append(rama.walec_y(x0 + w / 2, yt - 1, O.sruba_z, O.sruba_otwor, st + 2))
    zn = P.magazynek_z0 - 0.5                           # niskie wsporniki koncza sie pod magazynkiem
    for x0 in O.wsporniki_tyl_niskie:
        w = O.wspornik_niski_w
        dod.append(box(x0, yt, z0, x0 + w, yt + st, zn))
        dod.append(box(x0, yt + st, z0, x0 + zt, Y_TYL - O.t, zn))
        otw.append(rama.walec_y(x0 + zt + (w - zt) / 2, yt - 1, O.sruba_z, O.sruba_otwor, st + 2))
    # komora elektroniki: okna serwisowe. U gory rynienka na jezyczek pokrywy (listwa wiszaca pod daszkiem),
    # po bokach listwy oporowe, u dolu wyciecie na ucho pokrywy i klocek z tulejka M3 za nim.
    zo0, zo1 = O.okna_z
    xs = X_KOMORA + O.t                                 # wewnetrzna powierzchnia sciany komory
    xr = xs + O.okno_luz + O.jezyk_t + O.okno_luz        # poczatek listwy rynienki
    for y0, y1 in O.okna_y:
        yc = (y0 + y1) / 2
        otw.append(box(X_KOMORA - 1, y0, zo0, xs, y1, zo1))
        otw.append(box(X_KOMORA - 1, yc - O.ucho_pokrywy_w / 2, -1, xs, yc + O.ucho_pokrywy_w / 2, zo0 + 1))   # wyciecie na ucho
        dod.append(box(xr, y0 + O.jezyk_od_konca - 4, zo1, xr + O.rynienka_t, y1 - O.jezyk_od_konca + 4, H - O.t + 0.5))
        for a, c in ((y0 - 4.0, y0 + O.okno_polka), (y1 - O.okno_polka, y1 + 4.0)):
            # listwa siega 2 mm ponad i ponizej okna: przy rownej wysokosci stykala sie ze sciana sama krawedzia
            # i siatka STL miala krawedzie wspolne dla czterech trojkatow (przeglad 27.11.2026)
            dod.append(box(xs, a, zo0 - 2.0, xs + O.t, c, zo1 + 2.0))
        dod.append(box(xs, yc - O.ucho_gniazdo_w / 2, 0, xs + O.ucho_gniazdo_t, yc + O.ucho_gniazdo_w / 2, zo0))
        otw.append(cq.Workplane("YZ").circle(O.tulejka_otwor / 2).extrude(O.ucho_gniazdo_t + 2).translate((xs - 1, yc, zo0 / 2 + 0.5)).val())
    xk = (X_KOMORA + O.t + X_ZEWN) / 2
    otw.append(box(xk - O.iec_w / 2, Y_TYL - O.t - 2, O.iec_z - O.iec_h / 2, xk + O.iec_w / 2, Y_TYL + 2, O.iec_z + O.iec_h / 2))
    # wlacznik w tylnej scianie komory: otwor na wylot + wybranie od srodka pod zatrzaski
    dx, dz, ob = O.wlacznik_dl / 2, O.wlacznik_wys / 2, O.wlacznik_obrzeze
    otw.append(box(xk - dx, Y_TYL - O.t - 2, O.wlacznik_z - dz, xk + dx, Y_TYL + 2, O.wlacznik_z + dz))
    otw.append(box(xk - dx - ob, Y_TYL - O.t - 2, O.wlacznik_z - dz - ob, xk + dx + ob, Y_TYL - O.wlacznik_panel,
                   O.wlacznik_z + dz + ob))
    # przelotka RJ45 keystone pod gniazdem IEC
    dx, dz = O.rj45_w / 2, O.rj45_h / 2
    otw.append(box(xk - dx, Y_TYL - O.t - 2, O.rj45_z - dz, xk + dx, Y_TYL + 2, O.rj45_z + dz))
    otw.append(box(xk - dx, Y_TYL - O.t - 2, O.rj45_z - dz - O.rj45_wybranie, xk + dx, Y_TYL - O.rj45_panel,
                   O.rj45_z + dz + O.rj45_wybranie))
    for y in O.przepust_komory_y:
        otw.append(box(X_ZEWN - 2, y - O.przepust_komory_w / 2, -1, X_ZEWN + O.t + 2, y + O.przepust_komory_w / 2,
                       O.przepust_komory_h))
    # wyswietlacz: okno na wylot + gniazdo plytki od srodka
    otw.append(_na_skosie(_kostka(O.oled_okno_w, O.oled_okno_h, -O.t - 2, 2).translate((0, O.oled_okno_dy, 0)),
                          O.oled_x + O.oled_okno_dx))
    otw.append(_na_skosie(_kostka(O.oled_pcb_w, O.oled_pcb_h, -O.t - 2, -O.oled_lico), O.oled_x))
    # przepust kablowy w tylnej scianie
    otw.append(box(O.przepust_x - O.przepust_w / 2, Y_TYL - O.t - 1, -1, O.przepust_x + O.przepust_w / 2, Y_TYL + 1,
                   O.przepust_h))
    s = _suma([s] + dod)
    for o in otw:
        s = s.cut(o)
    return s.clean()


def pokrywy():
    """Zdejmowane pokrywy okien komory elektroniki: nazwa -> bryla (w polozeniu zamontowanym).

    Zakladanie: jezyczek u gory wsunac ukosnie za scianke (w rynienke), dol docisnac i wkrecic srube.
    """
    zo0, zo1 = O.okna_z
    lz = O.okno_luz
    xs = X_KOMORA + O.t
    out = {}
    for nazwa, (y0, y1) in zip(("przod", "srodek", "tyl"), O.okna_y):
        yc = (y0 + y1) / 2
        pk = cq.Workplane("XY").add(box(X_KOMORA, y0 + lz, zo0 + lz, xs, y1 - lz, zo1 - lz))
        ja, jb = y0 + O.jezyk_od_konca, y1 - O.jezyk_od_konca
        pk = pk.union(cq.Workplane("XY").add(box(xs, ja, zo1 - 8.0, xs + lz + O.jezyk_t, jb, zo1 - lz)))            # nasada jezyczka
        pk = pk.union(cq.Workplane("XY").add(box(xs + lz, ja, zo1 - lz, xs + lz + O.jezyk_t, jb, zo1 + O.jezyk_h)))  # jezyczek za scianka
        pk = pk.union(cq.Workplane("XY").add(box(X_KOMORA, yc - O.ucho_pokrywy_w / 2 + lz, 1.0, xs,
                                                 yc + O.ucho_pokrywy_w / 2 - lz, zo0 + lz)))                         # ucho pod srube
        zsr = zo0 / 2 + 0.5                                # sruba M3 z lbem stozkowym
        pk = pk.cut(cq.Workplane("YZ").circle(1.7).extrude(O.t + 2).translate((X_KOMORA - 1, yc, zsr)))
        pk = pk.cut(cq.Workplane("YZ").circle(3.2).workplane(offset=1.7).circle(1.7).loft().translate((X_KOMORA, yc, zsr)))
        for i in range(O.went_n):                          # wentylacja przy zasilaczu
            y = O.went_y0 + i * O.went_podzialka
            if y0 + 12 <= y <= y1 - 12:
                pk = pk.cut(cq.Workplane("XY").add(box(X_KOMORA - 2, y - O.went_w / 2, O.went_z[0], X_KOMORA + O.t + 2,
                                                       y + O.went_w / 2, O.went_z[1])))
        out["pokrywa lewa " + nazwa] = pk.val()
    return out


def rezerwy():
    """Miejsce zajmowane wewnatrz obudowy przez wlacznik i wyswietlacz: nazwa -> bryla."""
    dx, dz = O.wlacznik_dl / 2 + 1, O.wlacznik_wys / 2 + 1
    xk = (X_KOMORA + O.t + X_ZEWN) / 2
    return {
        "REZERWA wlacznik": box(xk - dx, Y_TYL - O.t - O.wlacznik_glebokosc, O.wlacznik_z - dz,
                                xk + dx, Y_TYL - O.t, O.wlacznik_z + dz),
        "REZERWA gniazdo RJ45": box(xk - O.rj45_w / 2 - 2, Y_TYL - O.t - O.rj45_glebokosc, O.rj45_z - O.rj45_h / 2 - 3,
                                    xk + O.rj45_w / 2 + 2, Y_TYL - O.t, O.rj45_z + O.rj45_h / 2 + 3),
        "REZERWA zasilacz 24 V": box(X_ZEWN - 2 - O.zasilacz[1], O.zasilacz_y, 5, X_ZEWN - 2, O.zasilacz_y + O.zasilacz[0],
                                     5 + O.zasilacz[2]),
        "REZERWA gniazdo IEC": box(xk - O.iec_w / 2 - 2, Y_TYL - O.t - O.iec_glebokosc, O.iec_z - O.iec_h / 2 - 2,
                                   xk + O.iec_w / 2 + 2, Y_TYL - O.t, O.iec_z + O.iec_h / 2 + 2),
        "REZERWA elektronika": box(X_ZEWN - 2 - O.elektronika[4], O.elektronika[0], O.elektronika[2],
                                   X_ZEWN - 2, O.elektronika[1], O.elektronika[3]),
        "REZERWA zasilacz HV": box(X_ZEWN - 2 - O.zasilacz_hv[4], O.zasilacz_hv[0], O.zasilacz_hv[2],
                                   X_ZEWN - 2, O.zasilacz_hv[1], O.zasilacz_hv[3]),
        "REZERWA wyswietlacz": _na_skosie(_kostka(O.oled_pcb_w, O.oled_pcb_h, -O.t - O.oled_glebokosc, -O.t), O.oled_x),
    }


# --------------------------------------------------------------- segmenty
def _obszary():
    """Nazwa segmentu -> prostopadloscian (x0, y0, x1, y1), ktory go wycina z calej obudowy."""
    xl, xr = X_CIECIA_NAROZNE
    ys = (-DUZO,) + Y_CIECIA + (DUZO,)
    xs = (xl,) + X_CIECIA + (xr,)
    ob = {}
    for strona, x0, x1 in (("lewy", -DUZO, xl), ("prawy", xr, DUZO)):
        for i, czesc in enumerate(("przod", "srodek", "tyl")):
            ob[f"bok {strona} {czesc}"] = (x0, ys[i], x1, ys[i + 1])
    for i, czesc in enumerate(("lewy", "srodkowy", "prawy")):
        ob[f"front {czesc}"] = (xs[i], -DUZO, xs[i + 1], Y_PODZIAL)
        ob[f"tyl {czesc}"] = (xs[i], Y_PODZIAL, xs[i + 1], DUZO)
    return ob


def _zlacza():
    """Lista zakladek: (wlasciciel kolnierza, os, wspolrzedna ciecia, zwrot, ograniczenie (x0, y0, x1, y1))."""
    xl, xr = X_CIECIA_NAROZNE
    z = []
    for strona, x0, x1 in (("lewy", -DUZO, xl), ("prawy", xr, DUZO)):
        z.append((f"bok {strona} przod", "y", Y_CIECIA[0], +1, (x0, -DUZO, x1, DUZO)))
        z.append((f"bok {strona} srodek", "y", Y_CIECIA[1], +1, (x0, -DUZO, x1, DUZO)))
    for rzad, y0, y1 in (("front", -DUZO, Y_PODZIAL), ("tyl", Y_PODZIAL, DUZO)):
        z.append((f"{rzad} lewy", "x", X_CIECIA[0], +1, (-DUZO, y0, DUZO, y1)))
        z.append((f"{rzad} srodkowy", "x", X_CIECIA[1], +1, (-DUZO, y0, DUZO, y1)))
    # narozniki (nieklejone): kolnierze naleza do bokow, zeby front i tyl dalo sie dosunac wzdluz Y
    z.append(("bok lewy przod", "x", xl, +1, (-DUZO, -DUZO, DUZO, Y_CZOLO + O.t)))
    yt = Y_TYL - O.tyl_polka - 4.0                    # kolnierze narozne tylko tam, gdzie siega tyl
    z.append(("bok lewy tyl", "x", xl, +1, (-DUZO, yt, DUZO, DUZO)))
    z.append(("bok prawy przod", "x", xr, -1, (-DUZO, -DUZO, DUZO, Y_CZOLO + O.t)))
    z.append(("bok prawy tyl", "x", xr, -1, (-DUZO, yt, DUZO, DUZO)))
    return z


def _prostopadloscian(x0, y0, x1, y1):
    return box(x0, y0, -10, x1, y1, H + 10)


def segmenty():
    """Zwraca slownik nazwa -> bryla segmentu (z kolnierzami zakladek)."""
    cala = skorupa()
    g = O.t + O.klej
    kol_wlasny = warstwa(O.t, g + O.kolnierz_t)                        # czesc kolnierza we wlasnym segmencie
    kol_obcy = warstwa(g, g + O.kolnierz_t).cut(warstwa(0.0, g))       # czesc wsuwana, ze szczelina na klej
    seg = {n: cala.intersect(_prostopadloscian(*ob)) for n, ob in _obszary().items()}
    for wlasciciel, os_, c, zwrot, (x0, y0, x1, y1) in _zlacza():
        a0, a1 = sorted((c - zwrot * O.kotwa, c))
        b0, b1 = sorted((c, c + zwrot * O.zakladka))
        if os_ == "x":
            pa = _prostopadloscian(max(x0, a0), y0, min(x1, a1), y1)
            pb = _prostopadloscian(max(x0, b0), y0, min(x1, b1), y1)
        else:
            pa = _prostopadloscian(x0, max(y0, a0), x1, min(y1, a1))
            pb = _prostopadloscian(x0, max(y0, b0), x1, min(y1, b1))
        seg[wlasciciel] = seg[wlasciciel].fuse(kol_wlasny.intersect(pa)).fuse(kol_obcy.intersect(pb))
    seg = {n: s.clean() for n, s in seg.items()}
    seg.update(pokrywy())
    return seg


def rozsun(nazwa, bryla, r):
    """Przesuniecie segmentu do widoku rozstrzelonego."""
    if r <= 0:
        return bryla
    dx = dy = 0.0
    slowa = nazwa.split()
    if slowa[0] == "pokrywa":
        dx = -2.5 * r
        dy = {"przod": -r, "srodek": 0.0, "tyl": r}[slowa[2]]
    elif slowa[0] == "bok":
        dx = -r if slowa[1] == "lewy" else r
        dy = {"przod": -r, "srodek": 0.0, "tyl": r}[slowa[2]]
    else:
        dy = -2 * r if slowa[0] == "front" else 2 * r
        dx = {"lewy": -r / 2, "srodkowy": 0.0, "prawy": r / 2}[slowa[1]]
    return bryla.translate((dx, dy, 0))


KOLORY_SEGMENTOW = ((0.93, 0.93, 0.90), (0.62, 0.70, 0.80))


def kolor_segmentu(i):
    return KOLORY_SEGMENTOW[i % 2]


# ---------------------------------------------------------------- kontrola
def _bb(s):
    b = s.BoundingBox()
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


def kontrola(seg):
    w = []

    def sprawdz(ok, tekst):
        w.append((bool(ok), tekst))

    for n, s in seg.items():
        b = _bb(s)
        wym = sorted((b[3] - b[0], b[4] - b[1], b[5] - b[2]), reverse=True)
        sprawdz(wym[0] <= O.druk_max, f"Segment '{n}': {wym[0]:.0f} x {wym[1]:.0f} x {wym[2]:.0f} mm "
                                      f"miesci sie w polu druku {O.druk_max:.0f} mm")
        sprawdz(len(s.Solids()) == 1, f"Segment '{n}' jest jedna bryla")
    sprawdz(Y_TYL - Y_SKOS0 <= P.limit_glebokosci, f"Glebokosc z obudowa {Y_TYL - Y_SKOS0:.0f} mm "
            f"miesci sie na biurku ({P.limit_glebokosci:.0f} mm)")
    # zakladki nie moga wchodzic w material sasiada
    nazwy = list(seg)
    zle = []
    for i, a in enumerate(nazwy):
        for b in nazwy[i + 1:]:
            if rama._nakladanie(_bb(seg[a]), _bb(seg[b]), 0.01):
                v = seg[a].intersect(seg[b]).Volume()
                if v > 0.5:
                    zle.append(f"{a} / {b} ({v:.0f} mm3)")
    sprawdz(not zle, "Segmenty nie wchodza w siebie" + ("" if not zle else ": " + "; ".join(zle)))
    # kolizje z rama: prawdziwe przeciecia bryl we wszystkich skrajnych polozeniach
    rez = rezerwy()
    b = _bb(rez["REZERWA wyswietlacz"])
    sprawdz(b[2] >= 1.0, f"Wyswietlacz z przewodami konczy sie {b[2]:.0f} mm nad blatem (min. 1)")
    zle = [f"{r} / {n}" for r, bryla in rez.items() for n, s in seg.items()
           if rama._nakladanie(_bb(bryla), _bb(s), 0.01) and bryla.intersect(s).Volume() > 0.5]
    sprawdz(5 + O.zasilacz[2] <= H - O.t - 2 and O.zasilacz[1] + 4 <= O.komora_w,
            f"Zasilacz {O.zasilacz[0]:.0f} x {O.zasilacz[1]:.0f} x {O.zasilacz[2]:.0f} mm miesci sie w komorze "
            f"(wysokosc w swietle {H - O.t:.0f} mm); wklada sie go od spodu, okno {O.okna_z[1] - O.okna_z[0]:.0f} mm daje dostep do zaciskow")
    slope = (Z_POLKA - O.front_prog) / math.sin(math.radians(O.front_kat))
    sprawdz(slope >= O.oled_pcb_h + 1.5, f"Skos frontu ma {slope:.1f} mm - plytka wyswietlacza {O.oled_pcb_h:.0f} mm sie miesci")
    nazwy_r = list(rez)
    zle += [f"{a} / {b}" for i, a in enumerate(nazwy_r) for b in nazwy_r[i + 1:]
            if rama._nakladanie(_bb(rez[a]), _bb(rez[b]), 0.01)]
    sprawdz(not zle, "Wlacznik, wyswietlacz, zasilacz, gniazdo IEC i elektronika nie wchodza w scianki ani w siebie"
            + ("" if not zle else ": " + "; ".join(zle)))
    rowki, rama.PROFILE_Z_ROWKAMI = rama.PROFILE_Z_ROWKAMI, False
    try:
        ys = (P.pisak_y_min, (P.pisak_y_min + P.pisak_y_max) / 2, P.pisak_y_max, P.gniazda_y)
        xs = (P.pisak_x_min, (P.pisak_x_min + P.pisak_x_max) / 2, P.pisak_x_max)
        kolizje, sprawdzone = set(), set()
        for y in ys:
            for x in xs:
                for cz in rama.zbuduj(y, x):
                    klucz = (cz.nazwa, tuple(round(v, 2) for v in cz.bb))
                    if klucz in sprawdzone:
                        continue
                    sprawdzone.add(klucz)
                    for n, s in list(seg.items()) + list(rez.items()):
                        if rama._nakladanie(cz.bb, _bb(s), 0.01) and cz.bryla.intersect(s).Volume() > 0.5:
                            kolizje.add(f"{cz.nazwa} / {n} (Y={y:.0f} X={x:.0f})")
    finally:
        rama.PROFILE_Z_ROWKAMI = rowki
    # montaz: kazdy zespol musi dac sie nasunac na rame w swoim kierunku
    rama.PROFILE_Z_ROWKAMI = False
    try:
        czesci = [cz for cz in rama.zbuduj("srodek", "srodek") if cz.rodzaj != "odniesienie"]
    finally:
        rama.PROFILE_Z_ROWKAMI = rowki
    kierunki = {"bok lewy": (-1, 0, 0), "bok prawy": (1, 0, 0), "front": (0, 0, 1), "tyl": (0, 1, 0), "pokrywa": (-1, 0, 0)}
    blokady = set()
    for n, s in seg.items():
        kx, ky, kz = next(v for k, v in kierunki.items() if n.startswith(k))
        for krok in range(5, 81, 5):
            ruch = s.translate((kx * krok, ky * krok, kz * krok))
            bb = _bb(ruch)
            for cz in czesci:
                if rama._nakladanie(cz.bb, bb, 0.01) and cz.bryla.intersect(ruch).Volume() > 0.5:
                    blokady.add(f"{n} / {cz.nazwa}")
    sprawdz(not blokady, "Boki daja sie nasunac z bokow, tyl od tylu, front zalozyc od gory (80 mm drogi bez kolizji)"
            + ("" if not blokady else ": " + "; ".join(sorted(blokady)[:10])))
    sprawdz(not kolizje, f"Brak kolizji obudowy, wlacznika i wyswietlacza z rama w {len(ys) * len(xs)} polozeniach bramy i glowicy"
            + ("" if not kolizje else ": " + "; ".join(sorted(kolizje)[:10])))
    return w


def opis(seg):
    gestosc = 1.25      # g/cm3, PLA / PETG
    t = ["# FVSP 3000 — enclosure: segments to print", "",
         f"Generated by `fvsp_obudowa.py` (version {WERSJA}). All dimensions follow from the parameters in the script.", "",
         f"Enclosure size: {X_PRAWA - X_KOMORA:.0f} × {Y_TYL - Y_SKOS0:.0f} × {H:.0f} mm "
         f"(width × depth × height). Wall {O.t:.0f} mm, overlaps {O.zakladka:.0f} mm, "
         f"glue gap {O.klej} mm.", "",
         "| Segment | Size [mm] | Volume [cm³] | Mass at 100 % infill [g] | File |", "|---|---|---:|---:|---|"]
    suma = 0.0
    for n, s in seg.items():
        b = _bb(s)
        v = s.Volume() / 1000.0
        suma += v
        t.append(f"| {n} | {b[3] - b[0]:.0f} × {b[4] - b[1]:.0f} × {b[5] - b[2]:.0f} | {v:.0f} | {v * gestosc:.0f} | "
                 f"`obudowa_stl/{n.replace(' ', '_')}.stl` |")
    t += ["", f"Total approx. {suma:.0f} cm³, i.e. approx. {suma * gestosc / 1000:.2f} kg of filament at full infill.", "",
          "Segment names: bok = side, lewy = left, prawy = right, przod = front, srodek / srodkowy = middle, tyl = rear, "
          "pokrywa = cover.", "",
          "## Gluing and assembly", "",
          "Four sub-assemblies are glued, each on its own. The sub-assemblies are not glued to each other, because the "
          "side roofs reach over the gantry beam.", "",
          "1. Left side and right side: front, middle and rear segments slide onto each other along Y.",
          "2. Front: left, middle and right segments slide together along X. Same for the rear.",
          "3. On the frame: the sides slide on from the left and from the right until their feet reach the side beams, "
          "then the rear from behind, and the front from above (its shelf and sill wrap around the Y motors; it sits "
          "on the corner flanges of the sides).",
          f"4. Brackets (a {O.stopka_t:.0f} mm foot against the profile + a horizontal {O.polka_wsp_t:.0f} mm shelf above the screw, "
          f"on the front with a rib on top) with a {O.sruba_otwor} mm hole, M5 screws at a height of {O.sruba_z:.0f} mm. "
          f"Sides, {len(O.wsporniki_bok)} each: an M5 × 35 screw through the foot and the side beam into the thread in the end "
          f"face of a crossbar (the same screw joins the frame; without the enclosure a washer goes under the head). "
          f"Front and rear: a screw with a T-nut in the crossbar slot. Front {len(O.wsporniki_front)} "
          f"(front crossbar), rear {len(O.wsporniki_tyl) + len(O.wsporniki_tyl_niskie)} (rear crossbar; low ones under "
          f"the pen magazine, with a single side rib instead of a shelf). In total "
          f"{2 * len(O.wsporniki_bok) + len(O.wsporniki_front) + len(O.wsporniki_tyl) + len(O.wsporniki_tyl_niskie)} "
          f"screws, all horizontal. The space under the shelf is "
          "empty, so an Allen key can be turned from below with the plotter tilted.", "",
          "## Electronics bay covers", "",
          "The outer wall of the bay (left side) has three service windows, one per segment. A cover sits flush "
          f"with the wall. At the top it has a {O.jezyk_t} mm tongue that goes {O.jezyk_h} mm behind the wall, into a channel between the wall "
          "and a strip hanging under the roof, so the top of the cover cannot fall inwards. At the bottom there is one lug with a countersunk M3 "
          f"screw driven into a heat-set insert ({O.tulejka_otwor:.0f} mm hole) in a block behind the wall cut-out; the screw is "
          f"{O.okna_z[0] / 2 + 0.5:.1f} mm above the desk, so an Allen key is needed. At the sides the cover rests on strips. "
          "Fitting: slide the tongue in at an angle from below, press the bottom home, drive the screw. The rear cover has ventilation "
          "slots. The rear wall of the bay has an opening for an RJ45 keystone coupler (LAN) below the IEC inlet. The power supply is inserted from below (the enclosure has no bottom) and pushed against the partition; the window gives access to its terminals. The power switch and the mains inlet are "
          "in the rear wall of the bay, not on the covers.", "",
          "## Orientation on the printer bed", "",
          "- Sides: on the outer wall (the roof and the brackets then stand vertically, no supports).",
          "- Front: on end, cross-section on the bed; the bracket ribs then come out horizontal and need supports.",
          "- Rear: flat, outer face on the bed (the brackets stand vertically).",
          "- Covers: flat, outer face on the bed (the tongue points up).", ""]
    return "\n".join(t)


def zle_krawedzie_stl(plik):
    """Liczba krawedzi siatki STL, ktore nie naleza do dokladnie dwoch trojkatow (0 = siatka zamknieta i jednoznaczna)."""
    import struct
    from collections import Counter
    d = Path(plik).read_bytes()
    n = struct.unpack("<I", d[80:84])[0] if len(d) >= 84 else 0
    if n and 84 + n * 50 == len(d):                  # STL binarny
        tr = [struct.unpack("<9f", d[96 + i * 50: 132 + i * 50]) for i in range(n)]
    else:                                            # STL tekstowy
        w = [c for l in d.decode("ascii", "ignore").splitlines() if l.strip().startswith("vertex")
             for c in map(float, l.split()[1:4])]
        tr = [w[i:i + 9] for i in range(0, len(w), 9)]
    k = Counter()
    for t in tr:
        p = [tuple(round(c, 4) for c in t[j:j + 3]) for j in (0, 3, 6)]
        for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[0])):
            k[tuple(sorted((a, b)))] += 1
    return sum(1 for v in k.values() if v != 2)


# ------------------------------------------------------------ uruchomienie
if "show_object" in globals():                      # CQ-editor
    print(f"FVSP 3000 obudowa {WERSJA} (rama {rama.WERSJA})")
    if POKAZ_RAME:
        rama.pokaz(show_object, rama.zbuduj(POZYCJA_Y, POZYCJA_X))      # noqa: F821
    for _i, (_n, _s) in enumerate(segmenty().items()):
        show_object(rozsun(_n, _s, ROZSUNIECIE), name="OBUDOWA " + _n,   # noqa: F821
                    options={"color": tuple(int(255 * v) for v in kolor_segmentu(_i))})
    if ROZSUNIECIE <= 0:
        for _n, _s in rezerwy().items():
            show_object(_s, name=_n, options={"color": (240, 60, 60), "alpha": 0.5})      # noqa: F821

if __name__ == "__main__" and "show_object" not in globals():
    SEG = segmenty()
    wyniki = kontrola(SEG)
    for ok, tekst in wyniki:
        print(("OK   " if ok else "BLAD ") + tekst)
    stl = _TU / "obudowa_stl"
    stl.mkdir(exist_ok=True)
    zloz = cq.Assembly(name="FVSP_3000_obudowa")
    for i, (n, s) in enumerate(SEG.items()):
        cq.exporters.export(cq.Workplane("XY").add(s), str(stl / (n.replace(" ", "_") + ".stl")),
                            tolerance=0.02, angularTolerance=0.2)
        zloz.add(s, name=n.replace(" ", "_"), color=cq.Color(*kolor_segmentu(i), 1.0))
    zloz.export(str(_TU / "fvsp_obudowa.step"))
    zle = {p.name: n for p in sorted(stl.glob("*.stl")) if (n := zle_krawedzie_stl(p))}
    print(("OK   " if not zle else "BLAD ") + "siatki STL: kazda krawedz nalezy do dwoch trojkatow"
          + ("" if not zle else f" - wadliwe: {zle}"))
    (_TU / "ENCLOSURE.md").write_text(opis(SEG), encoding="utf-8")
    print(f"Obudowa {X_PRAWA - X_KOMORA:.0f} x {Y_TYL - Y_SKOS0:.0f} x {H:.0f} mm, {len(SEG)} segmentow; "
          f"zapisano obudowa_stl\\, fvsp_obudowa.step i ENCLOSURE.md")
    raise SystemExit(0 if all(ok for ok, _ in wyniki) else 1)
