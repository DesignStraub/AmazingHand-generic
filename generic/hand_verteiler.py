# Hand sym1 – Halter für den Bus-Verteiler (läuft in hand_build.py nach hand_schalen.py, im selben Namensraum).
# Eine Lochrasterplatine 40 × 40 × 1,6 mm (aus einer üblichen 50 × 70 geschnitten) steht hinten auf der Handwurzel
# zwischen Handplatte und Rückenschale. Zwei Schienen an der Handwurzel führen ihre Seitenkanten; eingeschoben wird sie
# von oben, bevor Handplatte und Handwurzel verschraubt werden. Danach hält die Handplatte sie vorne, oben die
# Fingermodule. Die Bauteile (Steckplätze für 8 Servos + Zuleitung) sitzen auf der Rückseite, bis 6 mm hoch und
# innerhalb y ±18; bei abgenommener Rückenschale kommt man an alle Stecker. Die Teile bleiben symmetrisch (beide Hände).
VT_B, VT_H, VT_D = 40.0, 40.0, 1.6        # Platine: Breite (y), Höhe (z), Dicke (x)
VT_X1 = -27.3                             # Vorderseite der Platine (Rückseite der Handplatte bei x −27, 0,3 Luft)
VT_Z0 = 18.5                              # Unterkante der Platine (steht auf dem Absatz der Schienen)
VT_LUFT = 0.15                            # Spiel in der Nut je Seite
VT_NUT_T = 1.8                            # so tief greift der Platinenrand in die Schiene
VT_SX = (-31.0, -24.0)                    # Schiene in x (hinter x −27 ragt sie über die Handwurzel hinaus)
VT_SB = 4.0                               # Schiene außen neben der Nut (y)
VT_SZ1 = 43.9                             # Oberkante der Schienen (Handplatte beginnt bei z 44,4)
VT_TEILE = 6.0                            # Bauteilhöhe auf der Rückseite der Platine
WZ_HINTEN = -27.0                         # Rückkante der Handwurzel

status('Verteiler: Schienen')
_yb = VT_B / 2
_nut = (VT_X1 - VT_D - VT_LUFT, VT_X1 + VT_LUFT)


def _schiene():
    # vorne auf der Handwurzel (0,5 mm eingelassen), hinten frei darüber (unter der Schiene liegt die Rückenschale)
    s_ = union([box2(WZ_HINTEN, VT_SX[1], _yb - VT_NUT_T, _yb + VT_LUFT + VT_SB, WZ_TOP - 0.5, VT_SZ1),
                box2(VT_SX[0], WZ_HINTEN + 0.01, _yb - VT_NUT_T, _yb + VT_LUFT + VT_SB, WZ_TOP, VT_SZ1)])
    return minus(s_, [box2(_nut[0], _nut[1], _yb - VT_NUT_T - 1.0, _yb + VT_LUFT, VT_Z0, VT_SZ1 + 1.0)])


halter = union([_schiene(), tf(_schiene(), SY)])
platine = box2(VT_X1 - VT_D, VT_X1, -_yb, _yb, VT_Z0, VT_Z0 + VT_H)
raum = box2(VT_X1 - VT_D - VT_TEILE, VT_X1 - VT_D, -_yb + 2.0, _yb - 2.0, VT_Z0 + 1.0, VT_Z0 + VT_H)

status('Verteiler: Prüfungen')
VR = {'platine_mm': [VT_B, VT_H, VT_D], 'platine_lage_mm': bbox_mm(platine), 'bauteilraum_mm': bbox_mm(raum)}
_gegen = {'handplatte': plate, 'handrueckenschale': top, 'handflaechenschale': palm, 'abdeckung': deckel,
          'fensterdeckel': fdeckel, 'handwurzel_alt': wurzel}
kv = {}
for an, a_ in (('halter', halter), ('platine', platine), ('bauteilraum', raum)):
    for gn, g_ in _gegen.items():
        if an == 'halter' and gn == 'handwurzel_alt':
            continue
        v_ = kollision(a_, g_)
        if v_ > 0.01:
            kv['%s / %s' % (an, gn)] = v_
    for k in ('mittel', 'aussen_R', 'aussen_L', 'daumen_R', 'daumen_L'):
        for n_, tb in modul_welt(k):
            v_ = kollision(a_, tb)
            if v_ > 0.01:
                kv['%s / %s %s' % (an, k, n_)] = round(kv.get('%s / %s %s' % (an, k, n_), 0) + v_, 2)
VR['kollision_mm3'] = kv
VR['platine_in_nut_mm3'] = kollision(platine, halter)
# Wie weit kann die Platine nach oben, bevor sie anstößt (sie bleibt dabei in den Schienen)?
_hoch = None
for d in (1, 2, 3, 4, 5, 6, 8, 10):
    p_ = tf(cp(platine), T_v((0, 0, d)))
    if any(kollision(p_, tb) > 0.01 for k in FINGER for n_, tb in modul_welt(k)) or kollision(p_, plate) > 0.01:
        _hoch = d
        break
VR['platine_nach_oben_frei_bis_mm'] = _hoch
status('Verteiler: an die Handwurzel')
wurzel = union([wurzel, halter])
TEILE['handwurzel'] = wurzel
VR['handwurzel_klumpen'] = klumpen(wurzel)
VR['handwurzel_volumen_mm3'] = round(vol(wurzel))
VR['halter_volumen_mm3'] = round(vol(halter))
# Rückenschale lässt sich weiter nach hinten abziehen
VR['rueckenschale_abziehen_mm3'] = {str(d): kollision(tf(cp(top), T_v((-d, 0, 0))), wurzel) for d in (0.5, 2, 5)}
VERTEILER_RES = VR
