"""FVSP 3000 - protokol Raspberry Pi <-> Pico (po USB, port szeregowy).

Ramka przed zakodowaniem:  typ (1) | nr (1) | dane (0..240) | CRC16 (2, mlodszy bajt pierwszy)
CRC16-CCITT (wielomian 0x1021, start 0xFFFF) liczone z pol: typ, nr, dane.
Na laczu ramka jest zakodowana metoda COBS i zakonczona bajtem 0x00. Zero wystepuje wiec tylko jako
koniec ramki i po dowolnym przeklamaniu odbiornik lapie rytm na najblizszym zerze.
Pi wysyla polecenie z kolejnym numerem; Pico odpowiada ramka STAN z tym samym numerem.
Ramke STAN z numerem 0xFF Pico wysyla samo, gdy cos sie stalo (stop awaryjny, krancowka, koniec bazowania).
Opis: PROTOCOL.md. Te same liczby sa w pico/protokol.h.
"""
import struct
from dataclasses import dataclass

DANE_MAX = 240
NR_SAMORZUTNY = 0xFF
KOLEJKA = 1024                 # porcji w kolejce Pico (ok. 2 s ruchu)
PORCJI_W_RAMCE = DANE_MAX // 12

# polecenia Pi -> Pico
PORCJE = 0x01                  # dane: n x (przyrost x, y, z jako int32)
STAN = 0x02                    # zapytanie o stan
STOP = 0x03                    # natychmiast zatrzymaj i wyczysc kolejke
WLACZ = 0x04                   # dane: 1 = zasil silniki, 0 = pusc
BAZUJ = 0x05                   # dane: os (0 x, 1 y, 2 z), przyrost szybki, przyrost wolny (int32, znak = kierunek do krancowki)
POZYCJA = 0x06                 # dane: x, y, z (int32) - ustaw liczniki polozenia
WYJSCIE = 0x07                 # dane: numer wyjscia, wartosc (0 = zasilacz HV stolu)
KASUJ = 0x08                   # skasuj blad
# odpowiedz Pico -> Pi
ODP_STAN = 0x80

# stany
JALOWY, RUCH, BAZOWANIE, ZATRZYMANY = 0, 1, 2, 3
NAZWY_STANOW = {JALOWY: "jalowy", RUCH: "ruch", BAZOWANIE: "bazowanie", ZATRZYMANY: "zatrzymany"}
# bledy
BRAK, B_KOLEJKA, B_STOP_AWARYJNY, B_KRANCOWKA, B_RAMKA, B_WYLACZONE, B_BAZOWANIE, B_LACZNOSC = range(8)
CZUWAK_S = 0.5      # Pico w ruchu albo bazowaniu zatrzymuje sie samo, gdy przez tyle sekund nie dostanie zadnej poprawnej ramki
NAZWY_BLEDOW = {BRAK: "", B_KOLEJKA: "kolejka pelna", B_STOP_AWARYJNY: "stop awaryjny", B_KRANCOWKA: "krancowka w czasie ruchu",
                B_RAMKA: "nieznane polecenie", B_WYLACZONE: "silniki wylaczone", B_BAZOWANIE: "bazowanie nieudane",
                B_LACZNOSC: "utrata lacznosci z Raspberry Pi"}
# flagi (bity)
F_KR_X, F_KR_Y1, F_KR_Y2, F_KR_Z, F_STOP, F_WLACZONE, F_HV, F_NIEDOMIAR = (1 << i for i in range(8))

_STAN = struct.Struct("<BBBHIiii")       # stan, flagi, blad, wolne, wykonane, x, y, z


def crc16(dane: bytes, crc=0xFFFF) -> int:
    for b in dane:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def cobs(dane: bytes) -> bytes:
    """Kodowanie COBS: wynik nie zawiera bajtu 0x00."""
    out, blok = bytearray(), bytearray()
    for b in dane:
        if b == 0:
            out.append(len(blok) + 1)
            out += blok
            blok.clear()
        else:
            blok.append(b)
            if len(blok) == 254:
                out.append(255)
                out += blok
                blok.clear()
    out.append(len(blok) + 1)
    out += blok
    return bytes(out)


def cobs_odkoduj(dane: bytes):
    """Zwraca odkodowane bajty albo None, gdy dane nie sa poprawnym COBS."""
    out, i, n = bytearray(), 0, len(dane)
    while i < n:
        kod = dane[i]
        if kod == 0 or i + kod > n:
            return None
        out += dane[i + 1:i + kod]
        i += kod
        if kod < 255 and i < n:
            out.append(0)
    return bytes(out)


def ramka(typ: int, nr: int, dane: bytes = b"") -> bytes:
    if len(dane) > DANE_MAX:
        raise ValueError("za dlugie dane ramki")
    srodek = bytes((typ, nr & 0xFF)) + dane
    return cobs(srodek + struct.pack("<H", crc16(srodek))) + b"\x00"


class Dekoder:
    """Sklada ramki z naplywajacych bajtow; smieci i ramki z bledna suma pomija."""

    def __init__(self):
        self.bufor = bytearray()
        self.odrzucone = 0

    def podaj(self, dane: bytes):
        """Zwraca liste (typ, nr, dane) dla kompletnych ramek."""
        self.bufor += dane
        out = []
        while True:
            i = self.bufor.find(0)
            if i < 0:
                if len(self.bufor) > DANE_MAX + 8:            # za dlugo bez konca ramki: smieci
                    self.bufor.clear()
                    self.odrzucone += 1
                break
            surowe = bytes(self.bufor[:i])
            del self.bufor[:i + 1]
            if not surowe:
                continue
            r = cobs_odkoduj(surowe)
            if r is None or len(r) < 4 or len(r) > DANE_MAX + 4 or crc16(r[:-2]) != r[-2] | (r[-1] << 8):
                self.odrzucone += 1
                continue
            out.append((r[0], r[1], r[2:-2]))
        return out


def dane_porcji(porcje) -> bytes:
    return b"".join(struct.pack("<iii", *p) for p in porcje)


def porcje_z_danych(dane: bytes):
    if len(dane) % 12:
        raise ValueError("dlugosc danych porcji nie dzieli sie przez 12")
    return [struct.unpack_from("<iii", dane, i) for i in range(0, len(dane), 12)]


@dataclass
class Stan:
    stan: int = JALOWY
    flagi: int = 0
    blad: int = BRAK
    wolne: int = KOLEJKA          # wolnych miejsc w kolejce
    wykonane: int = 0             # porcji wykonanych od wlaczenia (modulo 2**32)
    x: int = 0                    # polozenie w krokach
    y: int = 0
    z: int = 0

    def dane(self) -> bytes:
        return _STAN.pack(self.stan, self.flagi, self.blad, self.wolne, self.wykonane & 0xFFFFFFFF, self.x, self.y, self.z)

    @staticmethod
    def z_danych(dane: bytes) -> "Stan":
        return Stan(*_STAN.unpack(dane))

    @property
    def opis(self):
        return NAZWY_STANOW.get(self.stan, "?") + (f" ({NAZWY_BLEDOW.get(self.blad, self.blad)})" if self.blad else "")
