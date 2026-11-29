"""FVSP 3000 - login i haslo do strony i API plotera (HTTP Basic).

Nowy ploter ma login "fvsp" i haslo "fvsp". Dopoki obowiazuje haslo fabryczne, ploter wpuszcza tylko na strone
i do zmiany hasla - reszta API odmawia (403), wiec pierwsze wejscie na strone wymusza ustawienie nowego hasla
(mozna przy tym zmienic login). Pozniejsza zmiana tez na stronie. Zapomniane haslo: na Raspberry Pi
    python fvsp_usluga.py --kasuj-haslo
przywraca fvsp/fvsp. W pliku ustawien lezy tylko skrot hasla (PBKDF2-SHA256 z sola).
Uwaga: HTTP Basic po zwyklym HTTP chroni przed przypadkowym dostepem w sieci domowej, nie przed podsluchem.
"""
import base64
import hashlib
import hmac
import json
import os
import threading
from pathlib import Path

ITERACJE = 200_000
FABRYCZNY_LOGIN = FABRYCZNE_HASLO = "fvsp"
HASLO_MIN = 6


class BladDostepu(ValueError):
    """Nowy login albo haslo nie nadaja sie; tresc do pokazania uzytkownikowi."""


def _skrot(haslo, sol):
    return hashlib.pbkdf2_hmac("sha256", haslo.encode("utf-8"), sol, ITERACJE)


def naglowek(login, haslo):
    """Wartosc naglowka Authorization dla klienta."""
    return "Basic " + base64.b64encode(f"{login}:{haslo}".encode("utf-8")).decode("ascii")


class Dostep:
    def __init__(self, plik=None):
        """plik: plik ustawien uslugi (JSON); None = nic nie jest zapisywane (testy)."""
        self.plik = Path(plik) if plik else None
        self._blokada = threading.Lock()
        self._dobry = None            # ostatni poprawny naglowek (PBKDF2 jest celowo wolne, strona pyta co sekunde)
        self._fabryczne()
        try:
            d = json.loads(self.plik.read_text(encoding="utf-8"))["dostep"]
            self.login, self.sol, self.skrot = str(d["login"]), bytes.fromhex(d["sol"]), bytes.fromhex(d["skrot"])
            self.wymagana_zmiana = False
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    def _fabryczne(self):
        self.login, self.sol = FABRYCZNY_LOGIN, b"fvsp-fabryczne"
        self.skrot = _skrot(FABRYCZNE_HASLO, self.sol)
        self.wymagana_zmiana = True
        self._dobry = None

    def sprawdz(self, wartosc):
        """wartosc: naglowek Authorization z zapytania (albo None)."""
        if not wartosc:
            return False
        with self._blokada:
            if self._dobry is not None and hmac.compare_digest(wartosc.encode(), self._dobry):
                return True
            try:
                rodzaj, dane = wartosc.split(None, 1)
                login, haslo = base64.b64decode(dane.strip(), validate=True).decode("utf-8").split(":", 1)
            except (ValueError, UnicodeDecodeError):
                return False
            if rodzaj.lower() != "basic":
                return False
            ok = (hmac.compare_digest(login.encode(), self.login.encode())
                  & hmac.compare_digest(_skrot(haslo, self.sol), self.skrot))
            if ok:
                self._dobry = wartosc.encode()
            return bool(ok)

    def _zapisz(self, wpis):
        if self.plik is None:
            return
        try:
            d = json.loads(self.plik.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        if wpis is None:
            d.pop("dostep", None)
        else:
            d["dostep"] = wpis
        self.plik.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")

    def zmien(self, login, haslo):
        """Ustawia nowy login i haslo (i zapisuje). Podnosi BladDostepu, gdy sie nie nadaja."""
        login = (login or "").strip()
        if not login or ":" in login:
            raise BladDostepu("login nie moze byc pusty ani zawierac dwukropka")
        if len(haslo or "") < HASLO_MIN:
            raise BladDostepu(f"haslo musi miec co najmniej {HASLO_MIN} znakow")
        if haslo == FABRYCZNE_HASLO or haslo == login:
            raise BladDostepu("haslo nie moze byc fabryczne ani takie samo jak login")
        with self._blokada:
            sol = os.urandom(16)
            skrot = _skrot(haslo, sol)
            self._zapisz({"login": login, "sol": sol.hex(), "skrot": skrot.hex()})
            self.login, self.sol, self.skrot = login, sol, skrot
            self.wymagana_zmiana, self._dobry = False, None

    def kasuj(self):
        """Powrot do loginu i hasla fabrycznego (zapomniane haslo)."""
        with self._blokada:
            self._zapisz(None)
            self._fabryczne()
