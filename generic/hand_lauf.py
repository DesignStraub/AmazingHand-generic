# Hand sym1 – hand_build.py (samt hand_schalen.py) in Etappen ausführen, für Ausführer mit Zeitgrenze (z. B. der
# Fusion-MCP: ein Aufruf darf ~30 s dauern, längere Läufe brechen dort nach etwa einer Minute ohne Meldung ab).
# Als Fusion-Skript („Skripte und Add-Ins“) braucht man das nicht: dort hand_build.py direkt ausführen.
#
# Jeder Aufruf führt Anweisungen der obersten Ebene aus, bis HAND_ETAPPE_SEK (20 s) verbraucht sind, und merkt sich die
# Stelle im Namensraum. Aufruf (immer im selben Namensraum, z. B. einem Modul in sys.modules):
#   import sys, types
#   NS = sys.modules.setdefault('hand_ns', types.ModuleType('hand_ns')).__dict__
#   NS.update(HAND_DIR='<Ordner>', HAND_DAUMEN='R', HAND_LAUF_NEU=True)     # HAND_LAUF_NEU nur beim ersten Aufruf
#   exec(open(NS['HAND_DIR'] + '/hand_lauf.py', encoding='utf-8').read(), NS); NS['LAUF']
# … wiederholen (ohne HAND_LAUF_NEU), bis LAUF['fertig'] wahr ist.
import ast, time

_t = time.time()
if globals().pop('HAND_LAUF_NEU', False) or 'LAUF' not in globals():
    _src = open(HAND_DIR + '/hand_build.py', encoding='utf-8').read()
    LAUF = {'q': [('hand_build.py', s) for s in ast.parse(_src).body], 'i': 0, 'fertig': False, 'fehler': None, 'aufrufe': 0}
LAUF['aufrufe'] += 1
while LAUF['i'] < len(LAUF['q']) and not LAUF['fehler']:
    _f, _s = LAUF['q'][LAUF['i']]
    LAUF['i'] += 1
    # Zeilen wie „exec(open(HERE + '/hand_schalen.py' …))“ in hand_build.py: hier die Anweisungen der Datei einsetzen
    _teil = next((t_ for t_ in ('hand_schalen.py', 'hand_verteiler.py') if isinstance(_s, ast.If) and t_ in ast.dump(_s)), None)
    if _teil:
        if eval(compile(ast.Expression(_s.test), _f, 'eval'), globals()):
            _sch = ast.parse(open(HAND_DIR + '/' + _teil, encoding='utf-8').read()).body
            LAUF['q'][LAUF['i']:LAUF['i']] = [(_teil, s) for s in _sch]
        continue
    try:
        exec(compile(ast.Module([_s], []), _f, 'exec'), globals())
    except Exception as _e:
        import traceback
        LAUF['fehler'] = '%s Zeile %d: %s' % (_f, _s.lineno, traceback.format_exc()[-1500:])
    if time.time() - _t > globals().get('HAND_ETAPPE_SEK', 20):
        break
LAUF['fertig'] = LAUF['i'] >= len(LAUF['q']) and not LAUF['fehler']
LAUF['stand'] = '%s %d/%d, %.1f s' % (_f, LAUF['i'], len(LAUF['q']), time.time() - _t)
