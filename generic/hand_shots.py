# Hand sym1 – Ansichten aus dem Fusion-Fenster (läuft nach hand_build.py im Dokument hand/variant = 'sym1')
#   HAND_DIR = '<Ordner dieses Skripts>'; HAND_BILDER = ['schraeg', ...] (optional); exec(open(HAND_DIR + '/hand_shots.py').read())
# Bilder: export/renders/Hand_sym1_<Daumen>_<name>.png
import adsk.core, adsk.fusion, math, os

if globals().get('HAND_DIR'):
    REN = HAND_DIR + '/export/renders'
elif globals().get('HAND_ROOT'):
    REN = HAND_ROOT + '/hand/export/renders'
else:
    raise RuntimeError('HAND_DIR = <Ordner mit hand_shots.py> setzen')
os.makedirs(REN, exist_ok=True)
app = adsk.core.Application.get()


def _variant_of(d):
    try:
        a_ = adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType')).attributes.itemByName('hand', 'variant')
        return a_.value if a_ else None
    except Exception:
        return None


doc = next((d for d in app.documents if _variant_of(d) == globals().get('HAND_VARIANT', 'sym1')), None)
if doc is None:
    raise RuntimeError('Hand-Dokument (sym1) ist nicht offen – erst hand_build.py')
doc.activate()
design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root = design.rootComponent
seite = globals().get('HAND_DAUMEN', 'R')


def P(p): return adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)


SHOTS = {   # Name: (Auge, Ziel, Bildwinkel, sichtbar: 'alles' | Körpernamen-Anfänge + 'daumen', Größe)
    'handflaeche': ((700, 0, 95), (12, 0, 90), 16, 'alles', (1100, 1300)),
    'handruecken': ((-700, 0, 95), (-12, 0, 90), 16, 'alles', (1100, 1300)),
    'schraeg': ((520, -430, 330), (5, 0, 80), 17, 'alles', (1300, 1300)),
    'wurzel_oben': ((60, 0, 650), (5, 0, 10), 10, ('Handwurzel', 'Abdeckung', 'daumen'), (1200, 1100)),
    'wurzel_schraeg': ((420, -300, 360), (5, 0, 12), 13, ('Handwurzel', 'Abdeckung', 'daumen', 'Handplatte'), (1300, 1100)),
    'flansch_unten': ((80, 0, -600), (0, 0, 5), 10, ('Handwurzel', 'Abdeckung'), (1100, 1100)),
    # freies Daumenfenster mit Fensterdeckel (Seite folgt HAND_DAUMEN: Daumen R → Fenster −y)
    'fensterdeckel': ((300, -560, 150), (12, -38, 42), 11, 'alles', (1300, 1100)),
    'schalen_innen': ((60, 0, 650), (5, 0, 10), 13, ('Handflächenschale', 'Handrückenschale', 'Fensterdeckel', 'Abdeckung'), (1200, 1100)),
    # Verteiler-Platine in ihren Schienen: von hinten, Rückenschale ab ('finger' = alle Fingermodule)
    'verteiler': ((-560, -330, 230), (-28, 0, 40), 8, ('Handplatte', 'Handwurzel', 'Abdeckung', 'Verteiler', 'Handflächenschale',
                                                        'Fensterdeckel', 'finger'), (1300, 1100)),
}
if seite == 'L':        # freies Fenster auf +y
    e_, t_, *r_ = SHOTS['fensterdeckel']
    SHOTS['fensterdeckel'] = ((e_[0], -e_[1], e_[2]), (t_[0], -t_[1], t_[2]), *r_)
vp = app.activeViewport
try:
    vp.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
except Exception:
    pass


def show(what):
    daumen_occ = None
    occs = list(root.occurrences)
    # Vorkommen 0 = Mittelfinger, 1/2 = Außenfinger, 3 = Daumen (Reihenfolge aus hand_build.py; Hilfs-Vorkommen gelöscht)
    for i, o_ in enumerate(occs):
        o_.isLightBulbOn = what == 'alles' or 'finger' in what or ('daumen' in what and i == 3)
    for b in root.bRepBodies:
        b.isLightBulbOn = what == 'alles' or any(b.name.startswith(w) for w in what)


def aim(eye, tgt, pa, up=(0, 0, 1)):
    cam = vp.camera
    cam.isFitView = False
    cam.cameraType = adsk.core.CameraTypes.PerspectiveCameraType
    cam.perspectiveAngle = math.radians(pa)
    cam.eye, cam.target = P(eye), P(tgt)
    cam.upVector = adsk.core.Vector3D.create(*up)
    vp.camera = cam
    adsk.doEvents()
    vp.refresh()


done = []
for name in globals().get('HAND_BILDER') or list(SHOTS):
    eye, tgt, pa, what, (w_, h_) = SHOTS[name]
    show(what)
    up = (1, 0, 0) if name in ('wurzel_oben', 'flansch_unten', 'schalen_innen') else (0, 0, 1)
    aim(eye, tgt, pa, up)
    fn = os.path.join(REN, 'Hand_sym1_%s_%s.png' % (seite, name))
    vp.saveAsImageFile(fn, w_, h_)
    done.append(fn)
show('alles')
aim((520, -430, 330), (5, 0, 80), 17)
HAND_SHOTS = done
