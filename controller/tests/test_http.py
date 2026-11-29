"""Testy API HTTP plotera na symulatorze Pico. Uruchomienie: python test_http.py"""
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

TU = Path(__file__).resolve().parent
for d in ("common", "pi"):
    sys.path.insert(0, str(TU.parent / d))
sys.path.insert(0, str(TU))
import fvsp_format as ff
import fvsp_ploter as fp
from fvsp_http import serwer
from fvsp_pico import Pico
from symulator_pico import SymulatorPico


class Stanowisko:
    """Ploter z symulatorem i serwer HTTP na wolnym porcie. Czas symulatora nie zalezy od zegara komputera:
    watek na przemian przesuwa go o 20 ms i wola krok plotera, wiec test jest szybki i powtarzalny
    (przy czasie przyspieszanym zegarem watek gubil porcje i symulator slusznie zglaszal niedomiar)."""

    def __init__(self, dostep=None, naglowki=None, sieci=None, zegar=None):
        self.dostep, self.naglowki, self.sieci, self.zegar = dostep, naglowki or {}, sieci, zegar or time.monotonic

    def _petla(self):
        while not self.stop.is_set():
            if not self.wstrzymany.is_set():
                with self.ploter.blokada:
                    self.sym.uplyw(0.02)
                self.ploter.krok()
            time.sleep(0.0005)               # oddaj procesor watkom HTTP

    def __enter__(self):
        self.sym = SymulatorPico(start_kroki=(4000, 3000, 500))
        self.ploter = fp.Ploter(Pico(self.sym, czekaj=lambda s: None))
        self.stop = threading.Event()
        self.wstrzymany = threading.Event()  # test moze zatrzymac czas symulatora
        threading.Thread(target=self._petla, daemon=True).start()
        self.http = serwer(self.ploter, "127.0.0.1", 0, self.dostep, self.sieci, self.zegar)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.adres = f"http://127.0.0.1:{self.http.server_address[1]}"
        return self

    def __exit__(self, *a):
        self.stop.set()
        self.http.shutdown()
        self.http.server_close()

    def get(self, sciezka):
        with urllib.request.urlopen(urllib.request.Request(self.adres + sciezka, headers=self.naglowki), timeout=5) as r:
            return r.read()

    def post(self, sciezka, dane=b""):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.adres + sciezka, data=dane, method="POST",
                                                               headers=self.naglowki), timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def czekaj_na(self, stan, limit=20.0):
        koniec = time.monotonic() + limit
        while time.monotonic() < koniec:
            s = json.loads(self.get("/api/stan"))
            if s["stan"] == stan:
                return s
            time.sleep(0.01)
        raise AssertionError(f"nie doczekano sie stanu {stan}: {s}")


def tekst_zadania():
    return ff.tekst(ff.Zadanie(arkusz=(594, 420), nazwa="proba http", czas_s=30, pisaki=[
        ff.Pisak(2, 0.35, opis="czarny", lamane=[[(10, 10), (60, 10)], [(60, 20), (10, 20), (10, 60)]]),
        ff.Pisak(5, 0.13, lamane=[[(300, 200), (310, 210)]])])).encode("utf-8")


def test_strona_i_stan():
    with Stanowisko() as s:
        strona = s.get("/").decode("utf-8")
        assert "FVSP 3000" in strona and "FLAT VINTAGE SAND PLOTTER" in strona and "/api/stan" in strona
        st = json.loads(s.get("/api/stan"))
        assert st["stan"] == "niezbazowany" and st["sciezek"] == 0
        try:
            s.get("/nie-ma")
        except urllib.error.HTTPError as e:
            assert e.code == 404
        else:
            raise AssertionError("brak 404")


def test_bledy():
    with Stanowisko() as s:
        assert s.post("/api/polecenie/start")[0] == 409                    # bez bazowania
        assert s.post("/api/polecenie/wysadz")[0] == 404
        kod, j = s.post("/api/zadanie", b'{"fvsp": 1, "arkusz": [594, 420], "pisaki": []}\n')
        assert kod == 400 and "uciety" in j["blad"]
        kod, j = s.post("/api/zadanie", b"\xff\xfe")
        assert kod == 400 and "UTF-8" in j["blad"]


def test_cale_zadanie_przez_http():
    with Stanowisko() as s:
        assert s.post("/api/polecenie/bazuj") == (200, {"ok": True, "stan": "bazowanie"})
        s.czekaj_na("gotowy")
        kod, j = s.post("/api/zadanie", tekst_zadania())
        assert kod == 200 and j["sciezek"] == 3 and j["pisaki"] == [2, 5] and j["nazwa"] == "proba http"
        assert s.post("/api/polecenie/start")[0] == 200
        st = s.czekaj_na("zmiana_pisaka")
        assert st["pisak_do_zalozenia"] == 2
        assert s.post("/api/zadanie", tekst_zadania())[0] == 409           # w czasie pracy nie da sie podmienic zadania
        s.post("/api/polecenie/potwierdz_pisak")
        time.sleep(0.05)
        st = s.czekaj_na("zmiana_pisaka")
        assert st["pisak_do_zalozenia"] == 5 and st["sciezka"] == 2
        s.post("/api/polecenie/potwierdz_pisak")
        st = s.czekaj_na("gotowy")
        assert st["postep"] == 1.0 and st["komunikat"] == "zadanie zakonczone" and not st["pico"]["niedomiar"]


def test_start_razem_z_zadaniem():
    with Stanowisko() as s:                                              # niezbazowany: sam sie bazuje i rusza
        kod, j = s.post("/api/zadanie?start=1", tekst_zadania())
        assert kod == 200 and j["start"] == "po_bazowaniu"
        st = s.czekaj_na("zmiana_pisaka")
        assert st["pisak_do_zalozenia"] == 2
        s.post("/api/polecenie/przerwij")
        s.czekaj_na("gotowy")
        kod, j = s.post("/api/zadanie?start=1", tekst_zadania())            # zbazowany: od razu
        assert kod == 200 and j["start"] == "od_razu"
        s.czekaj_na("zmiana_pisaka")
        s.post("/api/polecenie/przerwij")
        s.czekaj_na("gotowy")
        kod, j = s.post("/api/zadanie", tekst_zadania())                    # bez prosby: czeka na Start
        assert kod == 200 and j["start"] == "" and json.loads(s.get("/api/stan"))["stan"] == "gotowy"


def test_logowanie():
    import tempfile
    import fvsp_dostep
    H = fvsp_dostep.naglowek
    with tempfile.TemporaryDirectory() as d:
        plik = Path(d) / "u.json"
        dostep = fvsp_dostep.Dostep(plik)
        assert dostep.wymagana_zmiana and dostep.login == "fvsp"
        with Stanowisko(dostep) as s:
            for proba in ({}, {"Authorization": H("fvsp", "zle")}, {"Authorization": "Basic %%%"}):
                s.naglowki = proba
                try:
                    s.get("/")
                except urllib.error.HTTPError as e:
                    assert e.code == 401 and "Basic" in e.headers["WWW-Authenticate"]
                else:
                    raise AssertionError("wpuszczono bez hasla")
                assert s.post("/api/zadanie", tekst_zadania())[0] == 401
            # haslo fabryczne: strona i zmiana hasla tak, reszta nie
            s.naglowki = {"Authorization": H("fvsp", "fvsp")}
            assert "FVSP 3000" in s.get("/").decode("utf-8")
            assert json.loads(s.get("/api/dostep")) == {"wlaczone": True, "login": "fvsp", "wymagana_zmiana": True}
            kod, j = s.post("/api/zadanie", tekst_zadania())
            assert kod == 403 and j["zmiana_hasla"]
            assert s.post("/api/polecenie/bazuj")[0] == 403
            try:
                s.get("/api/stan")
            except urllib.error.HTTPError as e:
                assert e.code == 403
            else:
                raise AssertionError("stan dostepny przy hasle fabrycznym")
            assert s.ploter.stan()["stan"] == "niezbazowany" and s.ploter.zadanie is None
            for login, haslo in (("marcin", "fvsp"), ("marcin", "krot"), ("", "tusz i piasek"), ("a:b", "tusz i piasek"),
                                 ("marcin", "marcin")):
                assert s.post("/api/dostep", json.dumps({"login": login, "haslo": haslo}).encode())[0] == 400
            assert s.post("/api/dostep", b"to nie json")[0] == 400
            assert s.post("/api/dostep", json.dumps({"login": "marcin", "haslo": "tusz i piasek"}).encode())[0] == 200
            assert s.post("/api/polecenie/bazuj")[0] == 401                  # stare dane juz nie dzialaja
            s.naglowki = {"Authorization": H("marcin", "tusz i piasek")}
            assert json.loads(s.get("/api/stan"))["stan"] == "niezbazowany"
            assert s.post("/api/zadanie", tekst_zadania())[0] == 200
        assert "tusz" not in plik.read_text(encoding="utf-8")                # w pliku jest tylko skrot
        d2 = fvsp_dostep.Dostep(plik)                                        # po ponownym uruchomieniu uslugi
        assert not d2.wymagana_zmiana and d2.sprawdz(H("marcin", "tusz i piasek")) and not d2.sprawdz(H("fvsp", "fvsp"))
        d2.kasuj()                                                           # zapomniane haslo
        assert fvsp_dostep.Dostep(plik).wymagana_zmiana and d2.sprawdz(H("fvsp", "fvsp"))


def test_zadanie_poza_polem_i_kasowanie_w_ruchu():
    with Stanowisko() as s:
        poza = ff.tekst(ff.Zadanie(arkusz=(620, 440), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (610, 435)]])]))
        kod, j = s.post("/api/zadanie?start=1", poza.encode("utf-8"))
        assert kod == 400 and "polu maszyny" in j["blad"]
        assert json.loads(s.get("/api/stan"))["stan"] == "niezbazowany"      # nie ruszyl nawet bazowania
        s.wstrzymany.set()                                                   # czas stoi: bazowanie nie zdazy sie skonczyc
        s.post("/api/zadanie?start=1", tekst_zadania())
        assert s.post("/api/polecenie/kasuj_blad")[0] == 409                 # nie w czasie pracy
        assert s.post("/api/polecenie/przerwij")[0] == 200                   # przerwanie bazowania
        st = json.loads(s.get("/api/stan"))
        assert st["stan"] == "niezbazowany" and st["komunikat"] == "bazowanie przerwane"


def test_tylko_siec_lokalna_i_blokada_po_blednych_logowaniach():
    import fvsp_dostep
    import fvsp_http
    H = fvsp_dostep.naglowek
    st = fvsp_http.Straznik()
    assert all(st.z_sieci(a) for a in ("127.0.0.1", "192.168.1.40", "10.2.3.4", "172.20.0.5", "::1", "fe80::1%eth0",
                                        "::ffff:192.168.1.7"))
    assert not any(st.z_sieci(a) for a in ("8.8.8.8", "172.32.0.1", "2001:db8::1", "to nie adres"))
    assert fvsp_http.Straznik(["192.168.1.0/24"]).z_sieci("192.168.1.9") and not fvsp_http.Straznik(["192.168.1.0/24"]).z_sieci("192.168.2.9")
    with Stanowisko(sieci=["10.0.0.0/8"]) as s:                              # klient testu ma 127.0.0.1: spoza sieci
        try:
            s.get("/")
        except urllib.error.HTTPError as e:
            assert e.code == 403
        else:
            raise AssertionError("wpuszczono spoza dozwolonej sieci")
        assert s.post("/api/polecenie/bazuj")[0] == 403 and s.ploter.stan()["stan"] == "niezbazowany"
    czas = [1000.0]
    dostep = fvsp_dostep.Dostep()
    dostep.zmien("marcin", "tusz i piasek")
    dobre, zle = {"Authorization": H("marcin", "tusz i piasek")}, {"Authorization": H("marcin", "zgaduje")}
    with Stanowisko(dostep, zegar=lambda: czas[0]) as s:
        for _ in range(20):                                                  # zapytania bez danych logowania nie licza sie
            s.naglowki = {}
            assert s.post("/api/polecenie/bazuj")[0] == 401
        s.naglowki = zle
        for _ in range(fvsp_http.PROBY_MAX - 1):
            assert s.post("/api/polecenie/bazuj")[0] == 401
        s.naglowki = dobre
        assert json.loads(s.get("/api/stan"))["stan"] == "niezbazowany"      # dobre logowanie zeruje licznik
        s.naglowki = zle
        for _ in range(fvsp_http.PROBY_MAX):
            assert s.post("/api/polecenie/bazuj")[0] == 401
        s.naglowki = dobre                                                   # teraz blokada, nawet z dobrym haslem
        kod, j = s.post("/api/polecenie/bazuj")
        assert kod == 429 and "blednych logowan" in j["blad"] and s.ploter.stan()["stan"] == "niezbazowany"
        czas[0] += fvsp_http.BLOKADA + 1
        assert s.post("/api/polecenie/bazuj")[0] == 200


if __name__ == "__main__":
    for nazwa, f in sorted(globals().items()):
        if nazwa.startswith("test_"):
            f()
            print("OK  ", nazwa)
