#!/usr/bin/env python3
"""FVSP 3000 - jezyki interfejsu: angielski (domyslny) i polski.

Napisy w kodzie sa po angielsku; tr("...") zwraca tlumaczenie dla wybranego jezyka.
Nowy napis: uzyc tr("English text") i dopisac polski odpowiednik do slownika PL.
Brak wpisu w PL nie jest bledem - napis zostaje po angielsku (test pilnuje kompletnosci).
"""

JEZYKI = ("en", "pl")
NAZWY = {"en": "English", "pl": "Polski"}
DOMYSLNY = "en"
_jezyk = DOMYSLNY

PL = {
    # pasek narzedzi i okno glowne
    "FVSP 3000 - export window": "FVSP 3000 – okno eksportu",
    "Open PDF": "Otwórz PDF",
    "Page": "Strona",
    "Sheet [mm]": "Arkusz [mm]",
    "Margin": "Margines",
    "Angle [deg]": "Kąt [°]",
    "+90 (Ctrl+R)": "+90 (Ctrl+R)",
    "Text": "Tekst",
    "Fill outlines": "Obrysy wypełnień",
    "Preview by pens": "Podgląd wg pisaków",
    "Whole plan": "Cały plan",
    "Sheet preview (Ctrl+P)": "Podgląd arkusza (Ctrl+P)",
    "Export job": "Eksport zadania",
    "Export SVG": "Eksport SVG",
    "Send to plotter": "Wyślij do plotera",
    "Plotter address (name or IP):": "Adres plotera (nazwa albo IP):",
    "The plotter address is empty.": "Adres plotera jest pusty.",
    "The plotter refused the job: {powod}": "Ploter nie przyjął zadania: {powod}",
    "No connection to the plotter at {adres} ({blad})": "Brak połączenia z ploterem pod adresem {adres} ({blad})",
    "Sent to the plotter {adres} (profile {profil}): {sciezki} paths, {pisaki} pens, approx. {minuty:.0f} min.":
        "Wysłano do plotera {adres} (profil {profil}): {sciezki} ścieżek, {pisaki} pisaków, ok. {minuty:.0f} min.",
    "The plotter is drawing.": "Ploter rysuje.",
    "The plotter is homing and will start by itself.": "Ploter się bazuje i zacznie sam.",
    "Press Start on the plotter.": "Naciśnij Start na ploterze.",
    "The plotter rejected the login or password (see Settings).": "Ploter odrzucił login albo hasło (zobacz Ustawienia).",
    "The plotter still has the factory password. Open {adres} in a browser, log in as fvsp / fvsp and set your own password.":
        "Ploter ma jeszcze hasło fabryczne. Otwórz {adres} w przeglądarce, zaloguj się jako fvsp / fvsp i ustaw własne hasło.",
    "Settings": "Ustawienia",
    "Program": "Program",
    "Plotter": "Ploter",
    "Login": "Login",
    "Password": "Hasło",
    "The password is kept only until the program closes (install the keyring package to store it).":
        "Hasło jest pamiętane tylko do zamknięcia programu (zainstaluj pakiet keyring, żeby je zapisywać).",
    "Start drawing right after sending": "Zacznij rysować od razu po wysłaniu",
    "Speed profile": "Profil prędkości",
    "Speed profiles": "Profile prędkości",
    "New": "Nowy",
    "Delete": "Usuń",
    "Profile name": "Nazwa profilu",
    "New profile": "Nowy profil",
    "The profile name must be unique and not empty.": "Nazwa profilu musi być niepusta i inna niż pozostałe.",
    "The plotter clips these values to its own limits.": "Ploter przycina te wartości do własnych granic.",
    "Drawing speed [mm/s]": "Prędkość kreślenia [mm/s]",
    "Travel speed, pen up [mm/s]": "Prędkość przejazdu z pisakiem w górze [mm/s]",
    "Drawing acceleration [mm/s2]": "Przyspieszenie przy kreśleniu [mm/s2]",
    "Travel acceleration [mm/s2]": "Przyspieszenie przejazdu [mm/s2]",
    "Corner rounding [mm]": "Ścinanie narożników [mm]",
    "Pause after pen down [s]": "Postój po opuszczeniu pisaka [s]",
    "Plotter job": "Zadanie plotera",
    "Pens (F9)": "Pisaki (F9)",
    "Pens": "Pisaki",
    "Language": "Język",
    "Open plan": "Otwórz plan",
    "Cannot open the file:\n{blad}": "Nie można otworzyć pliku:\n{blad}",
    "Error": "Błąd",
    "Open a PDF plan (Ctrl+O)": "Otwórz plan PDF (Ctrl+O)",
    "Plan {w:.0f} x {h:.0f} mm   |   frame centre: X {cx:.1f}  Y {cy:.1f} mm, angle {kat:.1f} deg, sheet {fw:.0f} x {fh:.0f} mm":
        "Plan {w:.0f} × {h:.0f} mm   |   środek ramki: X {cx:.1f}  Y {cy:.1f} mm, kąt {kat:.1f}°, arkusz {fw:.0f} × {fh:.0f} mm",
    "The magazine is empty. Set at least one pen.": "Magazynek jest pusty. Ustaw przynajmniej jeden pisak.",
    "Save job": "Zapisz zadanie",
    "Save SVG": "Zapisz SVG",
    "slot {nr}: {przed} -> {po} paths,\n   line {kreska:.1f} m, travel {d0:.1f} -> {d1:.1f} m":
        "gn. {nr}: {przed} -> {po} ścieżek,\n   kreska {kreska:.1f} m, dojazdy {d0:.1f} -> {d1:.1f} m",
    "Estimated time: approx. {h:.0f} h {m:.0f} min": "Szacowany czas: ok. {h:.0f} h {m:.0f} min",
    "Saved {plik}: {sciezki} paths, {kreska:.1f} m of line, {pisaki} pens, approx. {minuty:.0f} min":
        "Zapisano {plik}: {sciezki} ścieżek, {kreska:.1f} m kreski, {pisaki} pisaków, ok. {minuty:.0f} min",
    # panel pisakow
    "Magazine: width, ink colour, note (slot 1 next to the priming strip)":
        "Magazynek: grubość, kolor tuszu, opis (gniazdo 1 przy pasku do rozpisywania)",
    "empty": "pusty",
    "note": "opis",
    "Lines on the plan": "Linie na planie",
    "All automatic": "Wszystkie automatycznie",
    "Dashed lines": "Linie przerywane",
    "as drawn": "jak w projekcie",
    "longer dashes, factor:": "dłuższe kreski, mnożnik:",
    "solid line, with pen:": "linia ciągła, pisakiem:",
    "same pen": "ten sam pisak",
    "Dense hatching (e.g. string winding)": "Gęste kreskowania (np. owijka strun)",
    "zigzag, pen stays down": "zygzakiem, bez podnoszenia pisaka",
    "thinned, every n-th stroke:": "rzadziej, co n-ta kreska:",
    "skip": "pomiń",
    "Paths": "Ścieżki",
    "Join into polylines, ends within [mm]": "Łącz w łamane, końce do [mm]",
    "{n} pcs": "{n} szt.",
    "no pens": "brak pisaków",
    "auto -> {pisak}": "auto -> {pisak}",
    # podglad arkusza
    "Sheet preview before saving": "Podgląd arkusza przed zapisem",
    "Show pen-up travel": "Pokaż przejazdy z podniesionym pisakiem",
    "Total: {sciezki} paths, {kreska:.1f} m of line, {pisaki} pens": "Razem: {sciezki} ścieżek, {kreska:.1f} m kreski, {pisaki} pisaków",
    ", converted dashed lines: {n}": ", przerobione linie przerywane: {n}",
    ", converted hatchings: {n}": ", przerobione kreskowania: {n}",
    " (at {v:.0f} mm/s and {t} s per pen lift)": " (przy {v:.0f} mm/s i {t} s na podniesienie pisaka)",
    "Save...": "Zapisz...",
    "Close": "Zamknij",
    # logika (fvsp_core)
    "fill outlines": "obrysy wypełnień",
    "text": "tekst",
    "{nr}: empty": "{nr}: pusty",
    "slot {nr} ({grubosc:.2f} mm): {przed} -> {po} paths, line {kreska:.1f} m, travel {d0:.1f} -> {d1:.1f} m":
        "gniazdo {nr} ({grubosc:.2f} mm): {przed} -> {po} ścieżek, kreska {kreska:.1f} m, dojazdy {d0:.1f} -> {d1:.1f} m",
    ", labels {n}": ", napisy {n}",
}


def ustaw(jezyk):
    """Wybiera jezyk interfejsu ("en" albo "pl"); nieznany kod = domyslny."""
    global _jezyk
    _jezyk = jezyk if jezyk in JEZYKI else DOMYSLNY
    return _jezyk


def jezyk():
    return _jezyk


def tr(napis, **kw):
    """Napis w wybranym jezyku; argumenty nazwane sa wstawiane przez str.format."""
    tekst = PL.get(napis, napis) if _jezyk == "pl" else napis
    return tekst.format(**kw) if kw else tekst
