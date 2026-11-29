# Glossary: Polish names used in the code

The documentation is in English. The source code grew up in Polish: file names, identifiers, comments, test names and the service's messages. The desktop exporter's interface is bilingual (English by default).

This page lists the words you will meet most often.

## Files and folders

| Name | Meaning |
|---|---|
| `fvsp_rama.py` | frame |
| `fvsp_obudowa.py`, `obudowa_stl/` | enclosure |
| `fvsp_wsporniki.py`, `wsporniki_stl/` | brackets (printed drive parts) |
| `fvsp_naped.py` | drive |
| `fvsp_glowica.py` | head |
| `fvsp_magazynek.py` | pen magazine |
| `fvsp_zbiornik.py`, `zbiornik_stl/` | water tank |
| `fvsp_wspolne.py` | shared (CAD parameters and helpers) |
| `fvsp_okno_wx.py` | window (the exporter GUI) |
| `fvsp_pisaki.json` | pens (exporter settings file) |
| `fvsp_kreslenie.py` | drawing |
| `fvsp_planer.py` | motion planner |
| `fvsp_ploter.py` | plotter (state machine of the service) |
| `fvsp_usluga.py` | service (entry point on the Raspberry Pi) |
| `fvsp_dostep.py` | access (login and password) |
| `fvsp_stale.py` | constants |
| `fvsp_ustawienia.json` | settings (of the service) |
| `strona.html` | web page |
| `symulator_pico.py` | Pico simulator |
| `gen_stol_pcb.py` | table PCB generator |
| `gen_zasilacz_hv_kicad.py` | HV supply generator |
| `fvsp_esc_kafel_stol_v3` | table tile v3 |
| `fvsp_esc_pasek` | (pen test) strip board |

## Printed part names

| Name | Meaning |
|---|---|
| `bok` / `front` / `tyl` | side / front / rear |
| `lewy` / `prawy` / `srodek`, `srodkowy` | left / right / middle |
| `przod` | front (of a side) |
| `pokrywa` | cover |
| `wspornik_silnika_Y` | Y motor bracket |
| `wspornik_bramy` | gantry bracket |
| `napinacz_rolki_Y` | Y idler tensioner |
| `sanki_rolki` | idler slide |
| `zacisk_paska` | belt clamp |
| `wanienka` / `pokrywka` / `wlew` / `korek` | tub / lid / filler / plug |

## Words in identifiers and comments

| Polish | English |
|---|---|
| arkusz | sheet |
| bazowanie, bazuj | homing, home |
| belka | beam |
| blad, błąd | error |
| brama | gantry |
| czesc, część | part |
| czuwak | watchdog |
| dojazd | travel move (pen up) |
| gniazdo | slot (in the magazine), pocket |
| grubosc, grubość | width (of a pen or line), thickness |
| haslo, hasło | password |
| kafel | tile |
| kolejka | queue |
| kolor | colour |
| kontrola, sprawdz | check |
| krancowka, krańcówka | endstop |
| kreska | stroke, line length |
| kreskowanie | hatching |
| lamana, łamana | polyline |
| margines | margin |
| niedomiar | underrun |
| okno | window (also the export window on the plan) |
| pasek | belt; strip |
| pasek do rozpisywania | pen test (priming) strip |
| pisak | pen |
| plyta, płyta | board, plate |
| podglad, podgląd | preview |
| poprzeczka | crossbar |
| porcja | motion segment (2 ms slice) |
| predkosc, prędkość | speed |
| profil | profile (aluminium extrusion; speed profile) |
| prowadnica, szyna | linear rail |
| przerywana | dashed |
| przyrost | increment |
| rolka | idler |
| silnik | motor |
| skuwka | (pen) cap |
| stan | state |
| sterownik | controller; driver |
| stol, stół | table |
| sciezka, ścieżka | path |
| uzbroj, uzbrój | arm (the emergency-stop relay) |
| wozek, wózek | carriage |
| wyslij, wyślij | send |
| zadanie | job |
| zapisz / wczytaj | save / load |
| zasilacz | power supply |
| zbuduj | build |
| zespol, zespół | assembly |
| zloz, złożenie | assemble, assembly (of the whole model) |
