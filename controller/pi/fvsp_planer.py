"""FVSP 3000 - planer ruchu (Raspberry Pi).

Zamienia lamane w milimetrach na porcje dla Pico: profil predkosci z ograniczonym przyspieszeniem,
zwalnianie w naroznikach, probkowanie co porcje i zamiana na przyrosty licznikow krokow.
Bez zaleznosci spoza biblioteki standardowej. Opis porcji: common/fvsp_stale.py.
"""
import math
import sys
from dataclasses import dataclass
from pathlib import Path

_WSPOLNE = Path(__file__).resolve().parent.parent / "common"
if str(_WSPOLNE) not in sys.path:
    sys.path.insert(0, str(_WSPOLNE))
from fvsp_stale import DT, KROK, LICZNIK_START, PRZYROST_MAX, TIKI_PORCJI


@dataclass
class Ustawienia:
    kroki_mm_xy: float = 3200 * 2 / 60.0     # silnik 0,9 st. (400 krokow), podzial 1/16, kolo GT2 30T = 60 mm na obrot
    kroki_mm_z: float = 200 * 16 / 6.0       # podnoszenie pisaka: wartosc robocza, do ustalenia z glowica
    v_rys: float = 20.0                      # mm/s, pisak na papierze (ogranicza wyplyw tuszu)
    v_jazda: float = 150.0                   # mm/s, przejazd z pisakiem w gorze
    a_rys: float = 800.0                     # mm/s2
    a_jazda: float = 1500.0
    odchylenie: float = 0.02                 # mm, dopuszczalne sciecie naroznika; z niego wynika predkosc w narozniku
    v_z: float = 20.0                        # mm/s
    a_z: float = 400.0


def predkosci_w_wierzcholkach(odcinki, v_max, a, odchylenie):
    """Dopuszczalna predkosc w kazdym wierzcholku lamanej (poczatek i koniec = 0).

    odcinki: lista (dlugosc, (ux, uy)). Najpierw limit z kata zalamania, potem przejscie w przod
    i w tyl, zeby dalo sie rozpedzic i wyhamowac na dlugosci odcinkow.
    """
    n = len(odcinki)
    v = [0.0] * (n + 1)
    for i in range(1, n):
        (_, a_u), (_, b_u) = odcinki[i - 1], odcinki[i]
        cos_t = -(a_u[0] * b_u[0] + a_u[1] * b_u[1])          # cos kata miedzy odcinkami (-1 = prosto)
        if cos_t < -0.999999:
            v[i] = v_max
        elif cos_t > 0.999999:
            v[i] = 0.0                                         # zawracanie
        else:
            s = math.sqrt(0.5 * (1.0 - cos_t))
            v[i] = min(v_max, math.sqrt(a * odchylenie * s / (1.0 - s)))
    for i in range(1, n + 1):                                  # rozpedzanie
        v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * a * odcinki[i - 1][0]))
    for i in range(n - 1, -1, -1):                             # hamowanie
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * a * odcinki[i][0]))
    return v


def fazy_odcinka(dl, v0, v1, v_max, a):
    """Trapez predkosci na jednym odcinku: lista (czas, predkosc poczatkowa, przyspieszenie)."""
    vp = min(v_max, math.sqrt((2 * a * dl + v0 * v0 + v1 * v1) / 2))
    vp = max(vp, v0, v1)
    d1, d3 = (vp * vp - v0 * v0) / (2 * a), (vp * vp - v1 * v1) / (2 * a)
    d2 = max(0.0, dl - d1 - d3)
    out = []
    if vp > v0:
        out.append(((vp - v0) / a, v0, a))
    if d2 > 1e-12:
        out.append((d2 / vp, vp, 0.0))
    if vp > v1:
        out.append(((vp - v1) / a, vp, -a))
    return out


class Planer:
    """Pamieta polozenie w jednostkach licznikow Pico i wydaje kolejne porcje (dx, dy, dz)."""

    def __init__(self, ust: Ustawienia = None, start=(0.0, 0.0), z=0.0):
        self.u = ust or Ustawienia()
        self.xy = (float(start[0]), float(start[1]))
        self.z = float(z)
        self._lic = [self._jedn(start[0], self.u.kroki_mm_xy), self._jedn(start[1], self.u.kroki_mm_xy),
                     self._jedn(z, self.u.kroki_mm_z)]

    @staticmethod
    def _jedn(mm, kroki_mm):
        return round(mm * kroki_mm * KROK) + LICZNIK_START

    def kroki(self):
        """Polozenie w pelnych krokach, tak jak policzy je Pico."""
        return tuple(l // KROK for l in self._lic)

    def _porcja(self, cel):
        d = []
        for i, c in enumerate(cel):
            p = round((c - self._lic[i]) / TIKI_PORCJI)
            if abs(p) > PRZYROST_MAX:
                raise ValueError("predkosc poza zakresem Pico (ponad pol kroku na tik)")
            self._lic[i] += p * TIKI_PORCJI
            d.append(p)
        return tuple(d)

    def ruch(self, punkty, v_max=None, a=None):
        """Jedzie po lamanej od biezacego polozenia przez podane punkty; zatrzymuje sie na koncu. Generator porcji."""
        u = self.u
        v_max, a = v_max or u.v_rys, a or u.a_rys
        pts, odc = [self.xy], []
        for p in punkty:
            dx, dy = p[0] - pts[-1][0], p[1] - pts[-1][1]
            dl = math.hypot(dx, dy)
            if dl < 1e-6:
                continue
            odc.append((dl, (dx / dl, dy / dl)))
            pts.append((float(p[0]), float(p[1])))
        if not odc:
            return
        vw = predkosci_w_wierzcholkach(odc, v_max, a, u.odchylenie)
        fazy = []                                              # (czas, v0, przysp, nr odcinka, droga na poczatku fazy)
        for i, (dl, _) in enumerate(odc):
            s = 0.0
            for czas, v0, acc in fazy_odcinka(dl, vw[i], vw[i + 1], v_max, a):
                fazy.append((czas, v0, acc, i, s))
                s += v0 * czas + 0.5 * acc * czas * czas
        t_calk = sum(f[0] for f in fazy)
        n = max(1, math.ceil(t_calk / DT - 1e-9))
        k, t0 = 0, 0.0                                         # biezaca faza i czas jej poczatku
        zl = self._lic[2]
        for j in range(1, n + 1):
            t = j * DT
            if j == n or t >= t_calk:
                x, y = pts[-1]
            else:
                while t > t0 + fazy[k][0] and k < len(fazy) - 1:
                    t0 += fazy[k][0]
                    k += 1
                czas, v0, acc, i, s0 = fazy[k]
                tau = min(t - t0, czas)
                s = min(s0 + v0 * tau + 0.5 * acc * tau * tau, odc[i][0])
                x, y = pts[i][0] + odc[i][1][0] * s, pts[i][1] + odc[i][1][1] * s
            yield self._porcja((self._jedn(x, u.kroki_mm_xy), self._jedn(y, u.kroki_mm_xy), zl))
        self.xy = pts[-1]

    def os_z(self, cel, v=None, a=None):
        """Przesuwa os podnoszenia na wysokosc cel [mm]. Generator porcji."""
        u = self.u
        v, a = v or u.v_z, a or u.a_z
        dl = abs(cel - self.z)
        if dl < 1e-6:
            return
        kier = 1.0 if cel > self.z else -1.0
        fazy = fazy_odcinka(dl, 0.0, 0.0, v, a)
        t_calk = sum(f[0] for f in fazy)
        n = max(1, math.ceil(t_calk / DT - 1e-9))
        k, t0, s0 = 0, 0.0, 0.0
        for j in range(1, n + 1):
            t = j * DT
            if j == n or t >= t_calk:
                s = dl
            else:
                while t > t0 + fazy[k][0] and k < len(fazy) - 1:
                    czas, v0, acc = fazy[k]
                    s0 += v0 * czas + 0.5 * acc * czas * czas
                    t0 += czas
                    k += 1
                czas, v0, acc = fazy[k]
                tau = min(t - t0, czas)
                s = min(s0 + v0 * tau + 0.5 * acc * tau * tau, dl)
            yield self._porcja((self._lic[0], self._lic[1], self._jedn(self.z + kier * s, u.kroki_mm_z)))
        self.z = float(cel)

    def postoj(self, sekundy):
        """Porcje bez ruchu (np. czekanie, az tusz ruszy)."""
        for _ in range(max(0, round(sekundy / DT))):
            yield (0, 0, 0)

    def koniec(self):
        """Jedna porcja bez ruchu. Usluga dopisuje ja na koncu kazdego ciagu, ktory celowo sie konczy:
        Pico uznaje oproznienie kolejki po porcji z ruchem za niedomiar (Pi nie nadazylo z dosylaniem)."""
        yield (0, 0, 0)
