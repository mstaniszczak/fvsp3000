#!/usr/bin/env python3
"""FVSP 3000 - screenshots for the README.

Runs the exporter on examples/demo_plan.pdf and saves its windows to docs/images/:

    exporter_window.png     main window: sheet frame placed on the plan, preview by pens
    exporter_preview.png    sheet preview before saving (what the plotter will draw)
    exporter_settings.png   settings dialog

The exporter runs with a throw-away settings file (a small demo pen set), so your own
desktop/fvsp_pisaki.json and stored plotter password are not read or changed.
The windows have to be visible on screen while the script runs (about 15 s).

Usage:  python tools/make_screenshots.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
PLAN = ROOT / "examples" / "demo_plan.pdf"
sys.path.insert(0, str(ROOT / "desktop"))

import fvsp_core as core            # noqa: E402
import fvsp_okno_wx as okno         # noqa: E402

# demo pen set: (line width [mm], ink colour)
PENS = [(0.13, "#2e7d32"), (0.18, "#c0392b"), (0.25, "#1c4fa1"), (0.35, "#000000"), (0.5, "#000000"), (0.7, "#000000")]
SIZE = (1400, 860)                  # main window [px]
FRAME = (322.0, 262.0, 10.0)        # sheet frame on the plan: centre X, Y [mm], angle [deg]


def grab(wx, win, name):
    """Copies the window as it is on screen into docs/images/<name>."""
    wx.GetApp().Yield()
    r = win.GetScreenRect()
    if sys.platform.startswith("linux") and shutil.which("import"):
        # under X11 wx.ScreenDC does not see dialogs reliably; ImageMagick reads the real screen
        subprocess.run(["import", "-window", "root", "-crop", f"{r.width}x{r.height}+{r.x}+{r.y}", "+repage",
                        str(OUT / name)], check=True)
    else:
        bmp = wx.Bitmap(r.width, r.height)
        mem = wx.MemoryDC(bmp)
        mem.Blit(0, 0, r.width, r.height, wx.ScreenDC(), r.x, r.y)
        mem.SelectObject(wx.NullBitmap)
        bmp.SaveFile(str(OUT / name), wx.BITMAP_TYPE_PNG)
    print(f"saved docs/images/{name} ({r.width} x {r.height})")


def hook(wx, win):
    win.SetSize(SIZE)
    win.CentreOnScreen()

    def main_window():
        c = win.canvas
        c.cx, c.cy = FRAME[:2]
        win.sp_a.SetValue(FRAME[2])
        win.on_params()
        win.cb_pens.SetValue(True)
        win.render_preview()
        win.panel.FitInside()
        win.SendSizeEvent()
        c.fit()
        wx.CallLater(800, lambda: (win.Refresh(), win.Update()))       # repaint everything once the layout has settled
        wx.CallLater(2000, lambda: (grab(wx, win, "exporter_window.png"), wx.CallLater(300, preview)))

    def preview():
        dlg = win.podglad(pokaz=False)
        dlg.Show()
        dlg.Raise()

        def done():
            grab(wx, dlg, "exporter_preview.png")
            dlg.Destroy()
            wx.CallLater(300, settings)
        wx.CallLater(2000, done)

    def settings():
        def shot():
            dlg = next(w for w in wx.GetTopLevelWindows() if isinstance(w, wx.Dialog) and w.IsShown())
            grab(wx, dlg, "exporter_settings.png")
            dlg.EndModal(wx.ID_CANCEL)
            wx.CallLater(300, win.Close)
        wx.CallLater(1500, shot)
        win.ustawienia()

    wx.CallLater(3000, main_window)         # the plan is opened by run_gui right after this hook


def main():
    if not PLAN.exists():
        sys.exit(f"{PLAN} is missing - run examples/make_demo_plan.py first")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "settings.json"
        slots = [{"nr": i + 1, "grubosc": PENS[i][0] if i < len(PENS) else 0.0, "opis": "",
                  "kolor": PENS[i][1] if i < len(PENS) else "#000000"} for i in range(core.LICZBA_GNIAZD)]
        cfg.write_text(json.dumps({"gniazda": slots, "maksymalizuj": False, "jezyk": "en"}), encoding="utf-8")
        core.PLIK_KONFIGURACJI = cfg                        # throw-away settings file
        core.MAGAZYN = core.MagazynHasla(systemowy=False)   # never touch the system credential store
        return okno.run_gui([sys.argv[0], str(PLAN)], hook=hook)


if __name__ == "__main__":
    sys.exit(main())
