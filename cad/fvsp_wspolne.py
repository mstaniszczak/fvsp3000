"""FVSP 3000 - czesc wspolna modeli CadQuery: parametry, kolory, typ Czesc, proste bryly.

Nie ma tu zadnej geometrii do ogladania. Z tego pliku korzystaja:
  fvsp_rama.py       rama, stol, prowadnice, brama + zlozenie calosci
  fvsp_naped.py      silniki, kola, rolki, paski w rowkach profili (osie Y i X)
  fvsp_wsporniki.py  czesci drukowane: wsporniki belek bocznych z mocowaniem silnikow i rolek Y, wsporniki bramy
  fvsp_glowica.py    glowica z pisakiem
  fvsp_magazynek.py  pas serwisowy: pasek do rozpisywania, magazynek pisakow
  fvsp_zbiornik.py   zbiornik wody pod stolem i wlew
  fvsp_obudowa.py    obudowa drukowana (calosc: rama + wszystko + obudowa)
Kazdy z nich otwiera sie osobno w CQ-editor (F5) i pokazuje tylko swoje czesci, w ukladzie ramy.

Uklad wspolrzednych [mm]: X - szerokosc (w prawo), Y - glebokosc (od operatora w tyl),
Z - w gore. Poczatek: lewy przedni naroznik ramy na blacie biurka.
Wszystkie wymiary wynikaja z jednego obiektu parametrow `P`.
"""

import importlib
import math
from dataclasses import dataclass, field

import cadquery as cq


# -------------------------------------------------------------- parametry
@dataclass(frozen=True)
class Parametry:
    # papier i pole kreslenia
    papier_x: float = 594.0
    papier_y: float = 420.0
    margines: float = 5.0             # pole kreslenia = papier minus margines z kazdej strony
    # ograniczenia stanowiska
    limit_glebokosci: float = 640.0   # biurko
    cel_glebokosci: float = 600.0
    # profile
    prof: float = 20.0                # modul profilu: belki boczne 2040 V-slot na sztorc, reszta 2020
    stopka_h: float = 12.0            # nic nie wisi ponizej ramy, wiec stopki sa niskie
    # stol: plyta ze sklejki z frezowanym gniazdem, w ktore wklejone sa cztery kafle PCB
    # (przedni rzad obrocony o 180 st.); gora kafli lezy w plaszczyznie sklejki
    plyta_t: float = 12.0             # sklejka
    plyta_przod: float = 42.0         # sklejka przed gniazdem (dochodzi do strefy silnikow Y)
    plyta_x_luz: float = 2.0          # odstep sklejki od belek bocznych
    plyta_tyl: float = 4.0            # sklejka za gniazdem
    wypust_odstep: float = 5.0        # wypust sklejki pod pasek do rozpisywania konczy sie tyle przed magazynkiem
    # plytka elektrod pod paskiem do rozpisywania (fvsp_esc_pasek w gen_stol_pcb.py), wklejona w gniazdo w wypuscie
    pasek_pcb_x: float = 204.0
    pasek_pcb_y: float = 27.0
    pasek_pcb_pady: tuple = ((7.0, 24.0), (197.0, 3.0))     # pady HV w ukladzie plytki (od spodu)
    otwor_pad_pasek_d: float = 10.0   # otwory w wypuscie pod pady plytki paska
    kafel_x: float = 302.0            # wymiary kafla jak w gen_stol_pcb.py (fvsp_esc_kafel_stol_v3)
    kafel_y: float = 216.0
    kafel_t: float = 1.6              # laminat = glebokosc gniazda
    kafel_pas: float = 1.0            # miedz od zewnetrznej krawedzi kafla
    kafel_brzeg: float = 1.0          # miedz od krawedzi kafla
    kafel_pady: tuple = ((151.0, 138.24), (169.0, 69.12))   # pady HV w ukladzie kafla (od spodu)
    otwor_pad_d: float = 12.0         # otwory w sklejce pod pady i przewody HV
    wybranie_d: float = 22.0          # wybrania w naroznikach gniazda (na palce i promien freza)
    # prowadnice MGN12 (szyna 12 mm przykrywa wlot rowka V-slot i lezy na plaskich brzegach scianki;
    # MGN9 zapadalaby sie w rowek). Os Y: wozki MGN12H, os X: krotki MGN12C.
    szyna_w: float = 12.0
    szyna_h: float = 8.0
    wozek_w: float = 27.0
    wozek_l: float = 45.4             # MGN12H (os Y)
    wozek_x_l: float = 34.7           # MGN12C (os X)
    wozek_H: float = 13.0             # wysokosc zespolu szyna + wozek
    wozek_h1: float = 3.0             # przeswit wozka nad powierzchnia montazu
    wozek_otwory: tuple = (20.0, 20.0)    # rozstaw otworow M3 wozka MGN12H: w poprzek szyny, wzdluz szyny
    # brama: belka jedzie PRZED pisakiem, glowica jest ZA belka
    polka_bramy_od: float = 10.0      # polka wspornika bramy jest tyle nad belka boczna (pod nia zacisk paska Y i gora wozka Y)
    polka_bramy_t: float = 10.0       # grubosc polki, na ktorej lezy belka X
    wspornik_bramy_t: float = 6.0     # scianka wspornika bramy przy wozku Y i listwa przed belka X
    wspornik_bramy_l: float = 48.0    # dlugosc scianki przy wozku (wzdluz Y)
    silnik_x_sciana: float = 5.0      # scianka, do ktorej przykrecony jest silnik X (za belka X)
    belka_t: float = 20.0             # belka X z profilu 2020
    belka_h: float = 20.0
    belka_x_odstep: float = 15.0      # belka X zaczyna sie tyle od lewej krawedzi ramy (przed nia kolo paska X)
    belka_x_odstep_p: float = 19.0    # i konczy tyle przed prawa (za nia rolka zwrotna z napinaczem)
    pisak_do_belki: float = 25.0      # os pisaka -> tylna sciana belki
    # glowica i pisak (rapidograf)
    glowica_pol_w: float = 25.0       # polowa szerokosci wozka glowicy
    uchwyt_pol_w: float = 12.0        # polowa szerokosci uchwytu przy pisaku
    luz_glowicy: float = 3.0
    pisak_d: float = 10.0
    pisak_r_zajety: float = 6.0       # promien zajmowany przez zaparkowany pisak
    pisak_l: float = 125.0
    # pas serwisowy ZA arkuszem (wzdluz X): pasek do rozpisywania, magazynek
    pas_odstep: float = 24.0          # minimalny odstep: tylna krawedz papieru -> os pasa (os gniazd)
    pas_g: float = 28.0               # glebokosc pasa w Y
    gniazda_n: int = 14
    magazynek_pod: float = 17.0       # dol magazynku nad dolem ramy (nizej zostaje miejsce na mocowania obudowy)
    # zbiornik wody: drukowana wanienka z pokrywka POD plyta stolu, w prawym tylnym narozniku ramy
    # (przy poprzeczce tylnej i prawej belce bocznej), w calosci w wysokosci profilu 2020
    zb_dl: float = 134.0              # dlugosc wzdluz X (dalej w lewo sa otwory z przewodami wysokiego napiecia)
    zb_g: float = 164.0               # glebokosc wzdluz Y (od poprzeczki tylnej w strone srodkowej)
    zb_luz_dol: float = 1.0           # nad dolna plaszczyzna profili
    zb_luz_gora: float = 0.5          # pod sklejka stolu
    zb_scianka: float = 3.0
    zb_dno: float = 2.0
    zb_pokrywka: float = 3.0
    zb_rowek_w: float = 1.7           # rowek w pokrywce na uszczelke z filamentu TPU 1,75 mm (wciskana)
    zb_rowek_g: float = 1.4           # glebokosc rowka; filament wystaje ok. 0,35 mm i jest sciskany
    zb_ucho: float = 24.0             # ucha mocujace: przedluzenia scianek, sruba M5 do rowka profilu
    zb_ucho_t: float = 5.0
    zb_krociec_d: float = 7.0         # krocce na wezyk silikonowy 5-6 mm (wewn.)
    zb_krociec_otwor: float = 4.0
    zb_krociec_l: float = 10.0
    # wlew: otwarty kubek z korkiem w pasie serwisowym, na prawo od magazynku, na wysokosci stolu.
    # Polaczony wezykiem z dolnym kroccem zbiornika (naczynia polaczone): tedy sie dolewa i widac poziom.
    wl_x: float = 30.0                # wymiar kubka wzdluz X
    wl_y: float = 27.0                # i wzdluz Y
    wl_od_belki: float = 7.0          # odstep od prawej belki bocznej (za belka jest napinacz rolki Y)
    wl_scianka: float = 2.5
    wl_korek: float = 2.0             # grubosc korka; jego gora jest na rowno ze stolem
    gniazda_podzialka: float = 24.0
    pasek_w: float = 25.0             # pasek do rozpisywania: wymiar w Y
    pasek_l: float = 200.0            # i w X
    # naped
    silnik: float = 42.3              # NEMA17: bok korpusu
    silnik_l: float = 48.0
    silnik_wal: float = 24.0          # dlugosc walu nad czolem silnika (do zmierzenia na posiadanych silnikach)
    # Paski biegna w petlach pionowych, schowane w profilach. Pasek Y: gorny bieg w gornym rowku belki
    # bocznej 2040, powrot SRODKOWA KOMORA profilu (V-slot 2040 jest w srodku pusty). Pasek X: gorny i dolny
    # rowek belki X 2020. Biegi sa rozstawione o ok. 19 mm, stad kola 30T. Prowadnice Y sa na zewnetrznych
    # scianach belek bocznych (gorna komorka), poprzeczki lacza sie z belkami w dolnych rowkach bocznych.
    kolo_zeby: int = 30               # GT2 30T: srednica podzialowa 19,1 mm
    kolo_d: float = 23.0              # srednica kolnierzy
    kolo_h: float = 14.0
    pasek_t: float = 1.5              # grubosc paska w modelu
    kolo_x_os: float = 1.5            # os kola napedowego X od lewej krawedzi ramy (silnik X wisi nad belka boczna)
    kolo_x_os_p: float = 6.5          # os rolki zwrotnej X od prawej krawedzi ramy (srodkowe polozenie napinacza)
    pasek_y_wglab: float = 1.0        # grzbiet gornego biegu paska Y jest tyle pod gorna powierzchnia belki bocznej
    napinacz_skok: float = 3.0        # napinacze rolek: tyle w kazda strone od polozenia srodkowego
    napinacz_przod: float = 6.0       # sanki napinacza siegaja tyle przed os rolki
    napinacz_tyl: float = 6.5         # od kolnierza rolki do konca sanek (luz 1,5 + scianka 5 z nakretka M4)
    napinacz_sciana: float = 5.0      # scianka, przez ktora przechodzi sruba napinajaca M4
    napinacz_czolo: float = 6.0       # plyta napinacza Y przykrecona do czola belki bocznej
    rolka_h: float = 10.0             # szerokosc rolek zwrotnych
    silnik_y_sciana: float = 6.0      # scianka wspornika silnika Y; silnik lezy poziomo, wzdluz X, do srodka ramy
    oslona_silnika_y: float = 4.0     # odstep oslony (obudowa) od silnika Y
    szyna_y_l: float = 500.0          # prowadnica Y = dlugosc belki bocznej
    szyna_x_l: float = 630.0          # prowadnica X (650 mm docieta o 20 mm)

    # ---------------------------------------------------- wymiary wynikowe
    # X
    @property
    def x_wewn_l(self): return self.prof
    @property
    def papier_x0(self): return self.x_wewn_l + self.glowica_pol_w + self.luz_glowicy - self.margines
    @property
    def papier_x1(self): return self.papier_x0 + self.papier_x
    @property
    def pisak_x_min(self): return self.papier_x0 + self.margines
    @property
    def pisak_x_max(self): return self.papier_x1 - self.margines
    @property
    def x_wewn_p(self): return self.pisak_x_max + self.glowica_pol_w + self.luz_glowicy
    @property
    def rama_x(self): return self.x_wewn_p + self.prof
    @property
    def kolo_podz(self): return self.kolo_zeby * 2.0 / math.pi      # srednica podzialowa GT2
    @property
    def wystaje_bok(self): return self.silnik / 2 - self.kolo_x_os    # tyle silnik X wystaje poza rame
    @property
    def gabaryt_x(self): return self.rama_x + 2 * self.wystaje_bok
    @property
    def belka_x0(self): return self.belka_x_odstep
    @property
    def belka_x1(self): return self.rama_x - self.belka_x_odstep_p
    @property
    def napinacz_zasieg(self):        # od osi rolki (polozenie srodkowe) do zewnetrznej powierzchni scianki ze sruba
        return self.kolo_d / 2 + self.napinacz_tyl + self.napinacz_skok + self.napinacz_sciana
    # pas serwisowy: od lewej pasek do rozpisywania, magazynek
    @property
    def pasek_x0(self): return self.papier_x0 + 15.0
    @property
    def pasek_xc(self): return self.pasek_x0 + self.pasek_l / 2
    @property
    def gniazda_x(self):
        x0 = self.pasek_x0 + self.pasek_l + 40.0
        return [x0 + i * self.gniazda_podzialka for i in range(self.gniazda_n)]
    @property
    def magazynek_z0(self): return self.z_rama + self.magazynek_pod
    # zbiornik wody (obrys wanienki bez uch i kroccow)
    @property
    def zb_x1(self): return self.x_wewn_p                       # przy prawej belce bocznej
    @property
    def zb_x0(self): return self.zb_x1 - self.zb_dl
    @property
    def zb_y1(self): return self.plyta_y1 - self.prof           # przy przedniej scianie poprzeczki tylnej
    @property
    def zb_y0(self): return self.zb_y1 - self.zb_g
    @property
    def zb_z0(self): return self.z_rama + self.zb_luz_dol
    @property
    def zb_z1(self): return self.z_poprzeczki - self.zb_luz_gora    # gora pokrywki
    @property
    def zb_zt(self): return self.zb_z1 - self.zb_pokrywka           # gora wanienki = spod pokrywki
    @property
    def zb_z_max(self): return self.zb_zt - 3.5                     # najwyzszy poziom wody (pod kroccem odpowietrzenia)
    @property
    def zb_sruby(self):               # wkrety pokrywki (x, y): slupki przy sciankach i dwa posrodku, wewnatrz uszczelki
        d = self.zb_scianka + 2.5
        x0, x1, y0, y1 = self.zb_x0, self.zb_x1, self.zb_y0, self.zb_y1
        xc = (x0 + x1) / 2
        yb = [y0 + (y1 - y0) * k / 3 for k in (1, 2)]
        return ([(x, y) for x in (x0 + 12.0, xc, x1 - 12.0) for y in (y0 + d, y1 - d)]
                + [(x, y) for x in (x0 + d, x1 - d) for y in yb] + [(xc, y) for y in yb])
    @property
    def zb_pojemnosc_ml(self):        # do poziomu zb_z_max
        return ((self.zb_dl - 2 * self.zb_scianka) * (self.zb_g - 2 * self.zb_scianka)
                * (self.zb_z_max - self.zb_z0 - self.zb_dno)) / 1000.0
    # wlew (kubek) za poprzeczka tylna
    @property
    def wl_x1(self): return self.x_wewn_p - self.wl_od_belki
    @property
    def wl_x0(self): return self.wl_x1 - self.wl_x
    @property
    def wl_y0(self): return self.plyta_y1                       # przy tylnej scianie poprzeczki tylnej
    @property
    def wl_y1(self): return self.wl_y0 + self.wl_y
    @property
    def wl_z0(self): return self.z_rama + 2.0
    @property
    def wl_z1(self): return self.z_stol - self.wl_korek         # gora kubka; korek konczy sie na poziomie stolu
    # wypust sklejki stolu pod pasek do rozpisywania (za poprzeczka tylna, na lewo od magazynku)
    @property
    def wypust_x0(self): return self.prof + 6.0                  # obok jest napinacz rolki Y
    @property
    def wypust_x1(self): return self.gniazda_x[0] - 13.0 - self.wypust_odstep
    @property
    def wypust_y1(self): return self.gniazda_y + self.pas_g / 2
    @property
    def pasek_pcb_x0(self): return self.pasek_x0 - (self.pasek_pcb_x - self.pasek_l) / 2
    @property
    def pasek_pcb_y0(self): return self.wypust_y1 - self.pasek_pcb_y      # plytka dochodzi do tylnej krawedzi wypustu
    @property
    def pasek_pcb_pady_rama(self):    # pady plytki paska w ukladzie ramy
        return [(self.pasek_pcb_x0 + x, self.pasek_pcb_y0 + y) for x, y in self.pasek_pcb_pady]
    # Y
    @property
    def kolo_y_przod(self): return self.silnik / 2                    # os silnikow Y (leza w poprzek, na przodzie ramy)
    @property
    def szyna_y0(self):               # poczatek belek bocznych i prowadnic Y; przed nimi kola napedowe paska Y
        return float(math.ceil(self.kolo_y_przod + self.kolo_d / 2 + 1.0))
    @property
    def kolo_y_tyl(self):             # os rolek zwrotnych Y (srodkowe polozenie napinacza, za plyta czolowa)
        return (self.szyna_y0 + self.szyna_y_l + self.napinacz_czolo + 0.5 + max(self.napinacz_przod, self.kolo_d / 2)
                + self.napinacz_skok)
    @property
    def strefa_silnikow_y(self): return self.silnik + self.oslona_silnika_y     # do tego Y siega oslona silnikow Y
    @property
    def silnik_y_x1(self): return self.prof + self.silnik_y_sciana + self.silnik_l    # koniec lewego silnika Y od krawedzi ramy
    @property
    def pisak_y_min(self):            # wozek Y nie zjezdza z prowadnicy, a brama nie wjezdza nad oslone silnikow Y
        return float(math.ceil(max(
            self.szyna_y0 + self.wozek_l / 2 + self.belka_t / 2 + self.pisak_do_belki,
            self.strefa_silnikow_y + 3.0 + self.wspornik_bramy_t + self.belka_t + self.pisak_do_belki)))
    @property
    def papier_y0(self): return self.pisak_y_min - self.margines
    @property
    def papier_y1(self): return self.papier_y0 + self.papier_y
    @property
    def pisak_y_max(self): return self.papier_y1 - self.margines
    @property
    def stol_x0(self): return (self.papier_x0 + self.papier_x1) / 2 - self.kafel_x
    @property
    def stol_x1(self): return self.stol_x0 + 2 * self.kafel_x
    @property
    def stol_y0(self): return (self.papier_y0 + self.papier_y1) / 2 - self.kafel_y
    @property
    def stol_y1(self): return self.stol_y0 + 2 * self.kafel_y
    @property
    def szew_x(self): return (self.stol_x0 + self.stol_x1) / 2
    @property
    def szew_y(self): return (self.stol_y0 + self.stol_y1) / 2
    @property
    def plyta_y0(self): return self.stol_y0 - self.plyta_przod
    @property
    def plyta_y1(self): return self.stol_y1 + self.plyta_tyl
    @property
    def gniazda_y(self):              # pas serwisowy zaczyna sie za plyta stolu
        return max(self.papier_y1 + self.pas_odstep, self.plyta_y1 + 1.0 + self.pas_g / 2)
    @property
    def pady_hv(self):                # pady HV wszystkich kafli w ukladzie ramy
        out = []
        for i in range(2):
            for px, py in self.kafel_pady:
                out.append((self.stol_x0 + i * self.kafel_x + px, self.szew_y + py))                  # rzad tylny
                out.append((self.stol_x0 + (i + 1) * self.kafel_x - px, self.szew_y - py))            # rzad przedni, obrocony
        return out
    @property
    def podpory(self):                # poprzeczki pod plyta stolu: (nazwa, x0, y0, x1, y1)
        m, W = self.prof, self.rama_x
        return [("poprzeczka przednia 2020", m, self.plyta_y0, W - m, self.plyta_y0 + m),    # miedzy belkami bocznymi,
                ("poprzeczka srodkowa 2020", m, self.szew_y - m / 2, W - m, self.szew_y + m / 2),  # w ich dolnych rowkach
                ("poprzeczka tylna 2020", m, self.plyta_y1 - m, W - m, self.plyta_y1)]
    @property
    def belki_boczne_l(self): return self.szyna_y_l
    @property
    def rama_y(self):                 # glebokosc ramy: wsporniki rolek Y z tylu, silnik X przy magazynku, pas serwisowy
        return float(math.ceil(max(self.kolo_y_tyl + self.napinacz_zasieg,
                                   self.belka_tyl(self.gniazda_y) + self.silnik_x_sciana - 1.0 + self.silnik_l,
                                   self.gniazda_y + self.pas_g / 2)))
    @property
    def gabaryt_y(self): return self.rama_y
    # Z
    @property
    def z_rama(self): return self.stopka_h
    @property
    def z_poprzeczki(self): return self.z_rama + self.prof            # gora poprzeczek 2020
    @property
    def z_boczne(self): return self.z_rama + 2 * self.prof            # gora belek bocznych 2040
    @property
    def z_szyna_y(self): return self.z_rama + 1.5 * self.prof         # os prowadnic Y (gorna komorka belki, sciana zewnetrzna)
    @property
    def z_pas_y1(self): return self.z_boczne - self.pasek_y_wglab - self.pasek_t / 2      # srodek gornego biegu paska Y
    @property
    def z_pas_y(self): return self.z_pas_y1 - self.kolo_podz / 2      # os silnikow, kol i rolek paska Y
    @property
    def z_pas_y2(self): return self.z_pas_y - self.kolo_podz / 2      # srodek dolnego biegu (w srodkowej komorze profilu)
    @property
    def z_stol(self): return self.z_poprzeczki + self.plyta_t
    @property
    def z_polka_bramy(self): return self.z_boczne + self.polka_bramy_od      # spod polki wspornika bramy
    @property
    def z_belka(self): return self.z_polka_bramy + self.polka_bramy_t
    @property
    def z_szyna_x(self): return self.z_belka + self.belka_h / 2
    @property
    def z_silnik_x(self): return self.z_belka + self.belka_h / 2      # os silnika X = os belki (pasek w gornym i dolnym rowku)
    @property
    def gabaryt_z(self): return self.z_stol + self.pisak_l + 10.0
    @property
    def przeswit_pod_belka(self): return self.z_belka - self.z_stol

    # polozenia bramy (wszystko liczone od osi pisaka)
    def belka_tyl(self, pisak_y): return pisak_y - self.pisak_do_belki
    def belka_przod(self, pisak_y): return self.belka_tyl(pisak_y) - self.belka_t
    def belka_os(self, pisak_y): return self.belka_tyl(pisak_y) - self.belka_t / 2
    def wozek_y_os(self, pisak_y): return self.belka_os(pisak_y)      # wozek Y pod osia belki X
    def silnik_x_czolo(self, pisak_y): return self.belka_tyl(pisak_y) + self.silnik_x_sciana - 1.0

    def pozycja_y(self, p):
        return {"przod": self.pisak_y_min, "srodek": (self.pisak_y_min + self.pisak_y_max) / 2,
                "tyl": self.pisak_y_max, "magazynek": self.gniazda_y}.get(p, p)

    def pozycja_x(self, p):
        return {"lewo": self.pisak_x_min, "srodek": (self.pisak_x_min + self.pisak_x_max) / 2,
                "prawo": self.pisak_x_max, "pasek": self.pasek_xc, "gniazdo": self.gniazda_x[0]}.get(p, p)


P = Parametry()

KOLORY = {
    "profil": (0.78, 0.80, 0.82, 1.0), "szyna": (0.45, 0.47, 0.50, 1.0), "wozek": (0.20, 0.55, 0.30, 1.0),
    "druk": (0.95, 0.55, 0.15, 1.0), "zbiornik": (0.20, 0.70, 0.80, 1.0), "druk2": (0.85, 0.35, 0.20, 1.0), "pokrywka": (0.15, 0.50, 0.65, 1.0),
    "wlew": (0.30, 0.75, 0.55, 1.0), "silnik": (0.12, 0.12, 0.13, 1.0), "kolo": (0.70, 0.70, 0.72, 1.0),
    "plyta": (0.76, 0.62, 0.42, 1.0), "kafel": (0.10, 0.45, 0.20, 1.0), "papier": (0.97, 0.97, 0.93, 1.0),
    "guma": (0.15, 0.15, 0.15, 1.0), "alu": (0.60, 0.63, 0.68, 1.0), "pisak": (0.10, 0.10, 0.45, 1.0),
    "pasek": (0.25, 0.25, 0.28, 1.0),
    "rez_mag": (0.20, 0.45, 0.95, 0.35), "rez_pasek": (0.95, 0.85, 0.20, 0.55),
    "rez_zbiornik": (0.20, 0.80, 0.85, 0.35), "rez_glowica": (0.95, 0.20, 0.20, 0.18),
}



@dataclass
class Czesc:
    nazwa: str
    bryla: cq.Shape
    kolor: str
    rodzaj: str = "czesc"        # "czesc" | "rezerwa" | "odniesienie"
    ruch: str = "stale"          # "stale" | "brama" | "glowica"
    styk: tuple = ()             # nazwy (prefiksy) czesci, z ktorymi nakladanie obwiedni jest dozwolone
    dokladnie: bool = False      # True: kolizje tej czesci liczone na prawdziwych brylach, nie na obwiedniach
    bb: tuple = field(default=None)

    def __post_init__(self):
        b = self.bryla.BoundingBox()
        self.bb = (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


# ------------------------------------------------------------------ bryly
def ustaw(shape: cq.Shape, x0=None, y0=None, z0=None) -> cq.Shape:
    """Przesuwa bryle tak, by minimum obwiedni trafilo w podane wspolrzedne."""
    b = shape.BoundingBox()
    return shape.translate(cq.Vector((x0 - b.xmin) if x0 is not None else 0,
                                     (y0 - b.ymin) if y0 is not None else 0,
                                     (z0 - b.zmin) if z0 is not None else 0))


def box(x0, y0, z0, x1, y1, z1) -> cq.Shape:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()


def walec(xc, yc, z0, d, h) -> cq.Shape:
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((xc, yc, z0)).val()


def walec_y(xc, y0, zc, d, h) -> cq.Shape:
    """Walec o osi rownoleglej do Y."""
    return cq.Workplane("XZ").circle(d / 2).extrude(-h).translate((xc, y0, zc)).val()


def nema17(wal_l=22.0) -> cq.Shape:
    """Silnik NEMA17 w ukladzie lokalnym: korpus od Z=-dlugosc do 0, wal w +Z."""
    s = P.silnik
    kor = cq.Workplane("XY").rect(s, s).extrude(-P.silnik_l).edges("|Z").chamfer(4.0)
    kor = kor.union(cq.Workplane("XY").circle(11).extrude(2))
    if wal_l > 0:
        kor = kor.union(cq.Workplane("XY").circle(2.5).extrude(2 + wal_l))
    return kor.val()


# ---------------------------------------------------------------- kontrola
def nakladanie(a, b, tol=0.05):
    return all(min(a[i + 3], b[i + 3]) - max(a[i], b[i]) > tol for i in range(3))


def odstep(a, b):
    return max(max(a[i] - b[i + 3], b[i] - a[i + 3], 0.0) for i in range(3))


# ---------------------------------------------------------------- podglad
def pokaz(show, czesci):
    """Pokazuje czesci w CQ-editor, kazda jako osobny obiekt (da sie je wylaczac na liscie).

    show - funkcja show_object z CQ-editor. Czesci pelne dostaja sam kolor (bez klucza "alpha"),
    bo rozne wersje CQ-editor roznie rozumieja te wartosc. Rezerwy miejsca maja 0.5, czyli
    polprzezroczystosc niezaleznie od interpretacji.
    """
    for cz in czesci:
        opcje = {"color": tuple(int(255 * v) for v in KOLORY[cz.kolor][:3])}
        if cz.rodzaj == "rezerwa":
            opcje["alpha"] = 0.5
        show(cz.bryla, name=cz.nazwa, options=opcje)
    return czesci


def modul(nazwa):
    """Importuje modul czesci i wczytuje go na nowo (CQ-editor trzyma moduly w pamieci,
    wiec bez tego nie widzialby zmian w plikach)."""
    return importlib.reload(importlib.import_module(nazwa))
