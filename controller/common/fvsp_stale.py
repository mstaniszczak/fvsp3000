"""FVSP 3000 - stale wspolne dla uslugi na Raspberry Pi i firmware Pico.

Te same wartosci sa w pico/stale.h; zmiana tutaj wymaga zmiany tam (pilnuje tego test w tests/).

Ruch jest podawany do Pico PORCJAMI. Porcja trwa stala liczbe tikow zegara krokow i niesie dla kazdej osi
PRZYROST: liczbe ze znakiem dodawana w kazdym tiku do 32-bitowego licznika osi. Przepelnienie licznika
to jeden krok. Jeden krok = 2**32 jednostek licznika, wiec predkosc w krokach na tik = przyrost / 2**32.
Licznik nie jest zerowany miedzy porcjami, dlatego kroki wypadaja rowno takze przy malych predkosciach.
"""
TICK_HZ = 100_000         # czestotliwosc zegara krokow w Pico
TIKI_PORCJI = 200         # tikow na porcje: 2 ms
BITY = 32
KROK = 1 << BITY          # jednostek licznika na jeden krok
LICZNIK_START = KROK // 2   # licznik osi startuje od polowy kroku, wiec krok wypada w polowie drogi miedzy pozycjami
PRZYROST_MAX = (1 << 31) - 1      # najwyzej pol kroku na tik, czyli 50 kHz
OSIE = ("x", "y", "z")    # x, y (oba silniki Y jada razem), z = podnoszenie pisaka
DT = TIKI_PORCJI / TICK_HZ
