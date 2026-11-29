#!/usr/bin/env python3
"""FVSP 3000 - logika programu (bez GUI).

PDF -> geometria w mm, magazynek pisakow, mapa linii na pisaki,
laczenie odcinkow w lamane, kolejnosc rysowania, eksport SVG 1:1 i zadania dla plotera (.fvsp).

Wymagania:  pip install pymupdf shapely Hershey-Fonts
"""
import base64
import datetime
import json
import math
import sys
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pymupdf
import shapely

from fvsp_i18n import JEZYKI, tr
from shapely.geometry import LineString, MultiLineString, Polygon, box
from shapely.ops import linemerge

# format zadania jest wspolny z oprogramowaniem plotera (controller/common)
_WSPOLNE = Path(__file__).resolve().parent.parent / "controller" / "common"
if str(_WSPOLNE) not in sys.path:
    sys.path.insert(0, str(_WSPOLNE))
import fvsp_format

MM = 25.4 / 72.0          # punkt PDF -> mm
FLATTEN_STEP = 0.4        # mm, dlugosc odcinka przy splaszczaniu krzywych
TOL_DOMYSLNA = 0.05       # mm, tolerancja laczenia koncow
LICZBA_GNIAZD = 14
GRUBOSCI_ISO = (0.13, 0.18, 0.25, 0.35, 0.5, 0.7, 1.0, 1.4, 2.0)
PRZERYWANE = ("oryginal", "dluzsze", "ciagla")   # tryby rysowania linii przerywanych
KRESKOWANIA = ("oryginal", "zygzak", "rzadsze", "pomin")   # tryby rysowania gestych kreskowan
# zalozenia do szacowania czasu kreslenia
V_KRESLENIA = 20.0        # mm/s
T_CYKLU_PISAKA = 0.6      # s na podniesienie, przeskok i opuszczenie
T_ZMIANY_PISAKA = 20.0    # s na odlozenie, pobranie i rozpisanie
POMIN = "pomin"           # wartosc w mapie: grupa nie jest rysowana
PLIK_KONFIGURACJI = Path(__file__).with_name("fvsp_pisaki.json")


# ---------------------------------------------------------------- PDF -> mm

def _bezier(p0, p1, p2, p3):
    """Splaszcza krzywa Beziera 3. stopnia do lamanej (wspolrzedne w mm)."""
    ctrl = math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3)
    n = max(4, math.ceil(ctrl / FLATTEN_STEP))
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def _pt(p):
    return (round(p.x * MM, 3), round(p.y * MM, 3))


def _path_polylines(drawing):
    """Zamienia jedna sciezke PDF na liste lamanych (lista punktow w mm)."""
    lines, cur = [], []

    def push(points):
        nonlocal cur
        if cur and cur[-1] == points[0]:
            cur.extend(points[1:])
        else:
            if len(cur) > 1:
                lines.append(cur)
            cur = list(points)

    for item in drawing["items"]:
        kind = item[0]
        if kind == "l":
            push([_pt(item[1]), _pt(item[2])])
        elif kind == "c":
            pts = _bezier(*[_pt(p) for p in item[1:5]])
            push([(round(x, 3), round(y, 3)) for x, y in pts])
        elif kind == "re":
            r = item[1]
            push([(round(x * MM, 3), round(y * MM, 3)) for x, y in
                  ((r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1), (r.x0, r.y0))])
        elif kind == "qu":
            q = item[1]
            push([_pt(q.ul), _pt(q.ur), _pt(q.lr), _pt(q.ll), _pt(q.ul)])
    if len(cur) > 1:
        if drawing.get("closePath") and cur[0] != cur[-1]:
            cur.append(cur[0])
        lines.append(cur)
    return lines


def _wzor_kresek(dashes):
    """Wzor linii przerywanej z PDF ("[ 6 3 ] 0") jako (lista dlugosci [mm], faza [mm]); None dla linii ciaglej."""
    if not dashes:
        return None
    try:
        srodek, _, faza = dashes.partition("]")
        wzor = [float(v) * MM for v in srodek.replace("[", " ").split()]
        faza = float(faza.split()[0]) * MM if faza.split() else 0.0
    except ValueError:
        return None
    if not wzor or any(v < 0 for v in wzor) or sum(wzor) <= 1e-6:
        return None
    if len(wzor) % 2:
        wzor = wzor * 2                       # nieparzysta liczba: wzor powtarza sie na przemian kreska / przerwa
    return wzor, faza


DL_KROPKI = 0.1           # mm: kropka linii kropkowanej (kreska zerowej dlugosci z zaokraglonym koncem) jako krotki odcinek


def _kreskuj(lamana, wzor, faza=0.0, limit=20000, kropka=0.0):
    """Dzieli lamana na kreski wedlug wzoru PDF (kreska, przerwa, ...). Wzor biegnie wzdluz calej lamanej.
    Gdy kresek byloby wiecej niz limit (wzor drobniejszy niz sens rysowania pisakiem), zwraca lamana bez zmian.
    kropka > 0: kreska zerowej dlugosci (wzor "[0 6]" - w PDF widoczna jako kropka, gdy konce linii sa zaokraglone
    albo kwadratowe) zostaje odcinkiem tej dlugosci; inaczej znika, tak jak w PDF z koncami plaskimi."""
    okres = sum(wzor)
    dl = sum(math.dist(a, b) for a, b in zip(lamana, lamana[1:]))
    if dl <= 0 or dl / okres * len(wzor) / 2 > limit:
        return [lamana]
    i, zostalo = 0, wzor[0]                   # polozenie we wzorze po uwzglednieniu fazy
    faza %= okres
    while faza > 0:
        if faza >= zostalo:
            faza -= zostalo
            i = (i + 1) % len(wzor)
            zostalo = wzor[i]
        else:
            zostalo -= faza
            faza = 0
    kreski, cur = [], ([lamana[0]] if i % 2 == 0 else None)
    for a, b in zip(lamana, lamana[1:]):
        odc = math.dist(a, b)
        if odc <= 0:
            continue
        ux, uy = (b[0] - a[0]) / odc, (b[1] - a[1]) / odc
        s = 0.0
        while odc - s > 1e-9:
            krok = min(zostalo, odc - s)
            s += krok
            zostalo -= krok
            p = (round(a[0] + ux * s, 3), round(a[1] + uy * s, 3))
            if cur is not None:
                cur.append(p)
            if zostalo <= 1e-9:               # koniec kreski albo przerwy
                if cur is not None:
                    if len(cur) > 1 and cur[0] != cur[-1]:
                        kreski.append(cur)
                    elif kropka > 0 and wzor[i] == 0:
                        kreski.append([(round(p[0] - ux * kropka / 2, 3), round(p[1] - uy * kropka / 2, 3)),
                                       (round(p[0] + ux * kropka / 2, 3), round(p[1] + uy * kropka / 2, 3))])
                    cur = None
                else:
                    cur = [p]
                i = (i + 1) % len(wzor)
                zostalo = wzor[i]
    if cur is not None and len(cur) > 1 and cur[0] != cur[-1]:
        kreski.append(cur)
    return kreski


def _hex(color):
    if not color:
        return "#000000"
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02x}" for c in color[:3])


@dataclass(frozen=True)
class Grupa:
    """Klucz grupy linii na planie: rodzaj + grubosc + kolor."""
    rodzaj: str        # "linia" | "wypelnienie" | "tekst"
    grubosc: float     # mm (dla tekstu: typowa wysokosc pisma / 10)
    kolor: str         # "#rrggbb"

    @property
    def id(self):
        return f"{self.rodzaj}|{self.grubosc:.3f}|{self.kolor}"

    @property
    def opis(self):
        if self.rodzaj == "wypelnienie":
            return tr("fill outlines")
        if self.rodzaj == "tekst":
            return tr("text")
        return f"{self.grubosc:.2f} mm"


@dataclass
class TextLine:
    text: str
    origin: tuple      # mm
    size: float        # mm
    direction: tuple   # (cos, sin) w ukladzie strony
    bbox: tuple        # mm, ramka tego fragmentu
    line_bbox: tuple = ()   # mm, ramka calego wiersza (do reguly "w calosci albo wcale")


GRUPA_TEKST = Grupa("tekst", 0.0, "#000000")
GRUPA_WYPELNIENIA = Grupa("wypelnienie", 0.0, "#000000")


class PlanPage:
    """Geometria jednej strony PDF: lamane pogrupowane wg grubosci i koloru + tekst."""

    def __init__(self, page):
        # Strona obrocona w PDF (/Rotate): PyMuPDF podaje rysunki i tekst w ukladzie nieobroconym, a rozmiar strony
        # i podglad w obroconym. Obrot jest wiec wpisywany w tresc strony (tylko w pamieci), zeby wszystko bylo
        # w jednym ukladzie - takim, jaki widac na ekranie.
        if page.rotation:
            page.remove_rotation()
        self.width = page.rect.width * MM
        self.height = page.rect.height * MM
        groups = defaultdict(list)
        for d in page.get_drawings():
            lamane = _path_polylines(d)
            if "s" in d["type"]:
                key = Grupa("linia", round((d.get("width") or 0) * MM, 3), _hex(d.get("color")))
                wzor = _wzor_kresek(d.get("dashes"))
                if wzor:                      # linia przerywana zapisana jednym poleceniem PDF: rozbij na kreski
                    konce = d.get("lineCap") or 0
                    kropka = DL_KROPKI if max(konce if isinstance(konce, (tuple, list)) else (konce,)) > 0 else 0.0
                    lamane = [k for l in lamane for k in _kreskuj(l, *wzor, kropka=kropka)]
            else:
                key = GRUPA_WYPELNIENIA
            groups[key].extend(lamane)
        self.groups = {k: linemerge(MultiLineString(v)) for k, v in groups.items() if v}
        self.dlugosc = {k: g.length for k, g in self.groups.items()}      # mm
        self.texts = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                lb = tuple(v * MM for v in line["bbox"])
                for sp in line["spans"]:
                    if not sp["text"].strip():
                        continue
                    self.texts.append(TextLine(
                        text=sp["text"],
                        origin=(sp["origin"][0] * MM, sp["origin"][1] * MM),
                        size=sp["size"] * MM,
                        direction=tuple(line["dir"]),
                        bbox=tuple(v * MM for v in sp["bbox"]),
                        line_bbox=lb,
                    ))
        self._kreski = None

    def kreski_tekstu(self):
        """Tekst zamieniony na lamane (uklad planu, mm); lista rownolegla do self.texts."""
        if self._kreski is None:
            self._kreski = [tekst_na_kreski(t) for t in self.texts]
        return self._kreski

    def lista_grup(self):
        """Grupy w kolejnosci do pokazania: linie wg grubosci i koloru, wypelnienia, tekst."""
        linie = sorted((g for g in self.groups if g.rodzaj == "linia"),
                       key=lambda g: (g.grubosc, g.kolor))
        reszta = [g for g in (GRUPA_WYPELNIENIA,) if g in self.groups]
        if self.texts:
            reszta.append(GRUPA_TEKST)
        return linie + reszta

    def typowy_tekst(self):
        """Mediana wysokosci pisma [mm]."""
        if not self.texts:
            return 0.0
        s = sorted(t.size for t in self.texts)
        return s[len(s) // 2]


# ---------------------------------------------------------------- tekst -> kreski

FONT_KRESKOWY = "futural"     # jednokreskowy font Hersheya (prosty, bezszeryfowy)
_H_BAZA, _H_WERSALIK = 9.0, 21.0   # linia bazowa i wysokosc wersalika w jednostkach fontu
WERSALIK_DO_STOPNIA = 0.70    # wysokosc wersalika / stopien pisma (jak w Helvetice)
_ZAMIANY = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "∅": "O", "⌀": "O", "ß": "s",
                          "–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
                          "×": "x", "°": "o", "\u00a0": " "})
# znaki dorysowywane do litery bazowej (font Hersheya ma tylko ASCII)
_PRZEKRESLONE = {"ł": "kreska_l", "Ł": "kreska_L", "ø": "srednica", "Ø": "srednica",
                 "∅": "srednica", "⌀": "srednica"}
_LACZACE = {"\u0301": "ostry", "\u0300": "ciezki", "\u0307": "kropka", "\u0308": "dwie_kropki",
            "\u0328": "ogonek", "\u030c": "daszek_odwr", "\u0302": "daszek"}
_WLASNE = {      # znaki, ktorych nie ma w foncie: (kreski w jednostkach fontu, szerokosc)
    "°": ([[(4 + 2.5 * math.cos(math.radians(a)), -9.5 + 2.5 * math.sin(math.radians(a)))
            for a in range(0, 361, 30)]], 8.0),
    "±": ([[(9.0, -9.0), (9.0, 3.0)], [(3.0, -3.0), (15.0, -3.0)], [(3.0, 8.0), (15.0, 8.0)]], 18.0),
}
_font = None


def _dodatki(ch):
    """Nazwy znakow, ktore trzeba dorysowac do litery bazowej (akcent, ogonek, przekreslenie)."""
    if ch in _PRZEKRESLONE:
        return [_PRZEKRESLONE[ch]]
    return [_LACZACE[c] for c in unicodedata.normalize("NFD", ch)[1:] if c in _LACZACE]


def _kreski_dodatku(nazwa, x0, x1, top):
    """Kreski znaku diakrytycznego w jednostkach fontu; x0..x1 = zakres litery, top = jej gora."""
    cx = (x0 + x1) / 2

    def kropka(x, y):
        return [(x - 1, y), (x, y + 1), (x + 1, y), (x, y - 1), (x - 1, y)]

    if nazwa == "ostry":
        return [[(cx - 1, top - 3), (cx + 3, top - 7)]]
    if nazwa == "ciezki":
        return [[(cx + 1, top - 3), (cx - 3, top - 7)]]
    if nazwa == "kropka":
        return [kropka(cx, top - 5)]
    if nazwa == "dwie_kropki":
        return [kropka(cx - 3, top - 5), kropka(cx + 3, top - 5)]
    if nazwa == "daszek":
        return [[(cx - 3, top - 3), (cx, top - 7), (cx + 3, top - 3)]]
    if nazwa == "daszek_odwr":
        return [[(cx - 3, top - 7), (cx, top - 3), (cx + 3, top - 7)]]
    if nazwa == "ogonek":
        x = x1 - (2 if top > -8 and x1 - x0 > 10 else 0)
        return [[(x, _H_BAZA), (x - 2, _H_BAZA + 2), (x - 2, _H_BAZA + 4), (x - 1, _H_BAZA + 5),
                 (x + 1, _H_BAZA + 5)]]
    if nazwa == "kreska_l":
        return [[(cx - 3, 1), (cx + 3, -5)]]
    if nazwa == "kreska_L":
        return [[(x0 - 3, 2), (x0 + 4, -3)]]
    if nazwa == "srednica":
        return [[(x0 - 1, _H_BAZA + 1), (x1 + 1, top - 1)]]
    return []


def _kreski_napisu(tekst):
    """Kreski calego napisu w jednostkach fontu, ze znakami diakrytycznymi."""
    baza = _znaki_fontu(tekst)
    glify = list(_font.glyphs_for_text(baza))
    if len(glify) != len(tekst):                 # nietypowe znaki: napis bez znakow diakrytycznych
        return [k for k in _font.strokes_for_text(baza) if len(k) > 1]
    out, kursor = [], 0.0
    for ch, g in zip(tekst, glify):
        if ch in _WLASNE:
            kreski, szer = _WLASNE[ch]
            out.extend([(kursor + x, y) for x, y in k] for k in kreski)
            kursor += szer
            continue
        lewa, prawa = g._HersheyGlyph__left_side, g._HersheyGlyph__right_side
        kreski = [[(kursor - lewa + x, y) for x, y in k] for k in g.strokes if len(k) > 1]
        out.extend(kreski)
        dod = _dodatki(ch) if ord(ch) > 127 else ()
        if dod and kreski:
            xs = [p[0] for k in kreski for p in k]
            top = min(p[1] for k in kreski for p in k)
            top = _H_BAZA - _H_WERSALIK if top < -8 else -5.0     # wersalik albo wysokosc "x"
            for nazwa in dod:
                out.extend(_kreski_dodatku(nazwa, min(xs), max(xs), top))
        kursor += prawa - lewa
    return out


def _znaki_fontu(tekst):
    """Litery bazowe: znaki spoza fontu zamienione na najblizsze dostepne (znak za znak)."""
    out = []
    for ch in tekst.translate(_ZAMIANY):
        if ord(ch) < 128:
            out.append(ch)
        else:
            baza = unicodedata.normalize("NFKD", ch)[0]
            out.append(baza if ord(baza) < 128 else "?")
    return "".join(out)


def tekst_na_kreski(t):
    """Zamienia fragment tekstu z PDF na liste lamanych w ukladzie planu [mm].

    Wysokosc wersalika = 0,7 stopnia pisma; szerokosc dopasowana do szerokosci
    oryginalu (w granicach 0,6-1,5), zeby napis zajmowal to samo miejsce.
    Polskie i inne znaki diakrytyczne sa dorysowywane do liter bazowych.
    """
    global _font
    if _font is None:
        from HersheyFonts import HersheyFonts
        _font = HersheyFonts()
        _font.load_default_font(FONT_KRESKOWY)
    kreski = _kreski_napisu(t.text)
    if not kreski:
        return []
    s = WERSALIK_DO_STOPNIA * t.size / _H_WERSALIK
    xs = [p[0] for k in kreski for p in k]
    x0, szer = min(xs), (max(xs) - min(xs)) * s
    dx, dy = t.direction
    d = math.hypot(dx, dy) or 1.0
    dx, dy = dx / d, dy / d
    k_x, odstep = 1.0, 0.0
    cel = None
    if abs(dy) < 0.02:
        cel = t.bbox[2] - t.bbox[0]
    elif abs(dx) < 0.02:
        cel = t.bbox[3] - t.bbox[1]
    if cel and szer > 0:
        wciecie = len(t.text) - len(t.text.lstrip())
        cel_netto = cel * len(t.text.strip()) / max(len(t.text), 1)
        k_x = min(1.5, max(0.6, cel_netto / szer))
        odstep = cel * wciecie / max(len(t.text), 1) + max(0.0, (cel_netto - szer * k_x) / 2)
    out = []
    for k in kreski:
        pts = []
        for x, y in k:
            u = (x - x0) * s * k_x + odstep
            v = (y - _H_BAZA) * s
            pts.append((t.origin[0] + u * dx - v * dy, t.origin[1] + u * dy + v * dx))
        out.append(pts)
    return out


def iter_lines(geom):
    if geom.is_empty:
        return
    if isinstance(geom, LineString):
        yield geom
    elif hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from iter_lines(g)


# ---------------------------------------------------------------- magazynek

def _rgb(hexcolor):
    h = hexcolor.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _odleglosc_koloru(a, b):
    """Odleglosc dwoch kolorow "#rrggbb" w skali 0..1."""
    return math.dist(_rgb(a), _rgb(b)) / math.sqrt(3)


@dataclass
class Gniazdo:
    nr: int                      # 1..LICZBA_GNIAZD, liczone od paska rozpisywania
    grubosc: float = 0.0         # mm; 0 = gniazdo puste
    opis: str = ""
    kolor: str = "#000000"       # kolor tuszu; tak tez rysowany w podgladzie i w SVG

    @property
    def puste(self):
        return self.grubosc <= 0

    @property
    def etykieta(self):
        if self.puste:
            return tr("{nr}: empty", nr=self.nr)
        return f"{self.nr}: {self.grubosc:.2f} mm" + (f" {self.opis}" if self.opis else "")


PLOTER_ADRES = "fvsp.local"            # domyslna nazwa plotera w sieci domowej


class MagazynHasla:
    """Hasla do ploterow w systemowym magazynie poswiadczen (Windows: Menedzer poswiadczen, Linux: pek kluczy)
    przez biblioteke keyring. Osobny wpis dla kazdej pary adres + login. Bez biblioteki (albo z systemowy=False,
    jak w testach) hasla zyja tylko w pamieci programu - nigdy nie trafiaja do pliku ustawien."""
    USLUGA = "FVSP 3000"

    def __init__(self, systemowy=True):
        self._k = None
        if systemowy:
            try:
                import keyring
                self._k = keyring
            except ImportError:
                pass
        self._pamiec = {}

    @property
    def trwaly(self):
        return self._k is not None

    @staticmethod
    def konto(adres, login):
        try:
            adres = adres_plotera(adres)
        except Exception:                     # pusty albo dziwny adres: klucz z tego, co wpisano
            adres = adres.strip()
        return f"{login.strip()}@{adres.lower()}"

    def wczytaj(self, adres, login):
        konto = self.konto(adres, login)
        if self._k is not None:
            try:                              # "ploter": wspolny wpis z pierwszej wersji (27.11.2026), tylko do odczytu
                return (self._k.get_password(self.USLUGA, konto) or self._k.get_password(self.USLUGA, "ploter") or "")
            except Exception:                 # brak dzialajacego magazynu w systemie
                pass
        return self._pamiec.get(konto, "")

    def zapisz(self, adres, login, haslo):
        konto = self.konto(adres, login)
        if haslo:
            self._pamiec[konto] = haslo
        else:
            self._pamiec.pop(konto, None)
        if self._k is None:
            return
        try:
            if haslo:
                self._k.set_password(self.USLUGA, konto, haslo)
            elif self._k.get_password(self.USLUGA, konto):
                self._k.delete_password(self.USLUGA, konto)
        except Exception:
            pass


MAGAZYN = MagazynHasla()


@dataclass
class ProfilRuchu:
    """Zestaw predkosci wysylany w naglowku zadania; ploter przycina go do wlasnych granic."""
    nazwa: str
    v_rys: float = 20.0          # mm/s, pisak na papierze
    v_jazda: float = 150.0       # mm/s, przejazd z pisakiem w gorze
    a_rys: float = 800.0         # mm/s2
    a_jazda: float = 1500.0
    odchylenie: float = 0.02     # mm, dopuszczalne sciecie naroznika (wieksze = szybciej przez narozniki)
    postoj: float = 0.05         # s, postoj po opuszczeniu pisaka

    POLA = ("v_rys", "v_jazda", "a_rys", "a_jazda", "odchylenie", "postoj")

    def ruch(self):
        return {"profil": self.nazwa, **{k: getattr(self, k) for k in self.POLA}}


def profile_domyslne():
    return [ProfilRuchu("Standard"),
            ProfilRuchu("Draft", v_rys=40.0, v_jazda=200.0, a_rys=1500.0, a_jazda=2500.0, odchylenie=0.1, postoj=0.03),
            ProfilRuchu("Fine", v_rys=10.0, v_jazda=100.0, a_rys=400.0, a_jazda=1000.0, odchylenie=0.01, postoj=0.1)]


@dataclass
class Konfiguracja:
    gniazda: list = field(default_factory=list)
    mapa: dict = field(default_factory=dict)       # Grupa.id -> nr gniazda | POMIN
    tolerancja: float = TOL_DOMYSLNA
    uklad: str = ""                                # zapamietany uklad paneli okna
    przerywane: str = "oryginal"                   # jeden z PRZERYWANE
    przerywane_mnoznik: float = 3.0                # dla trybu "dluzsze"
    przerywane_pisak: int = 0                      # dla trybu "ciagla": 0 = ten sam pisak, inaczej nr gniazda
    kreskowanie: str = "oryginal"                  # jeden z KRESKOWANIA
    kreskowanie_co: int = 3                        # dla trybu "rzadsze": zostaje co n-ta kreska
    jezyk: str = "en"                              # jezyk interfejsu: "en" | "pl"
    maksymalizuj: bool = True                      # po otwarciu planu okno na caly ekran i caly plan w widoku
    ploter_adres: str = PLOTER_ADRES               # nazwa albo IP plotera w sieci (do "Send to plotter")
    ploter_login: str = ""
    ploter_haslo: str = ""                         # trzymane w systemowym magazynie poswiadczen, nie w pliku ustawien
    start_po_wyslaniu: bool = True                 # ploter zaczyna rysowac od razu po odebraniu zadania
    profile: list = field(default_factory=profile_domyslne)     # profile predkosci (ProfilRuchu)
    profil: str = "Standard"                       # nazwa wybranego profilu

    @staticmethod
    def domyslna():
        gr = GRUBOSCI_ISO[:7]           # przykladowy zestaw: 7 czarnych pisakow, reszta gniazd pusta
        return Konfiguracja(gniazda=[Gniazdo(i + 1, gr[i] if i < len(gr) else 0.0)
                                     for i in range(LICZBA_GNIAZD)])

    @staticmethod
    def wczytaj(path=None):
        k = Konfiguracja.domyslna()
        try:
            d = json.loads(Path(path or PLIK_KONFIGURACJI).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return k
        for i, g in enumerate(d.get("gniazda", [])[:LICZBA_GNIAZD]):
            k.gniazda[i] = Gniazdo(i + 1, float(g.get("grubosc", 0)), str(g.get("opis", "")),
                                   str(g.get("kolor", "#000000")))
        k.mapa = {str(a): b for a, b in d.get("mapa", {}).items()
                  if b == POMIN or isinstance(b, int)}
        k.tolerancja = float(d.get("tolerancja", TOL_DOMYSLNA))
        k.uklad = str(d.get("uklad", ""))
        if d.get("przerywane") in PRZERYWANE:
            k.przerywane = d["przerywane"]
        k.przerywane_mnoznik = float(d.get("przerywane_mnoznik", 3.0))
        k.przerywane_pisak = int(d.get("przerywane_pisak", 0))
        if d.get("kreskowanie") in KRESKOWANIA:
            k.kreskowanie = d["kreskowanie"]
        k.kreskowanie_co = max(2, int(d.get("kreskowanie_co", 3)))
        if d.get("jezyk") in JEZYKI:
            k.jezyk = d["jezyk"]
        k.maksymalizuj = bool(d.get("maksymalizuj", True))
        k.ploter_adres = str(d.get("ploter_adres") or PLOTER_ADRES)
        k.ploter_login = str(d.get("ploter_login", ""))
        # haslo: z systemowego magazynu poswiadczen; starsze pliki mialy je jawnym tekstem - zniknie przy zapisie
        k.ploter_haslo = MAGAZYN.wczytaj(k.ploter_adres, k.ploter_login) or str(d.get("ploter_haslo", ""))
        k.start_po_wyslaniu = bool(d.get("start_po_wyslaniu", True))
        profile = []
        for p in d.get("profile", []):
            try:
                pr = ProfilRuchu(str(p["nazwa"]).strip(), **{n: float(p[n]) for n in ProfilRuchu.POLA if n in p})
            except (KeyError, TypeError, ValueError):
                continue
            if pr.nazwa and pr.nazwa not in [x.nazwa for x in profile]:
                profile.append(pr)
        if profile:
            k.profile = profile
        k.profil = str(d.get("profil", k.profil))
        return k

    def zapisz(self, path=None, haslo=None):
        """Zapisuje ustawienia. Haslo do plotera idzie do magazynu poswiadczen tylko przy zapisie wlasciwego pliku
        ustawien (path=None) albo gdy haslo=True - zapis kopii w inne miejsce nie rusza zapisanych hasel."""
        d = {"gniazda": [asdict(g) for g in self.gniazda], "mapa": self.mapa,
             "tolerancja": self.tolerancja, "uklad": self.uklad,
             "przerywane": self.przerywane, "przerywane_mnoznik": self.przerywane_mnoznik,
             "przerywane_pisak": self.przerywane_pisak,
             "kreskowanie": self.kreskowanie, "kreskowanie_co": self.kreskowanie_co,
             "jezyk": self.jezyk, "maksymalizuj": self.maksymalizuj, "ploter_adres": self.ploter_adres,
             "ploter_login": self.ploter_login,
             "start_po_wyslaniu": self.start_po_wyslaniu, "profil": self.profil,
             "profile": [{"nazwa": p.nazwa, **{n: getattr(p, n) for n in ProfilRuchu.POLA}} for p in self.profile]}
        Path(path or PLIK_KONFIGURACJI).write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        if haslo or (haslo is None and path is None):
            MAGAZYN.zapisz(self.ploter_adres, self.ploter_login, self.ploter_haslo)

    def profil_ruchu(self):
        """Wybrany profil predkosci (pierwszy, gdy zapamietanej nazwy juz nie ma)."""
        return next((p for p in self.profile if p.nazwa == self.profil), self.profile[0])

    def zaladowane(self):
        return [g for g in self.gniazda if not g.puste]

    def gniazdo(self, nr):
        return self.gniazda[nr - 1]

    # -- mapa linii na pisaki
    def auto(self, grupa, typowy_tekst=0.0):
        """Automatyczny wybor gniazda dla grupy (None gdy magazynek pusty)."""
        pisaki = self.zaladowane()
        if not pisaki:
            return None
        w = grupa.grubosc
        if grupa.rodzaj == "tekst":
            w = typowy_tekst / 10.0          # ISO 3098: grubosc kreski = wysokosc / 10
        w = max(w, 0.01)                 # linie "wlosowe" i obrysy wypelnien -> najcienszy pisak

        def ocena(g):                    # blizej zera = lepiej: grubosc (skala log) + kolor tuszu
            return abs(math.log(g.grubosc / w)) + 1.5 * _odleglosc_koloru(g.kolor, grupa.kolor)

        return min(pisaki, key=lambda g: (ocena(g), g.nr)).nr

    def przypisanie(self, grupa, typowy_tekst=0.0):
        """Zwraca (nr gniazda | None, czy_reczne). None = grupa pomijana."""
        r = self.mapa.get(grupa.id)
        if r == POMIN:
            return None, True
        if isinstance(r, int) and 1 <= r <= LICZBA_GNIAZD and not self.gniazdo(r).puste:
            return r, True
        return self.auto(grupa, typowy_tekst), False

    def ustaw(self, grupa, wartosc):
        """wartosc: None = automat, POMIN, albo nr gniazda."""
        if wartosc is None:
            self.mapa.pop(grupa.id, None)
        else:
            self.mapa[grupa.id] = wartosc


# ------------------------------------------------- laczenie i kolejnosc sciezek

def polacz_w_lamane(lines, tol=TOL_DOMYSLNA):
    """Laczy odcinki i lamane o wspolnych koncach w mozliwie dlugie lamane.

    lines: lista list punktow (x, y). Konce odlegle o <= tol sa jednym wezlem.
    W wezle, gdzie schodzi sie wiecej niz dwie linie, laczone sa pary dajace
    najprostsza kontynuacje. Duplikaty (ta sama linia narysowana dwa razy) sa usuwane.
    """
    widziane, uniq = set(), []
    for pts in lines:
        if len(pts) < 2:
            continue
        k = tuple((round(x, 2), round(y, 2)) for x, y in pts)
        k = min(k, k[::-1])
        if k in widziane:
            continue
        widziane.add(k)
        uniq.append(list(pts))

    wynik, otwarte = [], []
    for pts in uniq:                         # petle juz zamkniete zostaja bez zmian
        (wynik if len(pts) > 2 and math.dist(pts[0], pts[-1]) <= tol else otwarte).append(pts)

    n = len(otwarte)
    if n == 0:
        return wynik
    cell = max(tol, 1e-6)
    parent = list(range(2 * n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def punkt(e):
        pts = otwarte[e // 2]
        return pts[0] if e % 2 == 0 else pts[-1]

    siatka = defaultdict(list)
    for e in range(2 * n):
        p = punkt(e)
        cx, cy = math.floor(p[0] / cell), math.floor(p[1] / cell)
        for ix in (cx - 1, cx, cx + 1):
            for iy in (cy - 1, cy, cy + 1):
                for j in siatka.get((ix, iy), ()):
                    if math.dist(p, punkt(j)) <= tol:
                        ra, rb = find(e), find(j)
                        if ra != rb:
                            parent[ra] = rb
        siatka[(cx, cy)].append(e)

    wezly = defaultdict(list)
    for e in range(2 * n):
        wezly[find(e)].append(e)

    def kierunek(e):                         # wektor jednostkowy od konca w glab linii
        pts = otwarte[e // 2]
        a, b = (pts[0], pts[1]) if e % 2 == 0 else (pts[-1], pts[-2])
        d = math.dist(a, b) or 1.0
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)

    partner = {}
    for konce in wezly.values():
        if len(konce) < 2:
            continue
        if len(konce) == 2:
            partner[konce[0]], partner[konce[1]] = konce[1], konce[0]
            continue
        kier = {e: kierunek(e) for e in konce}
        pary = sorted((kier[a][0] * kier[b][0] + kier[a][1] * kier[b][1], a, b)
                      for i, a in enumerate(konce) for b in konce[i + 1:])
        for _, a, b in pary:                 # najpierw najprostsze przejscia
            if a not in partner and b not in partner:
                partner[a], partner[b] = b, a

    odwiedzone = [False] * n

    def idz(e_start):
        """Idzie od konca e_start przez kolejne linie; zwraca lamana."""
        out, e = [], e_start
        while True:
            i = e // 2
            if odwiedzone[i]:
                break
            odwiedzone[i] = True
            pts = otwarte[i] if e % 2 == 0 else otwarte[i][::-1]
            out.extend(pts[1:] if out else pts)
            nast = partner.get(e ^ 1)        # drugi koniec tej samej linii
            if nast is None:
                break
            e = nast
        return out

    for e in range(2 * n):                   # lancuchy: start z konca bez pary
        if e not in partner and not odwiedzone[e // 2]:
            wynik.append(idz(e))
    for i in range(n):                       # reszta to zamkniete obiegi
        if not odwiedzone[i]:
            pts = idz(2 * i)
            if math.dist(pts[0], pts[-1]) <= tol:
                pts[-1] = pts[0]
            wynik.append(pts)
    return wynik


# ---------------------------------------------------------------- linie przerywane

KRESKA_MAX = 20.0         # mm, najdluzsza kreska uznawana za element linii przerywanej
PRZERWA_MAX = 3.5         # mm, najwieksza przerwa miedzy kreskami
KAT_MAX = 25.0            # stopnie, dopuszczalne zalamanie miedzy kreska a przerwa
KRESEK_MIN = 3            # tyle kresek w rzedzie tworzy linie przerywana


def _dl(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def znajdz_przerywane(lines, tol=TOL_DOMYSLNA):
    """Wyszukuje linie przerywane zapisane jako osobne krotkie kreski.

    Zwraca (lancuchy, reszta): lancuch to lista kresek (lamanych) ulozonych
    i zorientowanych kolejno wzdluz linii; reszta to pozostale lamane.
    """
    kand = [i for i, p in enumerate(lines)
            if _dl(p) <= KRESKA_MAX and math.dist(p[0], p[-1]) > tol]
    if len(kand) < KRESEK_MIN:
        return [], list(lines)

    def punkt(i, e):
        return lines[i][0] if e == 0 else lines[i][-1]

    def wylot(i, e):              # kierunek "na zewnatrz" w danym koncu; None dla kropek
        p = lines[i]
        if _dl(p) < 0.5:
            return None
        a, b = (p[1], p[0]) if e == 0 else (p[-2], p[-1])
        d = math.dist(a, b) or 1.0
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)

    cos_max = math.cos(math.radians(KAT_MAX))
    cell = PRZERWA_MAX
    siatka = defaultdict(list)
    for i in kand:
        for e in (0, 1):
            p = punkt(i, e)
            siatka[(math.floor(p[0] / cell), math.floor(p[1] / cell))].append((i, e))

    pary = []
    for i in kand:
        for e in (0, 1):
            p = punkt(i, e)
            wi = wylot(i, e)
            cx, cy = math.floor(p[0] / cell), math.floor(p[1] / cell)
            for ix in (cx - 1, cx, cx + 1):
                for iy in (cy - 1, cy, cy + 1):
                    for j, f in siatka.get((ix, iy), ()):
                        if j <= i:
                            continue
                        q = punkt(j, f)
                        g = math.dist(p, q)
                        if not tol < g <= PRZERWA_MAX:
                            continue
                        gx, gy = (q[0] - p[0]) / g, (q[1] - p[1]) / g
                        wj = wylot(j, f)
                        if wi and wi[0] * gx + wi[1] * gy < cos_max:
                            continue
                        if wj and -(wj[0] * gx + wj[1] * gy) < cos_max:
                            continue
                        if not wi and not wj:
                            continue
                        pary.append((g, i, e, j, f))
    partner = {}
    for g, i, e, j, f in sorted(pary):
        if (i, e) not in partner and (j, f) not in partner:
            partner[(i, e)], partner[(j, f)] = (j, f), (i, e)

    uzyte, lancuchy = set(), []

    def idz(i, e):
        out = []                             # (indeks, kreska zorientowana wzdluz linii)
        while i not in uzyte:
            uzyte.add(i)
            out.append((i, lines[i] if e == 0 else lines[i][::-1]))
            nast = partner.get((i, 1 - e))
            if nast is None:
                break
            i, e = nast
        return out

    for i in kand:                           # lancuchy otwarte: start od wolnego konca
        for e in (0, 1):
            if i not in uzyte and (i, e) not in partner and (i, 1 - e) in partner:
                lancuchy.append(idz(i, e))
    for i in kand:                           # zamkniete obiegi kresek
        if i not in uzyte and (i, 0) in partner:
            lancuchy.append(idz(i, 0))
    dobre = [l for l in lancuchy if len(l) >= KRESEK_MIN]
    zajete = {i for l in dobre for i, _ in l}
    reszta = [p for i, p in enumerate(lines) if i not in zajete]
    return [[k for _, k in l] for l in dobre], reszta


def przerywana_na_ciagla(lancuch):
    """Jedna lamana przez wszystkie kreski lancucha (przerwy zostaja zarysowane)."""
    out = []
    for k in lancuch:
        out.extend(k)
    return out


def _wytnij(pts, s0, s1):
    """Fragment lamanej miedzy dlugosciami luku s0 i s1."""
    out, s = [], 0.0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if d <= 0:
            continue
        if s + d >= s0 and s <= s1:
            t0, t1 = max(0.0, (s0 - s) / d), min(1.0, (s1 - s) / d)
            pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            if not out or math.dist(out[-1], pa) > 1e-9:
                out.append(pa)
            out.append(pb)
        s += d
    return out


def przerywana_wydluzona(lancuch, mnoznik):
    """Ta sama linia z kreskami `mnoznik` razy dluzszymi (przerwy najwyzej 2 razy).

    Linia zaczyna sie i konczy kreska, tak jak oryginal.
    """
    dl = sorted(_dl(k) for k in lancuch)
    kreska = dl[len(dl) // 2] * mnoznik
    przerwy = sorted(math.dist(a[-1], b[0]) for a, b in zip(lancuch, lancuch[1:]))
    przerwa = przerwy[len(przerwy) // 2] * min(mnoznik, 2.0)
    pts = przerywana_na_ciagla(lancuch)
    calosc = _dl(pts)
    n = max(1, round((calosc + przerwa) / (kreska + przerwa)))
    if n == 1:
        return [pts]
    skala = calosc / (n * kreska + (n - 1) * przerwa)
    kreska, przerwa = kreska * skala, przerwa * skala
    out = []
    for i in range(n):
        s0 = i * (kreska + przerwa)
        seg = _wytnij(pts, s0, s0 + kreska)
        if len(seg) > 1:
            out.append(seg)
    return out


# ---------------------------------------------------------------- geste kreskowania

KRESKOWANIE_KRESKA_MAX = 3.0    # mm, najdluzsza kreska kreskowania
KRESKOWANIE_ODSTEP_MAX = 1.5    # mm, najwiekszy odstep miedzy srodkami sasiednich kresek
KRESKOWANIE_KAT_MAX = 10.0      # stopnie, dopuszczalna roznica kierunku sasiednich kresek
KRESKOWANIE_MIN = 8             # tyle kresek w szeregu tworzy kreskowanie


def znajdz_kreskowania(lines, tol=TOL_DOMYSLNA):
    """Wyszukuje geste kreskowania pasow: szeregi krotkich, rownoleglych kresek
    ulozonych jedna obok drugiej (np. owijka strun, przekroje cienkich elementow).

    Zwraca (szeregi, reszta): szereg to lista kresek [(x, y), (x, y)] w kolejnosci
    wzdluz pasa, wszystkie zwrocone w te sama strone; reszta to pozostale lamane.
    """
    kand = {}
    for i, p in enumerate(lines):
        if len(p) != 2:
            continue
        d = math.dist(p[0], p[1])
        if not tol < d <= KRESKOWANIE_KRESKA_MAX:
            continue
        kx, ky = (p[1][0] - p[0][0]) / d, (p[1][1] - p[0][1]) / d
        if ky < 0 or (ky == 0 and kx < 0):       # kierunek kanoniczny: kat w [0, 180)
            kx, ky = -kx, -ky
        a, b = (p[0], p[1]) if (p[1][0] - p[0][0]) * kx + (p[1][1] - p[0][1]) * ky > 0 else (p[1], p[0])
        kand[i] = (((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (kx, ky), d, a, b)
    if len(kand) < KRESKOWANIE_MIN:
        return [], list(lines)

    cell = KRESKOWANIE_ODSTEP_MAX
    siatka = defaultdict(list)
    for i, (m, *_) in kand.items():
        siatka[(math.floor(m[0] / cell), math.floor(m[1] / cell))].append(i)
    cos_kier = math.cos(math.radians(KRESKOWANIE_KAT_MAX))
    pary = []
    for i, (m, k, d, a, b) in kand.items():
        cx, cy = math.floor(m[0] / cell), math.floor(m[1] / cell)
        for ix in (cx - 1, cx, cx + 1):
            for iy in (cy - 1, cy, cy + 1):
                for j in siatka.get((ix, iy), ()):
                    if j <= i:
                        continue
                    m2, k2, d2, a2, b2 = kand[j]
                    g = math.dist(m, m2)
                    if not tol < g <= min(KRESKOWANIE_ODSTEP_MAX, 1.5 * max(d, d2)):
                        continue
                    if min(d, d2) < 0.8 * max(d, d2):
                        continue
                    if max(math.dist(a, a2), math.dist(b, b2)) > 1.25 * g + tol:
                        continue                 # konce nie leza na wspolnych krawedziach pasa
                    if abs(k[0] * k2[0] + k[1] * k2[1]) < cos_kier:
                        continue
                    ox, oy = (m2[0] - m[0]) / g, (m2[1] - m[1]) / g
                    if abs(ox * k[0] + oy * k[1]) > 0.8:      # kreski jedna za druga, nie obok siebie
                        continue
                    strona = 1 if k[0] * oy - k[1] * ox > 0 else -1
                    pary.append((g, i, strona, j, -strona))
    partner = {}
    for g, i, si, j, sj in sorted(pary):
        if (i, si) not in partner and (j, sj) not in partner:
            partner[(i, si)], partner[(j, sj)] = (j, sj), (i, si)

    uzyte, szeregi = set(), []

    def idz(i, s):                               # idzie od kreski i w strone s
        out = []
        while i not in uzyte:
            uzyte.add(i)
            out.append(i)
            nast = partner.get((i, s))
            if nast is None:
                break
            i, s = nast[0], -nast[1]
        return out

    for i in kand:                               # szeregi otwarte: start od kreski skrajnej
        for s in (1, -1):
            if i not in uzyte and (i, -s) not in partner and (i, s) in partner:
                szeregi.append(idz(i, s))
    for i in kand:                               # szeregi zamkniete (np. wokol okregu)
        if i not in uzyte and (i, 1) in partner:
            szeregi.append(idz(i, 1))
    dobre = [sz for sz in szeregi if len(sz) >= KRESKOWANIE_MIN]
    zajete = {i for sz in dobre for i in sz}
    wynik = []
    for sz in dobre:
        kreski, ref = [], None
        for i in sz:
            p = list(lines[i])
            kier = (p[1][0] - p[0][0], p[1][1] - p[0][1])
            if ref is not None and kier[0] * ref[0] + kier[1] * ref[1] < 0:
                p.reverse()
                kier = (-kier[0], -kier[1])
            ref = kier                           # porownanie z sasiadem: szereg moze zakrecac
            kreski.append(p)
        wynik.append(kreski)
    reszta = [p for i, p in enumerate(lines) if i not in zajete]
    return wynik, reszta


def kreskowanie_zygzak(szereg):
    """Caly szereg kresek jedna lamana: kreski rysowane na przemian w obie strony,
    polaczone krotkimi mostkami wzdluz krawedzi pasa (pisak sie nie podnosi)."""
    out = []
    for n, k in enumerate(szereg):
        out.extend(k if n % 2 == 0 else k[::-1])
    return out


def kreskowanie_rzadsze(szereg, co):
    """Co `co`-ta kreska szeregu."""
    return [k for n, k in enumerate(szereg) if n % max(1, co) == 0]


def dojazdy(paths, start=(0.0, 0.0)):
    """Suma przejazdow z podniesionym pisakiem [mm] dla danej kolejnosci."""
    s, p = 0.0, start
    for pts in paths:
        s += math.dist(p, pts[0])
        p = pts[-1]
    return s


def uloz_kolejnosc(paths, start=(0.0, 0.0), cell=20.0):
    """Kolejnosc rysowania: zawsze najblizszy wolny koniec (z odwracaniem lamanych).

    Zwraca (lista lamanych, punkt koncowy).
    """
    siatka = defaultdict(set)

    def kom(p):
        return (math.floor(p[0] / cell), math.floor(p[1] / cell))

    for i, pts in enumerate(paths):
        siatka[kom(pts[0])].add((i, 0))
        siatka[kom(pts[-1])].add((i, 1))

    out, pos = [], start
    for _ in range(len(paths)):
        cx, cy = kom(pos)
        best, best_d, r = None, math.inf, 0
        while True:
            for ix in range(cx - r, cx + r + 1):
                for iy in range(cy - r, cy + r + 1):
                    if max(abs(ix - cx), abs(iy - cy)) != r:
                        continue
                    for i, e in siatka.get((ix, iy), ()):
                        p = paths[i][0] if e == 0 else paths[i][-1]
                        d = math.dist(pos, p)
                        if d < best_d:
                            best, best_d = (i, e), d
            if best is not None and best_d <= r * cell:
                break                        # dalsze pierscienie nie dadza blizszego
            r += 1
            if r > 200 and best is not None:
                break
        i, e = best
        pts = paths[i] if e == 0 else paths[i][::-1]
        siatka[kom(paths[i][0])].discard((i, 0))
        siatka[kom(paths[i][-1])].discard((i, 1))
        out.append(pts)
        pos = pts[-1]
    return out, pos


# ---------------------------------------------------------------- eksport

@dataclass
class Okno:
    cx: float                 # srodek arkusza na planie [mm]
    cy: float
    paper_w: float = 594.0
    paper_h: float = 420.0
    margin: float = 5.0
    angle: float = 0.0        # stopnie, dodatni zgodnie z ruchem wskazowek na ekranie


def przygotuj_zadanie(plan, okno, konf, with_text=True, with_fills=True, lacz=True):
    """Przycina plan do okna i rozklada go na pisaki.

    Zwraca (zadanie, statystyki):
      zadanie = lista (Gniazdo, [lamane w ukladzie arkusza]) w kolejnosci gniazd;
      tekst jest juz zamieniony na kreski. statystyki = dict nr -> dict.
    """
    th = math.radians(okno.angle)
    co, si = math.cos(th), math.sin(th)
    hw, hh = okno.paper_w / 2, okno.paper_h / 2
    m = okno.margin

    def to_plan(u, v):
        du, dv = u - hw, v - hh
        return (okno.cx + co * du - si * dv, okno.cy + si * du + co * dv)

    def tdir(dx, dy):
        return (co * dx + si * dy, -si * dx + co * dy)

    def tf(x, y):
        du, dv = tdir(x - okno.cx, y - okno.cy)
        return (du + hw, dv + hh)

    clip = Polygon([to_plan(m, m), to_plan(okno.paper_w - m, m),
                    to_plan(okno.paper_w - m, okno.paper_h - m), to_plan(m, okno.paper_h - m)])
    typ = plan.typowy_tekst()

    surowe = defaultdict(list)
    n_przerywanych = 0
    n_kreskowan = 0
    alt = konf.przerywane_pisak
    alt_ok = 1 <= alt <= LICZBA_GNIAZD and not konf.gniazdo(alt).puste
    for grupa, geom in plan.groups.items():
        if grupa.rodzaj == "wypelnienie" and not with_fills:
            continue
        nr, _ = konf.przypisanie(grupa, typ)
        if nr is None:
            continue
        # kazda lamana przycinana osobno: przeciecie calej grupy naraz dzieliloby linie
        # w miejscach, gdzie sie krzyzuja
        linie = [[tf(x, y) for x, y in ls.coords]
                 for czesc in shapely.intersection(list(iter_lines(geom)), clip)
                 for ls in iter_lines(czesc)]
        if grupa.rodzaj == "linia" and konf.kreskowanie != "oryginal":
            szeregi, linie = znajdz_kreskowania(linie, konf.tolerancja)
            n_kreskowan += len(szeregi)
            for sz in szeregi:
                if konf.kreskowanie == "zygzak":
                    surowe[nr].append(kreskowanie_zygzak(sz))
                elif konf.kreskowanie == "rzadsze":
                    surowe[nr].extend(kreskowanie_rzadsze(sz, konf.kreskowanie_co))
        if grupa.rodzaj == "linia" and konf.przerywane != "oryginal":
            lancuchy, linie = znajdz_przerywane(linie, konf.tolerancja)
            n_przerywanych += len(lancuchy)
            for l in lancuchy:
                if konf.przerywane == "ciagla":
                    surowe[alt if alt_ok else nr].append(przerywana_na_ciagla(l))
                else:
                    surowe[nr].extend(przerywana_wydluzona(l, konf.przerywane_mnoznik))
        surowe[nr].extend(linie)

    teksty = defaultdict(int)
    if with_text and plan.texts:
        nr, _ = konf.przypisanie(GRUPA_TEKST, typ)
        if nr is not None:
            for t, kreski in zip(plan.texts, plan.kreski_tekstu()):
                if not clip.contains(box(*(t.line_bbox or t.bbox))):
                    continue                 # wiersz tekstu w calosci albo wcale
                if not all(clip.contains(LineString(k)) for k in kreski):
                    continue
                teksty[nr] += 1
                for k in kreski:
                    surowe[nr].append([tf(x, y) for x, y in k])

    zadanie, staty, pos = [], {}, (0.0, 0.0)
    for nr in sorted(set(surowe) | set(teksty)):
        linie = surowe.get(nr, [])
        przed = len(linie)
        dojazd_przed = dojazdy(linie, pos)
        if lacz:
            linie = polacz_w_lamane(linie, konf.tolerancja)
        start = pos
        linie, pos = uloz_kolejnosc(linie, pos) if linie else (linie, pos)
        staty[nr] = {
            "sciezki_przed": przed, "sciezki": len(linie),
            "kreska_m": sum(LineString(p).length for p in linie) / 1000.0,
            "dojazd_przed_m": dojazd_przed / 1000.0,
            "dojazd_m": dojazdy(linie, start) / 1000.0,
            "teksty": teksty.get(nr, 0),
            "przerywane": n_przerywanych,       # lacznie w oknie (ta sama liczba w kazdym wierszu)
            "kreskowania": n_kreskowan,         # jw.
        }
        zadanie.append((konf.gniazdo(nr), linie))
    return zadanie, staty


def zadanie_do_svg(zadanie, paper_w, paper_h):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{paper_w}mm" height="{paper_h}mm" '
           f'viewBox="0 0 {paper_w} {paper_h}">']
    for g, linie in zadanie:
        out.append(f'<g id="pisak_{g.nr}" data-gniazdo="{g.nr}" data-grubosc="{g.grubosc:.2f}" '
                   f'fill="none" stroke="{g.kolor}" stroke-width="{g.grubosc:.2f}" '
                   f'stroke-linecap="round" stroke-linejoin="round">')
        for pts in linie:
            d = "M" + " L".join(f"{u:.3f},{v:.3f}" for u, v in pts)
            out.append(f'<path d="{d}"/>')
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


def export_svg(plan, okno, konf, with_text=True, with_fills=True, lacz=True):
    """Zwraca (svg, statystyki wg gniazd)."""
    zadanie, staty = przygotuj_zadanie(plan, okno, konf, with_text, with_fills, lacz)
    return zadanie_do_svg(zadanie, okno.paper_w, okno.paper_h), staty


def zadanie_fvsp(zadanie, staty, okno, zrodlo="", nazwa="", profil=None):
    """Zadanie dla plotera (obiekt fvsp_format.Zadanie) z wyniku przygotuj_zadanie().
    profil: ProfilRuchu - jego predkosci ida w naglowku zadania; bez profilu ploter uzywa wlasnych.
    """
    return fvsp_format.Zadanie(
        arkusz=(okno.paper_w, okno.paper_h), margines=okno.margin, nazwa=nazwa, zrodlo=zrodlo,
        utworzono=datetime.datetime.now().isoformat(timespec="seconds"),
        czas_s=szacuj_czas(staty, profil.v_rys if profil else None), ruch=profil.ruch() if profil else {},
        pisaki=[fvsp_format.Pisak(g.nr, g.grubosc, g.kolor, g.opis, [list(map(tuple, l)) for l in linie])
                for g, linie in zadanie if linie])


PLOTER_PORT = 8080


class BladWysylki(Exception):
    """Zadanie nie dotarlo do plotera albo ploter go nie przyjal; tresc nadaje sie do pokazania uzytkownikowi."""


def adres_plotera(adres):
    """Z tego, co wpisal uzytkownik ("fvsp.local", "192.168.1.40", "http://ploter:8080/") robi adres bazowy uslugi."""
    a = adres.strip().rstrip("/")
    if not a:
        raise BladWysylki(tr("The plotter address is empty."))
    if "://" not in a:
        a = "http://" + a
    schemat, reszta = a.split("://", 1)
    host = reszta.split("/", 1)[0]
    if ":" not in host.rsplit("]", 1)[-1]:           # bez portu -> domyslny port uslugi
        host += f":{PLOTER_PORT}"
    return f"{schemat}://{host}"


def wyslij_do_plotera(adres, zadanie, login="", haslo="", start=False, czas_odpowiedzi=10.0):
    """Wysyla zadanie (fvsp_format.Zadanie) do uslugi plotera. Zwraca odpowiedz plotera (dict: nazwa, sciezek, pisaki,
    start: "od_razu" | "po_bazowaniu" | "").
    start=True: ploter zaczyna rysowac sam (niezbazowany najpierw sie bazuje); inaczej czeka na Start.
    """
    baza = adres_plotera(adres)
    naglowki = {"Content-Type": "text/plain; charset=utf-8"}
    if login or haslo:
        naglowki["Authorization"] = "Basic " + base64.b64encode(f"{login}:{haslo}".encode("utf-8")).decode("ascii")
    zapytanie = urllib.request.Request(baza + "/api/zadanie" + ("?start=1" if start else ""),
                                       data=fvsp_format.tekst(zadanie).encode("utf-8"), method="POST", headers=naglowki)
    try:
        with urllib.request.urlopen(zapytanie, timeout=czas_odpowiedzi) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:              # ploter odpowiedzial, ale odmowil (np. wlasnie rysuje)
        try:
            odp = json.loads(e.read())
            powod = odp["blad"]
        except (ValueError, KeyError, TypeError):
            odp, powod = {}, f"HTTP {e.code}"
        if e.code == 401:
            raise BladWysylki(tr("The plotter rejected the login or password (see Settings).")) from None
        if e.code == 403 and odp.get("zmiana_hasla"):
            raise BladWysylki(tr("The plotter still has the factory password. Open {adres} in a browser, "
                                 "log in as fvsp / fvsp and set your own password.", adres=baza)) from None
        raise BladWysylki(tr("The plotter refused the job: {powod}", powod=powod)) from None
    except (OSError, ValueError) as e:               # brak sieci, zla nazwa, to nie ploter
        raise BladWysylki(tr("No connection to the plotter at {adres} ({blad})", adres=baza,
                             blad=getattr(e, "reason", e))) from None


def szacuj_czas(staty, v_rys=None):
    """Szacunkowy czas kreslenia [s]: predkosc kreslenia v_rys (domyslnie V_KRESLENIA), T_CYKLU_PISAKA, T_ZMIANY_PISAKA."""
    kreska = sum(s["kreska_m"] for s in staty.values()) * 1000.0
    sciezki = sum(s["sciezki"] for s in staty.values())
    return kreska / (v_rys or V_KRESLENIA) + sciezki * T_CYKLU_PISAKA + len(staty) * T_ZMIANY_PISAKA


def podglad_zadania(zadanie, paper_w, paper_h, dpi=150, dojazdy_widoczne=False):
    """Rysuje arkusz tak, jak pojdzie na ploter: kolory tuszu, grubosci pisakow,
    kolejnosc pisakow. Opcjonalnie przejazdy z podniesionym pisakiem (niebieskie).
    Zwraca pymupdf.Pixmap.
    """
    doc = pymupdf.open()
    page = doc.new_page(width=paper_w / MM, height=paper_h / MM)
    pos = (0.0, 0.0)
    for g, linie in zadanie:
        if not linie:
            continue
        shape = page.new_shape()
        for pts in linie:
            shape.draw_polyline([pymupdf.Point(x / MM, y / MM) for x, y in pts])
        shape.finish(color=_rgb(g.kolor), width=g.grubosc / MM, closePath=False, lineCap=1, lineJoin=1)
        shape.commit()
        if dojazdy_widoczne:
            shape = page.new_shape()
            for pts in linie:
                if math.dist(pos, pts[0]) > 0.01:
                    shape.draw_line(pymupdf.Point(pos[0] / MM, pos[1] / MM),
                                    pymupdf.Point(pts[0][0] / MM, pts[0][1] / MM))
                pos = pts[-1]
            shape.finish(color=(0.1, 0.45, 1.0), width=0.08 / MM, stroke_opacity=0.6)
            shape.commit()
    return page.get_pixmap(dpi=dpi, alpha=False)


def opis_statystyk(staty, konf):
    """Krotkie podsumowanie tekstowe (po jednym wierszu na pisak)."""
    wiersze = []
    for nr, s in sorted(staty.items()):
        g = konf.gniazdo(nr)
        wiersze.append(
            tr("slot {nr} ({grubosc:.2f} mm): {przed} -> {po} paths, line {kreska:.1f} m, travel {d0:.1f} -> {d1:.1f} m",
               nr=nr, grubosc=g.grubosc, przed=s["sciezki_przed"], po=s["sciezki"], kreska=s["kreska_m"],
               d0=s["dojazd_przed_m"], d1=s["dojazd_m"])
            + (tr(", labels {n}", n=s["teksty"]) if s["teksty"] else ""))
    return wiersze


# ---------------------------------------------------------------- podglad

def podglad_pisakow(plan, konf, dpi=100, with_text=True, with_fills=True):
    """Rysuje cala strone w kolorach i grubosciach przypisanych pisakow.

    Grupy pomijane sa jasnoszare. Tekst jest rysowany kreskami, tak jak pojdzie
    na ploter. Zwraca pymupdf.Pixmap.
    """
    doc = pymupdf.open()
    page = doc.new_page(width=plan.width / MM, height=plan.height / MM)
    typ = plan.typowy_tekst()
    kolejka = []                             # pomijane pod spodem
    for grupa, geom in plan.groups.items():
        if grupa.rodzaj == "wypelnienie" and not with_fills:
            continue
        nr, _ = konf.przypisanie(grupa, typ)
        if nr is None:
            kolejka.insert(0, (geom, (0.85, 0.85, 0.85), 0.1))
        else:
            g = konf.gniazdo(nr)
            kolejka.append((geom, _rgb(g.kolor), g.grubosc))
    for geom, kolor, grub in kolejka:
        shape = page.new_shape()
        for ls in iter_lines(geom):
            shape.draw_polyline([pymupdf.Point(x / MM, y / MM) for x, y in ls.coords])
        shape.finish(color=kolor, width=grub / MM, closePath=False, lineCap=1, lineJoin=1)
        shape.commit()
    if with_text and plan.texts:
        nr, _ = konf.przypisanie(GRUPA_TEKST, typ)
        kolor = (0.85, 0.85, 0.85) if nr is None else _rgb(konf.gniazdo(nr).kolor)
        grub = 0.1 if nr is None else konf.gniazdo(nr).grubosc
        shape = page.new_shape()
        for kreski in plan.kreski_tekstu():
            for k in kreski:
                shape.draw_polyline([pymupdf.Point(x / MM, y / MM) for x, y in k])
        shape.finish(color=kolor, width=grub / MM, closePath=False, lineCap=1, lineJoin=1)
        shape.commit()
    return page.get_pixmap(dpi=dpi, alpha=False)


# ---------------------------------------------------------------- wiersz polecen

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        sys.exit("uzycie: python fvsp_core.py plan.pdf [cx cy [kat]]  -> plan_okno.svg + statystyka")
    _plan = PlanPage(pymupdf.open(sys.argv[1])[0])
    _konf = Konfiguracja.wczytaj()
    _a = [float(v) for v in sys.argv[2:5]]
    _okno = Okno(_a[0] if _a else 297.0, _a[1] if len(_a) > 1 else 210.0,
                 angle=_a[2] if len(_a) > 2 else 0.0)
    _svg, _st = export_svg(_plan, _okno, _konf)
    _out = Path(sys.argv[1]).with_name(Path(sys.argv[1]).stem + "_okno.svg")
    _out.write_text(_svg, encoding="utf-8")
    print(_out)
    print("\n".join(opis_statystyk(_st, _konf)))
