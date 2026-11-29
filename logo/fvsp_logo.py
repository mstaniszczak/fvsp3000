"""Logo FVSP 3000 - kreski fontem Hersheya 'futural' (ten sam co w fvsp_core.py).

Uruchomienie:  python fvsp_logo.py   (zapisuje pliki SVG i DXF obok siebie)
Wymagania:     pip install Hershey-Fonts shapely ezdxf

Pliki:
  FVSP_3000_logo.svg / .dxf          wypelnione ksztalty (obrysy) - do grawerowania
  FVSP_3000_logo_light.svg           to samo w jasnym kolorze, na ciemne tlo (README w trybie ciemnym)
  FVSP_3000_logo_kreski.svg / .dxf   osie kresek z gruboscia linii - do edycji i do plotera

Lamane fontu sa wygladzane: zalamania ostre zostaja, dlugie odcinki zostaja proste,
a ciagi krotkich odcinkow (luki) sa zamieniane na krzywe Beziera styczne w wezlach.
"""
import math, warnings
warnings.filterwarnings("ignore")
from HersheyFonts import HersheyFonts

F = HersheyFonts(); F.load_default_font("futural")
KAT_ZALAMANIA = math.radians(55)   # wiekszy skret w wezle = ostry naroznik
PROSTY = 2.0                       # odcinek tyle razy dluzszy od sasiada = prosty
PROSTY_MIN = 6.5                   # ...i co najmniej tej dlugosci [jedn. fontu, wersalik = 21]

def _u(v):
    d = math.hypot(*v); return (v[0] / d, v[1] / d)

def _kat(a, b):
    return abs(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]))

def _ciag(q, cykl, k0, k1):
    """Jeden ciag bez ostrych naroznikow -> polecenia ('L',p) / ('C',c1,c2,p).
    k0, k1: czy poczatek / koniec ciagu jest ostrym naroznikiem (a nie koncem kreski)."""
    n = len(q) - 1
    d = [_u((q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1])) for i in range(n)]
    L = [math.dist(q[i], q[i + 1]) for i in range(n)]
    if n == 1:
        return [("L", q[1])]
    def sas(i):
        s = []
        if i > 0 or cykl: s.append(L[(i - 1) % n])
        if i < n - 1 or cykl: s.append(L[(i + 1) % n])
        return s
    pr = [L[i] >= PROSTY_MIN and L[i] >= PROSTY * min(sas(i)) for i in range(n)]
    t = [None] * (n + 1)
    for i in range(n + 1):
        a, b = i - 1, i                      # odcinki przed i za wezlem
        if cykl: a %= n; b %= n
        elif i == 0 or i == n: continue
        if pr[a] and not pr[b]: t[i] = d[a]
        elif pr[b] and not pr[a]: t[i] = d[b]
        else: t[i] = _u((d[a][0] + d[b][0], d[a][1] + d[b][1]))
    if not cykl:
        def lustro(tt, c):                   # odbicie stycznej wzgledem cieciwy -> luk kolowy
            s = 2 * (tt[0] * c[0] + tt[1] * c[1]); return (s * c[0] - tt[0], s * c[1] - tt[1])
        t[0] = d[0] if k0 else lustro(t[1], d[0])
        t[n] = d[n - 1] if k1 else lustro(t[n - 1], d[n - 1])
    out = []
    for i in range(n):
        p0, p1 = q[i], q[i + 1]
        if pr[i]:
            out.append(("L", p1)); continue
        th = _kat(t[i], t[i + 1])
        h = L[i] / 3 if th < 1e-3 else min(L[i] / 2, L[i] * (4 / 3) * math.tan(th / 4) / (2 * math.sin(th / 2)))
        out.append(("C", (p0[0] + t[i][0] * h, p0[1] + t[i][1] * h),
                    (p1[0] - t[i + 1][0] * h, p1[1] - t[i + 1][1] * h), p1))
    return out

def wygladz(pts):
    """Lamana fontu -> lista polecen zaczynajaca sie od ('M',p)."""
    q = [pts[0]] + [p for a, p in zip(pts, pts[1:]) if p != a]
    if len(q) < 3:
        return [("M", q[0])] + [("L", p) for p in q[1:]]
    zamk = q[0] == q[-1] and len(q) > 3
    n = len(q) - 1
    d = [_u((q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1])) for i in range(n)]
    rog = [i for i in range(1, n) if _kat(d[i - 1], d[i]) > KAT_ZALAMANIA]
    if zamk:
        if _kat(d[-1], d[0]) > KAT_ZALAMANIA:
            zamk = False; kon = (True, True)
        elif rog:                           # obroc tak, zeby zaczynac w narozniku
            r = rog[0]; q = q[r:-1] + q[:r + 1]
            return wygladz_otw(q, True, True)
        else:
            return [("M", q[0])] + _ciag(q, True, False, False)
        return wygladz_otw(q, *kon)
    return wygladz_otw(q, False, False)

def wygladz_otw(q, k0, k1):
    n = len(q) - 1
    d = [_u((q[i + 1][0] - q[i][0], q[i + 1][1] - q[i][1])) for i in range(n)]
    rog = [0] + [i for i in range(1, n) if _kat(d[i - 1], d[i]) > KAT_ZALAMANIA] + [n]
    out = [("M", q[0])]
    for j, (a, b) in enumerate(zip(rog, rog[1:])):
        out += _ciag(q[a:b + 1], False, k0 if j == 0 else True, k1 if j == len(rog) - 2 else True)
    return out

def _bez(p0, c1, c2, p1, u):
    v = 1 - u
    return (v**3 * p0[0] + 3 * v * v * u * c1[0] + 3 * v * u * u * c2[0] + u**3 * p1[0],
            v**3 * p0[1] + 3 * v * v * u * c1[1] + 3 * v * u * u * c2[1] + u**3 * p1[1])

def probki(sciezki, n=12):
    for s in sciezki:
        p = None
        for c in s:
            if c[0] == "C":
                for k in range(1, n + 1): yield _bez(p, c[1], c[2], c[3], k / n)
            else:
                yield c[-1]
            p = c[-1]

def tekst(t, gladko=True):
    """Kreski napisu w jednostkach fontu (y w dol)."""
    S = [list(s) for s in F.strokes_for_text(t)]
    if gladko:
        return [wygladz(s) for s in S]
    return [[("M", s[0])] + [("L", p) for p in s[1:]] for s in S]

def ramka(sc):
    P = list(probki(sc)); xs = [p[0] for p in P]; ys = [p[1] for p in P]
    return min(xs), min(ys), max(xs), max(ys)

def wpasuj(sc, x, y, w, h=None, obrot=None):
    """Przenosi sciezki do prostokata (x, y, w, h). h=None: skala jednolita wg w.
    obrot 'ccw'/'cw': napis obrocony o 90 st., wtedy w = DLUGOSC napisu w pionie, a h pomijane."""
    x0, y0, x1, y1 = ramka(sc)
    sx = w / (x1 - x0); sy = sx if h is None else h / (y1 - y0)
    if obrot == "ccw":   f = lambda p: (x + (p[1] - y0) * sx, y + w - (p[0] - x0) * sx)
    elif obrot == "cw":  f = lambda p: (x + (y1 - p[1]) * sx, y + (p[0] - x0) * sx)
    else:                f = lambda p: (x + (p[0] - x0) * sx, y + (p[1] - y0) * sy)
    return [[(c[0],) + tuple(f(p) for p in c[1:]) for c in s] for s in sc], (y1 - y0) * (sx if obrot or h is None else sy)

def logo(H=30.0, h=6.0, gap=6.0, sep=6.5, podpis="FLAT VINTAGE SAND PLOTTER", obrot="ccw",
         pisaki=None, gladko=True):
    """Wymiary [mm] liczone po obrysie kreski (z gruboscia pisaka):
    H - wysokosc FVSP, h - wysokosc podpisu, gap - odstep wierszy, sep - odstepy wokol kreski."""
    w = dict(fvsp=2.2, podpis=0.5, kreska=0.5, n3000=0.9); w.update(pisaki or {})
    g = {}
    P = tekst(podpis, gladko); x0, y0, x1, y1 = ramka(tekst("H"))        # wersalik = wysokosc "H"
    kp = (h - w["podpis"]) / (y1 - y0)
    px0, _, px1, _ = ramka(P)
    W = (px1 - px0) * kp + w["podpis"]                                    # szerokosc obrysu podpisu
    g["podpis"] = [[(c[0],) + tuple((w["podpis"] / 2 + (p[0] - px0) * kp, H + gap + w["podpis"] / 2 + (p[1] - y0) * kp)
                                    for p in c[1:]) for c in s] for s in P]
    g["fvsp"], _ = wpasuj(tekst("FVSP", gladko), w["fvsp"] / 2, w["fvsp"] / 2, W - w["fvsp"], H - w["fvsp"])
    T = H + gap + h
    xk = W + sep + w["kreska"] / 2
    g["kreska"] = [[("M", (xk, w["kreska"] / 2)), ("L", (xk, T - w["kreska"] / 2))]]
    x3 = xk + w["kreska"] / 2 + sep + w["n3000"] / 2
    g["n3000"], h3 = wpasuj(tekst("3000", gladko), x3, w["n3000"] / 2, T - w["n3000"], obrot=obrot)
    Wc = x3 + h3 + w["n3000"] / 2
    fx0, fy0, fx1, fy1 = ramka(tekst("FVSP"))
    return g, (Wc, T), w, dict(rozciagniecie=((W - w["fvsp"]) / (fx1 - fx0)) / ((H - w["fvsp"]) / (fy1 - fy0)), W=W, h3=h3)

def d_sciezki(s, nd=3):
    o = []
    for c in s:
        o.append(c[0] + " ".join(f"{p[0]:.{nd}f},{p[1]:.{nd}f}" for p in c[1:]))
    return " ".join(o)

def svg(g, wym, w, m=0.0, tlo=None, kolor="#111"):
    W, T = wym
    ymax = max(p[1] for s in g.values() for p in probki(s)) + 0.5
    T = max(T, ymax)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+2*m:.2f}mm" height="{T+2*m:.2f}mm" '
         f'viewBox="{-m:.2f} {-m:.2f} {W+2*m:.2f} {T+2*m:.2f}">']
    if tlo:
        o.append(f'<rect x="{-m}" y="{-m}" width="{W+2*m:.2f}" height="{T+2*m:.2f}" fill="{tlo}"/>')
    for n, sc in g.items():
        o.append(f'<g id="{n}" fill="none" stroke="{kolor}" stroke-width="{w[n]:.2f}" '
                 f'stroke-linecap="round" stroke-linejoin="round">')
        o += [f'<path d="{d_sciezki(s)}"/>' for s in sc]
        o.append("</g>")
    o.append("</svg>")
    return "\n".join(o)

# ---------------------------------------------------------------- eksport dla grawera

def lamane(sc, n=24):
    """Sciezki z krzywymi -> geste lamane (listy punktow)."""
    out = []
    for s in sc:
        pts = [s[0][1]]
        for c in s[1:]:
            if c[0] == "C":
                pts += [_bez(pts[-1], c[1], c[2], c[3], k / n) for k in range(1, n + 1)]
            else:
                pts.append(c[1])
        out.append(pts)
    return out

def obrys(g, w):
    """Kreski z gruboscia -> wypelnione ksztalty (shapely), to co grawer ma wybrac."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    u = unary_union([LineString(p).buffer(w[n] / 2, quad_segs=16, cap_style="round", join_style="round")
                     for n, sc in g.items() for p in lamane(sc)])
    return u.simplify(0.002)             # odchylka do 0,002 mm, kilka razy mniej punktow

def _wielokaty(geom):
    return list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]

def svg_obrys(geom, kolor="#000"):
    x0, y0, x1, y1 = geom.bounds
    W, T = x1 - x0, y1 - y0
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.3f}mm" height="{T:.3f}mm" viewBox="0 0 {W:.3f} {T:.3f}">',
         f'<g id="grawer" fill="{kolor}" fill-rule="evenodd" stroke="none">']
    for pol in _wielokaty(geom):
        d = " ".join("M" + " L".join(f"{x - x0:.3f},{y - y0:.3f}" for x, y in list(r.coords)[:-1]) + " Z"
                     for r in [pol.exterior] + list(pol.interiors))
        o.append(f'<path d="{d}"/>')
    o += ["</g>", "</svg>"]
    return "\n".join(o)

def svg_kreski(g, w, geom, kolor="#000"):
    """Osie kresek z gruboscia linii (stroke-width), ten sam uklad wspolrzednych co obrys."""
    x0, y0, x1, y1 = geom.bounds
    W, T = x1 - x0, y1 - y0
    f = lambda sc: [[(c[0],) + tuple((p[0] - x0, p[1] - y0) for p in c[1:]) for c in s] for s in sc]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.3f}mm" height="{T:.3f}mm" viewBox="0 0 {W:.3f} {T:.3f}">']
    for n, sc in g.items():
        o.append(f'<g id="{n}" fill="none" stroke="{kolor}" stroke-width="{w[n]:.2f}" stroke-linecap="round" stroke-linejoin="round">')
        o += [f'<path d="{d_sciezki(s)}"/>' for s in f(sc)]
        o.append("</g>")
    o.append("</svg>")
    return "\n".join(o)

def _dxf():
    import ezdxf
    doc = ezdxf.new("R2000")
    doc.header["$INSUNITS"] = 4          # mm
    doc.header["$MEASUREMENT"] = 1       # metryczne
    return doc, doc.modelspace()

def dxf_obrys(geom, plik):
    """Zamkniete polilinie obrysow, mm, poczatek ukladu w lewym dolnym rogu, Y w gore."""
    x0, y0, x1, y1 = geom.bounds
    doc, msp = _dxf()
    doc.layers.add("GRAWER", color=7)
    for pol in _wielokaty(geom):
        for r in [pol.exterior] + list(pol.interiors):
            msp.add_lwpolyline([(x - x0, y1 - y) for x, y in list(r.coords)[:-1]], close=True, dxfattribs={"layer": "GRAWER"})
    doc.saveas(plik)

def dxf_kreski(g, w, geom, plik):
    """Osie kresek jako polilinie; warstwa na kazda grubosc (grubosc w nazwie warstwy)."""
    x0, y0, x1, y1 = geom.bounds
    doc, msp = _dxf()
    for n, sc in g.items():
        war = f"{n.upper()}_{w[n]:.1f}MM".replace(".", "_")
        doc.layers.add(war, color=7)
        for p in lamane(sc):
            zamk = len(p) > 2 and math.dist(p[0], p[-1]) < 1e-9
            msp.add_lwpolyline([(x - x0, y1 - y) for x, y in (p[:-1] if zamk else p)], close=zamk,
                               dxfattribs={"layer": war, "const_width": w[n]})
    doc.saveas(plik)

if __name__ == "__main__":
    import pathlib
    tu = pathlib.Path(__file__).resolve().parent
    g, wym, w, info = logo()
    geom = obrys(g, w)
    (tu / "FVSP_3000_logo.svg").write_text(svg_obrys(geom), encoding="utf-8")
    (tu / "FVSP_3000_logo_light.svg").write_text(svg_obrys(geom, kolor="#e6edf3"), encoding="utf-8")
    (tu / "FVSP_3000_logo_kreski.svg").write_text(svg_kreski(g, w, geom), encoding="utf-8")
    dxf_obrys(geom, tu / "FVSP_3000_logo.dxf")
    dxf_kreski(g, w, geom, tu / "FVSP_3000_logo_kreski.dxf")
    x0, y0, x1, y1 = geom.bounds
    print(f"logo {x1 - x0:.2f} x {y1 - y0:.2f} mm, ksztaltow: {len(_wielokaty(geom))}, grubosci: {w}")
