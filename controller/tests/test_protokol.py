"""Testy protokolu Pi-Pico i symulatora Pico. Uruchomienie: python test_protokol.py"""
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
for d in ("common", "pi"):
    sys.path.insert(0, str(TU.parent / d))
sys.path.insert(0, str(TU))
import fvsp_protokol as pr
import fvsp_planer as pl
from fvsp_pico import BladPico, Pico
from fvsp_stale import DT
from symulator_pico import SymulatorPico

SPMM = pl.Ustawienia().kroki_mm_xy


def para(**kw):
    sym = SymulatorPico(**kw)
    return sym, Pico(sym, czekaj=lambda s: None)


def test_crc_i_ramka():
    assert pr.crc16(b"123456789") == 0x29B1                      # wartosc wzorcowa CRC-16/CCITT-FALSE
    r = pr.ramka(pr.PORCJE, 7, pr.dane_porcji([(1, -2, 3), (2 ** 31 - 1, -2 ** 31, 0)]))
    d = pr.Dekoder()
    (typ, nr, dane), = d.podaj(r)
    assert (typ, nr) == (pr.PORCJE, 7) and pr.porcje_z_danych(dane) == [(1, -2, 3), (2 ** 31 - 1, -2 ** 31, 0)]
    assert pr.PORCJI_W_RAMCE == 20


def test_smieci_i_uszkodzenia():
    d = pr.Dekoder()
    dobra = pr.ramka(pr.STAN, 1)
    zla = bytearray(pr.ramka(pr.WLACZ, 2, b"\x01"))
    zla[2] ^= 0x40                                               # przeklamany bajt
    strumien = b"\x13smieci\xa5\x00" + dobra + bytes(zla) + pr.ramka(pr.STOP, 3)
    wynik = []
    for i in range(0, len(strumien), 3):                         # bajty przychodza po kawalku
        wynik += d.podaj(strumien[i:i + 3])
    assert [(t, n) for t, n, _ in wynik] == [(pr.STAN, 1), (pr.STOP, 3)] and d.odrzucone == 2
    # smieci bez zera przed dobra ramka psuja tylko ja jedna; nastepna przechodzi
    assert d.podaj(b"abc" + pr.ramka(pr.STAN, 4) + pr.ramka(pr.STAN, 5)) == [(pr.STAN, 5, b"")]


def test_cobs():
    for dane in (b"", b"\x00", b"\x00\x00", b"abc", b"a\x00b", bytes(range(256)) * 2, b"\x01" * 254, b"\x01" * 255 + b"\x00"):
        k = pr.cobs(dane)
        assert 0 not in k and pr.cobs_odkoduj(k) == dane, dane[:8]
    assert pr.cobs_odkoduj(b"\x05ab") is None


def test_stan_tam_i_z_powrotem():
    s = pr.Stan(pr.RUCH, pr.F_WLACZONE | pr.F_KR_Z, pr.B_KOLEJKA, 17, 2 ** 32 + 5, -3, 40000, 12)
    w = pr.Stan.z_danych(s.dane())
    assert (w.stan, w.flagi, w.blad, w.wolne, w.wykonane, w.x, w.y, w.z) == (pr.RUCH, s.flagi, pr.B_KOLEJKA, 17, 5, -3, 40000, 12)
    assert "kolejka pelna" in w.opis


def test_ruch_przez_symulator():
    sym, pico = para(start_kroki=(1000, 1000, 100))
    assert pico.odswiez().stan == pr.JALOWY and pico.stan.wolne == pr.KOLEJKA
    try:
        pico.wyslij_porcje([(1, 1, 0)])
    except BladPico as e:
        assert "wylaczone" in str(e)
    else:
        raise AssertionError("porcje przyjete przy wylaczonych silnikach")
    pico.wlacz()
    start = (1000 / SPMM, 1000 / SPMM)
    planer = pl.Planer(start=start, z=100 / pl.Ustawienia().kroki_mm_z)
    porcje = list(planer.ruch([(60.0, 25.0), (60.0, 80.0)], 150.0, 1500.0)) + list(planer.koniec())
    wyslane = 0
    while wyslane < len(porcje) or pico.stan.stan == pr.RUCH:    # dosylanie w miare zwalniania kolejki
        wyslane += pico.wyslij_porcje(porcje[wyslane:wyslane + 300])
        sym.uplyw(0.1)
        pico.odswiez()
    assert pico.stan.stan == pr.JALOWY and pico.stan.wykonane == len(porcje)
    assert (pico.stan.x, pico.stan.y, pico.stan.z) == planer.kroki() == sym.kroki()
    assert abs(pico.stan.x - 60 * SPMM) <= 1 and abs(pico.stan.y - 80 * SPMM) <= 1
    assert not pico.stan.flagi & pr.F_NIEDOMIAR                  # ruch konczy sie postojem, to nie niedomiar


def test_kolejka_pelna_i_niedomiar():
    sym, pico = para(start_kroki=(1000, 1000, 100), czuwak=None)     # tu czas skacze bez rozmowy z Pico
    pico.wlacz()
    duzo = [(1000, 0, 0)] * (pr.KOLEJKA + 100)
    n = pico.wyslij_porcje(duzo)
    assert n == pr.KOLEJKA and pico.stan.wolne == 0
    s = pico.polecenie(pr.PORCJE, pr.dane_porcji([(1, 0, 0)]))
    assert s.blad == pr.B_KOLEJKA
    sym.uplyw(pr.KOLEJKA * DT + 0.1)
    assert pico.odswiez().flagi & pr.F_NIEDOMIAR and pico.stan.stan == pr.JALOWY and pico.stan.wolne == pr.KOLEJKA


def test_stop_i_stop_awaryjny():
    sym, pico = para(start_kroki=(1000, 1000, 100))
    pico.wlacz()
    pico.wyslij_porcje([(1000, 0, 0)] * 500)
    sym.uplyw(0.2)
    assert pico.stop().stan == pr.JALOWY and pico.stan.wolne == pr.KOLEJKA and pico.stan.wykonane == 100
    pico.wyslij_porcje([(1000, 0, 0)] * 500)
    sym.wcisnij_stop()
    pico.odswiez()
    assert pico.stan.stan == pr.ZATRZYMANY and pico.stan.blad == pr.B_STOP_AWARYJNY and pico.stan.flagi & pr.F_STOP
    assert pico.zdarzenia and pico.zdarzenia[-1].blad == pr.B_STOP_AWARYJNY
    assert pico.kasuj_blad().stan == pr.ZATRZYMANY               # nie da sie skasowac, poki przycisk jest wcisniety
    sym.wcisnij_stop(False)
    assert pico.kasuj_blad().stan == pr.JALOWY and pico.stan.blad == pr.BRAK


def test_bazowanie_i_wyjscie():
    sym, pico = para(start_kroki=(5000, 800, 300))
    pico.wlacz()
    for os in (0, 1, 2):
        znak = 1 if os == 2 else -1                              # krancowka Z jest u gory skoku
        szybki = znak * round(30 * SPMM * pl.KROK / 100_000)     # 30 mm/s w strone krancowki
        assert pico.bazuj(os, szybki, szybki // 6).stan == pr.BAZOWANIE
        for _ in range(400):
            sym.uplyw(0.05)
            if pico.odswiez().stan != pr.BAZOWANIE:
                break
        assert pico.stan.stan == pr.JALOWY and (pico.stan.x, pico.stan.y, pico.stan.z)[os] == 0
    assert pico.stan.flagi & (pr.F_KR_X | pr.F_KR_Y1 | pr.F_KR_Y2 | pr.F_KR_Z)
    assert pico.wyjscie(0, True).flagi & pr.F_HV and not pico.wyjscie(0, False).flagi & pr.F_HV
    pico.ustaw_pozycje(10, 20, 30)
    assert (pico.odswiez().x, pico.stan.y, pico.stan.z) == (10, 20, 30)


def test_brak_odpowiedzi():
    class Gluche:
        def write(self, d):
            pass

        def read(self):
            return b""
    try:
        Pico(Gluche(), czas_odpowiedzi=0.05).odswiez()
    except BladPico as e:
        assert "nie odpowiada" in str(e)
    else:
        raise AssertionError("brak wyjatku")


def test_czuwak_zatrzymuje_po_utracie_lacznosci():
    sym, pico = para(start_kroki=(1000, 1000, 100))
    pico.wlacz()
    assert pico.wyslij_porcje([(1000, 0, 0)] * 600) == 600
    for _ in range(8):                                             # rozmowa trwa: czuwak milczy
        sym.uplyw(0.05)
        assert pico.odswiez().stan == pr.RUCH
    sym.uplyw(pr.CZUWAK_S + 0.05)                                  # cisza dluzsza niz czuwak
    s = pico.odswiez()
    assert s.stan == pr.ZATRZYMANY and s.blad == pr.B_LACZNOSC and s.wolne == pr.KOLEJKA     # kolejka wyrzucona
    k = sym.kroki()
    sym.uplyw(1.0)
    assert sym.kroki() == k
    assert pico.kasuj_blad().stan == pr.JALOWY
    sym.uplyw(5.0)                                                 # w spoczynku czuwak nie zglasza bledu
    assert pico.odswiez().stan == pr.JALOWY and not pico.stan.blad


if __name__ == "__main__":
    for nazwa, f in sorted(globals().items()):
        if nazwa.startswith("test_"):
            f()
            print("OK  ", nazwa)
