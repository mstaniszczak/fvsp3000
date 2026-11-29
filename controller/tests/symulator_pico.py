"""FVSP 3000 - symulator Pico: mowi tym samym protokolem co firmware i liczy polozenie tak samo.

Sluzy do testow uslugi na Raspberry Pi bez sprzetu. Czas plynie tylko wtedy, gdy wywola sie uplyw().
Jest tez lacze dla klasy Pico: write() podaje bajty symulatorowi, read() oddaje jego odpowiedzi.
"""
import struct
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
import fvsp_protokol as pr
from fvsp_stale import DT, KROK, LICZNIK_START, TIKI_PORCJI


class SymulatorPico:
    def __init__(self, start_kroki=(0, 0, 0), czuwak=pr.CZUWAK_S):
        self.czuwak = czuwak                 # None wylacza (testy samego protokolu, w ktorych czas skacze)
        self._cisza = 0.0                    # czas od ostatniej poprawnej ramki [s]
        self.dekoder = pr.Dekoder()
        self.wyjscie = bytearray()
        self.kolejka = deque()
        self.licznik = [k * KROK + LICZNIK_START for k in start_kroki]
        self.stan, self.blad = pr.JALOWY, pr.BRAK
        self.wlaczone = self.hv = self.stop_awaryjny = self.niedomiar = False
        self.wykonane = 0
        self.czas = 0.0
        self.krancowki_na = [0, 0, 0]        # polozenie krancowki osi [kroki]
        self.krancowki_strona = (-1, -1, 1)  # -1: wcisnieta, gdy polozenie <= krancowki; +1: gdy >= (Z bazuje do gory)
        self._baz = None                     # (os, przyrost szybki, przyrost wolny, faza)
        self._ostatnia = (0, 0, 0)
        self.slad = []                       # polozenia [kroki] po kazdej porcji, do sprawdzen w testach

    # --- lacze dla klasy Pico
    def write(self, dane):
        for typ, nr, d in self.dekoder.podaj(bytes(dane)):
            self._cisza = 0.0
            self._polecenie(typ, nr, d)

    def read(self):
        out = bytes(self.wyjscie)
        self.wyjscie.clear()
        return out

    # --- stan
    def kroki(self):
        return tuple(l // KROK for l in self.licznik)

    def _wcisnieta(self, os, k=None, zapas=0):
        k = self.kroki()[os] if k is None else k
        if self.krancowki_strona[os] < 0:
            return k <= self.krancowki_na[os] - zapas
        return k >= self.krancowki_na[os] + zapas

    def _flagi(self):
        f = 0
        if self._wcisnieta(0):
            f |= pr.F_KR_X
        if self._wcisnieta(1):
            f |= pr.F_KR_Y1 | pr.F_KR_Y2
        if self._wcisnieta(2):
            f |= pr.F_KR_Z
        for warunek, bit in ((self.stop_awaryjny, pr.F_STOP), (self.wlaczone, pr.F_WLACZONE), (self.hv, pr.F_HV),
                             (self.niedomiar, pr.F_NIEDOMIAR)):
            if warunek:
                f |= bit
        return f

    def _stan(self):
        k = self.kroki()
        return pr.Stan(self.stan, self._flagi(), self.blad, pr.KOLEJKA - len(self.kolejka), self.wykonane, *k)

    def _odpowiedz(self, nr):
        self.wyjscie += pr.ramka(pr.ODP_STAN, nr, self._stan().dane())

    def _zatrzymaj(self, blad):
        self.kolejka.clear()
        self._baz = None
        self.stan, self.blad = pr.ZATRZYMANY, blad
        self._odpowiedz(pr.NR_SAMORZUTNY)

    # --- polecenia
    def _polecenie(self, typ, nr, d):
        if typ == pr.PORCJE:
            porcje = pr.porcje_z_danych(d)
            if self.stan == pr.ZATRZYMANY:
                pass                                             # blad zostaje, porcje przepadaja
            elif not self.wlaczone:
                self.blad = pr.B_WYLACZONE
            elif len(porcje) > pr.KOLEJKA - len(self.kolejka):
                self.blad = pr.B_KOLEJKA
            else:
                self.kolejka.extend(porcje)
                self.blad = pr.BRAK
                if self.stan == pr.JALOWY:
                    self.stan = pr.RUCH
        elif typ == pr.STAN:
            pass
        elif typ == pr.STOP:
            self.kolejka.clear()
            self._baz = None
            if self.stan != pr.ZATRZYMANY:
                self.stan = pr.JALOWY
        elif typ == pr.WLACZ:
            self.wlaczone = bool(d[0])
        elif typ == pr.BAZUJ:
            os, szybki, wolny = struct.unpack("<Bii", d)
            if self.stan != pr.JALOWY or not self.wlaczone or os > 2:
                self.blad = pr.B_WYLACZONE if not self.wlaczone else pr.B_RAMKA
            else:
                self.stan, self._baz = pr.BAZOWANIE, [os, szybki, wolny, 0]
        elif typ == pr.POZYCJA:
            nowe, stare = struct.unpack("<iii", d), self.kroki()
            self.krancowki_na = [na + n - s for na, n, s in zip(self.krancowki_na, nowe, stare)]   # krancowka stoi w miejscu
            self.licznik = [k * KROK + LICZNIK_START for k in nowe]
        elif typ == pr.WYJSCIE:
            if d[0] == 0:
                self.hv = bool(d[1])
        elif typ == pr.KASUJ:
            if not self.stop_awaryjny:
                self.blad = pr.BRAK
                self.niedomiar = False
                if self.stan == pr.ZATRZYMANY:
                    self.stan = pr.JALOWY
        else:
            self.blad = pr.B_RAMKA
        self._odpowiedz(nr)
        if self.blad in (pr.B_KOLEJKA, pr.B_RAMKA, pr.B_WYLACZONE):   # bledy pojedynczego polecenia nie zostaja
            self.blad = pr.BRAK

    # --- zdarzenia z zewnatrz
    def wcisnij_stop(self, tak=True):
        self.stop_awaryjny = tak
        if tak:
            self._zatrzymaj(pr.B_STOP_AWARYJNY)

    # --- czas
    def uplyw(self, sekundy):
        """Wykonuje tyle porcji (albo krokow bazowania), ile miesci sie w podanym czasie."""
        self.czas += sekundy
        for _ in range(int(round(sekundy / DT))):
            self._cisza += DT
            if (self.czuwak is not None and self._cisza > self.czuwak and self.stan in (pr.RUCH, pr.BAZOWANIE)):
                self._zatrzymaj(pr.B_LACZNOSC)                    # Pi zamilklo: nie jedz dalej z kolejki
                continue
            if self.stan == pr.RUCH:
                if not self.kolejka:
                    self.niedomiar = any(self._ostatnia)          # kolejka skonczyla sie w ruchu
                    self.stan = pr.JALOWY
                    continue
                p = self.kolejka.popleft()
                przed = self.kroki()
                for i in range(3):
                    self.licznik[i] += p[i] * TIKI_PORCJI
                self.wykonane += 1
                self._ostatnia = p
                self.slad.append(self.kroki())
                po = self.kroki()
                if any(self._wcisnieta(i, po[i], zapas=50) and (po[i] - przed[i]) * self.krancowki_strona[i] > 0
                       for i in range(3)):
                    self._zatrzymaj(pr.B_KRANCOWKA)               # wjazd gleboko za krancowke w czasie rysowania
            elif self.stan == pr.BAZOWANIE:
                os, szybki, wolny, faza = self._baz
                wcisnieta = self._wcisnieta(os)
                if faza == 0:                                     # szybko do krancowki
                    if wcisnieta:
                        self._baz[3] = 1
                    else:
                        self.licznik[os] += szybki * TIKI_PORCJI
                elif faza == 1:                                   # odjazd
                    if not wcisnieta:
                        self._baz[3] = 2
                    else:
                        self.licznik[os] -= wolny * TIKI_PORCJI
                else:                                             # wolno z powrotem; tu jest zero osi
                    if wcisnieta:
                        self.licznik[os] = LICZNIK_START
                        self.krancowki_na[os] = 0
                        self._baz, self.stan = None, pr.JALOWY
                        self._odpowiedz(pr.NR_SAMORZUTNY)
                    else:
                        self.licznik[os] += wolny * TIKI_PORCJI
