#!/usr/bin/env python3
"""Testy logiki FVSP 3000.  Uruchomienie: python test_fvsp_core.py [plan.pdf]"""
import math
import sys
import tempfile
import time
from pathlib import Path

import fvsp_core as c

c.MAGAZYN = c.MagazynHasla(systemowy=False)      # testy nigdy nie dotykaja prawdziwego magazynu poswiadczen


def dl(paths):
    return sum(math.dist(a, b) for p in paths for a, b in zip(p, p[1:]))


def test_laczenie_proste():
    # trzy odcinki tej samej prostej podane w losowej kolejnosci i kierunku
    segs = [[(10, 0), (20, 0)], [(10, 0), (0, 0)], [(20, 0), (30, 0)]]
    out = c.polacz_w_lamane(segs, 0.05)
    assert len(out) == 1 and len(out[0]) == 4, out
    assert abs(dl(out) - 30) < 1e-9


def test_tolerancja():
    segs = [[(0, 0), (10, 0)], [(10.03, 0), (20, 0)], [(20.5, 0), (30, 0)]]
    out = c.polacz_w_lamane(segs, 0.05)
    assert len(out) == 2, out                 # przerwa 0,03 sklejona, 0,5 nie


def test_skrzyzowanie():
    # krzyz z czterech ramion: maja powstac dwie proste, nie dwa narozniki
    segs = [[(0, 0), (-10, 0)], [(0, 0), (10, 0)], [(0, 0), (0, -10)], [(0, 0), (0, 10)]]
    out = c.polacz_w_lamane(segs, 0.05)
    assert len(out) == 2
    for p in out:
        assert len(p) == 3 and (p[0][0] == -p[2][0]) and (p[0][1] == -p[2][1]), p


def test_trojnik():
    segs = [[(0, 0), (-10, 0)], [(0, 0), (10, 0)], [(0, 0), (0, 10)]]
    out = c.polacz_w_lamane(segs, 0.05)
    assert len(out) == 2 and sorted(len(p) for p in out) == [2, 3]


def test_petla_i_duplikaty():
    kw = [[(0, 0), (10, 0)], [(10, 0), (10, 10)], [(10, 10), (0, 10)], [(0, 10), (0, 0)],
          [(10, 0), (0, 0)]]                  # ostatni to duplikat pierwszego
    out = c.polacz_w_lamane(kw, 0.05)
    assert len(out) == 1 and out[0][0] == out[0][-1] and abs(dl(out) - 40) < 1e-9, out


def test_kolejnosc():
    paths = [[(100, 0), (110, 0)], [(0, 0), (10, 0)], [(60, 0), (50, 0)], [(20, 0), (30, 0)]]
    out, pos = c.uloz_kolejnosc(paths, (0, 0))
    assert [p[0][0] for p in out] == [0, 20, 50, 100] and pos == (110, 0), out
    assert c.dojazdy(out) < c.dojazdy(paths)
    assert abs(dl(out) - dl(paths)) < 1e-9


def test_mapa():
    k = c.Konfiguracja.domyslna()
    g = lambda w, kol="#000000": c.Grupa("linia", w, kol)
    assert k.auto(g(0.05)) == 1 and k.auto(g(0.15)) == 1 and k.auto(g(0.16)) == 2
    assert k.auto(g(0.35)) == 4 and k.auto(g(1.28)) == 7 and k.auto(g(0.0)) == 1
    assert k.auto(c.GRUPA_TEKST, typowy_tekst=2.5) == 3          # 2,5 mm / 10 -> 0,25
    k.gniazda[0].grubosc = 0                                     # wyjecie pisaka 0,13
    assert k.auto(g(0.05)) == 2
    k.ustaw(g(0.7), 3)
    assert k.przypisanie(g(0.7)) == (3, True)
    k.ustaw(g(0.15, "#7f7f7f"), c.POMIN)
    assert k.przypisanie(g(0.15, "#7f7f7f")) == (None, True)
    assert k.przypisanie(g(0.15)) == (2, False)                  # inny kolor = inna grupa
    k.ustaw(g(0.5), 1)                                           # reczne na puste gniazdo
    assert k.przypisanie(g(0.5)) == (5, False)                   # -> wraca automat
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "k.json"
        k.zapisz(p)
        k2 = c.Konfiguracja.wczytaj(p)
        assert k2.mapa == k.mapa and k2.gniazda == k.gniazda
    k.ustaw(g(0.7), None)
    assert k.przypisanie(g(0.7)) == (6, False)


def test_kolor_pisaka():
    k = c.Konfiguracja.domyslna()
    assert len(k.gniazda) == 14 and len(k.zaladowane()) == 7
    szara = c.Grupa("linia", 0.15, "#7f7f7f")
    assert k.auto(szara) == 1                                    # same czarne: decyduje grubosc
    k.gniazda[9] = c.Gniazdo(10, 0.25, "szary", "#808080")
    assert k.auto(szara) == 10                                   # szary pisak wygrywa mimo grubosci
    assert k.auto(c.Grupa("linia", 0.15, "#000000")) == 1        # czarna linia zostaje przy czarnym
    k.gniazda[10] = c.Gniazdo(11, 0.35, "czerwony", "#d00000")
    assert k.auto(c.Grupa("linia", 0.35, "#000000")) == 4


def _kreski(x0, n, kreska=2.0, przerwa=1.0, y=0.0):
    return [[(x0 + i * (kreska + przerwa), y), (x0 + i * (kreska + przerwa) + kreska, y)]
            for i in range(n)]


def test_przerywane():
    import random
    linia = _kreski(0, 10)                                       # 10 kresek, razem 29 mm
    kreskowanie = [[(50 + i * 1.5, 0), (50 + i * 1.5, 3)] for i in range(10)]   # rownolegle, nie w rzedzie
    dluga = [[(-5, -5), (40, 5)]]
    dwie = _kreski(0, 2, y=20)                                   # za malo kresek na linie przerywana
    wszystko = linia + kreskowanie + dluga + dwie
    random.Random(1).shuffle(wszystko)
    wszystko = [p[::-1] if i % 2 else p for i, p in enumerate(wszystko)]
    lanc, reszta = c.znajdz_przerywane(wszystko, 0.05)
    assert len(lanc) == 1 and len(lanc[0]) == 10, [len(l) for l in lanc]
    assert len(reszta) == 10 + 1 + 2
    ciagla = c.przerywana_na_ciagla(lanc[0])
    assert abs(c._dl(ciagla) - 29.0) < 1e-9
    assert abs(abs(ciagla[0][0] - ciagla[-1][0]) - 29.0) < 1e-9
    dl3 = c.przerywana_wydluzona(lanc[0], 3.0)
    assert len(dl3) == 4, len(dl3)                               # 10 kresek -> 4 dluzsze
    xs = sorted(x for k in dl3 for x, _ in k)
    assert abs(xs[0]) < 1e-9 and abs(xs[-1] - 29.0) < 1e-9       # zaczyna i konczy kreska
    assert all(c._dl(k) > 5.0 for k in dl3)
    # luk: kreski po okregu tez tworza jeden lancuch
    luk = []
    for i in range(12):
        a0, a1 = math.radians(i * 6), math.radians(i * 6 + 4)
        luk.append([(50 * math.cos(a), 50 * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)])
    lanc, reszta = c.znajdz_przerywane(luk, 0.05)
    assert len(lanc) == 1 and len(lanc[0]) == 12 and not reszta


def test_tekst():
    t = c.TextLine("Hg", (10.0, 50.0), 10.0, (1.0, 0.0), (10.0, 41.0, 22.0, 53.0))
    k = c.tekst_na_kreski(t)
    xs = [p[0] for s in k for p in s]
    ys = [p[1] for s in k for p in s]
    assert abs(min(ys) - 43.0) < 0.01, min(ys)          # wersalik 7 mm nad linia bazowa
    assert 50.0 < max(ys) < 53.0                        # "g" schodzi pod linie bazowa
    assert min(xs) >= 10.0 - 1e-6 and max(xs) <= 22.0 + 1e-6, (min(xs), max(xs))
    # ten sam napis pionowo (kierunek w gore strony): wersalik idzie w lewo
    t2 = c.TextLine("Hg", (10.0, 50.0), 10.0, (0.0, -1.0), (1.0, 38.0, 13.0, 50.0))
    k2 = c.tekst_na_kreski(t2)
    assert abs(min(p[0] for s in k2 for p in s) - 3.0) < 0.01
    assert max(p[1] for s in k2 for p in s) <= 50.0 + 1e-6
    assert c.tekst_na_kreski(c.TextLine("żółć Ł", (0, 0), 5, (1, 0), (0, 0, 20, 5)))
    assert c._znaki_fontu("żółć–Ł") == "zolc-L"


def test_polskie_znaki():
    def kreski(txt):
        return c.tekst_na_kreski(c.TextLine(txt, (0.0, 0.0), 10.0, (1.0, 0.0), (0.0, 0.0, 0.0, 0.0)))

    # litery bez znakow diakrytycznych: uklad identyczny z fontem
    wzor = [k for k in c._font.strokes_for_text("Hg 12.5") if len(k) > 1]
    assert [[(float(x), float(y)) for x, y in k] for k in c._kreski_napisu("Hg 12.5")] == \
           [[(float(x), float(y)) for x, y in k] for k in wzor]
    for pl, baza, ile in (("ą", "a", 1), ("ć", "c", 1), ("ę", "e", 1), ("ł", "l", 1), ("ń", "n", 1),
                          ("ó", "o", 1), ("ś", "s", 1), ("ź", "z", 1), ("ż", "z", 1), ("Ł", "L", 1),
                          ("Ż", "Z", 1), ("Ø", "O", 1), ("ü", "u", 2)):
        a, b = kreski("H" + pl), kreski("H" + baza)        # "H" ustala lewy brzeg napisu
        assert len(a) == len(b) + ile, (pl, len(a), len(b))
        assert a[:len(b)] == b, pl                      # litera bazowa bez zmian
    # akcent nad litera, ogonek pod linia bazowa (y rosnie w dol, linia bazowa y = 0)
    assert max(p[1] for p in kreski("ó")[-1]) < min(p[1] for k in kreski("o") for p in k)
    assert max(p[1] for p in kreski("ą")[-1]) > 0.5
    assert min(p[1] for p in kreski("Ż")[-1]) < -7.0     # nad wersalikiem (7 mm)
    # znak dodatkowy nie zmienia odstepow: "żo" i "zo" maja "o" w tym samym miejscu
    assert kreski("żo")[-1] == kreski("zo")[-1]
    assert len(kreski("45°")) == len(kreski("45")) + 1 and len(kreski("±")) == 3


def test_kreskowanie():
    import random
    # pas 60 x 1 mm zakreskowany ukosnie co 0,45 mm, kreski w losowej kolejnosci i kierunku
    kreski = []
    for n in range(130):
        x = n * 0.45
        k = [(x, 0.0), (x + 0.35, 1.0)]
        kreski.append(k if n % 3 else k[::-1])
    inne = [[(0, 0), (60, 0)], [(0.35, 1), (60.35, 1)], [(10, 5), (10.3, 5.9)],
            [(100, 0), (101, 0)], [(102, 0), (103, 0)], [(104, 0), (105, 0)]]      # krawedzie pasa, luzne kreski
    wszystkie = kreski + inne
    random.Random(1).shuffle(wszystkie)
    szeregi, reszta = c.znajdz_kreskowania(wszystkie, 0.05)
    assert len(szeregi) == 1 and len(szeregi[0]) == 130 and len(reszta) == len(inne), (len(szeregi), len(reszta))
    xs = [k[0][0] for k in szeregi[0]]
    assert xs == sorted(xs) or xs == sorted(xs, reverse=True)       # kolejnosc wzdluz pasa
    assert len({k[0][1] for k in szeregi[0]}) == 1                  # wszystkie zwrocone w te sama strone
    z = c.kreskowanie_zygzak(szeregi[0])
    assert len(z) == 260
    assert abs(dl([z]) - (dl(kreski) + 129 * 0.45)) < 1e-6          # kreski + mostki po krawedziach
    assert len(c.kreskowanie_rzadsze(szeregi[0], 3)) == 44
    # dwa pasy jeden nad drugim nie lacza sie w jeden szereg
    drugi = [[(x, y + 1.6) for x, y in k] for k in kreski]
    szeregi, reszta = c.znajdz_kreskowania(kreski + drugi, 0.05)
    assert sorted(len(s) for s in szeregi) == [130, 130] and not reszta
    # za malo kresek albo linia przerywana (kreski jedna za druga) to nie kreskowanie
    assert c.znajdz_kreskowania(kreski[:5], 0.05)[0] == []
    assert c.znajdz_kreskowania([[(i * 1.2, 0), (i * 1.2 + 0.8, 0)] for i in range(40)], 0.05)[0] == []


def test_jezyki():
    import ast
    import string
    import fvsp_i18n as i18n
    assert i18n.DOMYSLNY == "en" and c.Konfiguracja.domyslna().jezyk == "en"
    # kazdy napis uzyty w tr("...") ma polski odpowiednik z tymi samymi polami
    tu = Path(__file__).resolve().parent
    uzyte = set()
    for plik in ("fvsp_core.py", "fvsp_okno_wx.py"):
        for wezel in ast.walk(ast.parse((tu / plik).read_text(encoding="utf-8"))):
            if isinstance(wezel, ast.Call) and getattr(wezel.func, "id", "") == "tr":
                assert isinstance(wezel.args[0], ast.Constant), (plik, wezel.lineno)
                uzyte.add(wezel.args[0].value)
    assert len(uzyte) > 50
    brak = sorted(uzyte - set(i18n.PL))
    assert not brak, brak
    zbedne = sorted(set(i18n.PL) - uzyte)
    assert not zbedne, zbedne

    def pola(t):
        return sorted(f for _, f, _, _ in string.Formatter().parse(t) if f)

    for en, pl in i18n.PL.items():
        assert pola(en) == pola(pl), en
    try:
        k = c.Konfiguracja.domyslna()
        k.gniazda[9].grubosc = 0
        assert i18n.ustaw("en") == "en" and k.gniazda[9].etykieta == "10: empty" and c.GRUPA_TEKST.opis == "text"
        assert i18n.ustaw("pl") == "pl" and k.gniazda[9].etykieta == "10: pusty" and c.GRUPA_TEKST.opis == "tekst"
        assert i18n.tr("{n} pcs", n=3) == "3 szt."
        assert i18n.ustaw("xx") == "en"
        with tempfile.TemporaryDirectory() as d:
            k.jezyk, k.maksymalizuj = "pl", False
            k.zapisz(Path(d) / "k.json")
            k2 = c.Konfiguracja.wczytaj(Path(d) / "k.json")
            assert k2.jezyk == "pl" and k2.maksymalizuj is False
    finally:
        i18n.ustaw("en")


def test_zadanie_fvsp():
    k = c.Konfiguracja.domyslna()
    zadanie = [(k.gniazdo(2), [[(10.0, 10.0), (50.0, 10.004)], [(60.0, 60.0), (70.0, 70.0), (80.0, 60.0)]]),
               (k.gniazdo(5), []),                                   # pisak bez linii nie trafia do pliku
               (k.gniazdo(7), [[(100.0, 100.0), (101.0, 101.0)]])]
    staty = {2: {"kreska_m": 0.07, "sciezki": 2}, 7: {"kreska_m": 0.001, "sciezki": 1}}
    okno = c.Okno(0, 0)
    z = c.zadanie_fvsp(zadanie, staty, okno, zrodlo="plan.pdf", nazwa="proba")
    assert [p.gniazdo for p in z.pisaki] == [2, 7] and z.arkusz == (594.0, 420.0) and z.margines == 5.0
    assert z.czas_s == c.szacuj_czas(staty)
    with tempfile.TemporaryDirectory() as d:
        plik = Path(d) / "proba.fvsp"
        c.fvsp_format.zapisz(plik, z)
        w = c.fvsp_format.wczytaj(plik)
    assert w.sciezek == 3 and w.punktow == 7 and w.zrodlo == "plan.pdf"
    assert w.pisaki[0].grubosc == k.gniazdo(2).grubosc and w.pisaki[0].lamane[0][1] == (50.0, 10.0)


def test_adres_plotera():
    assert c.adres_plotera("fvsp.local") == "http://fvsp.local:8080"
    assert c.adres_plotera(" 192.168.1.40/ ") == "http://192.168.1.40:8080"
    assert c.adres_plotera("http://ploter:9000/") == "http://ploter:9000"
    try:
        c.adres_plotera("  ")
    except c.BladWysylki:
        pass
    else:
        raise AssertionError("pusty adres powinien byc bledem")
    k = c.Konfiguracja.domyslna()
    assert k.ploter_adres == "fvsp.local"
    with tempfile.TemporaryDirectory() as d:
        k.ploter_adres = "192.168.1.40"
        k.zapisz(Path(d) / "k.json")
        assert c.Konfiguracja.wczytaj(Path(d) / "k.json").ploter_adres == "192.168.1.40"


def test_wyslij_do_plotera():
    """Wysylka zadania do prawdziwej uslugi plotera (z symulatorem Pico) po HTTP."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "controller" / "tests"))
    from test_http import Stanowisko
    k = c.Konfiguracja.domyslna()
    zadanie = [(k.gniazdo(2), [[(10.0, 10.0), (50.0, 10.0)], [(60.0, 60.0), (70.0, 70.0)]]),
               (k.gniazdo(7), [[(100.0, 100.0), (101.0, 101.0)]])]
    staty = {2: {"kreska_m": 0.05, "sciezki": 2}, 7: {"kreska_m": 0.001, "sciezki": 1}}
    z = c.zadanie_fvsp(zadanie, staty, c.Okno(0, 0), zrodlo="plan.pdf", nazwa="proba wysylki")
    with Stanowisko() as s:
        adres = s.adres.replace("http://", "")                 # tak jak wpisze to uzytkownik: host:port
        odp = c.wyslij_do_plotera(adres, z)
        assert odp["start"] == "" and odp["ruch"]["profil"] == "" and odp["ruch"]["v_rys"] == 20
        assert odp["ok"] and odp["sciezek"] == 3 and odp["pisaki"] == [2, 7] and odp["nazwa"] == "proba wysylki"
        assert s.ploter.stan()["zadanie"] == "proba wysylki"
        s.post("/api/polecenie/bazuj")
        s.czekaj_na("gotowy")
        s.post("/api/polecenie/start")
        s.czekaj_na("zmiana_pisaka")
        try:                                                   # w czasie pracy ploter odmawia
            c.wyslij_do_plotera(adres, z)
        except c.BladWysylki as e:
            assert "trwa rysowanie" in str(e)
        else:
            raise AssertionError("ploter powinien odmowic")
        s.post("/api/polecenie/przerwij")
        wolny = s.adres
    try:                                                       # serwer juz zamkniety
        c.wyslij_do_plotera(wolny, z, czas_odpowiedzi=2)
    except c.BladWysylki as e:
        assert wolny in str(e)
    else:
        raise AssertionError("brak bledu przy braku polaczenia")


def test_profile_i_logowanie():
    """Profil predkosci idzie w naglowku zadania, wysylka z logowaniem i startem."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "controller" / "tests"))
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "controller" / "pi"))
    import fvsp_dostep
    from test_http import Stanowisko
    k = c.Konfiguracja.domyslna()
    assert [p.nazwa for p in k.profile] == ["Standard", "Draft", "Fine"] and k.profil_ruchu().nazwa == "Standard"
    assert k.start_po_wyslaniu
    k.profile.append(c.ProfilRuchu("Tusz bialy", v_rys=12, postoj=0.3))
    k.profil, k.ploter_login, k.ploter_haslo = "Tusz bialy", "marcin", "tusz i piasek"
    class Udawany:                                   # zamiast biblioteki keyring
        def __init__(self): self.sejf = {}
        def get_password(self, u, k): return self.sejf.get((u, k))
        def set_password(self, u, k, h): self.sejf[(u, k)] = h
        def delete_password(self, u, k): del self.sejf[(u, k)]
    stary = c.MAGAZYN
    c.MAGAZYN = c.MagazynHasla(systemowy=False)
    c.MAGAZYN._k = sejf = Udawany()
    try:
        with tempfile.TemporaryDirectory() as d:
            konto = "marcin@http://fvsp.local:8080"
            k.zapisz(Path(d) / "k.json", haslo=True)
            tresc = (Path(d) / "k.json").read_text(encoding="utf-8")
            assert "tusz i piasek" not in tresc and "ploter_haslo" not in tresc      # hasla nie ma w pliku
            assert sejf.sejf == {("FVSP 3000", konto): "tusz i piasek"}
            w = c.Konfiguracja.wczytaj(Path(d) / "k.json")
            # zapis kopii ustawien (takze z pustym haslem) nie rusza zapisanych hasel - uwaga z ponownego przegladu
            pusty = c.Konfiguracja.domyslna()
            pusty.ploter_login = "marcin"
            pusty.zapisz(Path(d) / "kopia.json")
            assert sejf.sejf == {("FVSP 3000", konto): "tusz i piasek"}
            # inny adres albo login to inny wpis: haslo jednego plotera nie idzie do drugiego
            assert c.MAGAZYN.wczytaj("192.168.1.40", "marcin") == "" and c.MAGAZYN.wczytaj("fvsp.local", "ktos") == ""
            assert c.MAGAZYN.wczytaj(" FVSP.local/ ", "marcin") == "tusz i piasek"   # ten sam ploter inaczej wpisany
            k2 = c.Konfiguracja.wczytaj(Path(d) / "k.json")
            k2.ploter_adres, k2.ploter_haslo = "192.168.1.40", "drugie haslo"
            k2.zapisz(Path(d) / "k.json", haslo=True)
            assert len(sejf.sejf) == 2 and c.Konfiguracja.wczytaj(Path(d) / "k.json").ploter_haslo == "drugie haslo"
            k2.ploter_adres = "fvsp.local"
            k2.zapisz(Path(d) / "k2.json")                                        # sam adres w kopii pliku
            assert c.Konfiguracja.wczytaj(Path(d) / "k2.json").ploter_haslo == "tusz i piasek"
            # starszy plik z haslem jawnym tekstem: haslo jest czytane, a po zapisie znika z pliku
            (Path(d) / "s.json").write_text('{"ploter_login": "m", "ploter_haslo": "stare haslo"}', encoding="utf-8")
            s2 = c.Konfiguracja.wczytaj(Path(d) / "s.json")
            assert s2.ploter_haslo == "stare haslo"
            s2.zapisz(Path(d) / "s.json", haslo=True)
            assert "stare haslo" not in (Path(d) / "s.json").read_text(encoding="utf-8")
            assert c.Konfiguracja.wczytaj(Path(d) / "s.json").ploter_haslo == "stare haslo"
            s2.ploter_haslo = ""
            s2.zapisz(Path(d) / "s.json", haslo=True)
            assert ("FVSP 3000", "m@http://fvsp.local:8080") not in sejf.sejf        # puste haslo czysci tylko swoj wpis
            assert len(sejf.sejf) == 2
        bez = c.MagazynHasla(systemowy=False)                                         # bez keyring: tylko pamiec
        bez.zapisz("fvsp.local", "m", "ulotne")
        assert bez.wczytaj("fvsp.local", "m") == "ulotne" and not bez.trwaly
    finally:
        c.MAGAZYN = stary
    assert w.profil_ruchu().v_rys == 12 and w.profil_ruchu().postoj == 0.3 and len(w.profile) == 4
    assert (w.ploter_login, w.ploter_haslo) == ("marcin", "tusz i piasek")
    w.profil = "nie ma takiego"
    assert w.profil_ruchu().nazwa == "Standard"
    zadanie = [(k.gniazdo(2), [[(10.0, 10.0), (50.0, 10.0)]])]
    staty = {2: {"kreska_m": 0.6, "sciezki": 1}}
    draft = k.profile[1]
    z = c.zadanie_fvsp(zadanie, staty, c.Okno(0, 0), nazwa="szybko", profil=draft)
    assert z.ruch["profil"] == "Draft" and z.ruch["v_rys"] == 40
    assert z.czas_s < c.zadanie_fvsp(zadanie, staty, c.Okno(0, 0)).czas_s          # szacunek liczy predkosc profilu
    dostep = fvsp_dostep.Dostep()
    with Stanowisko(dostep) as s:
        adres = s.adres.replace("http://", "")
        for login, haslo, fragment in (("", "", "login"), ("fvsp", "zle", "login"), ("fvsp", "fvsp", "fvsp / fvsp")):
            try:
                c.wyslij_do_plotera(adres, z, login=login, haslo=haslo, start=True)
            except c.BladWysylki as e:
                assert fragment in str(e), str(e)
            else:
                raise AssertionError("ploter przyjal zadanie mimo hasla")
        dostep.zmien("marcin", "tusz i piasek")
        odp = c.wyslij_do_plotera(adres, z, login="marcin", haslo="tusz i piasek", start=True)
        assert odp["start"] == "po_bazowaniu" and odp["ruch"]["profil"] == "Draft" and odp["ruch"]["v_rys"] == 40
        s.naglowki = {"Authorization": fvsp_dostep.naglowek("marcin", "tusz i piasek")}
        st = s.czekaj_na("zmiana_pisaka")                                          # zbazowal sie i ruszyl sam
        assert st["pisak_do_zalozenia"] == 2 and st["ruch"]["profil"] == "Draft"
        s.post("/api/polecenie/przerwij")


def _maly_pdf(obrot=0, dashes=None):
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=100 / c.MM, height=200 / c.MM)
    sh = page.new_shape()
    sh.draw_line((10 / c.MM, 20 / c.MM), (50 / c.MM, 20 / c.MM))
    sh.finish(color=(0, 0, 0), width=1, dashes=dashes, closePath=False)
    sh.commit()
    page.insert_text((10 / c.MM, 40 / c.MM), "Ab", fontsize=12)
    if obrot:
        page.set_rotation(obrot)
    return doc


def test_strona_obrocona():
    """Strona z /Rotate: geometria i tekst w tym samym ukladzie co podglad (uwaga z przegladu 27.11.2026)."""
    import pymupdf
    for obrot, oczekiwane, kierunek in ((0, (10, 20, 50, 20), (1, 0)), (90, (180, 10, 180, 50), (0, 1)),
                                         (180, (50, 180, 90, 180), (-1, 0)), (270, (20, 50, 20, 90), (0, -1))):
        doc = _maly_pdf(obrot)
        page = doc[0]
        widok = (page.rect.width * c.MM, page.rect.height * c.MM)            # to, co pokazuje podglad
        plan = c.PlanPage(page)
        assert (round(plan.width), round(plan.height)) == (round(widok[0]), round(widok[1])) == \
            ((100, 200) if obrot in (0, 180) else (200, 100)), obrot
        (g, geom), = [(g, v) for g, v in plan.groups.items() if g.rodzaj == "linia"]
        b = geom.bounds
        assert all(abs(x - y) < 0.01 for x, y in zip(b, oczekiwane)), (obrot, b)
        t = plan.texts[0]
        assert all(abs(x - y) < 1e-6 for x, y in zip(t.direction, kierunek)), (obrot, t.direction)
        assert 0 <= t.origin[0] <= plan.width and 0 <= t.origin[1] <= plan.height
        # ten sam punkt na podgladzie: ciemny piksel w miejscu srodka linii
        pm = page.get_pixmap(dpi=72, alpha=False)
        sx, sy = (b[0] + b[2]) / 2 / c.MM, (b[1] + b[3]) / 2 / c.MM
        assert pm.pixel(int(sx), int(sy))[0] < 128, obrot


def test_linia_przerywana_jednym_poleceniem():
    """Kreski zapisane w PDF wzorem (operator d) trafiaja do planu jako osobne kreski, nie jako linia ciagla."""
    wzor = "[6 3] 0"                                                          # punkty: kreska 6, przerwa 3
    plan = c.PlanPage(_maly_pdf(dashes=wzor)[0])
    (geom,) = [v for g, v in plan.groups.items() if g.rodzaj == "linia"]
    kreski = sorted(k.bounds[0] for k in geom.geoms)
    assert len(kreski) == 13, len(kreski)                                    # 40 mm = 113,4 pt; okres 9 pt
    assert abs(geom.length - (12 * 6 + 5.39) * c.MM) < 0.05, geom.length
    assert abs(kreski[1] - kreski[0] - 9 * c.MM) < 0.01
    ciagla = c.PlanPage(_maly_pdf()[0])
    (geom,) = [v for g, v in ciagla.groups.items() if g.rodzaj == "linia"]
    assert geom.geom_type == "LineString" and abs(geom.length - 40) < 0.01
    # wzor i faza
    assert c._wzor_kresek("[] 0") is None and c._wzor_kresek(None) is None and c._wzor_kresek("[0 0] 0") is None
    w, f = c._wzor_kresek("[ 3 ] 1.5")
    assert len(w) == 2 and abs(f - 1.5 * c.MM) < 1e-9
    k = c._kreskuj([(0, 0), (10, 0), (10, 10)], [4.0, 2.0], faza=5.0)        # start w przerwie, kreska przez naroznik
    assert k == [[(1.0, 0.0), (5.0, 0.0)], [(7.0, 0.0), (10.0, 0.0), (10.0, 1.0)], [(10.0, 3.0), (10.0, 7.0)],
                 [(10.0, 9.0), (10.0, 10.0)]], k
    assert c._kreskuj([(0, 0), (1000, 0)], [0.001, 0.001]) == [[(0, 0), (1000, 0)]]      # absurdalnie drobny wzor


def test_linia_kropkowana():
    """Wzor [0 6] z zaokraglonymi koncami to w PDF kropki; nie moga zniknac (uwaga z ponownego przegladu)."""
    import pymupdf
    def plan(lineCap):
        doc = pymupdf.open()
        page = doc.new_page(width=100 / c.MM, height=200 / c.MM)
        sh = page.new_shape()
        sh.draw_line((10 / c.MM, 20 / c.MM), (50 / c.MM, 20 / c.MM))
        sh.finish(color=(0, 0, 0), width=1.5, dashes="[0 6] 0", lineCap=lineCap, closePath=False)
        sh.commit()
        return c.PlanPage(doc[0])
    p = plan(1)
    (geom,) = [v for g, v in p.groups.items() if g.rodzaj == "linia"]
    kropki = sorted(geom.geoms, key=lambda k: k.bounds[0])
    assert len(kropki) == 19, len(kropki)                                    # 113,4 pt / 6 pt, pierwsza na poczatku
    assert all(abs(k.length - c.DL_KROPKI) < 1e-6 for k in kropki)
    assert abs(kropki[1].centroid.x - kropki[0].centroid.x - 6 * c.MM) < 0.01
    assert abs(kropki[0].centroid.x - 10) < 0.01 and abs(kropki[0].centroid.y - 20) < 0.01
    assert not [v for g, v in plan(0).groups.items() if g.rodzaj == "linia"]   # konce plaskie: w PDF tez nic nie widac
    # kropki dochodza do zadania dla plotera
    k = c.Konfiguracja.domyslna()
    zadanie, staty = c.przygotuj_zadanie(p, c.Okno(50, 100, 100, 200, 0, 0), k)
    assert sum(len(l) for _g, l in zadanie) == 19, sum(len(l) for _g, l in zadanie)


def test_plan(pdf):
    import pymupdf
    t = time.time()
    plan = c.PlanPage(pymupdf.open(pdf)[0])
    konf = c.Konfiguracja.domyslna()
    print(f"plan {plan.width:.0f} x {plan.height:.0f} mm, {len(plan.groups)} grup, "
          f"wczytanie {time.time() - t:.1f} s")
    for g in plan.lista_grup():
        nr, _ = konf.przypisanie(g, plan.typowy_tekst())
        print(f"  {g.opis:18s} {g.kolor}  {plan.dlugosc.get(g, 0) / 1000:6.1f} m  -> gniazdo {nr}")
    for okno in (c.Okno(297, 210), c.Okno(700, 400, angle=37.5)):
        t = time.time()
        z0, s0 = c.przygotuj_zadanie(plan, okno, konf, lacz=False)
        z1, s1 = c.przygotuj_zadanie(plan, okno, konf, lacz=True)
        print(f"okno ({okno.cx}, {okno.cy}, {okno.angle} st), {time.time() - t:.1f} s")
        print("\n".join("  " + w for w in c.opis_statystyk(s1, konf)))
        for (g0, l0), (g1, l1) in zip(z0, z1):
            # laczenie nie moze zgubic ani dodac kreski (poza duplikatami i mostkami <= tol)
            assert dl(l1) <= dl(l0) + konf.tolerancja * len(l0), g0.nr
            assert dl(l1) >= 0.97 * dl(l0), (g0.nr, dl(l0), dl(l1))
            assert len(l1) <= len(l0)
            for p in l1:
                for u, v in p:
                    assert okno.margin - 0.01 <= u <= okno.paper_w - okno.margin + 0.01
                    assert okno.margin - 0.01 <= v <= okno.paper_h - okno.margin + 0.01
        # kazdy pisak wystepuje w zadaniu dokladnie raz: liczba zmian pisaka = liczba uzytych pisakow
        numery = [g.nr for g, _ in z1]
        assert len(numery) == len(set(numery)) and numery == sorted(numery), numery
        assert all(linie for _, linie in z1)
        svg = c.zadanie_do_svg(z1, okno.paper_w, okno.paper_h)
        assert svg.count('<g id="pisak_') == len(numery)
        assert svg.count("<path") == sum(s["sciezki"] for s in s1.values())
        assert "<text" not in svg and sum(s["teksty"] for s in s1.values()) > 50
    okno = c.Okno(700, 400, angle=37.5)
    wyniki = {}
    for tryb in c.PRZERYWANE:
        konf.przerywane = tryb
        z, s = c.przygotuj_zadanie(plan, okno, konf)
        wyniki[tryb] = (sum(v["sciezki"] for v in s.values()), sum(v["kreska_m"] for v in s.values()),
                        c.szacuj_czas(s) / 60, next(iter(s.values()))["przerywane"])
        print(f"przerywane={tryb:9s}: {wyniki[tryb][0]} sciezek, {wyniki[tryb][1]:.1f} m, "
              f"ok. {wyniki[tryb][2]:.0f} min, wykryto {wyniki[tryb][3]} linii przerywanych")
    assert wyniki["ciagla"][0] < wyniki["dluzsze"][0] < wyniki["oryginal"][0]
    assert wyniki["ciagla"][1] > wyniki["oryginal"][1]
    konf.przerywane = "ciagla"
    konf.gniazda[9] = c.Gniazdo(10, 0.25, "czerwony", "#d00000")
    konf.przerywane_pisak = 10
    z, s = c.przygotuj_zadanie(plan, okno, konf)
    assert 10 in s and s[10]["sciezki"] > 10, s.keys()
    out = Path(tempfile.gettempdir()) / "fvsp_test"
    out.mkdir(exist_ok=True)
    c.podglad_zadania(z, okno.paper_w, okno.paper_h, dpi=120, dojazdy_widoczne=True).save(str(out / "podglad_zadania.png"))
    konf = c.Konfiguracja.domyslna()
    wyniki = {}
    for tryb in c.KRESKOWANIA:
        konf.kreskowanie = tryb
        z, s = c.przygotuj_zadanie(plan, okno, konf, with_text=False)
        wyniki[tryb] = (sum(v["sciezki"] for v in s.values()), sum(v["kreska_m"] for v in s.values()),
                        next(iter(s.values()))["kreskowania"])
        print(f"kreskowanie={tryb:9s}: {wyniki[tryb][0]} sciezek, {wyniki[tryb][1]:.1f} m (bez tekstu), "
              f"wykryto {wyniki[tryb][2]} kreskowan")
        for _g, linie in z:
            for p in linie:
                for u, v in p:
                    assert okno.margin - 0.01 <= u <= okno.paper_w - okno.margin + 0.01
                    assert okno.margin - 0.01 <= v <= okno.paper_h - okno.margin + 0.01
    assert wyniki["zygzak"][2] >= 5 and wyniki["oryginal"][2] == 0
    assert wyniki["pomin"][0] <= wyniki["zygzak"][0] < wyniki["rzadsze"][0] < wyniki["oryginal"][0]
    assert wyniki["zygzak"][0] < 0.5 * wyniki["oryginal"][0]
    assert wyniki["pomin"][1] < wyniki["rzadsze"][1] < wyniki["oryginal"][1] < wyniki["zygzak"][1]
    konf = c.Konfiguracja.domyslna()
    pm = c.podglad_pisakow(plan, konf, dpi=50)
    assert pm.width > 100
    pm.save(str(out / "podglad_pisakow.png"))
    (out / "okno.svg").write_text(svg, encoding="utf-8")
    # zadanie dla plotera: zapis, odczyt i zgodnosc z tym, co poszlo do SVG
    z, st = c.przygotuj_zadanie(plan, okno, konf)
    zf = c.zadanie_fvsp(z, st, okno, zrodlo=Path(pdf).name, nazwa="okno")
    c.fvsp_format.zapisz(out / "okno.fvsp", zf)
    w = c.fvsp_format.wczytaj(out / "okno.fvsp")
    assert w.sciezek == sum(len(l) for _g, l in z) and w.punktow == sum(len(p) for _g, l in z for p in l)
    assert [p.gniazdo for p in w.pisaki] == [g.nr for g, l in z if l]
    print(f"  okno.fvsp: {w.sciezek} sciezek, {w.punktow} punktow, {(out / 'okno.fvsp').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and name != "test_plan":
            fn()
            print("OK", name)
    if len(sys.argv) > 1:
        test_plan(sys.argv[1])
        print("OK test_plan")
