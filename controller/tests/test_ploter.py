"""Testy serca uslugi (klasa Ploter) na symulatorze Pico. Uruchomienie: python test_ploter.py"""
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
for d in ("common", "pi"):
    sys.path.insert(0, str(TU.parent / d))
sys.path.insert(0, str(TU))
import fvsp_format as ff
import fvsp_ploter as fp
import fvsp_protokol as pr
from fvsp_kreslenie import Maszyna
from fvsp_pico import Pico
from fvsp_planer import Ustawienia
from symulator_pico import SymulatorPico

U = Ustawienia()
M = Maszyna(arkusz_x0=43.0, arkusz_y_gora=516.0, x_max=640.0, y_max=520.0)


def zadanie():
    return ff.Zadanie(arkusz=(594, 420), nazwa="proba", czas_s=30, pisaki=[
        ff.Pisak(2, 0.35, opis="czarny", lamane=[[(10, 10), (60, 10)], [(60, 20), (10, 20), (10, 60)]]),
        ff.Pisak(5, 0.13, lamane=[[(300, 200), (310, 210)]])])


def uklad(start=(4000, 3000, 500)):
    sym = SymulatorPico(start_kroki=start)
    return sym, fp.Ploter(Pico(sym, czekaj=lambda s: None), M, U)


def biegnij(sym, p, az, limit_s=600.0, dt=0.05):
    """Kreci petla uslugi i czasem symulatora, az warunek az(stan) bedzie spelniony."""
    t = 0.0
    while t < limit_s:
        p.krok()
        if az(p.stan()):
            return t
        sym.uplyw(dt)
        t += dt
    raise AssertionError(f"nie doczekano sie, stan: {p.stan()}")


def zbazowany():
    sym, p = uklad()
    p.bazuj()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    return sym, p


def test_bazowanie():
    sym, p = uklad()
    try:
        p.zaladuj(zadanie())
        p.start()
    except RuntimeError as e:
        assert "bazowanie" in str(e)
    else:
        raise AssertionError("start bez bazowania")
    p.bazuj()
    assert p.stan()["stan"] == fp.BAZOWANIE
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    s = p.stan()
    assert (s["x_mm"], s["y_mm"]) == (0.0, 0.0) and abs(s["z_mm"] - M.z_gora) < 0.01      # po bazowaniu pisak w gorze
    assert p.planer.kroki() == sym.kroki()


def test_cale_zadanie_z_reczna_zmiana_pisaka():
    sym, p = zbazowany()
    n0 = len(sym.slad)                                                  # slad sprzed zadania to bazowanie
    p.zaladuj(zadanie())
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    s = p.stan()
    assert s["pisak_do_zalozenia"] == 2 and "gniazda 2" in s["komunikat"] and "czarny" in s["komunikat"]
    assert sym.kroki()[2] == round(M.z_gora * U.kroki_mm_z)             # czeka z pisakiem w gorze
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA and s["pisak_do_zalozenia"] == 5)
    assert p.stan()["sciezka"] == 2 and p.stan()["pisak"] == 2
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    s = p.stan()
    assert s["sciezka"] == 3 and s["postep"] == 1.0 and s["komunikat"] == "zadanie zakonczone"
    x, y, z = sym.kroki()
    assert abs(x - (43.0 + 310) * U.kroki_mm_xy) <= 1 and abs(y - (516.0 - 210) * U.kroki_mm_xy) <= 1
    assert z == round(M.z_gora * U.kroki_mm_z) and p.planer.kroki() == sym.kroki()
    assert not s["pico"]["niedomiar"]
    # rysowanie naprawde zeszlo pisakiem na papier i jechalo po liniach zadania
    na_papierze = [(kx / U.kroki_mm_xy, ky / U.kroki_mm_xy) for kx, ky, kz in sym.slad[n0:] if kz == 0]
    assert len(na_papierze) > 1000
    assert all(abs(py - 506.0) < 0.02 or abs(py - 496.0) < 0.02 or abs(px - 53.0) < 0.02 or px > 300 for px, py in na_papierze)


def test_pauza_i_wznowienie():
    sym, p = zbazowany()
    p.zaladuj(zadanie())
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] == 1 and s["z_mm"] == 0.0)   # rysuje pierwsza sciezke
    p.pauza()
    biegnij(sym, p, lambda s: s["stan"] == fp.PAUZA)
    s = p.stan()
    assert s["sciezka"] == 1 and abs(s["z_mm"] - M.z_gora) < 0.01       # dokonczyl sciezke i podniosl pisak
    x_przed = sym.kroki()
    sym.uplyw(2.0)
    p.krok()
    assert sym.kroki() == x_przed and p.stan()["stan"] == fp.PAUZA
    p.wznow()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA and s["pisak_do_zalozenia"] == 5)
    assert p.stan()["sciezka"] == 2


def test_przerwanie():
    sym, p = zbazowany()
    p.zaladuj(zadanie())
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] == 2 and s["z_mm"] == 0.0)
    p.przerwij()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    s = p.stan()
    assert s["komunikat"] == "przerwane" and abs(s["z_mm"] - M.z_gora) < 0.01
    assert p.planer.kroki() == sym.kroki()
    p.start()                                                           # to samo zadanie da sie puscic od nowa
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)


def test_stop_awaryjny():
    sym, p = zbazowany()
    p.zaladuj(zadanie())
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] == 1)
    sym.wcisnij_stop()
    p.krok()
    s = p.stan()
    assert s["stan"] == fp.BLAD and "stop awaryjny" in s["komunikat"] and s["pico"]["stop_awaryjny"]
    p.kasuj_blad()
    assert p.stan()["stan"] == fp.BLAD and "nie mozna skasowac" in p.stan()["komunikat"]
    sym.wcisnij_stop(False)
    p.kasuj_blad()
    assert p.stan()["stan"] == fp.NIEZBAZOWANY
    p.bazuj()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)


def test_dlugie_zadanie_bez_niedomiaru():
    import math
    lam = [[(20 + 0.4 * k, 100 + 30 * math.sin(k / 25)) for k in range(1200)],
           [(500, 400), (20, 20)], [(20, 400), (560, 30), (560, 400)]]
    z = ff.Zadanie(arkusz=(594, 420), nazwa="dlugie", pisaki=[ff.Pisak(1, 0.25, lamane=lam)])
    sym, p = zbazowany()
    p.zaladuj(z)
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    t = biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY, limit_s=900)
    assert not p.stan()["pico"]["niedomiar"] and p.stan()["sciezka"] == 3
    print(f"      {t:.0f} s rysowania w symulatorze, bez niedomiaru kolejki")


def test_start_po_bazowaniu():
    sym, p = uklad()
    assert p.zaladuj(zadanie(), start=True) == "po_bazowaniu" and p.stan()["stan"] == fp.BAZOWANIE
    assert p.stan()["start_po_bazowaniu"]
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)             # zbazowal sie i ruszyl sam
    p.przerwij()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    assert p.zaladuj(zadanie(), start=True) == "od_razu" and p.stan()["stan"] == fp.RYSUJE
    p.przerwij()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    assert p.zaladuj(zadanie()) == "" and p.stan()["stan"] == fp.GOTOWY   # bez prosby czeka na Start
    # przerwanie bazowania przez blad kasuje prosbe o start
    sym2, p2 = uklad()
    p2.zaladuj(zadanie(), start=True)
    sym2.wcisnij_stop()
    biegnij(sym2, p2, lambda s: s["stan"] == fp.BLAD)
    assert not p2.stan()["start_po_bazowaniu"]


def test_profil_ruchu_z_zadania():
    def czas(ruch):
        sym, p = zbazowany()
        z = ff.Zadanie(arkusz=(594, 420), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (310, 10), (310, 210)]])], ruch=ruch)
        p.zaladuj(z, start=True)
        biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
        p.potwierdz_pisak()
        t = biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
        assert p.stan()["komunikat"] == "zadanie zakonczone" and not p.stan()["pico"]["niedomiar"]
        return t, p.stan()["ruch"]
    t0, r0 = czas({})
    t1, r1 = czas({"profil": "Draft", "v_rys": 40, "a_rys": 1500, "odchylenie": 0.1})
    t2, r2 = czas({"profil": "wariat", "v_rys": 5000, "v_jazda": 0.001, "postoj": 60})
    assert r0["v_rys"] == U.v_rys and r0["profil"] == ""
    assert r1["v_rys"] == 40 and r1["profil"] == "Draft" and r1["v_jazda"] == U.v_jazda     # czego brak, to z plotera
    assert t1 < 0.65 * t0, (t0, t1)                                      # dwa razy szybsze kreslenie
    assert r2["v_rys"] == 100.0 and r2["v_jazda"] == 5.0 and r2["postoj"] == 2.0            # przyciete do granic


# ---- poprawki po przegladzie z 27.11.2026

def test_zadanie_poza_polem_maszyny():
    from fvsp_kreslenie import BladPola, sprawdz_pole
    sym, p = zbazowany()
    # arkusz 620 x 440 jest poprawny jako plik, ale jego dolny brzeg wypada poza polem ruchu
    z = ff.Zadanie(arkusz=(620, 440), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (610, 435)]])])
    ff.sprawdz(z)
    domyslna = Maszyna()
    try:
        sprawdz_pole(z, domyslna)
    except BladPola as e:
        assert "(610, 435)" in str(e) and "-15.0" in str(e)
    else:
        raise AssertionError("zadanie poza polem przeszlo")
    for start in (False, True):
        try:
            p.zaladuj(ff.Zadanie(arkusz=(700, 420), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (650, 10)]])]), start=start)
        except BladPola:
            pass
        else:
            raise AssertionError("ploter przyjal zadanie poza polem")
    assert p.zadanie is None and p.stan()["stan"] == fp.GOTOWY
    p.zaladuj(zadanie())                                                # w polu: przechodzi
    # sprzeczne ustawienia maszyny sa odrzucane od razu
    for zle in (dict(z_dol=3.0, z_gora=3.0), dict(z_gora=9.0), dict(x_min=10.0, x_max=10.0)):
        try:
            fp.Ploter(Pico(SymulatorPico(), czekaj=lambda s: None), Maszyna(**zle), U)
        except ValueError:
            pass
        else:
            raise AssertionError(f"przyjeto ustawienia {zle}")


def test_po_bazowaniu_pisak_nie_jest_na_papierze():
    sym, p = zbazowany()
    assert p.stan()["z_mm"] == M.z_gora and p.baz.pozycja[2] > M.z_gora > M.z_dol
    assert sym._flagi() & pr.F_KR_Z == 0                                # zjechal z krancowki na wysokosc przejazdow


def test_przerwanie_bazowania():
    sym, p = uklad()
    p.zaladuj(zadanie(), start=True)
    biegnij(sym, p, lambda s: s["stan"] == fp.BAZOWANIE and sym.stan == pr.BAZOWANIE)
    p.przerwij()
    assert p.stan()["stan"] == fp.NIEZBAZOWANY and sym.stan == pr.JALOWY and not p.stan()["start_po_bazowaniu"]
    k = sym.kroki()
    for _ in range(40):
        p.krok()
        sym.uplyw(0.05)
    assert sym.kroki() == k and p.stan()["stan"] == fp.NIEZBAZOWANY     # nic juz nie jedzie
    try:
        p.start()
    except RuntimeError:
        pass
    else:
        raise AssertionError("start bez bazowania")


def test_kasowanie_bledu_tylko_po_zatrzymaniu():
    sym, p = zbazowany()
    p.zaladuj(zadanie(), start=True)
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] >= 1 and len(sym.kolejka) > 100)
    for stan in (fp.RYSUJE,):
        try:
            p.kasuj_blad()
        except RuntimeError:
            pass
        else:
            raise AssertionError("skasowano blad w czasie rysowania")
        assert p.stan()["stan"] == stan and len(sym.kolejka) > 100       # rysowanie trwa, stan sie nie rozjechal
    sym.wcisnij_stop()
    biegnij(sym, p, lambda s: s["stan"] == fp.BLAD)
    sym.wcisnij_stop(False)
    p.kasuj_blad()
    assert p.stan()["stan"] == fp.NIEZBAZOWANY


def test_niedomiar_konczy_zadanie_bledem():
    sym, p = zbazowany()
    dlugie = ff.Zadanie(arkusz=(594, 420), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (500, 10), (500, 400)]])])
    p.zaladuj(dlugie, start=True)
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] >= 1 and sym.stan == pr.RUCH)
    sym.czuwak = None                                                   # tu sprawdzamy sam niedomiar, bez czuwaka Pico
    sym.uplyw(5.0)                                                      # usluga "zamarla" na 5 s: kolejka pusta w ruchu
    assert sym.niedomiar
    p.krok()
    st = p.stan()
    assert st["stan"] == fp.BLAD and "niedomiar" in st["komunikat"]
    wykonane = sym.wykonane
    for _ in range(40):                                                 # zadnego dosylania i ruchu po bledzie
        p.krok()
        sym.uplyw(0.05)
    assert sym.wykonane == wykonane and not sym.kolejka and p.stan()["stan"] == fp.BLAD
    for polecenie in (p.start, p.wznow):
        try:
            polecenie()
        except RuntimeError:
            pass
        assert p.stan()["stan"] == fp.BLAD
    p.kasuj_blad()
    assert p.stan()["stan"] == fp.NIEZBAZOWANY and not sym.niedomiar    # dalej tylko przez bazowanie


def test_blad_komunikacji_konczy_zadanie_bledem():
    sym, p = zbazowany()
    p.zaladuj(zadanie(), start=True)
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] >= 1)
    # blad dokladnie przy dosylaniu porcji (stan udalo sie odczytac)
    prawdziwe = p.pico.wyslij_porcje
    def zepsute(porcje):
        raise fp.BladPico("brak odpowiedzi")
    p.pico.wyslij_porcje = zepsute
    for _ in range(200):
        p.krok()
        sym.uplyw(0.05)
        if p.stan()["stan"] == fp.BLAD:
            break
    st = p.stan()
    assert st["stan"] == fp.BLAD and "komunikacji" in st["komunikat"] and not sym.kolejka    # Pico dostalo STOP
    p.pico.wyslij_porcje = prawdziwe
    # petla uslugi przezywa takze nieprzewidziany wyjatek
    import threading
    from fvsp_usluga import petla
    sym2, p2 = zbazowany()
    p2.zaladuj(zadanie(), start=True)
    def wybuch():
        raise ZeroDivisionError("niespodzianka")
    p2._krok = wybuch
    stop = threading.Event()
    w = threading.Thread(target=petla, args=(p2, stop, sym2, 0.001, 1.0), daemon=True)
    w.start()
    import time
    time.sleep(0.05)
    assert w.is_alive() and p2.stan()["stan"] == fp.BLAD and "niespodzianka" in p2.stan()["komunikat"]
    stop.set()


def test_odlaczone_usb():
    """Uwaga z ponownego przegladu: wyjatek portu szeregowego przy odczycie i zapisie, w Pico pelna kolejka."""
    import threading
    import time
    from fvsp_usluga import petla

    class OdlaczoneUSB(OSError):            # jak serial.SerialException
        pass

    def odlacz(p):
        def nie_ma(*a):
            raise OdlaczoneUSB("device disconnected")
        p.pico.lacze = type("Lacze", (), {"write": staticmethod(nie_ma), "read": staticmethod(nie_ma)})()

    def rysujacy():
        sym, p = zbazowany()
        dlugie = ff.Zadanie(arkusz=(594, 420), pisaki=[ff.Pisak(2, 0.35, lamane=[[(10, 10), (500, 10), (500, 400)]])])
        p.zaladuj(dlugie, start=True)
        biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
        p.potwierdz_pisak()
        biegnij(sym, p, lambda s: s["sciezka"] >= 1 and len(sym.kolejka) >= 500)
        return sym, p

    # 1. krok wolany wprost
    sym, p = rysujacy()
    odlacz(p)
    p.krok()
    st = p.stan()
    assert st["stan"] == fp.BLAD and "lacza" in st["komunikat"], st["komunikat"]
    assert len(sym.kolejka) >= 400                                      # STOP nie doszedl...
    sym.uplyw(pr.CZUWAK_S + 0.1)
    assert sym.stan == pr.ZATRZYMANY and sym.blad == pr.B_LACZNOSC and not sym.kolejka   # ...ale Pico stanelo samo
    for polecenie in (p.start, p.wznow, p.bazuj, p.kasuj_blad):         # bez lacza nic nie ruszy, stan zostaje "blad"
        try:
            polecenie()
        except Exception:
            pass
        assert p.stan()["stan"] == fp.BLAD
    # 2. w watku uslugi: watek zyje, stan jest "blad"
    sym, p = rysujacy()
    stop = threading.Event()
    w = threading.Thread(target=petla, args=(p, stop, sym, 0.001, 1.0), daemon=True)
    odlacz(p)
    w.start()
    time.sleep(0.1)
    assert w.is_alive() and p.stan()["stan"] == fp.BLAD
    stop.set()
    # 3. awaria() tez nie moze sie wysypac, gdy STOP rzuca wyjatkiem innym niz BladPico
    sym, p = rysujacy()
    def wybuch():
        raise OdlaczoneUSB("nie ma portu")
    p.pico.stop = wybuch
    p.awaria("proba")
    assert p.stan()["stan"] == fp.BLAD and p.stan()["komunikat"] == "proba"



def test_pauza_przerwij_start_nie_przenosi_postepu():
    """Sciezka odlozona przy pauzie nie moze przejsc do nastepnego biegu (postep skakal na stara sciezke)."""
    sym, p = zbazowany()
    p.zaladuj(zadanie())
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] == 1 and s["z_mm"] == 0.0)
    p.pauza()
    biegnij(sym, p, lambda s: s["stan"] == fp.PAUZA)
    p.przerwij()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    p.start()
    p.krok()
    assert p.stan()["sciezka"] == 0, p.stan()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)          # najpierw pisak, nic jeszcze nie narysowane
    assert p.stan()["sciezka"] == 0
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA and s["pisak_do_zalozenia"] == 5)
    assert p.stan()["sciezka"] == 2


def test_przerwij_bez_lacza():
    """Przerwij przy odlaczonym USB: od razu stan bledu, bez wyjatku do strony WWW."""
    for przed in ("rysuje", "bazowanie"):
        sym, p = uklad() if przed == "bazowanie" else zbazowany()
        if przed == "bazowanie":
            p.bazuj()
            biegnij(sym, p, lambda s: s["stan"] == fp.BAZOWANIE)
        else:
            p.zaladuj(zadanie(), start=True)
            biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
            p.potwierdz_pisak()
        def nie_ma(*a):
            raise OSError("device disconnected")
        p.pico.lacze = type("Lacze", (), {"write": staticmethod(nie_ma), "read": staticmethod(nie_ma)})()
        p.przerwij()
        st = p.stan()
        assert st["stan"] == fp.BLAD and "lacza" in st["komunikat"], (przed, st)


def test_ponowne_podlaczenie_usb():
    """Kabel wyjety i wlozony z powrotem: usluga otwiera port od nowa, Kasuj blad + bazowanie wystarcza."""
    from fvsp_usluga import LaczeSzeregowe
    sym, _ = uklad()

    class Serial:                                  # udaje pyserial; port otwarty przed wyjeciem kabla zostaje martwy
        podlaczone, generacja, otwarcia = True, 0, 0

        def __init__(self, port, baud, timeout=None, write_timeout=None):
            if not Serial.podlaczone:
                raise OSError(f"could not open port {port}")
            assert write_timeout is not None        # zapis z limitem czasu
            self.gen = Serial.generacja
            Serial.otwarcia += 1

        def _sprawdz(self):
            if not Serial.podlaczone or self.gen != Serial.generacja:
                raise OSError("device reports readiness to read but returned no data")

        def write(self, d):
            self._sprawdz()
            sym.write(d)

        def read(self, n):
            self._sprawdz()
            return sym.read()

        def close(self):
            pass

    mod = type("serial", (), {"Serial": Serial})
    p = fp.Ploter(Pico(LaczeSzeregowe("/dev/ttyACM0", serial_mod=mod), czekaj=lambda s: None), M, U)
    p.bazuj()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    p.zaladuj(zadanie(), start=True)
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    p.potwierdz_pisak()
    biegnij(sym, p, lambda s: s["sciezka"] >= 1)
    Serial.podlaczone, Serial.generacja = False, Serial.generacja + 1      # wyjety kabel
    p.krok()
    assert p.stan()["stan"] == fp.BLAD
    sym.uplyw(pr.CZUWAK_S + 0.1)                                          # Pico stanelo samo (czuwak)
    try:
        p.kasuj_blad()                                                    # bez kabla sie nie da
    except Exception:
        pass
    assert p.stan()["stan"] == fp.BLAD
    Serial.podlaczone = True                                              # kabel z powrotem
    p.kasuj_blad()
    assert p.stan()["stan"] == fp.NIEZBAZOWANY, p.stan()
    p.bazuj()
    biegnij(sym, p, lambda s: s["stan"] == fp.GOTOWY)
    p.start()
    biegnij(sym, p, lambda s: s["stan"] == fp.ZMIANA_PISAKA)
    assert Serial.otwarcia == 2
    # usluga startuje takze bez podlaczonego Pico i pokazuje blad
    Serial.podlaczone = False
    p2 = fp.Ploter(Pico(LaczeSzeregowe("/dev/ttyACM0", serial_mod=mod), czekaj=lambda s: None), M, U)
    p2.krok()
    assert p2.stan()["stan"] == fp.BLAD


if __name__ == "__main__":
    for nazwa, f in sorted(globals().items()):
        if nazwa.startswith("test_"):
            f()
            print("OK  ", nazwa)
