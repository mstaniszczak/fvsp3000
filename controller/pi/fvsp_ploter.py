"""FVSP 3000 - serce uslugi na Raspberry Pi: rysowanie zadania przez Pico.

Klasa Ploter nie wie nic o sieci ani o wyswietlaczu. Udostepnia polecenia (bazuj, zaladuj, start, pauza,
wznow, przerwij, potwierdz_pisak, kasuj_blad) i migawke stanu (stan()), z ktorej korzystaja strona WWW
i wyswietlacz. Cala praca dzieje sie w krok(): usluga wola go w petli co kilkadziesiat milisekund,
testy wolaja go recznie razem z uplywem czasu symulatora.

Zmiana pisaka: poki nie ma magazynku, ploter staje z pisakiem w gorze i czeka na potwierdzenie,
ze zalozono wlasciwy pisak (tryb reczny).
"""
import sys
import threading
from collections import deque
from dataclasses import dataclass, field, replace
from pathlib import Path

_TU = Path(__file__).resolve().parent
for _d in (_TU, _TU.parent / "common"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import fvsp_protokol as pr
from fvsp_kreslenie import Maszyna, porcje_zadania, sprawdz_pole
from fvsp_pico import BladPico
from fvsp_planer import Planer, Ustawienia
from fvsp_stale import DT, KROK, LICZNIK_START, TICK_HZ

# stany plotera
NIEZBAZOWANY, BAZOWANIE, GOTOWY, RYSUJE, PAUZA, ZMIANA_PISAKA, BLAD = (
    "niezbazowany", "bazowanie", "gotowy", "rysuje", "pauza", "zmiana_pisaka", "blad")


@dataclass
class Bazowanie:
    """Jak bazowac osie. Kolejnosc: najpierw pisak do gory (krancowka Z jest u gory skoku), potem X i Y."""
    kolejnosc: tuple = (2, 0, 1)
    kierunek: dict = field(default_factory=lambda: {0: -1, 1: -1, 2: 1})       # znak ruchu do krancowki
    v_szybko: float = 30.0            # mm/s
    v_wolno: float = 5.0
    # wspolrzedna [mm] w punkcie krancowki; Z rozne od wysokosci kreslenia, zeby "zbazowany" nie znaczylo "na papierze"
    pozycja: dict = field(default_factory=lambda: {0: 0.0, 1: 0.0, 2: 6.0})


# Granice, do ktorych ploter przycina ustawienia ruchu przyslane w naglowku zadania (klucze jak w fvsp_format.RUCH).
# Wartosci robocze; wlasciwe wyjda przy uruchamianiu maszyny.
GRANICE_RUCHU = {"v_rys": (1.0, 100.0), "v_jazda": (5.0, 300.0), "a_rys": (50.0, 3000.0), "a_jazda": (50.0, 5000.0),
                 "odchylenie": (0.002, 0.5), "postoj": (0.0, 2.0)}


class Ploter:
    ZAPAS = 600                       # tyle porcji (1,2 s) wyprzedzenia: w kolejce Pico i w buforze razem

    def __init__(self, pico, maszyna: Maszyna = None, ust: Ustawienia = None, bazowanie: Bazowanie = None):
        self.pico = pico
        self.m = maszyna or Maszyna()
        self.ust = ust or Ustawienia()
        self.baz = bazowanie or Bazowanie()
        self.m.sprawdz()
        if not (self.m.x_min <= self.baz.pozycja[0] <= self.m.x_max and self.m.y_min <= self.baz.pozycja[1] <= self.m.y_max
                and self.m.z_gora <= self.baz.pozycja[2] <= self.m.z_max):
            raise ValueError("punkt bazowania lezy poza polem ruchu maszyny (Z: nie nizej niz wysokosc przejazdow)")
        self.blokada = threading.RLock()
        self.stan_p = NIEZBAZOWANY
        self.komunikat = ""
        self.zadanie = None
        self.planer = None
        self._autostart = False       # zadanie przyszlo z prosba o start: ruszy samo, gdy skonczy sie bazowanie
        self.granice = dict(GRANICE_RUCHU)
        self._czysc_bieg()

    # ------------------------------------------------------------ pomocnicze
    def _czysc_bieg(self):
        self._zdarzenia = None        # generator porcje_zadania
        self._bufor = deque()         # porcje czekajace na wyslanie
        self._znaczniki = deque()     # (numer wyslanej porcji, numer sciezki)
        self._wyslane = 0
        self._baza_wykonanych = 0
        self._koniec_strumienia = False
        self._chce_pauzy = False
        self._czeka_na = None         # po oproznieniu kolejki przejdz do tego stanu
        self._odloz = None            # sciezka, przed ktora stanela pauza (nie moze przejsc do nastepnego biegu)
        self.pisak = None             # gniazdo biezacego pisaka
        self.pisak_do_zalozenia = None
        self.sciezka = 0
        self._baz_kolejka = []

    def _kroki_mm(self, os):
        return self.ust.kroki_mm_z if os == 2 else self.ust.kroki_mm_xy

    def _przyrost(self, os, v_mm_s):
        return round(v_mm_s * self._kroki_mm(os) * KROK / TICK_HZ)

    def _wykonane(self):
        return (self.pico.stan.wykonane - self._baza_wykonanych) & 0xFFFFFFFF

    def _synchronizuj(self):
        """Po zatrzymaniu: planer przyjmuje polozenie Pico, a Pico zeruje ulamki krokow."""
        s = self.pico.odswiez()
        self.pico.ustaw_pozycje(s.x, s.y, s.z)
        self.planer = Planer(self.ust, start=(s.x / self.ust.kroki_mm_xy, s.y / self.ust.kroki_mm_xy),
                             z=s.z / self.ust.kroki_mm_z)
        self.planer._lic = [k * KROK + LICZNIK_START for k in (s.x, s.y, s.z)]

    def ruch_zadania(self):
        """Ustawienia ruchu dla zaladowanego zadania: wlasne plotera, nadpisane profilem z zadania i przyciete do granic."""
        r = {"v_rys": self.ust.v_rys, "v_jazda": self.ust.v_jazda, "a_rys": self.ust.a_rys, "a_jazda": self.ust.a_jazda,
             "odchylenie": self.ust.odchylenie, "postoj": self.m.postoj_po_opuszczeniu}
        z = self.zadanie.ruch if self.zadanie else {}
        for k, (lo, hi) in self.granice.items():
            if k in z:
                r[k] = min(hi, max(lo, float(z[k])))
        r["profil"] = str(z.get("profil", "")) if z else ""
        return r

    def _blad(self, tekst):
        """Zatrzymuje wszystko i przechodzi w stan bledu; wyjscie tylko przez kasuj_blad() i ponowne bazowanie."""
        self._autostart = False
        self.stan_p, self.komunikat = BLAD, tekst             # najpierw stan: ma byc widoczny, nawet gdy STOP nie dojdzie
        try:
            self.pico.stop()                                  # nic nie moze dalej jechac z kolejki
        except Exception:                                     # lacze moze juz nie istniec; wtedy zatrzymuje czuwak Pico
            pass

    def awaria(self, tekst):
        """Dla petli uslugi: nieprzewidziany wyjatek tez konczy sie zatrzymaniem i stanem bledu."""
        with self.blokada:
            self._blad(tekst)
            self._czysc_bieg()

    # ------------------------------------------------------------ polecenia
    def bazuj(self):
        with self.blokada:
            if self.stan_p in (RYSUJE, PAUZA, ZMIANA_PISAKA, BAZOWANIE):
                raise RuntimeError("nie mozna bazowac w czasie pracy")
            self.pico.kasuj_blad()
            self.pico.wlacz(True)
            self._czysc_bieg()
            self._baz_kolejka = list(self.baz.kolejnosc)
            self.stan_p, self.komunikat = BAZOWANIE, ""
            self._baz_nastepna()

    def _baz_nastepna(self):
        if not self._baz_kolejka:
            poz = self.baz.pozycja
            self.pico.ustaw_pozycje(*(round(poz[os] * self._kroki_mm(os)) for os in (0, 1, 2)))
            self._synchronizuj()
            self._bufor.extend(self.planer.os_z(self.m.z_gora))      # po bazowaniu pisak do gory
            self._bufor.extend(self.planer.koniec())
            self._czeka_na = GOTOWY
            return
        os = self._baz_kolejka.pop(0)
        k = self.baz.kierunek[os]
        s = self.pico.bazuj(os, k * self._przyrost(os, self.baz.v_szybko), k * self._przyrost(os, self.baz.v_wolno))
        if s.stan != pr.BAZOWANIE:
            self._blad(f"Pico nie zaczelo bazowania osi {os}: {s.opis}")

    def zaladuj(self, zadanie, start=False):
        """Laduje zadanie. Ze start=True od razu zaczyna rysowac; niezbazowany ploter najpierw sam sie bazuje.
        Zwraca "od_razu", "po_bazowaniu" albo "" (zadanie czeka na Start).
        """
        with self.blokada:
            if self.stan_p in (RYSUJE, PAUZA, ZMIANA_PISAKA):
                raise RuntimeError("trwa rysowanie")
            sprawdz_pole(zadanie, self.m)                     # cala trajektoria w polu ruchu maszyny, inaczej BladPola
            self.zadanie = zadanie
            self.sciezka = 0
            self._autostart = False
            if not start or self.stan_p == BLAD:
                return ""
            if self.stan_p == GOTOWY:
                self.start()
                return "od_razu"
            if self.stan_p == NIEZBAZOWANY:
                self.bazuj()
            self._autostart = True
            return "po_bazowaniu"

    def start(self):
        with self.blokada:
            if self.stan_p != GOTOWY:
                raise RuntimeError("ploter nie jest gotowy" if self.stan_p != NIEZBAZOWANY else "najpierw bazowanie")
            if self.zadanie is None:
                raise RuntimeError("brak zadania")
            sprawdz_pole(self.zadanie, self.m)
            self._czysc_bieg()
            self._autostart = False
            self._baza_wykonanych = self.pico.odswiez().wykonane
            r = self.ruch_zadania()
            ust = replace(self.ust, v_rys=r["v_rys"], v_jazda=r["v_jazda"], a_rys=r["a_rys"], a_jazda=r["a_jazda"],
                          odchylenie=r["odchylenie"])
            self.planer.u = ust                               # planer bierze z ustawien sciecie naroznikow
            self._zdarzenia = porcje_zadania(self.zadanie, replace(self.m, postoj_po_opuszczeniu=r["postoj"]), ust,
                                             self.planer)
            self.stan_p, self.komunikat = RYSUJE, ""

    def pauza(self):
        with self.blokada:
            if self.stan_p == RYSUJE:
                self._chce_pauzy = True                      # stanie po biezacej sciezce, z pisakiem w gorze

    def wznow(self):
        with self.blokada:
            if self.stan_p == PAUZA:
                self.stan_p, self.komunikat = RYSUJE, ""
            self._chce_pauzy = False

    def potwierdz_pisak(self):
        with self.blokada:
            if self.stan_p == ZMIANA_PISAKA:
                self.pisak, self.pisak_do_zalozenia = self.pisak_do_zalozenia, None
                self.stan_p, self.komunikat = RYSUJE, ""

    def przerwij(self):
        """Natychmiast zatrzymuje, podnosi pisak i porzuca zadanie w toku (samo zadanie zostaje zaladowane)."""
        with self.blokada:
            self._autostart = False
            if self.stan_p not in (BAZOWANIE, RYSUJE, PAUZA, ZMIANA_PISAKA):
                return
            try:
                self.pico.stop()
            except BladPico as e:                             # bez lacza: od razu stan bledu, nie czekamy na krok()
                self._blad(f"przerwane, brak lacza z Pico: {e}")
                self._czysc_bieg()
                return
            self._czysc_bieg()
            if self.stan_p == BAZOWANIE:                      # polozenie zostaje nieznane
                self.stan_p, self.komunikat = NIEZBAZOWANY, "bazowanie przerwane"
                return
            self._synchronizuj()
            self._bufor.extend(self.planer.os_z(self.m.z_gora))
            self._bufor.extend(self.planer.koniec())
            self._czeka_na = GOTOWY
            self.stan_p, self.komunikat = RYSUJE, "przerwane"

    def kasuj_blad(self):
        with self.blokada:
            if self.stan_p != BLAD:                           # w czasie pracy w Pico czeka kolejka ruchu
                raise RuntimeError("kasowanie bledu jest mozliwe tylko po zatrzymaniu z bledem")
            s = self.pico.kasuj_blad()
            if s.stan == pr.ZATRZYMANY:
                self.komunikat = "nie mozna skasowac: " + s.opis
                return
            self._czysc_bieg()
            self.stan_p, self.komunikat = NIEZBAZOWANY, "po bledzie wymagane bazowanie"     # polozenie jest niepewne

    # ------------------------------------------------------------ praca
    def krok(self):
        """Jeden obrot petli: stan Pico, dosylanie porcji, przejscia miedzy stanami."""
        with self.blokada:
            try:
                self._krok()
            except BladPico as e:                             # takze blad przy dosylaniu porcji albo bazowaniu
                if self.stan_p != BLAD:
                    self._blad(f"blad komunikacji z Pico: {e}")
            except Exception as e:                            # nic nie moze zostawic stanu "rysuje" bez nadzoru
                self._blad(f"blad wewnetrzny sterownika: {e!r}")

    def _krok(self):
            s = self.pico.odswiez()
            if s.stan == pr.ZATRZYMANY and self.stan_p != BLAD:
                self._blad("Pico zatrzymane: " + s.opis)
                return
            if s.flagi & pr.F_NIEDOMIAR and self.stan_p in (RYSUJE, BAZOWANIE):
                # kolejka oproznila sie w ruchu: silniki stanely bez hamowania, polozenie jest niepewne
                self._blad("niedomiar kolejki Pico: ruch przerwany, wymagane bazowanie")
                return
            if self.stan_p == BAZOWANIE:
                if self._czeka_na is None and s.stan == pr.JALOWY:
                    self._baz_nastepna()
                elif self._czeka_na is not None:
                    self._dosylaj(s)
                return
            if self.stan_p == RYSUJE:
                self._dosylaj(s)
                self._postep()

    def _pobierz(self):
        """Przenosi zdarzenia z generatora do bufora, az nazbiera sie zapas albo trzeba stanac."""
        # zapas liczony razem z tym, co juz czeka w Pico: pauza i zmiana pisaka dzialaja najpozniej po ZAPAS porcjach
        while (self._zdarzenia is not None and self._czeka_na is None
               and self._wyslane - self._wykonane() + len(self._bufor) < self.ZAPAS):
            try:
                rodzaj, w = next(self._zdarzenia)
            except StopIteration:
                self._zdarzenia, self._czeka_na = None, GOTOWY
                break
            if rodzaj == "porcja":
                self._bufor.append(w)
            elif rodzaj == "sciezka":
                if self._chce_pauzy:
                    self._chce_pauzy = False
                    self._odloz = ("sciezka", w)
                    self._bufor.extend(self.planer.koniec())
                    self._czeka_na = PAUZA
                    break
                self._znaczniki.append((self._wyslane + len(self._bufor), w))
            elif rodzaj == "pisak":
                if w != self.pisak:
                    self.pisak_do_zalozenia = w
                    self._bufor.extend(self.planer.koniec())
                    self._czeka_na = ZMIANA_PISAKA
                    break

    def _dosylaj(self, s):
        odlozone = self._odloz
        if odlozone and self._czeka_na is None:                  # sciezka, przed ktora stanela pauza
            self._znaczniki.append((self._wyslane + len(self._bufor), odlozone[1]))
            self._odloz = None
        self._pobierz()
        if self._bufor and s.wolne > 0:
            paczka = [self._bufor[i] for i in range(min(len(self._bufor), s.wolne))]
            n = self.pico.wyslij_porcje(paczka)
            for _ in range(n):
                self._bufor.popleft()
            self._wyslane += n
        elif not self._bufor and self._czeka_na is not None and self.pico.stan.stan == pr.JALOWY \
                and self._wykonane_wszystko():
            cel, self._czeka_na = self._czeka_na, None
            if cel == GOTOWY:
                koniec = self.stan_p == RYSUJE and self.komunikat != "przerwane"
                po_bazowaniu = self.stan_p == BAZOWANIE
                self._zdarzenia = None
                self.stan_p = GOTOWY
                self.komunikat = "zadanie zakonczone" if koniec and self.zadanie else self.komunikat
                self._baza_wykonanych = self.pico.stan.wykonane
                self._wyslane = 0
                if po_bazowaniu and self._autostart and self.zadanie is not None:
                    self.start()                              # zadanie czekalo na koniec bazowania
            elif cel == ZMIANA_PISAKA:
                p = next((x for x in self.zadanie.pisaki if x.gniazdo == self.pisak_do_zalozenia), None)
                opis = f"{p.grubosc:.2f} mm {p.opis}".strip() if p else ""
                self.stan_p, self.komunikat = ZMIANA_PISAKA, f"zaloz pisak z gniazda {self.pisak_do_zalozenia}: {opis}"
            else:
                self.stan_p, self.komunikat = cel, ""

    def _wykonane_wszystko(self):
        return self.stan_p == BAZOWANIE or self._wykonane() >= self._wyslane

    def _postep(self):
        w = self._wykonane()
        while self._znaczniki and self._znaczniki[0][0] <= w:
            self.sciezka = self._znaczniki.popleft()[1]

    # ------------------------------------------------------------ migawka
    def stan(self):
        with self.blokada:
            z, s = self.zadanie, self.pico.stan
            sciezek = z.sciezek if z else 0
            return {
                "stan": self.stan_p, "komunikat": self.komunikat,
                "zadanie": z.nazwa if z else "", "sciezka": self.sciezka, "sciezek": sciezek,
                "postep": (self.sciezka / sciezek) if sciezek else 0.0,
                "pisak": self.pisak, "pisak_do_zalozenia": self.pisak_do_zalozenia,
                "czas_s": round(self._wykonane() * DT, 1) if self.stan_p in (RYSUJE, PAUZA, ZMIANA_PISAKA) else 0.0,
                "czas_szacowany_s": z.czas_s if z else 0.0,
                "ruch": self.ruch_zadania(), "start_po_bazowaniu": self._autostart,
                "x_mm": round(s.x / self.ust.kroki_mm_xy, 2), "y_mm": round(s.y / self.ust.kroki_mm_xy, 2),
                "z_mm": round(s.z / self.ust.kroki_mm_z, 2),
                "pico": {"stan": pr.NAZWY_STANOW.get(s.stan, "?"), "blad": pr.NAZWY_BLEDOW.get(s.blad, ""),
                         "wolne": s.wolne, "niedomiar": bool(s.flagi & pr.F_NIEDOMIAR),
                         "stop_awaryjny": bool(s.flagi & pr.F_STOP)},
            }
