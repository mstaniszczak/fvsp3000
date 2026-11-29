"""FVSP 3000 - format zadania dla plotera (plik .fvsp).

Jedno zrodlo prawdy dla programu na komputerze (zapis) i uslugi na Raspberry Pi (odczyt).
Bez zaleznosci spoza biblioteki standardowej. Opis formatu: JOB_FORMAT.md.

Plik to tekst UTF-8, jeden obiekt JSON w wierszu:
  1. naglowek          {"fvsp": 1, "arkusz": [594, 420], "pisaki": [...], ...}
  2. dla kazdego pisaka wiersz {"pisak": nr_gniazda}, a po nim jego lamane:
                       {"l": [x0, y0, x1, y1, ...]}
  3. stopka            {"koniec": true, "sciezek": N, "punktow": M}
Wspolrzedne w milimetrach w ukladzie ARKUSZA: poczatek w lewym gornym rogu, X w prawo, Y w dol
(tak jak rysunek widac na ekranie). Polozenie arkusza na stole zna dopiero ploter.
Naglowek moze miec klucz "ruch" (profil predkosci): {"profil": "Draft", "v_rys": 40, ...}; klucze w RUCH.
Ploter przycina te wartosci do wlasnych granic; brakujace bierze ze swoich ustawien.
"""
import json
import math
from dataclasses import dataclass, field

WERSJA = 1
ROZSZERZENIE = ".fvsp"
# ustawienia ruchu, ktore zadanie moze niesc w naglowku: klucz -> (jednostka, czy zero jest dozwolone)
RUCH = {"v_rys": ("mm/s", False), "v_jazda": ("mm/s", False), "a_rys": ("mm/s2", False), "a_jazda": ("mm/s2", False),
        "odchylenie": ("mm", False), "postoj": ("s", True)}
DOKLADNOSC = 2            # miejsc po przecinku w milimetrach (krok silnika to ok. 0,01 mm)


class BladFormatu(ValueError):
    """Plik zadania jest niepoprawny; komunikat mowi, ktory wiersz i dlaczego."""


@dataclass
class Pisak:
    gniazdo: int              # numer gniazda magazynku, 1..n
    grubosc: float            # mm
    kolor: str = "#000000"
    opis: str = ""
    lamane: list = field(default_factory=list)     # lista lamanych, kazda to lista punktow (x, y)

    @property
    def kreska_mm(self):
        return sum(math.dist(a, b) for l in self.lamane for a, b in zip(l, l[1:]))


@dataclass
class Zadanie:
    arkusz: tuple             # (szerokosc, wysokosc) w mm
    margines: float = 0.0
    nazwa: str = ""
    zrodlo: str = ""
    utworzono: str = ""
    czas_s: float = 0.0       # szacunek programu, tylko informacyjnie
    ruch: dict = field(default_factory=dict)       # profil predkosci: "profil" (nazwa) i klucze z RUCH; moze byc pusty
    pisaki: list = field(default_factory=list)

    @property
    def sciezek(self):
        return sum(len(p.lamane) for p in self.pisaki)

    @property
    def punktow(self):
        return sum(len(l) for p in self.pisaki for l in p.lamane)


def _r(v):
    v = round(float(v), DOKLADNOSC)
    return int(v) if v == int(v) else v


def _dojazd(lamane, start):
    d, pos = 0.0, start
    for l in lamane:
        d += math.dist(pos, l[0])
        pos = l[-1]
    return d, pos


def wiersze(zadanie: Zadanie):
    """Generator wierszy pliku (bez znakow konca wiersza)."""
    opis, pos = [], (0.0, 0.0)
    for p in zadanie.pisaki:
        dojazd, pos = _dojazd(p.lamane, pos) if p.lamane else (0.0, pos)
        opis.append({"gniazdo": p.gniazdo, "grubosc": _r(p.grubosc), "kolor": p.kolor, "opis": p.opis,
                     "sciezek": len(p.lamane), "kreska_mm": round(p.kreska_mm, 1), "dojazd_mm": round(dojazd, 1)})
    n = {"fvsp": WERSJA, "nazwa": zadanie.nazwa, "zrodlo": zadanie.zrodlo, "utworzono": zadanie.utworzono,
         "jednostka": "mm", "uklad": "arkusz: poczatek w lewym gornym rogu, x w prawo, y w dol",
         "arkusz": [_r(zadanie.arkusz[0]), _r(zadanie.arkusz[1])], "margines": _r(zadanie.margines),
         "czas_s": round(zadanie.czas_s)}
    if zadanie.ruch:
        n["ruch"] = zadanie.ruch
    n["pisaki"] = opis
    yield json.dumps(n, ensure_ascii=False)
    for p in zadanie.pisaki:
        yield json.dumps({"pisak": p.gniazdo})
        for l in p.lamane:
            yield '{"l":[' + ",".join(f"{_r(x)},{_r(y)}" for x, y in l) + "]}"
    yield json.dumps({"koniec": True, "sciezek": zadanie.sciezek, "punktow": zadanie.punktow})


def tekst(zadanie: Zadanie) -> str:
    return "\n".join(wiersze(zadanie)) + "\n"


def zapisz(sciezka, zadanie: Zadanie):
    sprawdz(zadanie)
    with open(sciezka, "w", encoding="utf-8", newline="\n") as f:
        for w in wiersze(zadanie):
            f.write(w + "\n")


def sprawdz(zadanie: Zadanie, tolerancja=0.011):
    """Podnosi BladFormatu, jesli zadanie nie nadaje sie do rysowania."""
    w, h = zadanie.arkusz
    if not (w > 0 and h > 0):
        raise BladFormatu("arkusz musi miec dodatnie wymiary")
    sprawdz_ruch(zadanie.ruch)
    widziane = set()
    for p in zadanie.pisaki:
        if p.gniazdo < 1:
            raise BladFormatu(f"numer gniazda {p.gniazdo} jest niepoprawny")
        if p.gniazdo in widziane:
            raise BladFormatu(f"pisak z gniazda {p.gniazdo} wystepuje wiecej niz raz")
        widziane.add(p.gniazdo)
        for i, l in enumerate(p.lamane):
            if len(l) < 2:
                raise BladFormatu(f"gniazdo {p.gniazdo}, lamana {i + 1}: mniej niz dwa punkty")
            for x, y in l:
                if not (math.isfinite(x) and math.isfinite(y)):
                    raise BladFormatu(f"gniazdo {p.gniazdo}, lamana {i + 1}: wspolrzedna nie jest liczba")
                if not (-tolerancja <= x <= w + tolerancja and -tolerancja <= y <= h + tolerancja):
                    raise BladFormatu(f"gniazdo {p.gniazdo}, lamana {i + 1}: punkt ({x}, {y}) poza arkuszem {w} x {h} mm")


def sprawdz_ruch(ruch):
    if not isinstance(ruch, dict):
        raise BladFormatu("ustawienia ruchu musza byc obiektem")
    for k, (_jedn, zero) in RUCH.items():
        if k in ruch:
            v = ruch[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 or (v == 0 and not zero):
                raise BladFormatu(f"ustawienia ruchu: {k} = {v!r} nie jest liczba dodatnia")


def _json(wiersz, nr):
    try:
        ob = json.loads(wiersz)
    except json.JSONDecodeError as e:
        raise BladFormatu(f"wiersz {nr}: to nie jest poprawny JSON ({e.msg})") from None
    if not isinstance(ob, dict):
        raise BladFormatu(f"wiersz {nr}: oczekiwany obiekt JSON")
    return ob


def czytaj(wiersze_pliku):
    """Czyta zadanie z dowolnego zrodla wierszy (plik, lista, strumien HTTP). Zwraca sprawdzone Zadanie."""
    it = ((i, w.strip()) for i, w in enumerate(wiersze_pliku, 1))
    it = ((i, w) for i, w in it if w)
    try:
        nr, pierwszy = next(it)
    except StopIteration:
        raise BladFormatu("plik jest pusty") from None
    n = _json(pierwszy, nr)
    if n.get("fvsp") != WERSJA:
        raise BladFormatu(f"wiersz {nr}: nieznana wersja formatu {n.get('fvsp')!r} (obslugiwana: {WERSJA})")
    try:
        z = Zadanie(arkusz=(float(n["arkusz"][0]), float(n["arkusz"][1])), margines=float(n.get("margines", 0)),
                    nazwa=str(n.get("nazwa", "")), zrodlo=str(n.get("zrodlo", "")), utworzono=str(n.get("utworzono", "")),
                    czas_s=float(n.get("czas_s", 0)), ruch=n.get("ruch") or {})
        opisy = {int(p["gniazdo"]): p for p in n.get("pisaki", [])}
    except (KeyError, IndexError, TypeError, ValueError):
        raise BladFormatu(f"wiersz {nr}: niepelny naglowek") from None
    biezacy, koniec = None, None
    for nr, w in it:
        if koniec is not None:
            raise BladFormatu(f"wiersz {nr}: dane po stopce")
        ob = _json(w, nr)
        if "l" in ob:
            if biezacy is None:
                raise BladFormatu(f"wiersz {nr}: lamana przed wyborem pisaka")
            wsp = ob["l"]
            if not isinstance(wsp, list) or len(wsp) < 4 or len(wsp) % 2:
                raise BladFormatu(f"wiersz {nr}: lamana musi miec parzysta liczbe wspolrzednych, co najmniej 4")
            try:
                biezacy.lamane.append([(float(wsp[i]), float(wsp[i + 1])) for i in range(0, len(wsp), 2)])
            except (TypeError, ValueError):
                raise BladFormatu(f"wiersz {nr}: wspolrzedna nie jest liczba") from None
        elif "pisak" in ob:
            g = ob["pisak"]
            if g not in opisy:
                raise BladFormatu(f"wiersz {nr}: pisak z gniazda {g!r} nie jest opisany w naglowku")
            o = opisy[g]
            biezacy = Pisak(gniazdo=g, grubosc=float(o.get("grubosc", 0)), kolor=str(o.get("kolor", "#000000")),
                            opis=str(o.get("opis", "")))
            z.pisaki.append(biezacy)
        elif ob.get("koniec"):
            koniec = ob
        else:
            raise BladFormatu(f"wiersz {nr}: nieznany rodzaj wiersza")
    if koniec is None:
        raise BladFormatu("brak stopki - plik jest uciety")
    if koniec.get("sciezek") != z.sciezek or koniec.get("punktow") != z.punktow:
        raise BladFormatu(f"stopka podaje {koniec.get('sciezek')} sciezek i {koniec.get('punktow')} punktow, "
                          f"w pliku jest {z.sciezek} i {z.punktow}")
    sprawdz(z)
    return z


def wczytaj(sciezka) -> Zadanie:
    with open(sciezka, encoding="utf-8") as f:
        return czytaj(f)
