#!/usr/bin/env python3
"""FVSP 3000 - okno eksportu (wxPython).

Otwiera wektorowy PDF, pozwala przesuwac i obracac ramke arkusza po planie,
przypisac linie do pisakow w magazynku i wyeksportowac przyciety SVG 1:1
z lamanymi polaczonymi i ulozonymi w kolejnosci rysowania.

Wymagania:  pip install pymupdf shapely Hershey-Fonts wxPython
Uruchomienie:  python fvsp_okno_wx.py [plan.pdf]

Sterowanie: kolko = zoom, przeciaganie tla = przesuwanie widoku,
przeciaganie ramki = wybor fragmentu, pole Kat = obrot ramki o dowolny kat,
Ctrl+R = dodatkowe 90 stopni. Magazynek i mapa linii sa w panelu "Pisaki":
mozna go przeciagnac na lewa lub prawa strone, odczepic jako osobne okno
albo schowac (F9 lub przycisk Pisaki). Ctrl+P = podglad arkusza przed zapisem
(to, co narysuje ploter, z szacowanym czasem). Ustawienia i uklad okna zapisuja
sie w fvsp_pisaki.json obok programu. Interfejs po angielsku albo po polsku
(lista Language na pasku; napisy w fvsp_i18n.py). Po otwarciu planu okno jest
maksymalizowane, a plan dopasowany do widoku (ustawienie "maksymalizuj" w json).
"""
import math
import sys
from pathlib import Path

import pymupdf

import fvsp_core as core
import fvsp_i18n as i18n
from fvsp_i18n import tr

# ------------------------------------------------------------- GUI (wxPython)

PREVIEW_DPI = 100


def run_gui(argv, hook=None):
    import wx
    import wx.aui

    class Canvas(wx.Panel):
        """Podglad planu z przesuwana i obracana ramka arkusza.

        Uklad planu jest w mm; ekran = offset + mm * scale.
        """

        def __init__(self, parent, on_change):
            super().__init__(parent, style=wx.FULL_REPAINT_ON_RESIZE | wx.WANTS_CHARS)
            self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
            self.on_change = on_change
            self.bmp = None
            self.plan_w = self.plan_h = 0.0
            self.scale = 1.0            # px na mm
            self.ox = self.oy = 0.0     # px
            self.cx = self.cy = 0.0     # srodek ramki na planie [mm]
            self.fw, self.fh, self.margin, self.angle = 594.0, 420.0, 5.0, 0.0
            self._drag = None           # ("frame"|"pan", dane)
            self.Bind(wx.EVT_PAINT, self.on_paint)
            self.Bind(wx.EVT_LEFT_DOWN, self.on_down)
            self.Bind(wx.EVT_LEFT_UP, self.on_up)
            self.Bind(wx.EVT_MOTION, self.on_motion)
            self.Bind(wx.EVT_MOUSEWHEEL, self.on_wheel)
            self.Bind(wx.EVT_MOUSE_CAPTURE_LOST, lambda e: setattr(self, "_drag", None))

        # -- przeliczenia
        def to_plan(self, px, py):
            return ((px - self.ox) / self.scale, (py - self.oy) / self.scale)

        def to_screen(self, x, y):
            return (self.ox + x * self.scale, self.oy + y * self.scale)

        def frame_corners(self, inset=0.0):
            th = math.radians(self.angle)
            co, si = math.cos(th), math.sin(th)
            hw, hh = self.fw / 2 - inset, self.fh / 2 - inset
            return [(self.cx + co * u - si * v, self.cy + si * u + co * v)
                    for u, v in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]

        def in_frame(self, x, y):
            th = math.radians(self.angle)
            co, si = math.cos(th), math.sin(th)
            dx, dy = x - self.cx, y - self.cy
            u, v = co * dx + si * dy, -si * dx + co * dy
            return abs(u) <= self.fw / 2 and abs(v) <= self.fh / 2

        # -- dane
        def set_page(self, bmp, plan_w, plan_h):
            self.bmp, self.plan_w, self.plan_h = bmp, plan_w, plan_h
            self.cx, self.cy = self.fw / 2, self.fh / 2
            self.fit()

        def fit(self):
            if not self.bmp:
                return
            cw, ch = self.GetClientSize()
            self.scale = 0.95 * min(cw / self.plan_w, ch / self.plan_h)
            self.ox = (cw - self.plan_w * self.scale) / 2
            self.oy = (ch - self.plan_h * self.scale) / 2
            self.Refresh()

        # -- rysowanie
        def on_paint(self, _ev):
            dc = wx.AutoBufferedPaintDC(self)
            dc.SetBackground(wx.Brush(wx.Colour(90, 90, 90)))
            dc.Clear()
            if not self.bmp:
                return
            gc = wx.GraphicsContext.Create(dc)
            gc.SetInterpolationQuality(wx.INTERPOLATION_FAST if self._drag else wx.INTERPOLATION_GOOD)
            gc.DrawBitmap(self.bmp, self.ox, self.oy,
                          self.plan_w * self.scale, self.plan_h * self.scale)
            red = wx.Colour(200, 30, 30)
            outer = [self.to_screen(*p) for p in self.frame_corners()]
            inner = [self.to_screen(*p) for p in self.frame_corners(self.margin)]
            path = gc.CreatePath()
            path.MoveToPoint(*outer[0])
            for p in outer[1:]:
                path.AddLineToPoint(*p)
            path.CloseSubpath()
            gc.SetBrush(wx.Brush(wx.Colour(200, 30, 30, 22)))
            gc.SetPen(wx.Pen(red, 1, wx.PENSTYLE_SHORT_DASH))
            gc.DrawPath(path)
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
            gc.SetPen(wx.Pen(red, 1))
            gc.StrokeLines([wx.Point2D(*p) for p in inner + inner[:1]])

        # -- mysz
        def on_down(self, ev):
            if not self.bmp:
                return
            self.SetFocus()
            x, y = self.to_plan(ev.GetX(), ev.GetY())
            if self.in_frame(x, y):
                self._drag = ("frame", (x - self.cx, y - self.cy))
            else:
                self._drag = ("pan", (ev.GetX() - self.ox, ev.GetY() - self.oy))
            if not self.HasCapture():
                self.CaptureMouse()

        def on_up(self, _ev):
            if self.HasCapture():
                self.ReleaseMouse()
            self._drag = None
            self.Refresh()

        def on_motion(self, ev):
            if not self._drag or not ev.Dragging():
                return
            kind, data = self._drag
            if kind == "frame":
                x, y = self.to_plan(ev.GetX(), ev.GetY())
                self.cx, self.cy = x - data[0], y - data[1]
                self.on_change()
            else:
                self.ox, self.oy = ev.GetX() - data[0], ev.GetY() - data[1]
            self.Refresh()

        def on_wheel(self, ev):
            if not self.bmp:
                return
            f = 1.2 if ev.GetWheelRotation() > 0 else 1 / 1.2
            new = min(max(self.scale * f, 0.05), 60.0)
            f = new / self.scale
            mx, my = ev.GetX(), ev.GetY()
            self.ox = mx - (mx - self.ox) * f     # zoom wokol kursora
            self.oy = my - (my - self.oy) * f
            self.scale = new
            self.Refresh()

    class PanelPisakow(wx.ScrolledWindow):
        """Panel boczny: magazynek (gniazda) i mapa linii na pisaki."""

        def __init__(self, parent, konf, on_change):
            super().__init__(parent, style=wx.VSCROLL)
            self.SetScrollRate(0, 12)
            self.konf = konf
            self.on_change = on_change
            self.plan = None
            self.wiersze = []           # (grupa, wx.Choice)
            self.col = wx.BoxSizer(wx.VERTICAL)

            def naglowek(tekst):
                st = wx.StaticText(self, label=tekst)
                st.SetFont(st.GetFont().Bold())
                self.col.Add(st, 0, wx.ALL, 6)

            naglowek(tr("Magazine: width, ink colour, note (slot 1 next to the priming strip)"))
            siatka = wx.FlexGridSizer(cols=4, vgap=3, hgap=6)
            self.grubosci = [tr("empty")] + [f"{g:.2f} mm" for g in core.GRUBOSCI_ISO]
            self.ch_gniazd, self.kol_gniazd, self.op_gniazd = [], [], []
            for g in konf.gniazda:
                siatka.Add(wx.StaticText(self, label=f"{g.nr}"), 0, wx.ALIGN_CENTER_VERTICAL)
                ch = wx.Choice(self, choices=self.grubosci)
                ch.SetSelection(self._indeks_grubosci(g.grubosc))
                ch.Bind(wx.EVT_CHOICE, self.on_magazynek)
                kol = wx.ColourPickerCtrl(self, colour=wx.Colour(g.kolor), size=(40, -1))
                kol.Bind(wx.EVT_COLOURPICKER_CHANGED, self.on_magazynek)
                op = wx.TextCtrl(self, value=g.opis, size=(110, -1))
                op.SetHint(tr("note"))
                op.Bind(wx.EVT_KILL_FOCUS, self.on_opis)
                siatka.AddMany([(ch, 0), (kol, 0), (op, 0)])
                self.ch_gniazd.append(ch)
                self.kol_gniazd.append(kol)
                self.op_gniazd.append(op)
            self.col.Add(siatka, 0, wx.LEFT | wx.RIGHT, 8)

            naglowek(tr("Lines on the plan"))
            self.siatka_linii = wx.FlexGridSizer(cols=4, vgap=3, hgap=6)
            self.col.Add(self.siatka_linii, 0, wx.LEFT | wx.RIGHT, 8)
            self.btn_auto = wx.Button(self, label=tr("All automatic"))
            self.btn_auto.Bind(wx.EVT_BUTTON, self.on_wszystkie_auto)
            self.col.Add(self.btn_auto, 0, wx.ALL, 8)

            naglowek(tr("Dashed lines"))
            self.ch_przer = wx.Choice(self, choices=[tr("as drawn"), tr("longer dashes, factor:"),
                                                     tr("solid line, with pen:")])
            self.ch_przer.SetSelection(core.PRZERYWANE.index(konf.przerywane))
            self.sp_mnoz = wx.SpinCtrlDouble(self, min=1.5, max=20.0, initial=konf.przerywane_mnoznik,
                                             inc=0.5, size=(70, -1))
            self.sp_mnoz.SetDigits(1)
            self.ch_alt = wx.Choice(self, size=(170, -1))
            rp = wx.BoxSizer(wx.HORIZONTAL)
            rp.Add(self.ch_przer, 0, wx.ALIGN_CENTER_VERTICAL)
            rp.Add(self.sp_mnoz, 0, wx.LEFT, 6)
            rp.Add(self.ch_alt, 0, wx.LEFT, 6)
            self.col.Add(rp, 0, wx.LEFT | wx.RIGHT, 8)
            self.ch_przer.Bind(wx.EVT_CHOICE, self.on_przerywane)
            self.sp_mnoz.Bind(wx.EVT_SPINCTRLDOUBLE, self.on_przerywane)
            self.ch_alt.Bind(wx.EVT_CHOICE, self.on_przerywane)
            self.odswiez_przerywane()

            naglowek(tr("Dense hatching (e.g. string winding)"))
            self.ch_kresk = wx.Choice(self, choices=[tr("as drawn"), tr("zigzag, pen stays down"),
                                                     tr("thinned, every n-th stroke:"), tr("skip")])
            self.ch_kresk.SetSelection(core.KRESKOWANIA.index(konf.kreskowanie))
            self.sp_co = wx.SpinCtrl(self, min=2, max=20, initial=konf.kreskowanie_co, size=(70, -1))
            rk = wx.BoxSizer(wx.HORIZONTAL)
            rk.Add(self.ch_kresk, 0, wx.ALIGN_CENTER_VERTICAL)
            rk.Add(self.sp_co, 0, wx.LEFT, 6)
            self.col.Add(rk, 0, wx.LEFT | wx.RIGHT, 8)
            self.ch_kresk.Bind(wx.EVT_CHOICE, self.on_kreskowanie)
            self.sp_co.Bind(wx.EVT_SPINCTRL, self.on_kreskowanie)
            self.sp_co.Show(konf.kreskowanie == "rzadsze")

            naglowek(tr("Paths"))
            rz = wx.BoxSizer(wx.HORIZONTAL)
            self.cb_lacz = wx.CheckBox(self, label=tr("Join into polylines, ends within [mm]"))
            self.cb_lacz.SetValue(True)
            self.sp_tol = wx.SpinCtrlDouble(self, min=0.0, max=2.0, initial=konf.tolerancja,
                                            inc=0.01, size=(70, -1))
            self.sp_tol.SetDigits(2)
            self.sp_tol.Bind(wx.EVT_SPINCTRLDOUBLE, self.on_tol)
            rz.Add(self.cb_lacz, 0, wx.ALIGN_CENTER_VERTICAL)
            rz.Add(self.sp_tol, 0, wx.LEFT, 6)
            self.col.Add(rz, 0, wx.LEFT | wx.RIGHT, 8)
            self.raport = wx.StaticText(self, label="")
            self.col.Add(self.raport, 0, wx.ALL, 8)
            self.SetSizer(self.col)

        def _indeks_grubosci(self, grubosc):
            for i, g in enumerate(core.GRUBOSCI_ISO):
                if abs(g - grubosc) < 1e-6:
                    return i + 1
            return 0

        # -- magazynek
        def on_magazynek(self, _ev=None):
            for g, ch, kol in zip(self.konf.gniazda, self.ch_gniazd, self.kol_gniazd):
                i = ch.GetSelection()
                g.grubosc = core.GRUBOSCI_ISO[i - 1] if i > 0 else 0.0
                g.kolor = kol.GetColour().GetAsString(wx.C2S_HTML_SYNTAX).lower()
            self.odswiez_mape()
            self.odswiez_przerywane()
            self.on_change()

        def on_opis(self, ev):
            for g, op in zip(self.konf.gniazda, self.op_gniazd):
                g.opis = op.GetValue()
            self.konf.zapisz()
            self.odswiez_mape()
            self.odswiez_przerywane()
            ev.Skip()

        # -- linie przerywane
        def odswiez_przerywane(self):
            """Lista pisakow dla linii ciaglej i widocznosc pol zalezna od trybu."""
            pisaki = self.konf.zaladowane()
            self.ch_alt.Set([tr("same pen")] + [g.etykieta for g in pisaki])
            numery = [g.nr for g in pisaki]
            if self.konf.przerywane_pisak in numery:
                self.ch_alt.SetSelection(1 + numery.index(self.konf.przerywane_pisak))
            else:
                self.konf.przerywane_pisak = 0
                self.ch_alt.SetSelection(0)
            tryb = self.konf.przerywane
            self.sp_mnoz.Show(tryb == "dluzsze")
            self.ch_alt.Show(tryb == "ciagla")
            self.Layout()

        def on_przerywane(self, _ev=None):
            self.konf.przerywane = core.PRZERYWANE[self.ch_przer.GetSelection()]
            self.konf.przerywane_mnoznik = self.sp_mnoz.GetValue()
            i = self.ch_alt.GetSelection()
            self.konf.przerywane_pisak = self.konf.zaladowane()[i - 1].nr if i > 0 else 0
            self.odswiez_przerywane()
            self.konf.zapisz()

        def on_kreskowanie(self, _ev=None):
            self.konf.kreskowanie = core.KRESKOWANIA[self.ch_kresk.GetSelection()]
            self.konf.kreskowanie_co = self.sp_co.GetValue()
            self.sp_co.Show(self.konf.kreskowanie == "rzadsze")
            self.Layout()
            self.konf.zapisz()

        def on_tol(self, _ev=None):
            self.konf.tolerancja = self.sp_tol.GetValue()
            self.konf.zapisz()

        # -- mapa linii
        def set_plan(self, plan):
            self.plan = plan
            self.siatka_linii.Clear(delete_windows=True)
            self.wiersze = []
            for grupa in plan.lista_grup():
                probka = wx.Panel(self, size=(18, 14), style=wx.BORDER_SIMPLE)
                probka.SetBackgroundColour(wx.Colour(grupa.kolor))
                if grupa.rodzaj == "tekst":
                    ile = tr("{n} pcs", n=len(plan.texts))
                else:
                    ile = f"{plan.dlugosc.get(grupa, 0) / 1000:.1f} m"
                ch = wx.Choice(self, size=(210, -1))
                ch.Bind(wx.EVT_CHOICE, lambda ev, g=grupa: self.on_wybor(g, ev))
                self.siatka_linii.AddMany([
                    (probka, 0, wx.ALIGN_CENTER_VERTICAL),
                    (wx.StaticText(self, label=grupa.opis), 0, wx.ALIGN_CENTER_VERTICAL),
                    (wx.StaticText(self, label=ile), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALIGN_RIGHT),
                    (ch, 0)])
                self.wiersze.append((grupa, ch))
            self.odswiez_mape()

        def odswiez_mape(self):
            """Wypelnia listy wyboru zgodnie z aktualnym magazynkiem i mapa."""
            if not self.plan:
                return
            typ = self.plan.typowy_tekst()
            pisaki = self.konf.zaladowane()
            for grupa, ch in self.wiersze:
                auto = self.konf.auto(grupa, typ)
                auto_txt = tr("no pens") if auto is None else self.konf.gniazdo(auto).etykieta
                ch.Set([tr("auto -> {pisak}", pisak=auto_txt), tr("skip")] + [g.etykieta for g in pisaki])
                nr, reczne = self.konf.przypisanie(grupa, typ)
                if not reczne:
                    ch.SetSelection(0)
                elif nr is None:
                    ch.SetSelection(1)
                else:
                    ch.SetSelection(2 + [g.nr for g in pisaki].index(nr))
            self.FitInside()
            self.Layout()

        def on_wybor(self, grupa, ev):
            i = ev.GetSelection()
            pisaki = self.konf.zaladowane()
            self.konf.ustaw(grupa, None if i == 0 else core.POMIN if i == 1 else pisaki[i - 2].nr)
            self.on_change()

        def on_wszystkie_auto(self, _ev=None):
            for grupa, _ch in self.wiersze:
                self.konf.ustaw(grupa, None)
            self.odswiez_mape()
            self.on_change()

    class Plotno(wx.Panel):
        """Prosty podglad bitmapy: kolko = zoom, przeciaganie = przesuwanie."""

        def __init__(self, parent):
            super().__init__(parent, style=wx.FULL_REPAINT_ON_RESIZE)
            self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
            self.bmp, self.scale, self.ox, self.oy, self._drag = None, 1.0, 0.0, 0.0, None
            self.Bind(wx.EVT_PAINT, self.on_paint)
            self.Bind(wx.EVT_LEFT_DOWN, self.on_down)
            self.Bind(wx.EVT_LEFT_UP, self.on_up)
            self.Bind(wx.EVT_MOTION, self.on_motion)
            self.Bind(wx.EVT_MOUSEWHEEL, self.on_wheel)
            self.Bind(wx.EVT_MOUSE_CAPTURE_LOST, lambda e: setattr(self, "_drag", None))

        def set_bitmap(self, bmp, fit=True):
            self.bmp = bmp
            if fit:
                cw, ch = self.GetClientSize()
                self.scale = 0.97 * min(cw / bmp.GetWidth(), ch / bmp.GetHeight())
                self.ox = (cw - bmp.GetWidth() * self.scale) / 2
                self.oy = (ch - bmp.GetHeight() * self.scale) / 2
            self.Refresh()

        def on_paint(self, _ev):
            dc = wx.AutoBufferedPaintDC(self)
            dc.SetBackground(wx.Brush(wx.Colour(90, 90, 90)))
            dc.Clear()
            if self.bmp:
                gc = wx.GraphicsContext.Create(dc)
                gc.SetInterpolationQuality(wx.INTERPOLATION_FAST if self._drag else wx.INTERPOLATION_BEST)
                gc.DrawBitmap(self.bmp, self.ox, self.oy, self.bmp.GetWidth() * self.scale,
                              self.bmp.GetHeight() * self.scale)

        def on_down(self, ev):
            self._drag = (ev.GetX() - self.ox, ev.GetY() - self.oy)
            if not self.HasCapture():
                self.CaptureMouse()

        def on_up(self, _ev):
            if self.HasCapture():
                self.ReleaseMouse()
            self._drag = None
            self.Refresh()

        def on_motion(self, ev):
            if self._drag and ev.Dragging():
                self.ox, self.oy = ev.GetX() - self._drag[0], ev.GetY() - self._drag[1]
                self.Refresh()

        def on_wheel(self, ev):
            f = 1.25 if ev.GetWheelRotation() > 0 else 1 / 1.25
            new = min(max(self.scale * f, 0.02), 40.0)
            f = new / self.scale
            self.ox = ev.GetX() - (ev.GetX() - self.ox) * f
            self.oy = ev.GetY() - (ev.GetY() - self.oy) * f
            self.scale = new
            self.Refresh()

    class OknoPodgladu(wx.Dialog):
        """Podglad arkusza przed zapisem: to, co narysuje ploter, plus statystyka."""

        def __init__(self, parent, zadanie, staty, konf, paper_w, paper_h):
            super().__init__(parent, title=tr("Sheet preview before saving"), size=(1250, 860),
                             style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX)
            self.zadanie, self.wymiar = zadanie, (paper_w, paper_h)
            self.plotno = Plotno(self)
            self.cb_doj = wx.CheckBox(self, label=tr("Show pen-up travel"))
            self.cb_doj.Bind(wx.EVT_CHECKBOX, lambda e: self.rysuj(False))
            profil = konf.profil_ruchu()
            czas = core.szacuj_czas(staty, profil.v_rys) / 60.0
            wiersze = core.opis_statystyk(staty, konf)
            n_prz = next(iter(staty.values()))["przerywane"] if staty else 0
            n_kr = next(iter(staty.values()))["kreskowania"] if staty else 0
            wiersze.append("")
            wiersze.append(tr("Total: {sciezki} paths, {kreska:.1f} m of line, {pisaki} pens",
                              sciezki=sum(s["sciezki"] for s in staty.values()),
                              kreska=sum(s["kreska_m"] for s in staty.values()), pisaki=len(staty))
                           + (tr(", converted dashed lines: {n}", n=n_prz) if n_prz else "")
                           + (tr(", converted hatchings: {n}", n=n_kr) if n_kr else ""))
            wiersze.append(tr("Estimated time: approx. {h:.0f} h {m:.0f} min", h=czas // 60, m=czas % 60)
                           + tr(" (at {v:.0f} mm/s and {t} s per pen lift)", v=profil.v_rys, t=core.T_CYKLU_PISAKA))
            info = wx.StaticText(self, label="\n".join(wiersze))
            btns = wx.BoxSizer(wx.HORIZONTAL)
            b_ok = wx.Button(self, wx.ID_OK, tr("Save..."))
            b_no = wx.Button(self, wx.ID_CANCEL, tr("Close"))
            btns.Add(self.cb_doj, 1, wx.ALIGN_CENTER_VERTICAL)
            btns.Add(b_ok, 0, wx.LEFT, 8)
            btns.Add(b_no, 0, wx.LEFT, 8)
            col = wx.BoxSizer(wx.VERTICAL)
            col.Add(self.plotno, 1, wx.EXPAND)
            col.Add(info, 0, wx.ALL, 8)
            col.Add(btns, 0, wx.EXPAND | wx.ALL, 8)
            self.SetSizer(col)
            self.Layout()
            wx.CallAfter(self.rysuj, True)

        def rysuj(self, fit):
            busy = wx.BusyCursor()
            try:
                pm = core.podglad_zadania(self.zadanie, *self.wymiar, dpi=150,
                                          dojazdy_widoczne=self.cb_doj.GetValue())
                bmp = wx.Bitmap.FromBuffer(pm.width, pm.height, pm.samples)
            finally:
                del busy
            self.plotno.set_bitmap(bmp, fit)

    class OknoUstawien(wx.Dialog):
        """Ustawienia programu: jezyk, ploter w sieci (adres, login, haslo, start po wyslaniu), profile predkosci.
        Pracuje na kopii; zastosuj() przepisuje ja do konfiguracji dopiero po OK."""

        def __init__(self, parent, konf):
            super().__init__(parent, title=tr("Settings"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
            self.profile = [core.ProfilRuchu(p.nazwa, **{n: getattr(p, n) for n in core.ProfilRuchu.POLA})
                            for p in konf.profile]
            self.biezacy = self.profile.index(next(p for p in self.profile if p.nazwa == konf.profil_ruchu().nazwa))
            col = wx.BoxSizer(wx.VERTICAL)

            def grupa(tytul):
                box = wx.StaticBoxSizer(wx.VERTICAL, self, tytul)
                siatka = wx.FlexGridSizer(cols=2, vgap=6, hgap=10)
                siatka.AddGrowableCol(1, 1)
                box.Add(siatka, 0, wx.EXPAND | wx.ALL, 6)
                col.Add(box, 0, wx.EXPAND | wx.ALL, 8)
                return box, siatka

            def wiersz(siatka, opis, ctrl):
                siatka.Add(wx.StaticText(self, label=opis), 0, wx.ALIGN_CENTER_VERTICAL)
                siatka.Add(ctrl, 1, wx.EXPAND)
                return ctrl

            _box, s = grupa(tr("Program"))
            self.ch_jezyk = wiersz(s, tr("Language"), wx.Choice(self, choices=[i18n.NAZWY[j] for j in i18n.JEZYKI]))
            self.ch_jezyk.SetSelection(i18n.JEZYKI.index(konf.jezyk))

            box, s = grupa(tr("Plotter"))
            self.tx_adres = wiersz(s, tr("Plotter address (name or IP):"), wx.TextCtrl(self, value=konf.ploter_adres))
            self.tx_login = wiersz(s, tr("Login"), wx.TextCtrl(self, value=konf.ploter_login))
            self.tx_haslo = wiersz(s, tr("Password"), wx.TextCtrl(self, value=konf.ploter_haslo, style=wx.TE_PASSWORD))
            self._zrodlo_hasla = (konf.ploter_adres, konf.ploter_login, konf.ploter_haslo)
            self.tx_adres.Bind(wx.EVT_TEXT, self.on_konto)
            self.tx_login.Bind(wx.EVT_TEXT, self.on_konto)
            if not core.MAGAZYN.trwaly:
                box.Add(wx.StaticText(self, label=tr("The password is kept only until the program closes (install the keyring package to store it).")),
                        0, wx.LEFT | wx.RIGHT, 6)
            self.cb_start = wx.CheckBox(self, label=tr("Start drawing right after sending"))
            self.cb_start.SetValue(konf.start_po_wyslaniu)
            box.Add(self.cb_start, 0, wx.ALL, 6)

            box, s = grupa(tr("Speed profiles"))
            rzad = wx.BoxSizer(wx.HORIZONTAL)
            self.ch_profil = wx.Choice(self, choices=[p.nazwa for p in self.profile])
            b_nowy = wx.Button(self, label=tr("New"))
            self.b_usun = wx.Button(self, label=tr("Delete"))
            rzad.Add(self.ch_profil, 1, wx.ALIGN_CENTER_VERTICAL)
            rzad.Add(b_nowy, 0, wx.LEFT, 6)
            rzad.Add(self.b_usun, 0, wx.LEFT, 6)
            box.Insert(0, rzad, 0, wx.EXPAND | wx.ALL, 6)
            self.tx_nazwa = wiersz(s, tr("Profile name"), wx.TextCtrl(self))
            self.sp = {}
            for nazwa, opis, lo, hi, cyfry, krok in (
                    ("v_rys", tr("Drawing speed [mm/s]"), 1, 100, 0, 1.0),
                    ("v_jazda", tr("Travel speed, pen up [mm/s]"), 5, 300, 0, 5.0),
                    ("a_rys", tr("Drawing acceleration [mm/s2]"), 50, 3000, 0, 50.0),
                    ("a_jazda", tr("Travel acceleration [mm/s2]"), 50, 5000, 0, 50.0),
                    ("odchylenie", tr("Corner rounding [mm]"), 0.002, 0.5, 3, 0.005),
                    ("postoj", tr("Pause after pen down [s]"), 0.0, 2.0, 2, 0.01)):
                sp = wx.SpinCtrlDouble(self, min=lo, max=hi, inc=krok, size=(110, -1))
                sp.SetDigits(cyfry)
                self.sp[nazwa] = wiersz(s, opis, sp)
            box.Add(wx.StaticText(self, label=tr("The plotter clips these values to its own limits.")), 0, wx.ALL, 6)
            self.ch_profil.Bind(wx.EVT_CHOICE, self.on_wybor)
            b_nowy.Bind(wx.EVT_BUTTON, self.on_nowy)
            self.b_usun.Bind(wx.EVT_BUTTON, self.on_usun)

            btns = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
            col.Add(btns, 0, wx.EXPAND | wx.ALL, 8)
            self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)
            self.pokaz()
            self.SetSizerAndFit(col)
            self.SetMinSize(self.GetSize())
            self.CentreOnParent()

        def on_konto(self, ev):
            """Inny adres albo login to inne zapisane haslo (albo puste pole), nie haslo poprzedniego plotera."""
            adres, login = self.tx_adres.GetValue().strip(), self.tx_login.GetValue().strip()
            a0, l0, h0 = self._zrodlo_hasla
            if core.MagazynHasla.konto(adres, login) == core.MagazynHasla.konto(a0, l0):
                self.tx_haslo.ChangeValue(h0)
            else:
                self.tx_haslo.ChangeValue(core.MAGAZYN.wczytaj(adres, login))
            ev.Skip()

        # -- profile
        def pokaz(self):
            """Wpisuje biezacy profil w pola."""
            p = self.profile[self.biezacy]
            self.ch_profil.Set([x.nazwa for x in self.profile])
            self.ch_profil.SetSelection(self.biezacy)
            self.tx_nazwa.SetValue(p.nazwa)
            for nazwa, sp in self.sp.items():
                sp.SetValue(getattr(p, nazwa))
            self.b_usun.Enable(len(self.profile) > 1)

        def zbierz(self):
            """Przepisuje pola do biezacego profilu. Zwraca False (z komunikatem), gdy nazwa jest pusta albo zajeta."""
            p = self.profile[self.biezacy]
            nazwa = self.tx_nazwa.GetValue().strip()
            if not nazwa or any(x.nazwa == nazwa for x in self.profile if x is not p):
                wx.MessageBox(tr("The profile name must be unique and not empty."), "FVSP 3000", wx.ICON_WARNING)
                return False
            p.nazwa = nazwa
            for n, sp in self.sp.items():
                setattr(p, n, sp.GetValue())
            return True

        def on_wybor(self, _ev):
            nowy = self.ch_profil.GetSelection()
            if self.zbierz():
                self.biezacy = nowy
            self.pokaz()

        def on_nowy(self, _ev):
            if not self.zbierz():
                return
            wzor = self.profile[self.biezacy]
            nazwa, i = tr("New profile"), 2
            while any(x.nazwa == nazwa for x in self.profile):
                nazwa, i = f"{tr('New profile')} {i}", i + 1
            self.profile.append(core.ProfilRuchu(nazwa, **{n: getattr(wzor, n) for n in core.ProfilRuchu.POLA}))
            self.biezacy = len(self.profile) - 1
            self.pokaz()
            self.tx_nazwa.SetFocus()
            self.tx_nazwa.SelectAll()

        def on_usun(self, _ev):
            if len(self.profile) > 1:
                del self.profile[self.biezacy]
                self.biezacy = min(self.biezacy, len(self.profile) - 1)
                self.pokaz()

        def on_ok(self, ev):
            if self.zbierz():
                ev.Skip()

        def zastosuj(self, konf):
            """Przepisuje ustawienia do konfiguracji (poza jezykiem). Zwraca wybrany jezyk."""
            konf.ploter_adres = self.tx_adres.GetValue().strip() or core.PLOTER_ADRES
            konf.ploter_login = self.tx_login.GetValue().strip()
            konf.ploter_haslo = self.tx_haslo.GetValue()
            konf.start_po_wyslaniu = self.cb_start.GetValue()
            konf.profile = self.profile
            konf.profil = self.profile[self.biezacy].nazwa
            return i18n.JEZYKI[self.ch_jezyk.GetSelection()]

    class Main(wx.Frame):
        def __init__(self):
            self.konf = core.Konfiguracja.wczytaj()
            i18n.ustaw(self.konf.jezyk)
            super().__init__(None, title=tr("FVSP 3000 - export window"), size=(1400, 860))
            self.doc = None
            self.plan = None
            self.pdf_path = None

            root = wx.Panel(self)
            bar = wx.WrapSizer(wx.HORIZONTAL)

            def add(ctrl, gap=6):
                bar.Add(ctrl, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, gap)
                return ctrl

            def label(text):
                add(wx.StaticText(root, label=text), 12)

            def spin(val, lo, hi, digits=0, inc=1.0, width=80):
                sp = wx.SpinCtrlDouble(root, min=lo, max=hi, initial=val, inc=inc,
                                       size=(width, -1), style=wx.SP_ARROW_KEYS | wx.TE_PROCESS_ENTER)
                sp.SetDigits(digits)
                sp.Bind(wx.EVT_SPINCTRLDOUBLE, self.on_params)
                sp.Bind(wx.EVT_TEXT_ENTER, self.on_params)
                return add(sp)

            btn_open = add(wx.Button(root, label=tr("Open PDF")))
            label(tr("Page"))
            self.sp_page = add(wx.SpinCtrl(root, min=1, max=1, initial=1, size=(60, -1)))
            label(tr("Sheet [mm]"))
            self.sp_w = spin(594, 50, 2000)
            self.sp_h = spin(420, 50, 2000)
            label(tr("Margin"))
            self.sp_m = spin(5, 0, 100, width=60)
            label(tr("Angle [deg]"))
            self.sp_a = spin(0, -180, 180, digits=1, width=70)
            btn_rot = add(wx.Button(root, label=tr("+90 (Ctrl+R)")))
            self.cb_text = add(wx.CheckBox(root, label=tr("Text")), 12)
            self.cb_fill = add(wx.CheckBox(root, label=tr("Fill outlines")))
            self.cb_pens = add(wx.CheckBox(root, label=tr("Preview by pens")))
            self.cb_text.SetValue(True)
            self.cb_fill.SetValue(True)
            btn_fit = add(wx.Button(root, label=tr("Whole plan")), 12)
            btn_prev = add(wx.Button(root, label=tr("Sheet preview (Ctrl+P)")))
            btn_exp = add(wx.Button(root, label=tr("Export job")))
            btn_svg = add(wx.Button(root, label=tr("Export SVG")))
            btn_wyslij = add(wx.Button(root, label=tr("Send to plotter")))
            self.tb_panel = add(wx.ToggleButton(root, label=tr("Pens (F9)")), 12)
            label(tr("Speed profile"))
            self.ch_profil = add(wx.Choice(root, choices=[]))
            self.ch_profil.Bind(wx.EVT_CHOICE, self.on_profil)
            self.pokaz_profile()
            btn_ust = add(wx.Button(root, label=tr("Settings")), 12)
            btn_ust.Bind(wx.EVT_BUTTON, self.ustawienia)

            # obszar roboczy z dokowanym panelem pisakow (lewo / prawo / osobne okno)
            host = wx.Panel(root)
            self.canvas = Canvas(host, self.update_status)
            self.panel = PanelPisakow(host, self.konf, self.on_pisaki)
            self.mgr = wx.aui.AuiManager(host)
            self.mgr.AddPane(self.canvas, wx.aui.AuiPaneInfo().Name("plan").CenterPane())
            self.mgr.AddPane(self.panel, wx.aui.AuiPaneInfo().Name("pisaki").Caption(tr("Pens"))
                             .Right().BestSize((470, 700)).MinSize((300, 200))
                             .FloatingSize((490, 760)).TopDockable(False).BottomDockable(False)
                             .Floatable(True).CloseButton(True))
            if self.konf.uklad:
                try:
                    self.mgr.LoadPerspective(self.konf.uklad, update=False)
                except Exception:  # noqa: BLE001 - zly zapis ukladu nie moze blokowac startu
                    pass
            self.mgr.GetPane("plan").Show()
            self.mgr.GetPane("pisaki").Caption(tr("Pens"))      # zapisany uklad pamieta stary podpis
            self.mgr.Update()
            self.tb_panel.SetValue(self.mgr.GetPane("pisaki").IsShown())
            self.mgr.Bind(wx.aui.EVT_AUI_PANE_CLOSE, self.on_panel_zamkniety)
            self.tb_panel.Bind(wx.EVT_TOGGLEBUTTON, lambda e: self.pokaz_panel(e.IsChecked()))
            self.Bind(wx.EVT_CLOSE, self.on_close)

            col = wx.BoxSizer(wx.VERTICAL)
            col.Add(bar, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 6)
            col.Add(host, 1, wx.EXPAND)
            root.SetSizer(col)
            self.CreateStatusBar()

            btn_open.Bind(wx.EVT_BUTTON, self.open_dialog)
            btn_rot.Bind(wx.EVT_BUTTON, self.rotate)
            btn_fit.Bind(wx.EVT_BUTTON, lambda e: self.canvas.fit())
            btn_exp.Bind(wx.EVT_BUTTON, self.export)
            btn_svg.Bind(wx.EVT_BUTTON, lambda e: self.export(svg=True))
            btn_wyslij.Bind(wx.EVT_BUTTON, self.wyslij)
            btn_prev.Bind(wx.EVT_BUTTON, self.podglad)
            self.sp_page.Bind(wx.EVT_SPINCTRL, lambda e: self.load_page())
            for cb in (self.cb_text, self.cb_fill, self.cb_pens):
                cb.Bind(wx.EVT_CHECKBOX, lambda e: self.render_preview())

            id_open, id_exp, id_rot, id_pan, id_prev = (wx.NewIdRef() for _ in range(5))
            self.Bind(wx.EVT_MENU, self.podglad, id=id_prev)
            self.Bind(wx.EVT_MENU, lambda e: self.pokaz_panel(None), id=id_pan)
            self.Bind(wx.EVT_MENU, self.open_dialog, id=id_open)
            self.Bind(wx.EVT_MENU, self.export, id=id_exp)
            self.Bind(wx.EVT_MENU, self.rotate, id=id_rot)
            self.SetAcceleratorTable(wx.AcceleratorTable([
                (wx.ACCEL_CTRL, ord("O"), id_open),
                (wx.ACCEL_CTRL, ord("E"), id_exp),
                (wx.ACCEL_CTRL, ord("R"), id_rot),
                (wx.ACCEL_NORMAL, wx.WXK_F9, id_pan),
                (wx.ACCEL_CTRL, ord("P"), id_prev),
            ]))
            self.update_status()

        # -- panel pisakow
        def pokaz_panel(self, pokaz=None):
            """pokaz: True / False, None = przelacz."""
            pane = self.mgr.GetPane("pisaki")
            if pokaz is None:
                pokaz = not pane.IsShown()
            pane.Show(pokaz)
            self.mgr.Update()
            self.tb_panel.SetValue(pokaz)

        def on_panel_zamkniety(self, ev):
            if ev.GetPane().name == "pisaki":
                self.tb_panel.SetValue(False)

        def on_close(self, ev):
            self.konf.uklad = self.mgr.SavePerspective()
            try:
                self.konf.zapisz()
            except OSError:
                pass
            self.mgr.UnInit()
            ev.Skip()

        # -- jezyk
        def pokaz_profile(self):
            """Lista profili predkosci na pasku wedlug ustawien."""
            nazwy = [p.nazwa for p in self.konf.profile]
            self.ch_profil.Set(nazwy)
            self.ch_profil.SetSelection(nazwy.index(self.konf.profil_ruchu().nazwa))

        def on_profil(self, _ev=None):
            self.konf.profil = self.ch_profil.GetStringSelection()
            self.konf.zapisz()

        def ustawienia(self, _ev=None):
            """Okno ustawien: jezyk, adres i logowanie do plotera, profile predkosci."""
            with OknoUstawien(self, self.konf) as dlg:
                if dlg.ShowModal() != wx.ID_OK:
                    return
                jezyk = dlg.zastosuj(self.konf)
            self.konf.zapisz()
            self.pokaz_profile()
            self.zmien_jezyk(jezyk)

        def zmien_jezyk(self, nowy):
            """Zmiana jezyka: zapis ustawienia i otwarcie okna od nowa (z tym samym planem)."""
            if nowy == self.konf.jezyk:
                return
            self.konf.jezyk = nowy
            self.konf.uklad = self.mgr.SavePerspective()
            self.konf.zapisz()
            plik, zmaks = self.pdf_path, self.IsMaximized()

            def od_nowa():
                okno = Main()
                if zmaks:
                    okno.Maximize()
                okno.Show()
                if plik:
                    okno.open_pdf(str(plik))
                self.Destroy()

            wx.CallAfter(od_nowa)

        # -- wczytywanie
        def open_dialog(self, _ev=None):
            with wx.FileDialog(self, tr("Open plan"), wildcard="PDF (*.pdf)|*.pdf",
                               style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
                if dlg.ShowModal() == wx.ID_OK:
                    self.open_pdf(dlg.GetPath())

        def open_pdf(self, path):
            try:
                self.doc = pymupdf.open(path)
            except Exception as e:  # noqa: BLE001
                wx.MessageBox(tr("Cannot open the file:\n{blad}", blad=e), tr("Error"), wx.ICON_ERROR)
                return
            self.pdf_path = Path(path)
            self.sp_page.SetRange(1, len(self.doc))
            self.sp_page.SetValue(1)
            if self.konf.maksymalizuj and not self.IsMaximized():
                self.Maximize()
            self.load_page()
            wx.CallAfter(self.canvas.fit)       # po zmianie rozmiaru okna: caly plan w widoku

        def load_page(self):
            if not self.doc:
                return
            busy = wx.BusyCursor()
            try:
                self.page = self.doc[self.sp_page.GetValue() - 1]
                self.plan = core.PlanPage(self.page)
                self.panel.set_plan(self.plan)
                self.render_preview(reset=True)
            finally:
                del busy
            self.update_status()

        def render_preview(self, reset=False):
            """Podglad: oryginalny PDF albo rysunek w kolorach przypisanych pisakow."""
            if not self.plan:
                return
            busy = wx.BusyCursor()
            try:
                if self.cb_pens.GetValue():
                    pm = core.podglad_pisakow(self.plan, self.konf, PREVIEW_DPI,
                                              self.cb_text.GetValue(), self.cb_fill.GetValue())
                else:
                    pm = self.page.get_pixmap(dpi=PREVIEW_DPI, alpha=False)
                bmp = wx.Bitmap.FromBuffer(pm.width, pm.height, pm.samples)
            finally:
                del busy
            if reset:
                self.canvas.set_page(bmp, self.plan.width, self.plan.height)
            else:
                self.canvas.bmp = bmp
                self.canvas.Refresh()

        # -- pisaki
        def on_pisaki(self):
            self.konf.zapisz()
            if self.cb_pens.GetValue():
                self.render_preview()

        # -- ramka
        def on_params(self, _ev=None):
            c = self.canvas
            c.fw, c.fh = self.sp_w.GetValue(), self.sp_h.GetValue()
            c.margin, c.angle = self.sp_m.GetValue(), self.sp_a.GetValue()
            c.Refresh()
            self.update_status()

        def rotate(self, _ev=None):
            a = self.sp_a.GetValue() + 90
            self.sp_a.SetValue(a - 360 if a > 180 else a)
            self.on_params()

        def update_status(self):
            if not self.plan:
                self.SetStatusText(tr("Open a PDF plan (Ctrl+O)"))
                return
            c = self.canvas
            self.SetStatusText(tr(
                "Plan {w:.0f} x {h:.0f} mm   |   frame centre: X {cx:.1f}  Y {cy:.1f} mm, angle {kat:.1f} deg, "
                "sheet {fw:.0f} x {fh:.0f} mm",
                w=self.plan.width, h=self.plan.height, cx=c.cx, cy=c.cy, kat=c.angle, fw=c.fw, fh=c.fh))

        # -- eksport
        def okno(self):
            c = self.canvas
            return core.Okno(c.cx, c.cy, c.fw, c.fh, c.margin, c.angle)

        def przygotuj(self):
            """Liczy zadanie dla aktualnego okna; None gdy nie ma planu lub pisakow."""
            if not self.plan:
                return None
            self.on_params()
            if not self.konf.zaladowane():
                wx.MessageBox(tr("The magazine is empty. Set at least one pen."),
                              "FVSP 3000", wx.ICON_WARNING)
                return None
            busy = wx.BusyCursor()
            try:
                return core.przygotuj_zadanie(self.plan, self.okno(), self.konf,
                                              self.cb_text.GetValue(), self.cb_fill.GetValue(),
                                              self.panel.cb_lacz.GetValue())
            finally:
                del busy

        def podglad(self, _ev=None, pokaz=True):
            """Podglad arkusza przed zapisem; z okna podgladu mozna od razu zapisac SVG."""
            wynik = self.przygotuj()
            if wynik is None:
                return None
            zadanie, staty = wynik
            c = self.canvas
            dlg = OknoPodgladu(self, zadanie, staty, self.konf, c.fw, c.fh)
            if not pokaz:                    # dla testow bez ekranu
                return dlg
            with dlg:
                if dlg.ShowModal() == wx.ID_OK:
                    self.zapisz(zadanie, staty)
            return None

        def export(self, _ev=None, path=None, svg=False):
            wynik = self.przygotuj()
            if wynik is not None:
                self.zapisz(*wynik, path=path, svg=svg)

        def zapisz(self, zadanie, staty, path=None, svg=False):
            c = self.canvas
            if path is None:
                name = f"{self.pdf_path.stem}_okno_x{c.cx:.0f}_y{c.cy:.0f}_k{c.angle:.0f}"
                # przycisk "Export SVG" proponuje SVG, "Export job" zadanie dla plotera; w obu da sie wybrac drugi rodzaj
                wzorce = (".svg", ".fvsp") if svg else (".fvsp", ".svg")
                opisy = {".fvsp": tr("Plotter job") + " (*.fvsp)|*.fvsp", ".svg": "SVG (*.svg)|*.svg"}
                with wx.FileDialog(self, tr("Save SVG") if svg else tr("Save job"), defaultDir=str(self.pdf_path.parent),
                                   defaultFile=name + wzorce[0],
                                   wildcard="|".join(opisy[w] for w in wzorce),
                                   style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
                    if dlg.ShowModal() != wx.ID_OK:
                        return
                    path = Path(dlg.GetPath())
                    if path.suffix.lower() not in wzorce:
                        path = path.with_name(path.name + wzorce[dlg.GetFilterIndex()])
            path = Path(path)
            if path.suffix.lower() == ".svg":
                path.write_text(core.zadanie_do_svg(zadanie, c.fw, c.fh), encoding="utf-8")
            else:                                # zadanie dla plotera
                core.fvsp_format.zapisz(path, core.zadanie_fvsp(zadanie, staty, self.okno(), zrodlo=self.pdf_path.name,
                                                               nazwa=path.stem, profil=self.konf.profil_ruchu()))
            czas = self.raport(staty)
            self.SetStatusText(tr(
                "Saved {plik}: {sciezki} paths, {kreska:.1f} m of line, {pisaki} pens, approx. {minuty:.0f} min",
                plik=path.name, sciezki=sum(s["sciezki"] for s in staty.values()),
                kreska=sum(s["kreska_m"] for s in staty.values()), pisaki=len(staty), minuty=czas))

        def wyslij(self, _ev=None, adres=None):
            """Liczy zadanie dla aktualnego okna i wysyla je do plotera po sieci; adres, logowanie, profil predkosci
            i to, czy ploter ma od razu rysowac, pochodza z ustawien."""
            wynik = self.przygotuj()
            if wynik is None:
                return None
            zadanie, staty = wynik
            k = self.konf
            adres = adres or k.ploter_adres
            c = self.canvas
            nazwa = f"{self.pdf_path.stem}_x{c.cx:.0f}_y{c.cy:.0f}_k{c.angle:.0f}"
            busy = wx.BusyCursor()
            try:
                odp = core.wyslij_do_plotera(
                    adres, core.zadanie_fvsp(zadanie, staty, self.okno(), zrodlo=self.pdf_path.name, nazwa=nazwa,
                                             profil=k.profil_ruchu()),
                    login=k.ploter_login, haslo=k.ploter_haslo, start=k.start_po_wyslaniu)
            except core.BladWysylki as e:
                del busy
                self.SetStatusText(str(e))
                if _ev is not None:
                    wx.MessageBox(str(e), "FVSP 3000", wx.ICON_ERROR)
                return None
            del busy
            czas = self.raport(staty)
            dalej = {"od_razu": tr("The plotter is drawing."), "po_bazowaniu": tr("The plotter is homing and will start by itself.")
                     }.get(odp.get("start"), tr("Press Start on the plotter."))
            self.SetStatusText(tr(
                "Sent to the plotter {adres} (profile {profil}): {sciezki} paths, {pisaki} pens, approx. {minuty:.0f} min.",
                adres=adres, profil=k.profil_ruchu().nazwa, sciezki=odp.get("sciezek", 0),
                pisaki=len(odp.get("pisaki", [])), minuty=czas) + " " + dalej)
            return odp

        def raport(self, staty):
            """Wpisuje w panel pisakow zestawienie zadania; zwraca szacowany czas w minutach."""
            czas = core.szacuj_czas(staty, self.konf.profil_ruchu().v_rys) / 60.0
            self.panel.raport.SetLabel("\n".join(
                tr("slot {nr}: {przed} -> {po} paths,\n   line {kreska:.1f} m, travel {d0:.1f} -> {d1:.1f} m",
                   nr=nr, przed=s["sciezki_przed"], po=s["sciezki"], kreska=s["kreska_m"],
                   d0=s["dojazd_przed_m"], d1=s["dojazd_m"]) for nr, s in sorted(staty.items()))
                + "\n" + tr("Estimated time: approx. {h:.0f} h {m:.0f} min", h=czas // 60, m=czas % 60))
            self.panel.FitInside()
            return czas

    app = wx.App(False)
    win = Main()
    win.Show()
    if hook:
        hook(wx, win)
    if len(argv) > 1:
        wx.CallAfter(win.open_pdf, argv[1])
    app.MainLoop()
    return 0


if __name__ == "__main__":
    sys.exit(run_gui(sys.argv))
