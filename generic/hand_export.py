# Hand sym1 – Druckteile als STEP und STL (läuft nach hand_build.py im Dokument hand/variant = HAND_VARIANT)
#   HAND_DIR = '<Ordner dieses Skripts>'; exec(open(HAND_DIR + '/hand_export.py', encoding='utf-8').read())
# Dateien: export/cad/step|stl/AmazingHand-generic_<Teil>.step|.stl (Lage wie in der Hand, mm).
# Das Hand-Dokument wird nur gelesen; STEP geht über ein ungespeichertes Hilfsdokument, das danach geschlossen wird.
import adsk.core, adsk.fusion, os

app = adsk.core.Application.get()
CAD = HAND_DIR + '/export/cad'
TEILE = {   # Körpername in Fusion (Anfang) → Dateiname
    'Handplatte sym1': 'Hand_Plate',
    'Handwurzel sym1': 'Wrist_Base',
    'Abdeckung Daumensitz sym1': 'Thumb_Seat_Cover',
    'Handflächenschale sym1': 'Palm_Shell',
    'Handrückenschale sym1': 'Back_Shell',
    'Fensterdeckel rechte Hand sym1': 'Window_Cap_Right_Hand',
    'Fensterdeckel linke Hand sym1': 'Window_Cap_Left_Hand',
}


def _variant_of(d):
    try:
        a_ = adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType')).attributes.itemByName('hand', 'variant')
        return a_.value if a_ else None
    except Exception:
        return None


doc = next((d for d in app.documents if _variant_of(d) == globals().get('HAND_VARIANT', 'sym1')), None)
if doc is None:
    raise RuntimeError('Hand-Dokument ist nicht offen')
doc.activate()
design = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
root = design.rootComponent
tbm = adsk.fusion.TemporaryBRepManager.get()
for d_ in ('step', 'stl'):
    os.makedirs(CAD + '/' + d_, exist_ok=True)

gefunden = {}
for b in root.bRepBodies:
    for k, v in TEILE.items():
        if b.name == k:
            gefunden[v] = b
# Der zweite Fensterdeckel (andere Hand) entsteht im Lauf mit dem anderen Daumen; hier: Spiegelbild an y = 0
FD = {'Window_Cap_Right_Hand': 'Window_Cap_Left_Hand', 'Window_Cap_Left_Hand': 'Window_Cap_Right_Hand'}
extra = {}
for a_, b_ in FD.items():
    if a_ in gefunden and b_ not in gefunden:
        t = tbm.copy(gefunden[a_])
        m = adsk.core.Matrix3D.create()
        m.setWithArray([1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
        tbm.transform(t, m)
        extra[b_] = t

em = design.exportManager
EXPORT = []
for v, b in gefunden.items():
    fn = '%s/stl/AmazingHand-generic_%s.stl' % (CAD, v)
    o = em.createSTLExportOptions(b, fn)
    o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    o.isBinaryFormat = True
    em.execute(o)
    EXPORT.append(fn)

# STEP (und STL des gespiegelten Deckels) über ein Hilfsdokument
hd = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
hdes = adsk.fusion.Design.cast(hd.products.itemByProductType('DesignProductType'))
hdes.designType = adsk.fusion.DesignTypes.DirectDesignType
hr = hdes.rootComponent
alle = [(v, tbm.copy(b)) for v, b in gefunden.items()] + list(extra.items())
for v, t in alle:
    for b_ in list(hr.bRepBodies):
        b_.deleteMe()
    nb = hr.bRepBodies.add(t)
    nb.name = 'AmazingHand-generic_' + v
    fn = '%s/step/AmazingHand-generic_%s.step' % (CAD, v)
    hdes.exportManager.execute(hdes.exportManager.createSTEPExportOptions(fn, hr))
    EXPORT.append(fn)
    if v in extra:
        fn = '%s/stl/AmazingHand-generic_%s.stl' % (CAD, v)
        o = hdes.exportManager.createSTLExportOptions(nb, fn)
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        o.isBinaryFormat = True
        hdes.exportManager.execute(o)
        EXPORT.append(fn)
hd.close(False)
doc.activate()
HAND_EXPORT = EXPORT
