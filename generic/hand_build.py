# Hand sym1 – symmetrische Hand auf Basis der Amazing Hand (Pollen Robotics, CC BY 4.0, siehe LIZENZ.md), Hand-Chat 11.12.2026
#
# Läuft in Fusion 360:  HAND_DIR = '<Ordner dieses Skripts>'; exec(open(HAND_DIR + '/hand_build.py', encoding='utf-8').read())
#   optional: HAND_DAUMEN = 'R' | 'L' (Seite des eingebauten Daumens, Standard 'R'), HAND_BILDER = True (Ansichten
#   speichern), HAND_STATUS = '<datei>' (Fortschritt). Statt HAND_DIR geht auch HAND_ROOT = '<yusu>/hardware'.
# Vorher: python -I hand_analyse.py (schreibt export/hand_layout.json; Fusion braucht kein numpy).
#
# Eigenes Fusion-Dokument (Design-Attribut hand/variant = 'sym1'; bei Yusu gespeichert als „Robo Hand“); fehlt es, wird
# ein neues angelegt und NICHT gespeichert. Andere Dokumente bleiben unberührt. Direktes Modellieren, jeder Lauf ersetzt
# alles (danach hat das Dokument ungespeicherte Änderungen).
#
# Aufbau (Koordinaten wie hand_analyse.py, mm: Ursprung Mitte Flansch-Unterseite, z zu den Fingern, x Handfläche, y quer):
#  * Komponente „Fingermodul (Amazing Hand)“ = Finger_Frame-1/-2, Proximal, Distal, Gimbal, Link, Hüllen (STEP, unverändert),
#    2 × SCS0009 als Platzhalter-Körper, Kleinteile (Kugelgelenke, Stangen, Schrauben …) als Netze. Vier Vorkommen:
#    Mittelfinger, zwei Außenfinger, Daumen (rechts oder links). Gleiches Modul überall.
#  * Handplatte sym1: Original R-Hand_Plate (STEP), mit G gedreht/verschoben, an der Handmitte geteilt, Zeigefinger-Hälfte
#    gespiegelt. Füße neu (senkrecht, auf der Handwurzel verschraubt wie im Original).
#  * Handwurzel sym1 (neu): Zentrierzapfen Ø 49 mit Lochkreis Ø 42 (Lochbild des Originals, 30° gedreht → spiegelbildlich,
#    SO-ARM_Interface passt), Platte, zwei Daumensitze (Auflage, Servotasche, Buchsentasche, 3 Schrauben von unten).
#  * Abdeckung sym1 für den freien Daumensitz (Platzhalter, die Schalen-Einsätze folgen).
import adsk.core, adsk.fusion, math, os, json, struct, tempfile, time

# Ordner mit den Hand-Skripten: HAND_DIR (z. B. '<fork>/generic') oder HAND_ROOT + '/hand' (Yusu: '<repo>/hardware')
if globals().get('HAND_DIR'):
    HERE = HAND_DIR
elif globals().get('HAND_ROOT'):
    HERE = HAND_ROOT + '/hand'
else:
    raise RuntimeError('HAND_DIR = <Ordner mit hand_build.py> setzen')
OUT = HERE + '/export'
REN = OUT + '/renders'
os.makedirs(REN, exist_ok=True)
with open(OUT + '/hand_layout.json', encoding='utf-8') as f_:
    LAY = json.load(f_)
for k_ in ('step_dir', 'asset_dir'):                 # in der Datei relativ zu export/
    LAY[k_] = os.path.normpath(os.path.join(OUT, LAY[k_]))
VARIANT = globals().get('HAND_VARIANT', 'sym1')   # anderes Dokument (z. B. 'probe' zum Ausprobieren)
DAUMEN = globals().get('HAND_DAUMEN', 'R')
FREI = 'L' if DAUMEN == 'R' else 'R'
STATUS = globals().get('HAND_STATUS')
T0 = time.time()
app = adsk.core.Application.get()


def status(s):
    if STATUS:
        with open(STATUS, 'w', encoding='utf-8') as f_:
            f_.write('%.0f s: %s' % (time.time() - T0, s))


# ================================================================ Dokument
def _variant_of(d):
    try:
        a_ = adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType')).attributes.itemByName('hand', 'variant')
        return a_.value if a_ else None
    except Exception:
        return None


doc = next((d for d in app.documents if _variant_of(d) == VARIANT), None)
if doc is None:
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    d0_ = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    d0_.designType = adsk.fusion.DesignTypes.DirectDesignType
    d0_.attributes.add('hand', 'variant', VARIANT)
doc.activate()
if app.activeDocument != doc:
    raise RuntimeError('Hand-Dokument ließ sich nicht aktivieren – Abbruch (nichts verändert)')
design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
if design.designType != adsk.fusion.DesignTypes.DirectDesignType:
    raise RuntimeError('Hand-Dokument ist nicht im Direktmodus – Abbruch')
root = design.rootComponent
tbm = adsk.fusion.TemporaryBRepManager.get()
BT = adsk.fusion.BooleanTypes
status('aufräumen')
for o_ in list(root.occurrences):
    o_.deleteMe()
for b_ in list(root.bRepBodies):
    b_.deleteMe()
for m_ in list(root.meshBodies):
    m_.deleteMe()


# ================================================================ Helfer (mm, 4×4-Listen)
def P(p): return adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)
def V(v): return adsk.core.Vector3D.create(*v)
def cyl(p1, p2, r): return tbm.createCylinderOrCone(P(p1), r / 10, P(p2), r / 10)
def zcyl(z0, z1, r, x=0.0, y=0.0): return cyl((x, y, z0), (x, y, z1), r)


def box2(x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    return tbm.createBox(adsk.core.OrientedBoundingBox3D.create(P(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), V((1, 0, 0)),
                                                                V((0, 1, 0)), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10))


def union(bs):
    a = bs[0]
    for b in bs[1:]:
        tbm.booleanOperation(a, b, BT.UnionBooleanType)
    return a


def minus(a, bs):
    for b in bs:
        tbm.booleanOperation(a, b, BT.DifferenceBooleanType)
    return a


def inter(a, b):
    tbm.booleanOperation(a, b, BT.IntersectionBooleanType)
    return a


def cp(tb): return tbm.copy(tb)
def vol(tb): return tb.volume * 1000.0                    # cm³ -> mm³


def mm4(A, B): return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def diag(a, b, c): return [[a, 0, 0, 0], [0, b, 0, 0], [0, 0, c, 0], [0, 0, 0, 1.0]]


SY, SM = diag(1.0, -1.0, 1.0), diag(-1.0, 1.0, 1.0)     # Spiegel Handmitte (y), Spiegel Modulmitte (Modul-x)
I4 = diag(1.0, 1.0, 1.0)


def m3d(T):
    m = adsk.core.Matrix3D.create()
    m.setWithArray([T[0][0], T[0][1], T[0][2], T[0][3] / 10, T[1][0], T[1][1], T[1][2], T[1][3] / 10,
                    T[2][0], T[2][1], T[2][2], T[2][3] / 10, 0.0, 0.0, 0.0, 1.0])
    return m


def m3d_starr(T):
    """Für Vorkommen: Drehteil exakt rechtwinklig machen (Fusion prüft das streng)."""
    x = [T[i][0] for i in range(3)]
    y = [T[i][1] for i in range(3)]
    n = math.sqrt(sum(c * c for c in x)); x = [c / n for c in x]
    d = sum(a * b for a, b in zip(x, y)); y = [b - d * a for a, b in zip(x, y)]
    n = math.sqrt(sum(c * c for c in y)); y = [c / n for c in y]
    z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(adsk.core.Point3D.create(T[0][3] / 10, T[1][3] / 10, T[2][3] / 10), V(x), V(y), V(z))
    return m


def tf(tb, T):
    tbm.transform(tb, m3d(T))
    return tb


def lbox(T, lo, hi):
    """Quader in einem lokalen Rahmen T (lo/hi lokal, mm)."""
    return tf(box2(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), T)


def lcyl(T, p1, p2, r):
    return tf(cyl(p1, p2, r), T)


def bbox_mm(tb):
    bb = tb.boundingBox
    return [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]


def inter_vol(a, b):
    c = cp(a)
    tbm.booleanOperation(c, cp(b), BT.IntersectionBooleanType)
    return round(vol(c), 2)


N = LAY['rahmen']                    # mittel, aussen_R, aussen_L, daumen_R, daumen_L (Modulrahmen = Finger_Frame-1)
G, TF1 = LAY['G'], LAY['T_F1']
_step = {}


def step_body(name):
    """STEP aus extern/ in eine Hilfskomponente importieren, Körper als Temp-BRep kopieren, Hilfskomponente löschen."""
    if name not in _step:
        im = app.importManager
        n0 = root.occurrences.count
        im.importToTarget(im.createSTEPImportOptions('%s/Amazing Hand Parts - %s.step' % (LAY['step_dir'], name)), root)
        occs = [root.occurrences.item(i) for i in range(n0, root.occurrences.count)]
        bs = []
        for o_ in occs:
            bs += [tbm.copy(b) for b in o_.bRepBodies]
            for sub in o_.childOccurrences:
                bs += [tbm.copy(b) for b in sub.bRepBodies]
        for o_ in occs:
            o_.deleteMe()
        if not bs:
            raise RuntimeError('STEP ohne Körper: ' + name)
        _step[name] = union(bs)
    return cp(_step[name])


# ================================================================ Darstellungen
def lib_appearance(name, base, rgb=None):
    ap = design.appearances.itemByName(name)
    if ap is None:
        for j in range(app.materialLibraries.count):
            lib = app.materialLibraries.item(j)
            if lib.name in ('Fusion-Darstellungsbibliothek', 'Fusion Appearance Library'):
                src = lib.appearances.itemByName(base)
                if src:
                    ap = design.appearances.addByCopy(src, name)
                    break
    if ap is None:
        return None
    for p in ap.appearanceProperties:
        if rgb and p.id in ('opaque_albedo', 'generic_diffuse', 'metal_f0'):
            try:
                adsk.core.ColorProperty.cast(p).value = adsk.core.Color.create(*rgb, 255)
            except Exception:
                pass
    return ap


MATTE, GLOSS, ANOD = 'Kunststoff - matt (Schwarz)', 'Kunststoff - glänzend (Weiß)', 'Aluminium - eloxiert, rau (Grau)'
# Fusion verliert beim STEP-Import die vorher angelegten Darstellungen (die Python-Objekte zeigen danach auf „Stahl“).
# Darum: nur Schlüssel merken (FARBE) und ganz am Ende frisch nach Namen holen und zuweisen.
AP_DEF = {'neu': ('Hand Neu Graphit', MATTE, (52, 56, 64)), 'pla': ('Hand PLA Hellgrau', MATTE, (200, 202, 206)),
          'tpu': ('Hand TPU Weiss', GLOSS, (240, 240, 238)), 'servo': ('Hand Servo', MATTE, (32, 34, 40)),
          'metall': ('Hand Metall', ANOD, (190, 192, 196)), 'gelb': ('Hand Messing', ANOD, (225, 190, 110)),
          'dunkel': ('Hand Dunkel', MATTE, (45, 45, 48)), 'deckel': ('Hand Abdeckung', MATTE, (225, 120, 30)),
          'platine': ('Hand Platine Gruen', MATTE, (40, 120, 70))}
FARBE = []                           # (Körper, Schlüssel)


def ap_of(mesh_name):
    if mesh_name in ('distal_shell', 'proximal_shell'):
        return 'tpu'
    if mesh_name == 'scs0009':
        return 'servo'
    if mesh_name.startswith('rotule_ball'):
        return 'gelb'
    if mesh_name in ('rotule_lever', 'custom_servo_horn', 'bushing_0608_04', 'spacer'):
        return 'dunkel'
    if LAY['step_name'].get(mesh_name):
        return 'pla'
    return 'metall'


# ================================================================ Fingermodul (eine Komponente, vier Vorkommen)
status('Fingermodul')
SL = LAY['servo_lokal']


def servo_tb():
    """SCS0009 als Platzhalter im eigenen Rahmen: Gehäuse, Laschen, Getriebedom und Welle (Achse −y)."""
    (x0, x1), (y0, y1), (z0, z1) = SL['koerper']
    s = box2(x0, x1, y0, y1, z0, z1)
    (lx0, lx1), (ly0, ly1), (lz0, lz1) = SL['laschen']
    d, w = SL['dom'], SL['welle']
    return union([s, box2(lx0, lx1, ly0, ly1, lz0, lz1), cyl((0, d['y'][0], 0), (0, d['y'][1] + 0.01, 0), d['r']),
                  cyl((0, w['y'][0], 0), (0, w['y'][1] + 0.01, 0), w['r'])])


def stl_lesen(fn):
    data = open(fn, 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    if 84 + 50 * n == len(data):
        return [struct.unpack('<12f', data[84 + 50 * i: 84 + 50 * i + 48])[3:] for i in range(n)]
    tris, pts = [], []
    for line in data.decode('ascii', 'ignore').splitlines():
        s_ = line.strip().split()
        if s_ and s_[0] == 'vertex':
            pts += [float(c) for c in s_[1:4]]
            if len(pts) == 9:
                tris.append(tuple(pts))
                pts = []
    return tris


def stl_lokal(mesh_name, T, tag):
    """Netz aus dem MuJoCo-Ordner (Meter) in mm und in den Modulrahmen gebracht, als STL in den Temp-Ordner."""
    k = LAY['asset_m_zu_mm']
    tris = stl_lesen('%s/%s.stl' % (LAY['asset_dir'], mesh_name))
    out = bytearray(b'Hand Kleinteil'.ljust(80, b' ')) + struct.pack('<I', len(tris))
    for t in tris:
        q = []
        for i in range(3):
            x, y, z = t[3 * i] * k, t[3 * i + 1] * k, t[3 * i + 2] * k
            q += [T[r][0] * x + T[r][1] * y + T[r][2] * z + T[r][3] for r in range(3)]
        out += struct.pack('<12fH', 0.0, 0.0, 0.0, *q, 0)
    d_ = os.path.join(tempfile.gettempdir(), 'hand_netze')
    os.makedirs(d_, exist_ok=True)
    p_ = os.path.join(d_, '%s_%s.stl' % (mesh_name[:40], tag))
    with open(p_, 'wb') as f_:
        f_.write(out)
    return p_


occ_mod = root.occurrences.addNewComponent(m3d(I4))
MOD = occ_mod.component
MOD.name = 'Fingermodul (Amazing Hand)'
MOD_TB = []                          # (Name, Temp-BRep im Modulrahmen) für die Prüfungen
n_mesh = 0
for i, part in enumerate(LAY['modul']):
    m, T = part['mesh'], part['T']
    if part['step']:
        tb = tf(step_body(part['step']), T)
        b = MOD.bRepBodies.add(cp(tb))
        b.name = part['step']
        MOD_TB.append((part['step'], tb))
    elif m == 'scs0009':
        tb = tf(servo_tb(), T)
        b = MOD.bRepBodies.add(cp(tb))
        b.name = 'SCS0009 (Platzhalter)'
        MOD_TB.append(('SCS0009', tb))
    else:
        ml = MOD.meshBodies.add(stl_lokal(m, T, str(i)), adsk.fusion.MeshUnits.MillimeterMeshUnit)
        b = ml.item(0)
        b.name = m.split('__')[0][:32]
        n_mesh += 1
    FARBE.append((b, ap_of(m)))

FINGER = ['mittel', 'aussen_R', 'aussen_L', 'daumen_' + DAUMEN]
# Im Direktmodus übernimmt Fusion eine nachträglich gesetzte Lage des ersten Vorkommens nicht (und rechnet sie in weitere
# Vorkommen ein). Darum: alle vier Vorkommen neu anlegen, das Hilfs-Vorkommen (Einheitsmatrix) danach löschen.
OCC = {}
for k in FINGER:
    OCC[k] = root.occurrences.addExistingComponent(MOD, m3d_starr(N[k]))
occ_mod.deleteMe()


def modul_welt(k, namen=None):
    """Temp-BReps des Moduls im Weltrahmen des Platzes k (für Prüfungen)."""
    return [(n, tf(cp(tb), N[k])) for n, tb in MOD_TB if namen is None or n in namen]


# ================================================================ Handplatte sym1
status('Handplatte')
Z_FUSS = 26.0                        # darunter neue, senkrechte Füße (Original-Füße sind nach G um 6° gekippt)
FUSS_X = (-27.0, 0.8)                # wie Original-Bein (Schnitt z 20)
FUSS_Y = (27.5, 34.8)                # innen wie Original, außen bis zum gekippten Bein bei Z_FUSS
FUSS_SCHRAUBEN = ((-4.01, 30.5), (-22.01, 30.5))   # wie Original (Kunststoffschraube 2,5 × 8 von unten)
WZ_TOP, WZ_BOT = 17.2, LAY['wurzel_boden']           # Handwurzel-Platte z 7,2 … 17,2 (wie Original)

orig_plate = tf(step_body('R-Hand_Plate'), mm4(G, TF1))
half = inter(cp(orig_plate), box2(-200, 200, 0.0, 300, -100, 400))
mir = tf(cp(half), SY)
plate = union([cp(half), mir])
minus(plate, [box2(-200, 200, -300, 300, -100, Z_FUSS)])
feet = []
for s in (1, -1):
    feet.append(box2(FUSS_X[0], FUSS_X[1], s * FUSS_Y[0], s * FUSS_Y[1], WZ_TOP, Z_FUSS + 0.5))
union([plate] + feet)
holes = []
for s in (1, -1):
    for x, y in FUSS_SCHRAUBEN:
        holes += [zcyl(WZ_TOP - 1, Z_FUSS + 6.0, 0.95, x, s * y), zcyl(WZ_TOP - 1, WZ_TOP + 0.8, 1.4, x, s * y)]
    # Ecke innen an der Handflächenseite: Der um 6° mitgedrehte Daumen-Servo käme dem Fuß hier 0,7 mm zu nahe
    holes.append(box2(-2.0, 1.5, s * 27.0, s * 29.0, WZ_TOP - 1, Z_FUSS + 1.0))
minus(plate, holes)

# ================================================================ Handwurzel sym1 (neu)
status('Handwurzel')
ZAPF_R, ZAPF_RI = 24.5, 17.0         # Zentrierzapfen Ø 49 / Ø 34 (wie Original), z 0 … 7,2
LK_R = 21.0                          # Lochkreis Ø 42 (Original + SO-ARM_Interface)
LK_PAARE = (-20.0, 20.0, 100.0, 140.0, 220.0, 260.0)   # 3 Paare um 0°/120°/240° (Original: um 30°/150°/270°)
LK_MITTE = (0.0, 120.0, 240.0)       # Ø 2,5 in der Paarmitte (wie Original; 0° = Handfläche = Kodierung)
WZ_X, WZ_Y, WZ_R = (-27.0, 35.0), 34.8, 6.0          # Platte (Ecken gerundet)
KABEL_R = 10.0                       # Kabel durch die Mitte (Ø 20)
SCHR_D, KOPF_D, KOPF_BIS = 2.8, 5.5, 13.2            # Schraube 2,5 von unten: Durchgang, Kopfsenkung bis z 13,2 (Original)

zapf = minus(zcyl(0.0, WZ_BOT + 0.01, ZAPF_R), [zcyl(-1, WZ_BOT + 1, ZAPF_RI)])
x0, x1 = WZ_X
wurzel = union([box2(x0 + WZ_R, x1 - WZ_R, -WZ_Y, WZ_Y, WZ_BOT, WZ_TOP), box2(x0, x1, -WZ_Y + WZ_R, WZ_Y - WZ_R, WZ_BOT, WZ_TOP)] +
               [zcyl(WZ_BOT, WZ_TOP, WZ_R, x, s * (WZ_Y - WZ_R)) for x in (x0 + WZ_R, x1 - WZ_R) for s in (1, -1)] + [zapf])

# Daumensitz rechts im Modulrahmen (Modul-z zeigt beim Daumen nach unten in die Handwurzel), dann gespiegelt
DS = LAY['daumensitz']
AUF = DS['auflage_z']


def sitz(T):
    # Eine durchgehende Auflage unter beiden Rahmen (2 mm Rand um Servotasche und Rahmen): Wände um die Tasche,
    # und die Abdeckung des freien Sitzes liegt ganz auf.
    pads = [lbox(T, (-14.5, DS['frame2_xy'][1][0] - 2.0, AUF), (14.5, DS['frame1_xy'][1][1] + 2.0, AUF + 40))]
    (tx0, tx1), (ty0, ty1), tz = DS['tasche']
    neg = [lbox(T, (-12.6, -48.0, -40.0), (12.6, 7.0, AUF)),                 # über der Auflage frei (Servos ±12,1)
           lbox(T, (tx0, ty0, -40.0), (tx1, ty1, tz)),                      # Servotasche
           lcyl(T, (0, 0, AUF - 4.0), (0, 0, DS['buchse']['z'][1] + 0.5), DS['buchse']['r'] + 0.3)]   # Buchse 0608
    for x, y in DS['loecher_xy']:
        neg += [lcyl(T, (x, y, AUF - 1), (x, y, AUF + 40), SCHR_D / 2), lcyl(T, (x, y, AUF + 4.0), (x, y, AUF + 40), KOPF_D / 2)]
    return pads, neg


pads_R, neg_R = sitz(N['daumen_R'])
pads_L, neg_L = [tf(cp(t), SY) for t in pads_R], [tf(cp(t), SY) for t in neg_R]
unten = box2(-200, 200, -200, 200, WZ_BOT, 200)
union([wurzel] + [inter(p, cp(unten)) for p in pads_R + pads_L])
negs = neg_R + neg_L + [zcyl(-1, WZ_TOP + 30, KABEL_R)]
for a in LK_PAARE:
    negs.append(zcyl(-1, WZ_BOT + 0.8, 1.2, LK_R * math.cos(math.radians(a)), LK_R * math.sin(math.radians(a))))
for a in LK_MITTE:
    negs.append(zcyl(-1, 3.0, 1.25, LK_R * math.cos(math.radians(a)), LK_R * math.sin(math.radians(a))))
for s in (1, -1):
    for x, y in FUSS_SCHRAUBEN:
        negs += [zcyl(-1, WZ_TOP + 1, SCHR_D / 2, x, s * y), zcyl(-1, KOPF_BIS, KOPF_D / 2, x, s * y)]
minus(wurzel, negs)

# ================================================================ Abdeckung für den freien Daumensitz (Platzhalter)
# Platte 2,5 mm auf der Auflage des freien Sitzes über Servotasche und Buchse, 3 Schrauben wie das Daumenmodul.
# Freigeschnitten um den eingebauten Daumen (+0,5 mm), der Schnitt auch an der Modulmitte gespiegelt: Die Abdeckung
# bleibt im Modulrahmen symmetrisch, dasselbe Teil passt links und rechts.
def inv_starr(T):
    R = [[T[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(R[i][k] * T[k][3] for k in range(3)) for i in range(3)]
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0.0, 0.0, 0.0, 1.0]]


dk = box2(-14.0, 14.0, -48.85, 7.5, AUF - 2.5, AUF)
minus(dk, [cyl((x, y, AUF - 4), (x, y, AUF + 1), SCHR_D / 2) for x, y in DS['loecher_xy']])
# Eingebauter Daumen im Rahmen des freien Sitzes, für beide Hände (rechts: Daumen R / Sitz L, links: Daumen L / Sitz R):
# so ist die Abdeckung unabhängig von HAND_DAUMEN dasselbe Teil.
frei_schnitt = []
for a_s, b_s in (('R', 'L'), ('L', 'R')):
    T_rel = mm4(inv_starr(N['daumen_' + b_s]), N['daumen_' + a_s])
    frei_schnitt += [tf(cp(tb), T_rel) for n, tb in MOD_TB if n in ('SCS0009', 'Finger_Frame-1', 'Finger_Frame-2')]
frei_schnitt += [tf(cp(a), SM) for a in frei_schnitt]
SPIEL = 0.5                          # Spiel: Schnittkörper zusätzlich um ±0,5 mm je Achse verschoben abziehen
for a in frei_schnitt:
    for d in ((0, 0, 0), (SPIEL, 0, 0), (-SPIEL, 0, 0), (0, SPIEL, 0), (0, -SPIEL, 0), (0, 0, SPIEL), (0, 0, -SPIEL)):
        T_ = diag(1.0, 1.0, 1.0)
        T_[0][3], T_[1][3], T_[2][3] = d
        minus(dk, [tf(cp(a), T_)])
deckel_lokal = dk
deckel = tf(cp(deckel_lokal), N['daumen_' + FREI])

# ================================================================ Schalen, Fensterdeckel (passt Handwurzel und Abdeckung an)
SCHALEN = globals().get('HAND_SCHALEN', True)
if SCHALEN:
    exec(open(HERE + '/hand_schalen.py', encoding='utf-8').read())

# ================================================================ Halter für den Bus-Verteiler (Schienen an der Handwurzel)
VERTEILER = SCHALEN and globals().get('HAND_VERTEILER', True)
if VERTEILER:
    exec(open(HERE + '/hand_verteiler.py', encoding='utf-8').read())

# ================================================================ Prüfungen
status('Prüfungen')
RES = {'variante': VARIANT, 'daumen': DAUMEN, 'G': G, 'dz': LAY['dz'], 'rahmen': {k: [round(N[k][i][3], 2) for i in range(3)] for k in N}}
RES['volumen_mm3'] = {'handplatte': round(vol(plate)), 'handwurzel': round(vol(wurzel)), 'abdeckung': round(vol(deckel)),
                      'original_handplatte': round(vol(orig_plate))}
RES['huelle_mm'] = {'handplatte': bbox_mm(plate), 'handwurzel': bbox_mm(wurzel)}
# Symmetrie: Mittelzelle des Originals (|y| < 17) gegen ihr Spiegelbild
a_ = inter(cp(orig_plate), box2(-200, 200, -17, 0, -100, 400))
b_ = tf(inter(cp(orig_plate), box2(-200, 200, 0, 17, -100, 400)), SY)
RES['mittelzelle_asymmetrie_mm3'] = round(vol(a_) + vol(b_) - 2 * inter_vol(a_, b_), 1)
RES['platte_spiegel_abweichung_mm3'] = round(vol(plate) - inter_vol(plate, tf(cp(plate), SY)), 1)
RES['wurzel_spiegel_abweichung_mm3'] = round(vol(wurzel) - inter_vol(wurzel, tf(cp(wurzel), SY)), 1)
RES['platte_wurzel_mm3'] = inter_vol(plate, wurzel)
# Fingermodule gegen Platte / Handwurzel / Abdeckung (nur feste Teile nahe der Hand)
NAH = ('Finger_Frame-1', 'Finger_Frame-2', 'SCS0009', 'Proximal')
kol, kol_ort = {}, {}
for k in FINGER:
    for n, tb in modul_welt(k, NAH):
        for tn, tgt in (('Platte', plate), ('Wurzel', wurzel), ('Abdeckung', deckel)):
            c_ = cp(tb)
            tbm.booleanOperation(c_, cp(tgt), BT.IntersectionBooleanType)
            v_ = vol(c_)
            if v_ > 0.01:
                key = '%s %s / %s' % (k, n, tn)
                kol[key] = kol.get(key, 0) + v_
                if v_ > 0.5:
                    kol_ort[key] = bbox_mm(c_)
RES['kollision_neu_mm3'] = {k: round(v, 2) for k, v in kol.items()}
RES['kollision_ort_mm'] = kol_ort
# Vergleich: Original-Platte gegen die Original-Module (gleiche Zellen -> gleiche Werte erwartet)
F0 = LAY['original_rahmen']
kol0 = {}
op0 = tf(step_body('R-Hand_Plate'), TF1)
for k in ('zeige', 'mittel', 'ring'):
    for n, tb in MOD_TB:
        if n in NAH:
            v_ = inter_vol(tf(cp(tb), F0[k]), op0)
            if v_ > 0.01:
                kol0['%s %s / Platte' % (k, n)] = kol0.get('%s %s / Platte' % (k, n), 0) + v_
RES['kollision_original_mm3'] = {k: round(v, 2) for k, v in kol0.items()}
# Eingebauter Daumen gegen die Teile des freien Sitzes und gegen den Spiegel-Daumen (Platzbedarf)
dm = union([cp(tb) for n, tb in modul_welt('daumen_' + DAUMEN, ('SCS0009', 'Finger_Frame-1', 'Finger_Frame-2'))])
RES['daumen_gegen_freie_seite'] = {'gegen_abdeckung_mm3': inter_vol(dm, deckel),
                                   'gegen_spiegeldaumen_mm3': inter_vol(dm, union([cp(tb) for n, tb in modul_welt('daumen_' + FREI, ('SCS0009', 'Finger_Frame-1', 'Finger_Frame-2'))]))}
# Daumenschrauben: wo sie unten aus der Handwurzel kommen (Achse = Modul-z, Kopf von unten)
def unten_xy(T, x, y):
    p0 = [sum(T[r][c] * v for c, v in enumerate((x, y, 0.0, 1.0))) for r in range(3)]
    d = [T[r][2] for r in range(3)]
    t = (WZ_BOT - p0[2]) / d[2]
    return [round(p0[0] + t * d[0], 2), round(p0[1] + t * d[1], 2), round(math.hypot(p0[0] + t * d[0], p0[1] + t * d[1]), 2)]


RES['daumenschrauben_unten_xy_r'] = {s_: [unten_xy(N['daumen_' + s_], x, y) for x, y in DS['loecher_xy']] for s_ in ('R', 'L')}
RES['daumenschrauben_neigung_grad'] = round(math.degrees(math.acos(abs(N['daumen_R'][2][2]))), 1)
# Taschenboden und Auflagen
RES['wurzel_min_boden_mm'] = round(min(bbox_mm(inter(cp(neg_R[1]), cp(unten)))[2], 99) - WZ_BOT, 2)

# ================================================================ Körper anlegen
status('Körper anlegen')
KOERPER = [('Handplatte sym1', plate, 'neu'), ('Handwurzel sym1', wurzel, 'neu')]
if SCHALEN:
    RES['schalen'] = SCHALEN_RES
    KOERPER += [('Abdeckung Daumensitz sym1', deckel, 'deckel'), ('Handflächenschale sym1', palm, 'tpu'),   # weich wie im Original
                ('Handrückenschale sym1', top, 'pla'), (FDECKEL_NAME + ' sym1', fdeckel, 'pla')]
else:
    KOERPER += [('Abdeckung Daumensitz sym1 (Platzhalter)', deckel, 'deckel')]
if VERTEILER:
    RES['verteiler'] = VERTEILER_RES
    KOERPER += [('Verteiler-Platine 40x40 (Platzhalter)', platine, 'platine')]
for name, tb, ap in KOERPER:
    b = root.bRepBodies.add(tb)
    b.name = name
    FARBE.append((b, ap))
AP = {k: lib_appearance(*v) for k, v in AP_DEF.items()}
n_farbe = 0
for b, k in FARBE:
    if AP.get(k):
        try:
            b.appearance = AP[k]
            n_farbe += 1
        except Exception:
            pass
with open(OUT + '/hand_sym1_result%s.json' % ('_L' if DAUMEN == 'L' else ''), 'w', encoding='utf-8') as f_:
    json.dump(RES, f_, indent=1, ensure_ascii=False)
HAND_DONE = {'sekunden': round(time.time() - T0), 'netze': n_mesh, 'farben': '%d/%d' % (n_farbe, len(FARBE)), 'kollision_neu': RES['kollision_neu_mm3'],
             'asym_mittelzelle': RES['mittelzelle_asymmetrie_mm3']}
if SCHALEN:
    HAND_DONE['schalen'] = {k: SCHALEN_RES[k] for k in ('kollision_teile_mm3', 'kollision_module_mm3', 'klumpen', 'fehlgeschlagen')}
if VERTEILER:
    HAND_DONE['verteiler'] = {k: VERTEILER_RES[k] for k in ('kollision_mm3', 'platine_in_nut_mm3', 'platine_nach_oben_frei_bis_mm',
                                                             'handwurzel_klumpen', 'rueckenschale_abziehen_mm3')}
status('fertig ' + json.dumps(HAND_DONE, ensure_ascii=False))
