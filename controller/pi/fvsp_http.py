"""FVSP 3000 - API HTTP i strona WWW plotera (tylko biblioteka standardowa).

  GET  /                      strona obslugi (strona.html)
  GET  /api/stan              migawka stanu (JSON)
  POST /api/zadanie           tresc pliku .fvsp w ciele zadania; laduje zadanie
  POST /api/zadanie?start=1   laduje i od razu rysuje (niezbazowany ploter najpierw sam sie bazuje)
  GET  /api/dostep            {"wlaczone", "login", "wymagana_zmiana"}
  POST /api/dostep            {"login": ..., "haslo": ...} - nowy login i haslo
Zapytania spoza dozwolonych sieci (domyslnie: adresy prywatne i lokalne) dostaja 403. Po PROBY_MAX blednych
logowaniach z jednego adresu w ciagu OKNO_PROB sekund ten adres jest blokowany na BLOKADA sekund (429).
Z obiektem fvsp_dostep.Dostep kazde zapytanie wymaga logowania HTTP Basic (401). Dopoki obowiazuje haslo fabryczne,
dziala tylko strona i /api/dostep; reszta odpowiada 403 z {"zmiana_hasla": true}.
  POST /api/polecenie/<nazwa> bazuj | start | pauza | wznow | przerwij | potwierdz_pisak | kasuj_blad
Bledy: 400 (zly plik zadania), 404 (nieznany adres), 409 (polecenie niemozliwe w tym stanie), tresc {"blad": "..."}.
"""
import ipaddress
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

_TU = Path(__file__).resolve().parent
for _d in (_TU, _TU.parent / "common"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import fvsp_format
from fvsp_dostep import BladDostepu
from fvsp_kreslenie import BladPola

POLECENIA = ("bazuj", "start", "pauza", "wznow", "przerwij", "potwierdz_pisak", "kasuj_blad")
ROZMIAR_MAX = 64 * 1024 * 1024
STRONA = _TU / "strona.html"
# sieci, z ktorych wolno sterowac ploterem, gdy usluga nie dostanie wlasnej listy: tylko adresy prywatne i lokalne
SIECI_DOMYSLNE = ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16",
                  "::1/128", "fe80::/10", "fc00::/7")
PROBY_MAX, OKNO_PROB, BLOKADA = 5, 300.0, 300.0      # bledne logowania: ile, w jakim czasie [s], blokada [s]


class Straznik:
    """Dozwolone sieci i blokada adresu po serii blednych logowan."""

    def __init__(self, sieci=None, zegar=time.monotonic):
        self.sieci = [ipaddress.ip_network(s, strict=False) for s in (sieci or SIECI_DOMYSLNE)]
        self.zegar = zegar
        self._proby = {}                     # adres -> [liczba blednych prob, czas pierwszej, zablokowany do]
        self._blokada = threading.Lock()

    def z_sieci(self, adres):
        try:
            ip = ipaddress.ip_address(adres.split("%")[0])
        except ValueError:
            return False
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        return any(ip in s for s in self.sieci if s.version == ip.version)

    def zablokowany(self, adres):
        """Ile sekund blokady zostalo (0 = wolno probowac)."""
        with self._blokada:
            w = self._proby.get(adres)
            return max(0.0, w[2] - self.zegar()) if w else 0.0

    def bledne_logowanie(self, adres):
        with self._blokada:
            t = self.zegar()
            w = self._proby.get(adres)
            if w is None or t - w[1] > OKNO_PROB:
                w = self._proby[adres] = [0, t, 0.0]
            w[0] += 1
            if w[0] >= PROBY_MAX:
                w[:] = [0, t, t + BLOKADA]
            if len(self._proby) > 1000:      # nie rosnij bez konca
                for k in [k for k, v in self._proby.items() if t - v[1] > OKNO_PROB and v[2] < t]:
                    del self._proby[k]

    def dobre_logowanie(self, adres):
        with self._blokada:
            self._proby.pop(adres, None)


def serwer(ploter, adres="0.0.0.0", port=8080, dostep=None, sieci=None, zegar=time.monotonic):
    """Zwraca gotowy serwer HTTP (uruchamia sie go przez serve_forever, zwykle w osobnym watku).
    sieci: lista dozwolonych sieci (CIDR); None = SIECI_DOMYSLNE."""
    straznik = Straznik(sieci, zegar)

    class Obsluga(BaseHTTPRequestHandler):
        server_version = "FVSP3000/1"

        def log_message(self, *a):          # bez wypisywania kazdego zapytania o stan
            pass

        def _odp(self, kod, tresc, typ="application/json; charset=utf-8"):
            dane = tresc if isinstance(tresc, bytes) else json.dumps(tresc, ensure_ascii=False).encode("utf-8")
            self.send_response(kod)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(dane)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dane)

        def _wpuszczony(self):
            klient = self.client_address[0]
            if not straznik.z_sieci(klient):
                self._odp(403, {"blad": "sterowanie ploterem jest dozwolone tylko z sieci lokalnej"})
                return False
            if dostep is None:
                return True
            zostalo = straznik.zablokowany(klient)
            if zostalo > 0:
                self.send_response(429)
                self.send_header("Retry-After", str(int(zostalo) + 1))
                dane = json.dumps({"blad": f"za duzo blednych logowan; sprobuj za {int(zostalo) + 1} s"}).encode("utf-8")
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(dane)))
                self.end_headers()
                self.wfile.write(dane)
                return False
            naglowek = self.headers.get("Authorization")
            if dostep.sprawdz(naglowek):
                straznik.dobre_logowanie(klient)
                return True
            if naglowek:                     # zapytanie bez danych logowania (pierwsze z przegladarki) nie jest proba
                straznik.bledne_logowanie(klient)
            dane = json.dumps({"blad": "wymagane logowanie"}).encode("utf-8")
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="FVSP 3000", charset="UTF-8"')
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return False

        def _po_zmianie_hasla(self):
            """Przy hasle fabrycznym wolno tylko obejrzec strone i zmienic haslo."""
            if dostep is None or not dostep.wymagana_zmiana:
                return True
            self._odp(403, {"blad": "najpierw ustaw nowe haslo na stronie plotera", "zmiana_hasla": True})
            return False

        def do_GET(self):
            if not self._wpuszczony():
                return
            if self.path == "/api/dostep":
                self._odp(200, {"wlaczone": dostep is not None, "login": dostep.login if dostep else "",
                                "wymagana_zmiana": bool(dostep and dostep.wymagana_zmiana)})
                return
            if self.path not in ("/", "/index.html") and not self._po_zmianie_hasla():
                return
            if self.path in ("/", "/index.html"):
                self._odp(200, STRONA.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/stan":
                self._odp(200, ploter.stan())
            else:
                self._odp(404, {"blad": "nie ma takiego adresu"})

        def do_POST(self):
            dl = int(self.headers.get("Content-Length") or 0)
            if dl > ROZMIAR_MAX:
                self._odp(400, {"blad": "plik zadania jest za duzy"})
                return
            cialo = self.rfile.read(dl) if dl else b""
            if not self._wpuszczony():
                return
            adr = urlsplit(self.path)
            if adr.path == "/api/dostep":
                if dostep is None:
                    self._odp(404, {"blad": "logowanie jest wylaczone"})
                    return
                try:
                    d = json.loads(cialo.decode("utf-8"))
                    dostep.zmien(d["login"], d["haslo"])
                except BladDostepu as e:
                    self._odp(400, {"blad": str(e)})
                except (ValueError, KeyError, TypeError):
                    self._odp(400, {"blad": "oczekiwany JSON z polami login i haslo"})
                else:
                    self._odp(200, {"ok": True, "login": dostep.login})
                return
            if not self._po_zmianie_hasla():
                return
            if adr.path == "/api/zadanie":
                chce_startu = parse_qs(adr.query).get("start", ["0"])[0] not in ("", "0")
                try:
                    zadanie = fvsp_format.czytaj(cialo.decode("utf-8").splitlines())
                    jak = ploter.zaladuj(zadanie, start=chce_startu)
                except UnicodeDecodeError:
                    self._odp(400, {"blad": "plik zadania nie jest tekstem UTF-8"})
                except (fvsp_format.BladFormatu, BladPola) as e:
                    self._odp(400, {"blad": str(e)})
                except RuntimeError as e:
                    self._odp(409, {"blad": str(e)})
                else:
                    self._odp(200, {"ok": True, "nazwa": zadanie.nazwa, "sciezek": zadanie.sciezek,
                                    "pisaki": [p.gniazdo for p in zadanie.pisaki], "czas_s": zadanie.czas_s,
                                    "start": jak, "ruch": ploter.ruch_zadania()})
            elif self.path.startswith("/api/polecenie/"):
                nazwa = self.path.rsplit("/", 1)[1]
                if nazwa not in POLECENIA:
                    self._odp(404, {"blad": "nieznane polecenie"})
                    return
                try:
                    getattr(ploter, nazwa)()
                except RuntimeError as e:
                    self._odp(409, {"blad": str(e)})
                else:
                    self._odp(200, {"ok": True, "stan": ploter.stan()["stan"]})
            else:
                self._odp(404, {"blad": "nie ma takiego adresu"})

    return ThreadingHTTPServer((adres, port), Obsluga)
