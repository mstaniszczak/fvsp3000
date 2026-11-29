"""FVSP 3000 - polaczenie uslugi na Raspberry Pi z Pico.

Lacze to dowolny obiekt z metodami write(bytes) i read() -> bytes (bez blokowania albo z krotkim czasem
oczekiwania): port szeregowy (pyserial) albo symulator z tests/symulator_pico.py.
"""
import sys
import time
from pathlib import Path

_WSPOLNE = Path(__file__).resolve().parent.parent / "common"
if str(_WSPOLNE) not in sys.path:
    sys.path.insert(0, str(_WSPOLNE))
import fvsp_protokol as pr


class BladPico(RuntimeError):
    pass


class Pico:
    def __init__(self, lacze, czas_odpowiedzi=0.5, czekaj=time.sleep):
        self.lacze = lacze
        self.dekoder = pr.Dekoder()
        self.nr = 0
        self.czas_odpowiedzi = czas_odpowiedzi
        self.czekaj = czekaj                 # w testach podmieniane na uplyw czasu symulatora
        self.stan = pr.Stan()
        self.zdarzenia = []                  # stany wyslane przez Pico samorzutnie

    def _odbierz(self):
        out = None
        for typ, nr, dane in self.dekoder.podaj(self.lacze.read()):
            if typ != pr.ODP_STAN:
                continue
            self.stan = pr.Stan.z_danych(dane)
            if nr == pr.NR_SAMORZUTNY:
                self.zdarzenia.append(self.stan)
            elif nr == self.nr:
                out = self.stan
        return out

    def polecenie(self, typ, dane=b"") -> pr.Stan:
        """Wysyla polecenie i czeka na stan z tym samym numerem. Blad Pico zwraca w stanie, brak odpowiedzi podnosi wyjatek."""
        self.nr = (self.nr + 1) % 0xFF       # 0xFF jest zarezerwowane dla ramek samorzutnych
        try:
            self.lacze.write(pr.ramka(typ, self.nr, dane))
        except Exception as e:               # odlaczone USB: wyjatek portu szeregowego zamiast braku odpowiedzi
            raise BladPico(f"brak lacza z Pico przy wysylaniu: {e!r}") from None
        koniec = time.monotonic() + self.czas_odpowiedzi
        while True:
            try:
                s = self._odbierz()
            except Exception as e:
                raise BladPico(f"brak lacza z Pico przy odbiorze: {e!r}") from None
            if s is not None:
                return s
            if time.monotonic() > koniec:
                raise BladPico(f"Pico nie odpowiada na polecenie 0x{typ:02x}")
            self.czekaj(0.002)

    def odswiez(self) -> pr.Stan:
        return self.polecenie(pr.STAN)

    def wyslij_porcje(self, porcje) -> int:
        """Wysyla tyle porcji z listy, ile zmiesci sie w kolejce; zwraca liczbe wyslanych."""
        wyslane = 0
        while wyslane < len(porcje):
            n = min(pr.PORCJI_W_RAMCE, len(porcje) - wyslane, self.stan.wolne)
            if n <= 0:
                break
            s = self.polecenie(pr.PORCJE, pr.dane_porcji(porcje[wyslane:wyslane + n]))
            if s.blad == pr.B_KOLEJKA:
                continue                     # stan.wolne jest juz aktualne, sprobuj mniejsza paczka
            if s.blad:
                raise BladPico(f"Pico odrzucilo porcje: {s.opis}")
            wyslane += n
        return wyslane

    def stop(self):
        return self.polecenie(pr.STOP)

    def wlacz(self, tak=True):
        return self.polecenie(pr.WLACZ, bytes((1 if tak else 0,)))

    def bazuj(self, os, przyrost_szybki, przyrost_wolny):
        import struct
        return self.polecenie(pr.BAZUJ, struct.pack("<Bii", os, przyrost_szybki, przyrost_wolny))

    def ustaw_pozycje(self, x, y, z):
        import struct
        return self.polecenie(pr.POZYCJA, struct.pack("<iii", x, y, z))

    def wyjscie(self, numer, wartosc):
        return self.polecenie(pr.WYJSCIE, bytes((numer, 1 if wartosc else 0)))

    def kasuj_blad(self):
        return self.polecenie(pr.KASUJ)
