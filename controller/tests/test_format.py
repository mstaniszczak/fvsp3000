"""Testy formatu zadania (.fvsp). Uruchomienie: python test_format.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
import fvsp_format as ff


def przyklad():
    return ff.Zadanie(arkusz=(594, 420), margines=5, nazwa="proba", zrodlo="plan.pdf", utworzono="2026-11-23T22:00:00",
                      czas_s=123.4, pisaki=[
                          ff.Pisak(3, 0.35, "#000000", "czarny", [[(10, 10), (100, 10), (100, 50.126)], [(5, 5), (6, 6)]]),
                          ff.Pisak(7, 0.13, "#ff0000", "", [[(200, 300), (201.004, 300.5)]])])


def blad(wiersze, fragment):
    try:
        ff.czytaj(wiersze)
    except ff.BladFormatu as e:
        assert fragment in str(e), f"oczekiwano '{fragment}', jest: {e}"
    else:
        raise AssertionError(f"brak bledu dla: {fragment}")


def test_tam_i_z_powrotem():
    z = przyklad()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.fvsp"
        ff.zapisz(p, z)
        w = ff.wczytaj(p)
    assert w.arkusz == (594.0, 420.0) and w.margines == 5 and w.nazwa == "proba" and w.zrodlo == "plan.pdf"
    assert [p.gniazdo for p in w.pisaki] == [3, 7] and w.pisaki[0].opis == "czarny" and w.pisaki[1].kolor == "#ff0000"
    assert w.sciezek == 3 and w.punktow == 7
    assert w.pisaki[0].lamane[0][2] == (100.0, 50.13)          # zaokraglenie do 0,01 mm
    assert w.pisaki[1].lamane[0][1] == (201.0, 300.5)


def test_naglowek_opisuje_pisaki():
    import json
    n = json.loads(next(ff.wiersze(przyklad())))
    assert n["fvsp"] == 1 and n["arkusz"] == [594, 420]
    p3 = n["pisaki"][0]
    assert p3["sciezek"] == 2 and abs(p3["kreska_mm"] - (90 + 40.126 + 2 ** 0.5)) < 0.1
    assert abs(p3["dojazd_mm"] - ((200 ** 0.5) + ((95 ** 2 + 45.126 ** 2) ** 0.5))) < 0.1


def test_bledy():
    dobre = list(ff.wiersze(przyklad()))
    blad([], "pusty")
    blad(dobre[:-1], "uciety")
    blad(['{"fvsp": 2, "arkusz": [1, 1]}'], "wersja")
    blad([dobre[0], '{"l":[1,2,3,4]}'], "przed wyborem pisaka")
    blad([dobre[0], '{"pisak": 9}'], "nie jest opisany")
    blad([dobre[0], '{"pisak": 3}', '{"l":[1,2,3]}'], "parzysta")
    blad([dobre[0], '{"pisak": 3}', '{"l":[1,2,700,4]}', '{"koniec": true, "sciezek": 1, "punktow": 2}'], "poza arkuszem")
    blad(dobre[:-1] + ['{"koniec": true, "sciezek": 99, "punktow": 7}'], "stopka podaje")
    blad([dobre[0], "to nie json"], "JSON")
    z = przyklad()
    z.pisaki.append(ff.Pisak(3, 0.5))
    try:
        ff.sprawdz(z)
    except ff.BladFormatu as e:
        assert "wiecej niz raz" in str(e)
    else:
        raise AssertionError("brak bledu dla powtorzonego pisaka")


def test_profil_ruchu():
    z = przyklad()
    assert '"ruch"' not in ff.tekst(z)                                   # bez profilu naglowek jest jak dawniej
    z.ruch = {"profil": "Draft", "v_rys": 40, "v_jazda": 200.0, "a_rys": 1500, "postoj": 0}
    w = ff.czytaj(ff.tekst(z).splitlines())
    assert w.ruch == z.ruch
    for zle in ({"v_rys": 0}, {"v_rys": -5}, {"a_jazda": "szybko"}, {"odchylenie": float("nan")}, {"postoj": -1}, {"v_rys": True}):
        z.ruch = zle
        try:
            ff.sprawdz(z)
        except ff.BladFormatu as e:
            assert "ustawienia ruchu" in str(e)
        else:
            raise AssertionError(f"brak bledu dla {zle}")
    n = '{"fvsp": 1, "arkusz": [594, 420], "pisaki": [], "ruch": [1, 2]}'
    blad([n, '{"koniec": true, "sciezek": 0, "punktow": 0}'], "ustawienia ruchu")


if __name__ == "__main__":
    for nazwa, f in sorted(globals().items()):
        if nazwa.startswith("test_"):
            f()
            print("OK  ", nazwa)
