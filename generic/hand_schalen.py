# Schalen sym1 – Handflächen- und Handrückenschale symmetrisch, neues Unterteil, Fensterdeckel (Hand-Chat, 11.12.2026)
# Nach Amazing Hand von Pollen Robotics (CC BY 4.0), siehe LIZENZ.md.
#
# Wird von hand_build.py ausgeführt (gleicher Namensraum: Helfer, LAY, N, G, TF1, plate, wurzel, deckel_lokal, FREI …).
# Ergebnis: palm, top (Schalen), wurzel (an die Schalen angepasst), deckel_lokal/deckel (Abdeckung, angepasst),
# fdeckel + FDECKEL_NAME (Fensterdeckel des freien Fensters), SCHALEN_RES (Prüfwerte).
#
# Schalen: Original R-Palm_Shell / R-Top_Shell mit G gesetzt, die +y-Hälfte samt Spiegelbild → ein Teil mit zwei
# Daumenfenstern, passt links und rechts. Oberhalb z 14 wie das Original. Darunter neu (das Original steht nach der
# 6°-Drehung schief): senkrechter Rand bis z 4,7, Lippe z 4,7 … 7,2 unter der Handwurzel-Platte wie im Original;
# Handfläche mit 4 Schrauben von unten, Rücken mit 2 Domen und Schrauben von hinten. Konturen aus hand_analyse.py.
# Fensterdeckel: Die Außenfläche der Schale über das Fenster fortgesetzt (Untrim) und 3,2 mm nach innen aufgedickt:
# Stopfen im Fenster (Fuge außen 0,3 mm), Lippe 1,9 … 3,2 mm unter der Außenfläche, 2,5 mm über den Fensterrand.
# Die Lippe liegt in einem Falz, den beide Fenster bekommen (Schale bleibt ein Teil); die Fensterwand ist bis zum Falz
# gerade in Einsetzrichtung, sonst passte der Stopfen nicht durch die engste Stelle. Der Deckel ist für die linke Hand
# spiegelbildlich: Die Handseite ist um das Fenster herum nicht symmetrisch. Er wird vor dem Zusammenbau von innen
# eingelegt, unten liegt er auf der Abdeckung des Daumensitzes auf.
VI = adsk.core.ValueInput
SCH = LAY['schalen']
ZB, ZL, ZC = 4.7, LAY['wurzel_boden'], SCH['zc']       # Rand unten, Lippe bis Plattenunterseite, Schnitt alt/neu
X_FUGE = -28.5                                          # Fuge Handfläche/Rücken am Boden
LIP_SCHR = ((14.65, 29.01), (-15.58, 30.0))             # Schrauben der Handflächen-Lippe (wie Original, gespiegelt)
DOM = (19.76, 12.4)                                     # Rücken-Dom: y ±19,76, z 12,4 (wie Original nach G)
SPIG_R = 25.2                                           # Zentrierzapfen frei
FD_TIEF, FD_LIP0, FD_RAND, FD_EIN = 3.2, 1.9, 2.5, 0.25  # Deckel: Dicke, Lippe ab, Lippe über den Rand, Stopfen eingerückt
FD_SPALT, FD_FALZ = 0.2, (1.75, 3.6)                    # Spalt am Fensterrand, Falz in der Schale (Tiefe von … bis)
FEHL = []                                               # boolesche Schritte, die auch mit Ausweichwerten scheiterten


def T_v(v):
    T_ = diag(1.0, 1.0, 1.0)
    T_[0][3], T_[1][3], T_[2][3] = v
    return T_


def minus_sicher(a, tools, tag):
    """Abziehen; scheitert ein Schritt (fast gleiche Flächen), mit leicht geändertem Versatz nochmal."""
    for i, (t, d) in enumerate(tools):
        for f in (1.0, 1.07, 0.93):
            try:
                minus(a, [tf(cp(t), T_v([f * c for c in d]))])
                break
            except Exception:
                pass
        else:
            FEHL.append('%s %d' % (tag, i))
    return a


def sechs(sp):
    return [(sp, 0, 0), (-sp, 0, 0), (0, sp, 0), (0, -sp, 0), (0, 0, sp), (0, 0, -sp)]


def neu_nach(fn):
    vor = set(b_.entityToken for b_ in root.bRepBodies)
    fn()
    return [b_ for b_ in root.bRepBodies if b_.entityToken not in vor]


def prism(pts, z0, z1, n=200):
    """Geschlossene Kurve (x, y in mm, Reihenfolge entlang der Kurve) als Spline, von z0 bis z1 extrudiert."""
    step = max(1, len(pts) // n)
    pp = pts[::step]
    if pp[0] == pp[-1]:
        pp = pp[:-1]
    sk = root.sketches.add(root.xYConstructionPlane)
    oc = adsk.core.ObjectCollection.create()
    for x, y in pp:
        oc.add(sk.modelToSketchSpace(adsk.core.Point3D.create(x / 10, y / 10, 0)))
    sk.sketchCurves.sketchFittedSplines.add(oc).isClosed = True
    prof = max([sk.profiles.item(i) for i in range(sk.profiles.count)], key=lambda p_: p_.areaProperties().area)
    ex = root.features.extrudeFeatures
    ei = ex.createInput(prof, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ei.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(z0 / 10))
    ei.setDistanceExtent(False, VI.createByReal((z1 - z0) / 10))
    b = neu_nach(lambda: ex.add(ei))[0]
    t = cp(b)
    b.deleteMe()
    sk.deleteMe()
    return t


# ================================================================ Schalen oben: Original, symmetrisch
status('Schalen: Original symmetrisch')
GT = mm4(G, TF1)
OBEN = {}
for n_ in ('R-Palm_Shell', 'R-Top_Shell'):
    s_ = tf(step_body(n_), GT)
    half = inter(s_, box2(-300, 300, 0.0, 300, -100, 400))
    OBEN[n_] = inter(union([cp(half), tf(cp(half), SY)]), box2(-300, 300, -300, 300, ZC, 400))
for s in (1, -1):        # alter unterer Rücken-Dom (wird neu gebaut) samt Resten
    minus(OBEN['R-Top_Shell'], [cyl((-37.0, s * DOM[0], DOM[1]), (-26.0, s * DOM[0], DOM[1]), 4.15),
                                box2(-29.5, -26.5, s * 18.5, s * 23.5, 15.9, 17.0)])

# ================================================================ Schalen unten: neu
status('Schalen: Unterteil')
R_OUT = prism(SCH['out'], ZB, ZC + 0.3)
ring = minus(R_OUT, [prism(SCH['inn'], ZB - 1, ZC + 1)])
L_OUT = prism(SCH['lippe_aussen'], ZB, ZL)
L_IN = prism(SCH['lippe_innen'], ZB - 1, ZL + 1)
PL = prism(SCH['platte'], ZL - 0.2, 90.0)
SPIG = zcyl(-1, ZL + 1, SPIG_R)
# Handfläche: Rand vorne, Lippe mit 4 Schraublöchern, hinten frei für den Lippenkasten des Rückens
p_skirt = inter(cp(ring), box2(X_FUGE, 100, -100, 100, -10, 50))
p_lip = inter(minus(cp(L_OUT), [cp(L_IN)]), box2(X_FUGE, 100, -100, 100, -10, 50))
minus(p_lip, [box2(X_FUGE - 0.3, -20.8, -27.5, 27.5, -10, 50), cp(SPIG)] +
      [zcyl(ZB - 1, ZL + 1, 1.25, x, s * y) for x, y in LIP_SCHR for s in (1, -1)])
palm = union([OBEN['R-Palm_Shell'], p_skirt, p_lip])
# Rücken: Rand hinten, Lippe hinten + Kasten bis x −21, zwei Dome mit Senkung von hinten
t_skirt = inter(cp(ring), box2(-100, X_FUGE, -100, 100, -10, 50))
t_lip = inter(cp(L_OUT), union([box2(-100, X_FUGE, -100, 100, -10, 50), box2(X_FUGE - 0.5, -21.0, -27.2, 27.2, -10, 50)]))
minus(t_lip, [cp(SPIG)])
wand = prism(SCH['lippe_aussen'], 0.0, 30.0)
dome = [inter(cyl((-45.0, s * DOM[0], DOM[1]), (-27.0, s * DOM[0], DOM[1]), 4.0), cp(wand)) for s in (1, -1)]
top = union([OBEN['R-Top_Shell'], t_skirt, t_lip] + dome)
minus(top, [cyl((-60.0, s * DOM[0], DOM[1]), (-30.0, s * DOM[0], DOM[1]), 2.5) for s in (1, -1)] +
      [cyl((-31.0, s * DOM[0], DOM[1]), (-26.0, s * DOM[0], DOM[1]), 1.35) for s in (1, -1)])
# Handfläche frei von den Füßen der Handplatte (x −27 … −24,5, |y| bis 34,8) und vom Rücken an der oberen Ecke
minus(palm, [box2(-27.3, -24.2, s * 32.9, s * 35.1, 13.0, 23.0) for s in (1, -1)])
for s in (1, -1):
    minus_sicher(palm, [(inter(cp(top), box2(-31.5, -27.5, s * 42.8, s * 46.6, 73.0, 106.0)), (0, 0, 0))], 'ecke')

# ================================================================ Handwurzel an die Schalen anpassen
status('Schalen: Handwurzel')
wurzel = inter(wurzel, union([cp(PL), box2(-100, 100, -100, 100, -5, ZL)]))
negs = []
for x, y in LIP_SCHR:
    for s in (1, -1):
        negs += [zcyl(ZL + 0.8, ZL + 7.0, 0.95, x, s * y), zcyl(ZL - 1, ZL + 0.8, 1.4, x, s * y)]   # Vorbohrung + Einlauf
for s in (1, -1):
    negs += [cyl((-28.0, s * DOM[0], DOM[1]), (-17.0, s * DOM[0], DOM[1]), 1.0),
             cyl((-28.0, s * DOM[0], DOM[1]), (-26.2, s * DOM[0], DOM[1]), 1.4)]
minus(wurzel, negs)
minus_sicher(wurzel, [(palm, d) for d in sechs(0.4) + [(-0.45, 0, 0)]] + [(plate, (0, 0, 0.02))], 'wurzel')

# ================================================================ Abdeckung (Sitzrahmen, samt Spiegelbild → ein Teil)
TL = inv_starr(N['daumen_L'])         # gerechnet am −y-Sitz; das Teil ist im Sitzrahmen symmetrisch
hind = [tf(cp(palm), TL), tf(cp(wurzel), TL), tf(cp(plate), TL)]
hind += [tf(cp(h), SM) for h in hind]
for i, h in enumerate(hind):
    minus_sicher(deckel_lokal, [(h, d) for d in sechs(0.3)], 'abdeckung%d' % i)

# ================================================================ Fenster (−y): Rand, Rahmen, fortgesetzte Außenfläche
status('Schalen: Fenster')
b_palm = root.bRepBodies.add(cp(palm))
F_AUS, LOOP = None, None
for f_ in b_palm.faces:
    if f_.area * 100 < 2000:
        continue
    for lp in f_.loops:
        if not lp.isOuter and lp.edges.count >= 4 and (f_.boundingBox.minPoint.y + f_.boundingBox.maxPoint.y) < 0:
            F_AUS, LOOP = f_, lp
kante = []
for e in LOOP.edges:
    ev = e.evaluator
    ok, p0, p1 = ev.getParameterExtents()
    ok2, ps = ev.getStrokes(p0, p1, 0.003)
    kante += [(p.x * 10, p.y * 10, p.z * 10) for p in ps]
cx = [sum(q[i] for q in kante) / len(kante) for i in range(3)]


def nrm(v):
    l_ = math.sqrt(sum(c * c for c in v))
    return [c / l_ for c in v]


def kreuz(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


nsum = [0.0, 0.0, 0.0]
for q in kante[::max(1, len(kante) // 24)]:
    ok, nv = F_AUS.evaluator.getNormalAtPoint(P(q))
    if ok:
        nsum = [nsum[0] + nv.x, nsum[1] + nv.y, nsum[2] + nv.z]
n_out = nrm(nsum)
if n_out[0] * cx[0] + n_out[1] * cx[1] < 0:       # nach außen (weg von der Handachse)
    n_out = [-c for c in n_out]
e1 = nrm(kreuz([0.0, 0.0, 1.0], n_out))
e2 = kreuz(n_out, e1)
FR = [[e1[0], e2[0], n_out[0], cx[0]], [e1[1], e2[1], n_out[1], cx[1]], [e1[2], e2[2], n_out[2], cx[2]], [0, 0, 0, 1.0]]
uv = sorted({(round(sum((q[i] - cx[i]) * e1[i] for i in range(3)), 3), round(sum((q[i] - cx[i]) * e2[i] for i in range(3)), 3))
             for q in kante}, key=lambda p_: math.atan2(p_[1], p_[0]))
uv = [tuple(sum(uv[(i + k) % len(uv)][j] for k in range(-3, 4)) / 7 for j in range(2)) for i in range(len(uv))]


def versatz2d(pts, d):
    out = []
    for i in range(len(pts)):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        t = nrm([b[0] - a[0], b[1] - a[1], 0.0])
        out.append((pts[i][0] + d * t[1], pts[i][1] - d * t[0]))
    return out


def fprism(d, z0=-16.0, z1=12.0):      # z entlang der Fensternormale, 0 = Fenstermitte
    """Fensterumriss (in der Fensterebene um d versetzt) entlang der Fensternormale extrudiert."""
    return tf(prism(versatz2d(uv, d), z0, z1), FR)


# Außenfläche als Fläche kopieren, Fensterloch zurücknehmen
oc_ = adsk.core.ObjectCollection.create()
oc_.add(F_AUS)
ofs = root.features.offsetFeatures
S0 = neu_nach(lambda: ofs.add(ofs.createInput(oc_, VI.createByReal(0.0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation, False)))[0]
uf = root.features.untrimFeatures
uf.add(uf.createInputFromFaces([S0.faces.item(0)], adsk.fusion.UntrimLoopTypes.InternalLoopsUntrimType, VI.createByReal(0.0)))
S0 = [b_ for b_ in root.bRepBodies if not b_.isSolid][-1]
b_palm.deleteMe()


def tiefe(b_):
    bb = b_.boundingBox
    m = [(bb.minPoint.x + bb.maxPoint.x) * 5, (bb.minPoint.y + bb.maxPoint.y) * 5, (bb.minPoint.z + bb.maxPoint.z) * 5]
    return sum((m[i] - cx[i]) * n_out[i] for i in range(3))


def versatz(d):
    """Fläche S0 um d mm versetzt (+ = nach außen)."""
    def mach(dd):
        o2 = adsk.core.ObjectCollection.create()
        o2.add(S0.faces.item(0))
        return neu_nach(lambda: ofs.add(ofs.createInput(o2, VI.createByReal(dd / 10), adsk.fusion.FeatureOperations.NewBodyFeatureOperation, False)))[0]
    S = mach(d)
    if (tiefe(S) - tiefe(S0)) * d < 0:
        S.deleteMe()
        S = mach(-d)
    return S


def dick(S, d, sym=False):
    oc = adsk.core.ObjectCollection.create()
    for i in range(S.faces.count):
        oc.add(S.faces.item(i))
    tk = root.features.thickenFeatures
    b_ = neu_nach(lambda: tk.add(tk.createInput(oc, VI.createByReal(d / 10), sym, adsk.fusion.FeatureOperations.NewBodyFeatureOperation, False)))[0]
    t = cp(b_)
    b_.deleteMe()
    return t


def schicht(a, b, rand):
    """Schicht zwischen a und b mm unter der Außenfläche (a < b, negativ = außerhalb), im Fensterumriss + rand."""
    S = versatz(-(a + b) / 2)
    z = inter(dick(S, (b - a) / 2, True), fprism(rand, -18.0, 16.0))
    S.deleteMe()
    return z


# ================================================================ Falz in beiden Fenstern
status('Schalen: Falz und Fensterdeckel')
falz = schicht(FD_FALZ[0], FD_FALZ[1], FD_RAND + 0.3)
# Fensterwand bis zum Falz gerade in Einsetzrichtung (sie wird im Original nach innen enger; der Deckel kommt von innen,
# sein Stopfen muss durch die engste Stelle – so bleibt der Spalt außen gleichmäßig FD_EIN + 0,05)
gerade = schicht(-1.0, FD_FALZ[0] + 0.1, 0.05)
falz = union([falz, gerade])
minus_sicher(palm, [(falz, (0, 0, 0)), (tf(cp(falz), SY), (0, 0, 0))], 'falz')

# ================================================================ Fensterdeckel (am −y-Fenster gebaut)
fd = dick(S0, -FD_TIEF)
if tiefe(fd) > tiefe(S0):                         # nach außen aufgedickt: andere Richtung
    fd = dick(S0, FD_TIEF)
inter(fd, fprism(FD_RAND))


def fenster_oeffnung():
    """Lichte Öffnung des −y-Fensters in der Fensterebene: je 0,5° der kleinste Abstand zur Fenstermitte unter allen
    Punkten der Schale, die innerhalb des äußeren Fensterumrisses und höchstens FD_LIP0 unter der Außenfläche liegen
    (also alles, was dem Stopfen im Weg sein kann). Daraus der Umriss des Stopfens: Spalt FD_SPALT zur Wand."""
    xs = [q[0] for q in kante]; ys = [q[1] for q in kante]; zs = [q[2] for q in kante]
    b_ = root.bRepBodies.add(inter(cp(palm), box2(min(xs) - 5, max(xs) + 5, min(ys) - 5, max(ys) + 5, min(zs) - 5, max(zs) + 5)))
    n = 720
    r_uv = polar(uv, n)
    s_ev = S0.faces.item(0).evaluator
    pts = []
    for f in b_.faces:
        ev = f.evaluator
        r_ = ev.parametricRange()
        u0, v0, u1, v1 = r_.minPoint.x, r_.minPoint.y, r_.maxPoint.x, r_.maxPoint.y
        for i in range(31):
            for j in range(31):
                pa = adsk.core.Point2D.create(u0 + (u1 - u0) * i / 30, v0 + (v1 - v0) * j / 30)
                if ev.isParameterOnFace(pa):
                    ok, p = ev.getPointAtParameter(pa)
                    pts.append(p)
        for e in f.edges:
            ok, p0, p1 = e.evaluator.getParameterExtents()
            ok, ps = e.evaluator.getStrokes(p0, p1, 0.002)
            pts += list(ps)
    b_.deleteMe()
    rmin = [1e9] * n
    n_pts = 0
    for p in pts:
        q = (p.x * 10, p.y * 10, p.z * 10)
        u = sum((q[i] - cx[i]) * e1[i] for i in range(3)); v = sum((q[i] - cx[i]) * e2[i] for i in range(3))
        r = math.hypot(u, v)
        k = int((math.atan2(v, u) % (2 * math.pi)) / (2 * math.pi) * n) % n
        if r > r_uv[k] + 0.3 or r >= rmin[k]:
            continue
        ok, pa = s_ev.getParameterAtPoint(p)        # Tiefe unter der (fortgesetzten) Außenfläche
        ok, s = s_ev.getPointAtParameter(pa)
        if math.sqrt((s.x - p.x) ** 2 + (s.y - p.y) ** 2 + (s.z - p.z) ** 2) * 10 > FD_LIP0 + 0.05:
            continue
        rmin[k] = r
        n_pts += 1
    ok_ = [k for k in range(n) if rmin[k] < 1e8]
    for k in range(n):                                 # leere Fächer: vom Nachbarn
        if rmin[k] > 1e8:
            rmin[k] = rmin[min(ok_, key=lambda j: min(abs(j - k), n - abs(j - k)))]
    rmin = [min(rmin[(k + d) % n] for d in (-1, 0, 1)) for k in range(n)]
    rmin = [sum(rmin[(k + d) % n] for d in range(-2, 3)) / 5 for k in range(n)]      # glätten (Spalt fängt das auf)
    wand_pts = [(rmin[k] * math.cos(2 * math.pi * (k + 0.5) / n), rmin[k] * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    return wand_pts, n_pts


def polar(pts, n=720):
    """Abstand zur Mitte je Winkel (sternförmige Kurve), linear zwischen den Punkten."""
    pr = sorted(((math.atan2(y, x) % (2 * math.pi), math.hypot(x, y)) for x, y in pts))
    pr = [(pr[-1][0] - 2 * math.pi, pr[-1][1])] + pr + [(pr[0][0] + 2 * math.pi, pr[0][1])]
    out, j = [], 0
    for k in range(n):
        t = 2 * math.pi * k / n
        while pr[j + 1][0] < t:
            j += 1
        (ta, ra), (tb_, rb) = pr[j], pr[j + 1]
        out.append(ra + (rb - ra) * (t - ta) / (tb_ - ta) if tb_ > ta else ra)
    return out


WAND_PTS, N_WAND = fenster_oeffnung()
r_st = [min(a_, b_) for a_, b_ in zip(polar(versatz2d(WAND_PTS, -FD_SPALT)), polar(versatz2d(uv, -FD_EIN)))]
STOPFEN = [(r_st[k] * math.cos(2 * math.pi * k / 720), r_st[k] * math.sin(2 * math.pi * k / 720)) for k in range(720)]
zone = schicht(-0.5, FD_LIP0, FD_RAND + 5.0)       # Schalenzone außerhalb des Stopfens weg → Stopfen + Lippe
minus(zone, [tf(prism(STOPFEN, -18.0, 14.0), FR)])
minus(fd, [zone])


def verdickt(tb, d, lo, hi):
    """Teil von tb im Quader lo…hi, alle Flächen um d mm nach außen versetzt (Spiel mit einem einzigen Schnitt)."""
    b_ = root.bRepBodies.add(inter(cp(tb), box2(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
    try:
        of = root.features.offsetFacesFeatures
        of.add(of.createInput([f for f in b_.faces], VI.createByReal(d / 10)))
        return cp(b_)
    finally:
        b_.deleteMe()


bf = fd.boundingBox
lo_ = [bf.minPoint.x * 10 - 2, bf.minPoint.y * 10 - 2, bf.minPoint.z * 10 - 2]
hi_ = [bf.maxPoint.x * 10 + 2, bf.maxPoint.y * 10 + 2, bf.maxPoint.z * 10 + 2]
try:
    minus(fd, [verdickt(wurzel, 0.15, lo_, hi_)])
except Exception:
    FEHL.append('deckel-wurzel verdickt → verschoben')
    minus_sicher(fd, [(wurzel, d) for d in sechs(0.15)], 'deckel-wurzel')
# Abdeckung hinter dem Deckel frei (0,2) und außerhalb der Schale weg, im Sitzrahmen samt Spiegelbild
W1 = schicht(-6.0, FD_TIEF + 0.2, FD_RAND + 0.5)
W2 = schicht(-8.2, -0.2, FD_RAND + 10.0)
for w in (W1, W2):
    wl = tf(cp(w), TL)
    minus_sicher(deckel_lokal, [(wl, (0, 0, 0)), (tf(cp(wl), SM), (0, 0, 0))], 'abdeckung-fenster')
S0.deleteMe()
deckel = tf(cp(deckel_lokal), N['daumen_' + FREI])
fdeckel = fd if FREI == 'L' else tf(cp(fd), SY)
FDECKEL_NAME = 'Fensterdeckel %s Hand' % ('rechte' if FREI == 'L' else 'linke')

# ================================================================ Prüfungen
status('Schalen: Prüfungen')


def klumpen(tb):
    return len(list(tb.lumps))


def haelften(tb):
    a_ = vol(inter(cp(tb), box2(-200, 200, 0, 200, -50, 200)))
    b_ = vol(inter(cp(tb), box2(-200, 200, -200, 0, -50, 200)))
    return round(a_ - b_, 1)


SR = {'volumen_mm3': {'handflaechenschale': round(vol(palm)), 'handrueckenschale': round(vol(top)), 'handwurzel': round(vol(wurzel)),
                      'abdeckung': round(vol(deckel)), 'fensterdeckel': round(vol(fdeckel))},
      'klumpen': {'handflaechenschale': klumpen(palm), 'handrueckenschale': klumpen(top), 'handwurzel': klumpen(wurzel),
                  'abdeckung': klumpen(deckel), 'fensterdeckel': klumpen(fdeckel)},
      'haelften_plus_minus_y_mm3': {'handflaechenschale': haelften(palm), 'handrueckenschale': haelften(top)},
      'abdeckung_spiegel_modulmitte_mm3': round(vol(deckel_lokal) - inter_vol(deckel_lokal, tf(cp(deckel_lokal), SM)), 2),
      'wand_bei_z14_mm': SCH['wand_mm'],
      'fensterdeckel_flaechen': fdeckel.faces.count,
      'fensterdeckel_kanten_unter_0.05mm': sum(1 for e in fdeckel.edges if e.length * 10 < 0.05),
      'fensterdeckel_offene_kanten': sum(1 for e in fdeckel.edges if e.coEdges.count != 2),   # Naht: 1 Fläche, 2 Seiten
      'fensteroeffnung_punkte': N_WAND}
_sp = sorted(a_ + 0.05 - b_ for a_, b_ in zip(polar(uv), r_st))       # Fensterkante (uv + 0,05) bis Stopfen, außen
SR['fensterdeckel_spalt_aussen_mm'] = {'min': round(_sp[0], 2), 'median': round(_sp[len(_sp) // 2], 2), 'max': round(_sp[-1], 2)}
TEILE = {'handflaechenschale': palm, 'handrueckenschale': top, 'handwurzel': wurzel, 'handplatte': plate, 'abdeckung': deckel,
         'fensterdeckel': fdeckel}


def bb_von(tb):
    b_ = tb.boundingBox
    return [b_.minPoint.x * 10, b_.minPoint.y * 10, b_.minPoint.z * 10], [b_.maxPoint.x * 10, b_.maxPoint.y * 10, b_.maxPoint.z * 10]


def kollision(a_, b_):
    """Überlappung in mm³; schneller: Hüllquader zuerst, dann nur der Teil von a im Hüllquader von b."""
    ba, bb = bb_von(a_), bb_von(b_)
    if not all(ba[0][i] < bb[1][i] + 0.05 and bb[0][i] < ba[1][i] + 0.05 for i in range(3)):
        return 0.0
    lo = [max(ba[0][i], bb[0][i]) - 0.1 for i in range(3)]
    hi = [min(ba[1][i], bb[1][i]) + 0.1 for i in range(3)]
    return inter_vol(inter(cp(a_), box2(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])), b_)


kol = {}
namen = list(TEILE)
for i, a_ in enumerate(namen):
    for b_ in namen[i + 1:]:
        status('Schalen: Prüfungen %s / %s' % (a_, b_))
        v_ = kollision(TEILE[a_], TEILE[b_])
        if v_ > 0.01:
            kol['%s / %s' % (a_, b_)] = v_
SR['kollision_teile_mm3'] = kol
# Schalen und Fensterdeckel gegen alle Fingermodule, auch den Daumen der anderen Seite (die Schalen sind für beide Hände)
km = {}
for k in ('mittel', 'aussen_R', 'aussen_L', 'daumen_R', 'daumen_L'):
    status('Schalen: Prüfungen Modul %s' % k)
    for n_, tb in modul_welt(k):
        for a_ in ('handflaechenschale', 'handrueckenschale', 'fensterdeckel'):
            if a_ == 'fensterdeckel' and k not in FINGER:
                continue
            v_ = kollision(TEILE[a_], tb)
            if v_ > 0.01:
                km['%s / %s %s' % (a_, k, n_)] = round(km.get('%s / %s %s' % (a_, k, n_), 0) + v_, 2)
SR['kollision_module_mm3'] = km
status('Schalen: Prüfungen Spiel')
# Deckel: Spiel nach außen (Lippe an der Schale) und nach innen (auf der Abdeckung)
ns = n_out if FREI == 'L' else [n_out[0], -n_out[1], n_out[2]]


def spiel(d, gegen):
    """Überlappung des um d mm entlang der Fensternormale verschobenen Deckels (bei berührenden Flächen leicht anders)."""
    for f in (1.0, 1.04, 0.96):
        try:
            return kollision(tf(cp(fdeckel), T_v([f * d * c for c in ns])), gegen)
        except Exception:
            pass
    return None


SR['deckel_spiel'] = {'aussen_0.2': spiel(0.2, palm), 'aussen_0.35': spiel(0.35, palm),
                      'innen_0.25': spiel(-0.25, deckel), 'innen_0.4': spiel(-0.4, deckel)}
SR['fehlgeschlagen'] = FEHL
SCHALEN_RES = SR
