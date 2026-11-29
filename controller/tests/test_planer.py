"""Testy planera ruchu. Uruchomienie: python test_planer.py"""
import math
import sys
import time
from pathlib import Path

TU = Path(__file__).resolve().parent
for d in ("common", "pi"):
    sys.path.insert(0, str(TU.parent / d))
from fvsp_stale import DT, KROK, LICZNIK_START, TIKI_PORCJI
import fvsp_planer as pl

SPMM = pl.Ustawienia().kroki_mm_xy


def odtworz(porcje, start=(0.0, 0.0), spmm=SPMM):
    """Model Pico: sumuje przyrosty; zwraca polozenia [mm] na koncu kazdej porcji."""
    lx, ly = round(start[0] * spmm * KROK) + LICZNIK_START, round(start[1] * spmm * KROK) + LICZNIK_START
    out = []
    for dx, dy, _ in porcje:
        lx += dx * TIKI_PORCJI
        ly += dy * TIKI_PORCJI
        out.append(((lx - LICZNIK_START) / KROK / spmm, (ly - LICZNIK_START) / KROK / spmm))
    return out


def predkosci(poz, start):
    p = [start] + poz
    return [math.dist(a, b) / DT for a, b in zip(p, p[1:])]


def od_lamanej(p, lam):
    best = 1e9
    for a, b in zip(lam, lam[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.dist(p, (a[0] + t * dx, a[1] + t * dy)))
    return best


def test_prosta():
    p = pl.Planer()
    porcje = list(p.ruch([(100.0, 0.0)], 20.0, 800.0))
    poz = odtworz(porcje)
    v = predkosci(poz, (0, 0))
    assert abs(poz[-1][0] - 100.0) < 1 / SPMM and abs(poz[-1][1]) < 1e-9
    assert p.kroki()[0] == round(100 * SPMM) and p.kroki()[1] == 0
    assert max(v) <= 20.0 * 1.001
    oczekiwany = 100 / 20 + 20 / 800                           # droga / predkosc + czas rozpedzania
    assert abs(len(porcje) * DT - oczekiwany) <= 2 * DT, (len(porcje) * DT, oczekiwany)
    przysp = max(abs(b - a) / DT for a, b in zip([0.0] + v, v + [0.0]))
    assert przysp <= 800.0 * 1.02, przysp


def test_naroznik():
    lam = [(0.0, 0.0), (30.0, 0.0), (30.0, 30.0)]
    p = pl.Planer()
    poz = odtworz(list(p.ruch(lam[1:], 20.0, 800.0)))
    v = predkosci(poz, (0, 0))
    i = min(range(len(poz)), key=lambda k: math.dist(poz[k], (30.0, 0.0)))
    s = math.sqrt(0.5)
    v_naroznik = math.sqrt(800 * 0.02 * s / (1 - s))
    assert min(v[i - 1:i + 2]) <= v_naroznik * 1.05, (v[i - 1:i + 2], v_naroznik)
    assert max(v) <= 20.0 * 1.001 and max(v) > 19.9
    odch = max(od_lamanej(q, lam) for q in poz)
    assert odch <= 0.02, odch                                  # sciecie naroznika przez probkowanie
    assert math.dist(poz[-1], (30.0, 30.0)) < 1 / SPMM


def test_okrag():
    r = 20.0
    lam = [(r * math.cos(k * 0.02), r * math.sin(k * 0.02)) for k in range(0, 315)]      # odcinki 0,4 mm
    p = pl.Planer(start=lam[0])
    poz = odtworz(list(p.ruch(lam[1:], 20.0, 800.0)), lam[0])
    v = predkosci(poz, lam[0])
    srodek = v[len(v) // 4: 3 * len(v) // 4]
    assert min(srodek) > 19.5, min(srodek)                     # gladka krzywa nie zwalnia
    assert max(abs(math.hypot(*q) - r) for q in poz) <= 0.01


def test_zawracanie():
    p = pl.Planer()
    poz = odtworz(list(p.ruch([(20.0, 0.0), (0.0, 0.0)], 20.0, 800.0)))
    v = predkosci(poz, (0, 0))
    i = max(range(len(poz)), key=lambda k: poz[k][0])
    assert abs(poz[i][0] - 20.0) < 0.01 and min(v[i - 1:i + 2]) < 2.0
    assert math.dist(poz[-1], (0, 0)) < 1 / SPMM


def test_ciaglosc_i_dokladnosc():
    p = pl.Planer()
    cel = [(12.345, 7.891), (250.004, 199.996), (0.333, 410.0), (584.0, 0.007)]
    for c in cel:
        for _ in p.ruch([c], 150.0, 1500.0):
            pass
        kx, ky, _ = p.kroki()
        assert abs(kx - c[0] * SPMM) <= 1.0 and abs(ky - c[1] * SPMM) <= 1.0, (c, kx, ky)   # blad sie nie sumuje


def test_os_z_i_postoj():
    p = pl.Planer()
    porcje = list(p.os_z(3.0)) + list(p.postoj(0.1)) + list(p.os_z(0.0))
    assert all(dx == 0 and dy == 0 for dx, dy, _ in porcje)
    assert p.kroki()[2] == 0 and sum(dz for _, _, dz in porcje) == 0
    assert sum(1 for q in porcje if q == (0, 0, 0)) >= 50


def test_zakres_predkosci():
    p = pl.Planer(pl.Ustawienia(kroki_mm_xy=1000.0))
    try:
        list(p.ruch([(100.0, 0.0)], 150.0, 1500.0))            # 150 000 krokow/s to ponad pol kroku na tik
    except ValueError:
        return
    raise AssertionError("brak bledu przy za duzej predkosci")


def test_wydajnosc():
    p = pl.Planer()
    lam = [(5 + 0.4 * k, 5 + 3 * math.sin(k / 10)) for k in range(2000)]
    t = time.perf_counter()
    n = sum(1 for _ in p.ruch(lam, 20.0, 800.0))
    na_s = n / (time.perf_counter() - t)
    print(f"      {n} porcji, {na_s:.0f} porcji/s (potrzeba {1 / DT:.0f})")
    assert na_s > 20 / DT


def test_zadanie_na_porcje():
    import tempfile
    import fvsp_format as ff
    import fvsp_kreslenie as kr
    z = ff.Zadanie(arkusz=(594, 420), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (60, 10)], [(60, 20), (10, 20), (10, 60)]]),
                                              ff.Pisak(5, 0.13, lamane=[[(300, 200), (310, 210)]])])
    m = kr.Maszyna(arkusz_x0=43.0, arkusz_y_gora=516.0)
    zd = list(kr.porcje_zadania(z, m))
    assert [w for r, w in zd if r == "pisak"] == [2, 5] and [w for r, w in zd if r == "sciezka"] == [1, 2, 3]
    porcje = [w for r, w in zd if r == "porcja"]
    lx = sum(p[0] for p in porcje) * TIKI_PORCJI / KROK / SPMM
    ly = sum(p[1] for p in porcje) * TIKI_PORCJI / KROK / SPMM
    assert abs(lx - (43.0 + 310)) < 0.02 and abs(ly - (516.0 - 210)) < 0.02      # koniec w ostatnim punkcie, w ukladzie maszyny
    assert sum(p[2] for p in porcje) == 0                                        # pisak wrocil do gory
    czas = kr.czas_zadania(z, m)
    assert 8.0 < czas < 20.0, czas
    plik = Path(tempfile.gettempdir()) / "fvsp_test" / "okno.fvsp"              # zapisuje go test programu na planie gitary
    if plik.exists():
        duze = ff.wczytaj(plik)
        t = time.perf_counter()
        czas = kr.czas_zadania(duze)
        print(f"      plan gitary: {duze.sciezek} sciezek, kreslenie {czas / 60:.0f} min (bez zmian pisaka), "
              f"planowanie {time.perf_counter() - t:.1f} s")


if __name__ == "__main__":
    for nazwa, f in sorted(globals().items()):
        if nazwa.startswith("test_"):
            f()
            print("OK  ", nazwa)
