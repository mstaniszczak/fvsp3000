"""FVSP 3000 - zamiana zadania (.fvsp) na ciag porcji dla Pico.

Uklad arkusza (poczatek w lewym gornym rogu, Y w dol) jest tu przeliczany na uklad maszyny
(X w prawo, Y od operatora w tyl): gora arkusza lezy przy tylnej krawedzi stolu, wiec operator
widzi rysunek normalnie. Zmiana pisaka jest na razie tylko zdarzeniem - jej ruchy zaleza od glowicy
i magazynku, ktorych jeszcze nie ma.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

_TU = Path(__file__).resolve().parent
for _d in (_TU, _TU.parent / "common"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
from fvsp_planer import Planer, Ustawienia
from fvsp_stale import DT


@dataclass
class Maszyna:
    """Polozenie arkusza w ukladzie maszyny [mm]. Zero maszyny ustala bazowanie; wartosci do kalibracji."""
    arkusz_x0: float = 0.0        # X lewej krawedzi arkusza
    arkusz_y_gora: float = 420.0  # Y gornej (tylnej) krawedzi arkusza
    z_gora: float = 3.0           # wysokosc pisaka przy przejazdach
    z_dol: float = 0.0            # pisak na papierze
    postoj_po_opuszczeniu: float = 0.05   # s, zanim pisak ruszy (tusz musi dotknac papieru)
    # Pole ruchu maszyny [mm]: poza nie pisak nie wyjedzie w zadnym zadaniu. Wartosci robocze - zmierzyc
    # po zlozeniu mechaniki (zasieg wozkow minus zapas) i wpisac razem z polozeniem arkusza.
    x_min: float = 0.0
    x_max: float = 594.0
    y_min: float = 0.0
    y_max: float = 420.0
    z_min: float = 0.0
    z_max: float = 6.0            # krancowka Z jest u gory skoku

    def sprawdz(self):
        """Podnosi ValueError, gdy ustawienia maszyny sa sprzeczne."""
        if not (self.x_min < self.x_max and self.y_min < self.y_max):
            raise ValueError("pole ruchu maszyny jest puste")
        if not (self.z_min <= self.z_dol < self.z_gora <= self.z_max):
            raise ValueError("wysokosci pisaka musza spelniac z_min <= z_dol < z_gora <= z_max")

    def punkt(self, x, y):
        return (self.arkusz_x0 + x, self.arkusz_y_gora - y)


class BladPola(ValueError):
    """Zadanie wychodzi poza pole ruchu maszyny."""


def sprawdz_pole(zadanie, maszyna: Maszyna, tolerancja=0.011):
    """Sprawdza cala trajektorie zadania wzgledem pola ruchu maszyny; podnosi BladPola z pierwszym zlym punktem."""
    m = maszyna
    for pisak in zadanie.pisaki:
        for i, lam in enumerate(pisak.lamane, 1):
            for x, y in lam:
                mx, my = m.punkt(x, y)
                if not (m.x_min - tolerancja <= mx <= m.x_max + tolerancja
                        and m.y_min - tolerancja <= my <= m.y_max + tolerancja):
                    raise BladPola(
                        f"zadanie nie miesci sie w polu maszyny: gniazdo {pisak.gniazdo}, lamana {i}, punkt arkusza "
                        f"({x:g}, {y:g}) mm wypada w ({mx:.1f}, {my:.1f}) mm, a pole to X {m.x_min:g}..{m.x_max:g}, "
                        f"Y {m.y_min:g}..{m.y_max:g} mm")


def porcje_zadania(zadanie, maszyna: Maszyna = None, ust: Ustawienia = None, planer: Planer = None):
    """Generator: ("pisak", nr_gniazda), ("sciezka", nr) albo ("porcja", (dx, dy, dz)).

    Pisak jest w gorze na poczatku i na koncu. Zdarzenie "sciezka" pojawia sie przed kazda lamana
    (do liczenia postepu).
    """
    m = maszyna or Maszyna()
    ust = ust or Ustawienia()
    pl = planer or Planer(ust, z=m.z_gora)
    nr = 0
    for pisak in zadanie.pisaki:
        yield ("pisak", pisak.gniazdo)
        for lam in pisak.lamane:
            nr += 1
            yield ("sciezka", nr)
            pts = [m.punkt(x, y) for x, y in lam]
            for p in pl.ruch([pts[0]], ust.v_jazda, ust.a_jazda):
                yield ("porcja", p)
            for p in pl.os_z(m.z_dol):
                yield ("porcja", p)
            for p in pl.postoj(m.postoj_po_opuszczeniu):
                yield ("porcja", p)
            for p in pl.ruch(pts[1:], ust.v_rys, ust.a_rys):
                yield ("porcja", p)
            for p in pl.os_z(m.z_gora):
                yield ("porcja", p)
    for p in pl.koniec():
        yield ("porcja", p)


def czas_zadania(zadanie, maszyna: Maszyna = None, ust: Ustawienia = None):
    """Czas kreslenia [s] bez zmian pisaka, policzony tym samym planerem, ktory bedzie rysowal."""
    return sum(1 for rodzaj, _ in porcje_zadania(zadanie, maszyna, ust) if rodzaj == "porcja") * DT
