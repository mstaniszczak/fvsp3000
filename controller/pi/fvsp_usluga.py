#!/usr/bin/env python3
"""FVSP 3000 - usluga plotera na Raspberry Pi.

  python fvsp_usluga.py --port-szeregowy /dev/ttyACM0      prawdziwe Pico (wymaga: pip install pyserial)
  python fvsp_usluga.py --symulator                        bez sprzetu: symulator Pico, czas rzeczywisty
  python fvsp_usluga.py --kasuj-haslo                      zapomniane haslo: powrot do fabrycznego fvsp / fvsp
Login i haslo ustawia sie na stronie plotera; pierwsze wejscie (fvsp / fvsp) wymusza zmiane hasla.
Strona obslugi: http://<adres>:8080/
"""
import argparse
import sys
import threading
import time
from pathlib import Path

_TU = Path(__file__).resolve().parent
for _d in (_TU, _TU.parent / "common", _TU.parent / "tests"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
import fvsp_dostep
from fvsp_http import serwer
from fvsp_pico import Pico
from fvsp_ploter import Ploter


class LaczeSzeregowe:
    """Port USB do Pico. Po bledzie portu (odlaczony kabel) zamyka go i przy nastepnym uzyciu otwiera od nowa,
    wiec po ponownym podlaczeniu wystarczy "Kasuj blad" i bazowanie, bez restartu uslugi. Zapis ma limit czasu:
    zawieszone Pico nie moze zablokowac watku sterowania (a przez blokade takze strony WWW)."""
    ZAPIS_S = 0.2

    def __init__(self, port, serial_mod=None):
        if serial_mod is None:
            import serial as serial_mod      # pyserial
        self.serial = serial_mod
        self.port = port
        self.s = None
        try:
            self._otworz()
        except Exception as e:               # usluga startuje bez Pico i pokazuje blad, zamiast konczyc sie wyjatkiem
            print(f"FVSP 3000: nie mozna otworzyc {port}: {e}")

    def _otworz(self):
        if self.s is None:
            self.s = self.serial.Serial(self.port, 115200, timeout=0, write_timeout=self.ZAPIS_S)
        return self.s

    def _zamknij(self):
        s, self.s = self.s, None
        try:
            if s is not None:
                s.close()
        except Exception:
            pass

    def write(self, dane):
        try:
            self._otworz().write(dane)
        except Exception:
            self._zamknij()
            raise

    def read(self):
        try:
            return self._otworz().read(4096)
        except Exception:
            self._zamknij()
            raise


def petla(ploter, stop, symulator=None, okres=0.02, przyspieszenie=1.0):
    """Kreci krokiem plotera; przy symulatorze przesuwa tez jego zegar."""
    poprzednio = time.monotonic()
    while not stop.is_set():
        teraz = time.monotonic()
        if symulator is not None:
            with ploter.blokada:
                symulator.uplyw((teraz - poprzednio) * przyspieszenie)
        poprzednio = teraz
        try:
            ploter.krok()
        except Exception as e:                # petla nie moze umrzec po cichu ze stanem "rysuje"
            ploter.awaria(f"blad wewnetrzny uslugi: {e!r}")
        stop.wait(okres)


def main(argv=None):
    ap = argparse.ArgumentParser(description="FVSP 3000 - usluga plotera")
    ap.add_argument("--ustawienia", default=str(_TU / "fvsp_ustawienia.json"), help="plik ustawien uslugi (haslo)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kasuj-haslo", action="store_true", help="przywraca login i haslo fabryczne (fvsp / fvsp) i konczy")
    g.add_argument("--port-szeregowy", help="port Pico, np. /dev/ttyACM0 albo COM5")
    g.add_argument("--symulator", action="store_true", help="symulator Pico zamiast sprzetu")
    ap.add_argument("--adres", default="0.0.0.0", help="adres nasluchu; 0.0.0.0 = wszystkie interfejsy Raspberry Pi")
    ap.add_argument("--siec", action="append", metavar="CIDR",
                    help="siec, z ktorej wolno sterowac (np. 192.168.1.0/24); mozna podac kilka razy. "
                         "Domyslnie adresy prywatne i lokalne.")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--przyspieszenie", type=float, default=1.0, help="tylko symulator: ile razy szybciej plynie czas")
    a = ap.parse_args(argv)
    dostep = fvsp_dostep.Dostep(a.ustawienia)
    if a.kasuj_haslo:
        dostep.kasuj()
        print("Przywrocono login i haslo fabryczne (fvsp / fvsp); strona poprosi o nowe haslo.")
        return
    sym = None
    if a.symulator:
        from symulator_pico import SymulatorPico
        from fvsp_protokol import CZUWAK_S
        sym = SymulatorPico(start_kroki=(4000, 3000, 500), czuwak=CZUWAK_S * max(1.0, a.przyspieszenie))
        lacze = sym
    else:
        lacze = LaczeSzeregowe(a.port_szeregowy)
    ploter = Ploter(Pico(lacze))
    stop = threading.Event()
    threading.Thread(target=petla, args=(ploter, stop, sym, 0.02, a.przyspieszenie), daemon=True).start()
    http = serwer(ploter, a.adres, a.port, dostep, a.siec)
    print(f"FVSP 3000: http://{a.adres}:{http.server_address[1]}/" + (" (symulator Pico)" if sym else "")
          + f", login: {dostep.login}" + (" (haslo fabryczne fvsp - strona poprosi o nowe)" if dostep.wymagana_zmiana else ""))
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        http.server_close()


if __name__ == "__main__":
    main()
