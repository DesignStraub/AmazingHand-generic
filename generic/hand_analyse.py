# Hand – Auswertung der Amazing Hand (Pollen Robotics, CC BY 4.0) und symmetrische Anordnung (Hand-Chat, 11.12.2026)
#
# Liest NUR Daten aus dem Amazing-Hand-Repo (STL + MuJoCo-Modell AH_Right/robot.xml), führt nichts davon aus.
# Gefunden über _amazing_hand(): HAND_EXT, extern/AmazingHand (auch im Hauptordner) oder – im Fork – der Ordner darüber.
# Ergebnis: export/hand_analyse.json (Lagen, Winkel, Lochbilder, Maße) und Bilder export/renders/Hand_*.png.
#   python -I hand_analyse.py            (nur numpy + Pillow; Pfade in hand_layout.json relativ zu export/)
#
# Koordinaten (wie das MuJoCo-Modell der rechten Hand, aber in mm): Ursprung = Mitte der Unterseite des Handgelenkteils
# (Anlage am Arm), z = Handachse zu den Fingern, x = Handfläche (+) / Handrücken (−), y = quer (+ = Daumenseite der
# rechten Hand). Alle Teile der Amazing Hand (cad/stl) liegen im selben Teilrahmen F1 (Zeigefinger, Finger_Frame-1);
# T_F1 aus dem MuJoCo-Modell bringt sie ins Handgelenk-System.
#
# Symmetrische Anordnung (Vorschlag): G dreht das Original um −6° um die Handgelenk-x-Achse (Mittelfinger aufrecht auf der
# Handachse) und schiebt es 1,8 mm quer. Zeigefinger, Mittelfinger und Daumen behalten zueinander genau die Lage des
# Originals (Griff Daumen–Zeigefinger und Daumen–Mittelfinger bleiben). Der dritte Finger ist das Spiegelbild des
# Zeigefingers, der Daumen der linken Hand das Spiegelbild des rechten. Gespiegelt wird mit S_Y·T·S_M (S_Y: Handmitte,
# S_M: Modulmitte), das ist eine echte Drehung: dasselbe Fingermodul, nur andersherum eingebaut (Servo 1/2 tauschen die
# Seite -> Konfiguration).
import math, os, sys, json, struct
import xml.etree.ElementTree as ET
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _amazing_hand():
    """Ordner des Amazing-Hand-Repos: HAND_EXT, sonst der Ordner darüber (im Fork liegt das Skript in generic/), sonst
    extern/AmazingHand neben dem Skript oder in einem Elternordner (Worktree -> Hauptordner)."""
    kand = [os.environ.get('HAND_EXT'), os.path.dirname(HERE)]
    a = HERE
    while True:
        kand += [os.path.join(a, 'extern', 'AmazingHand'), os.path.join(a, 'hardware', 'hand', 'extern', 'AmazingHand')]
        if os.path.dirname(a) == a:
            break
        a = os.path.dirname(a)
    for k in kand:
        if k and os.path.isdir(os.path.join(k, 'cad', 'step')) and os.path.isdir(os.path.join(k, 'Demo')):
            return os.path.abspath(k)
    raise SystemExit('Amazing-Hand-Daten nicht gefunden: HAND_EXT=<Ordner des Amazing-Hand-Repos> setzen')


EXT = _amazing_hand()
MJ_R = EXT + '/Demo/AHSimulation/AHSimulation/AH_Right/mjcf'
CAD_STL = EXT + '/cad/stl'
OUT = os.path.join(HERE, 'export')
REN = os.path.join(OUT, 'renders')

WURZEL_BODEN = 7.2                              # Unterseite der Handwurzel-Platte (über dem Zapfen z 0 … 7,2, wie Original)
TASCHE_BODEN = 8.2                              # tiefster Punkt der Daumen-Servotasche (1 mm Boden, wie Original)
# Daumen-Servotasche im Modulrahmen (2 × SCS0009 nebeneinander + 0,3 Spiel): x, y, Boden z (Modul-z zeigt beim Daumen
# nach unten in die Handwurzel)
TASCHE_LOKAL = ((-12.4, 12.4), (-38.65, -14.75), 21.6)
STEP_NAME = {'finger_frame_1': 'Finger_Frame-1', 'finger_frame_2': 'Finger_Frame-2', 'proximal': 'Proximal',
             'distal': 'Distal', 'proximal_shell': 'Proximal_Shell', 'distal_shell': 'Distal_Shell', 'gimbal': 'Gimbal',
             'link': 'Link'}
YUSU_H = 1100.0                                 # Körpergröße Yusu (mm)
HAND_LEN_K = 0.108                              # Handlänge / Körpergröße (Anthropometrie, Erwachsene)
HAND_BR_K = 0.050                               # Handbreite (Mittelhand ohne Daumen) / Körpergröße, grob


# ------------------------------------------------------------------ Netze und MuJoCo-Baum
def load_stl(p):
    with open(p, 'rb') as f:
        data = f.read()
    if data[:5].lower() == b'solid' and b'facet' in data[:400]:
        v = [[float(x) for x in s.split()[1:4]] for s in data.decode('ascii', 'ignore').splitlines()
             if s.strip().startswith('vertex')]
        return np.array(v).reshape(-1, 3, 3)
    n = struct.unpack('<I', data[80:84])[0]
    a = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return a['v'].reshape(-1, 3, 3).astype(float)


def volume(t):
    return np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6


def quat2mat(q):
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def tf(pos, quat):
    T = np.eye(4); T[:3, :3] = quat2mat(quat); T[:3, 3] = pos
    return T


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.0]])


def apply(T, tri):
    return tri @ T[:3, :3].T + T[:3, 3]


def mjcf_geoms(mjdir):
    """Sichtbare Mesh-Geoms in Nullstellung: (Körper, Mesh, T in mm, rgba, Gelenkkette)."""
    root = ET.parse(mjdir + '/robot.xml').getroot()
    vec = lambda el, k, d: np.array([float(x) for x in el.get(k).split()]) if el.get(k) else np.array(d, float)
    mats = {m.get('name'): vec(m, 'rgba', [.7, .7, .7, 1]) for m in root.iter('material')}
    out = []

    def walk(el, T, chain):
        for b in el.findall('body'):
            Tb = T @ tf(vec(b, 'pos', [0, 0, 0]), vec(b, 'quat', [1, 0, 0, 0]))
            ch = chain + [j.get('name') for j in b.findall('joint')]
            for g in b.findall('geom'):
                if g.get('mesh'):
                    Tg = Tb @ tf(vec(g, 'pos', [0, 0, 0]), vec(g, 'quat', [1, 0, 0, 0]))
                    Tg[:3, 3] *= 1000.0
                    out.append((b.get('name'), g.get('mesh'), Tg, mats.get(g.get('material'), np.array([.7, .7, .7, 1])), ch))
            walk(b, Tb, ch)
    walk(root.find('worldbody'), np.eye(4), [])
    return out


_mesh = {}


def mesh(name):
    if name not in _mesh:
        t = load_stl(os.path.join(MJ_R, 'assets', name + '.stl'))
        _mesh[name] = t * 1000.0 if np.abs(t).max() < 1.0 else t
    return _mesh[name]


# ------------------------------------------------------------------ Schnitte (Löcher, Konturen)
def section(tri, axis, h):
    o = [i for i in range(3) if i != axis]
    d = tri[:, :, axis] - h
    segs = []
    for t, dd in zip(tri, d):
        pts = [(t[i] + dd[i] / (dd[i] - dd[j]) * (t[j] - t[i]))[o]
               for i, j in ((0, 1), (1, 2), (2, 0)) if (dd[i] < 0) != (dd[j] < 0)]
        if len(pts) == 2:
            segs.append(pts)
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    adj = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        adj[key(a)].append((i, b)); adj[key(b)].append((i, a))
    used, loops = set(), []
    for i, (a, b) in enumerate(segs):
        if i in used:
            continue
        used.add(i); loop = [a, b]; cur = b
        while True:
            nxt = [(j, q) for j, q in adj[key(cur)] if j not in used]
            if not nxt:
                break
            j, q = nxt[0]; used.add(j); loop.append(q); cur = q
            if key(cur) == key(loop[0]):
                break
        if len(loop) > 4:
            L = np.array(loop); c = L.mean(0); r = np.linalg.norm(L - c, axis=1)
            area = abs(0.5 * np.sum(L[:-1, 0] * L[1:, 1] - L[1:, 0] * L[:-1, 1]))
            loops.append(dict(c=c, r=float(r.mean()), circ=bool(r.std() < 0.03 * r.mean() + 0.02), area=float(area),
                              lo=L.min(0), hi=L.max(0)))
    return loops


# ------------------------------------------------------------------ Schalen: Wandkonturen fürs neue Unterteil
SCHALE_ZC = 14.0                                # Schalen ab hier wie das Original (symmetrisch), darunter neu
SCHALE_MITTE = (-3.0, 0.0)                      # Strahlen-Mittelpunkt der Konturen (in der Hand)
SCHALE_DOM = ((-37.0, -26.0), 19.76, 12.4, 4.15)  # alter unterer Schraubdom der Rückenschale: x, |y|, z, r (wird neu gebaut)
# Versätze der Innenkontur (innen +): Außenkante der Lippe, Platte der Handwurzel (0,4 Spiel), Innenkante der Lippe
SCHALE_PEGEL = {'lippe_aussen': -0.5, 'platte': 0.4, 'lippe_innen': 9.5}


def schnitt_segmente(tri, h):
    """Schnitt eines Netzes mit z = h als lose Strecken (n, 2, 2)."""
    d = tri[:, :, 2] - h
    out = []
    for t, dd in zip(tri, d):
        pts = [(t[i] + dd[i] / (dd[i] - dd[j]) * (t[j] - t[i]))[:2] for i, j in ((0, 1), (1, 2), (2, 0)) if (dd[i] < 0) != (dd[j] < 0)]
        if len(pts) == 2:
            out.append(pts)
    return np.array(out).reshape(-1, 2, 2)


def schalen_konturen(palm, top):
    """Konturen der symmetrischen Schalen bei z = SCHALE_ZC (Netze schon im Hand-System nach G): Außen- und Innenwand per
    Strahlen (die zwei äußersten Treffer), daraus Versätze der Innenkontur (SCHALE_PEGEL). Symmetrisch = +y-Hälfte samt
    Spiegelbild, wie die Schalen in Fusion."""
    h = SCHALE_ZC + 0.05
    segs = []
    for nm, tri in (('palm', palm), ('top', top)):
        s = schnitt_segmente(tri, h)
        if nm == 'top':                               # alter Schraubdom (Fusion zieht dort einen Zylinder ab)
            (x0, x1), yd, zd, rd = SCHALE_DOM
            ry = math.sqrt(max(rd * rd - (h - zd) ** 2, 0.0))
            m = s.mean(1)
            s = s[~((m[:, 0] > x0) & (m[:, 0] < x1) & (np.abs(np.abs(m[:, 1]) - yd) < ry))]
        segs.append(s)
    s = np.concatenate(segs)
    a, b = s[:, 0].copy(), s[:, 1].copy()
    keep = (a[:, 1] >= 0) | (b[:, 1] >= 0)
    a, b = a[keep], b[keep]
    for p, q in ((a, b), (b, a)):                     # Strecken über y = 0 auf die +y-Seite kürzen
        neg = p[:, 1] < 0
        t = q[neg, 1] / (q[neg, 1] - p[neg, 1])
        p[neg] = q[neg] + t[:, None] * (p[neg] - q[neg])
    A = np.concatenate([a, a * [1, -1]]); B = np.concatenate([b, b * [1, -1]])
    C = np.array(SCHALE_MITTE)
    ang = np.radians(np.arange(0, 360, 0.5))
    E = B - A
    OUT, INN = np.full((len(ang), 2), np.nan), np.full((len(ang), 2), np.nan)
    w = A - C
    for k, t in enumerate(ang):
        d = np.array([np.cos(t), np.sin(t)])
        den = d[0] * E[:, 1] - d[1] * E[:, 0]
        with np.errstate(divide='ignore', invalid='ignore'):
            sr = (w[:, 0] * E[:, 1] - w[:, 1] * E[:, 0]) / den
            u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / den
        ok = (np.abs(den) > 1e-12) & (u >= -1e-9) & (u <= 1 + 1e-9) & (sr > 0)
        hs = np.sort(sr[ok])[::-1]
        if len(hs) == 0:                              # Loch in der Wand (alte Schraubensenkung): unten auffüllen
            continue
        so = hs[0]
        si = hs[1] if len(hs) > 1 else so - 1.8
        if not (1.2 <= so - si <= 3.0):
            si = so - 1.8
        OUT[k], INN[k] = C + so * d, C + si * d
    for Q in (OUT, INN):                               # Lücken über den Abstand vom Mittelpunkt
        r = np.hypot(*(Q - C).T)
        bad = np.isnan(r)
        idx = np.arange(len(r))
        r[bad] = np.interp(idx[bad], idx[~bad], r[~bad], period=len(r))
        Q[:] = C + r[:, None] * np.c_[np.cos(ang), np.sin(ang)]

    def glatt(P, n=2):
        Q = P.copy()
        for _ in range(n):
            Q = (np.roll(Q, 1, 0) + 2 * Q + np.roll(Q, -1, 0)) / 4
        return Q
    OUT, INN = glatt(OUT), glatt(INN)
    # vorzeichenbehafteter Abstand zur Innenkontur (innen +) auf einem Gitter, Pegel entlang derselben Strahlen
    gx, gy = np.arange(-60, 60, 0.2), np.arange(-60, 60, 0.2)
    X, Y = np.meshgrid(gx, gy, indexing='ij')
    pts = np.c_[X.ravel(), Y.ravel()]
    P0 = INN; EE = np.roll(INN, -1, 0) - P0; L2 = (EE ** 2).sum(1)
    dmin = np.full(len(pts), 1e9)
    wind = np.zeros(len(pts))
    for i in range(len(P0)):
        v = pts - P0[i]
        uu = np.clip((v @ EE[i]) / L2[i], 0, 1)
        dmin = np.minimum(dmin, np.hypot(*(v - uu[:, None] * EE[i]).T))
        y0, y1 = P0[i, 1], P0[i, 1] + EE[i, 1]       # Strahl nach +x: Kreuzungen zählen (innen = ungerade)
        cr = ((y0 <= pts[:, 1]) != (y1 <= pts[:, 1]))
        with np.errstate(divide='ignore', invalid='ignore'):
            xc = P0[i, 0] + (pts[:, 1] - y0) / (y1 - y0) * EE[i, 0]
        wind += cr & (xc > pts[:, 0])
    D = np.where(wind % 2 == 1, dmin, -dmin).reshape(X.shape)

    def d_at(q):                                       # bilinear
        fx = (q[:, 0] - gx[0]) / 0.2; fy = (q[:, 1] - gy[0]) / 0.2
        i0 = np.clip(np.floor(fx).astype(int), 0, len(gx) - 2); j0 = np.clip(np.floor(fy).astype(int), 0, len(gy) - 2)
        tx, ty = fx - i0, fy - j0
        return (D[i0, j0] * (1 - tx) * (1 - ty) + D[i0 + 1, j0] * tx * (1 - ty) + D[i0, j0 + 1] * (1 - tx) * ty
                + D[i0 + 1, j0 + 1] * tx * ty)
    rr = np.arange(0.5, 58.0, 0.02)
    res = {'zc': SCHALE_ZC, 'mitte': list(SCHALE_MITTE), 'out': OUT.round(3).tolist(), 'inn': INN.round(3).tolist()}
    for nm, lv in SCHALE_PEGEL.items():
        Q = []
        for t in ang:
            q = C + rr[:, None] * [np.cos(t), np.sin(t)]
            dv = d_at(q) - lv
            k = np.nonzero((dv[:-1] >= 0) & (dv[1:] < 0))[0]
            k = k[-1] if len(k) else int(np.argmin(np.abs(dv)))
            f = dv[k] / (dv[k] - dv[k + 1]) if k + 1 < len(dv) and dv[k] != dv[k + 1] else 0.0
            Q.append(C + (rr[k] + f * (rr[1] - rr[0])) * np.array([np.cos(t), np.sin(t)]))
        res[nm] = np.array(Q).round(3).tolist()
    wd = np.hypot(*(OUT - INN).T)
    res['wand_mm'] = [round(float(wd.min()), 2), round(float(np.median(wd)), 2), round(float(wd.max()), 2)]
    return res


# ------------------------------------------------------------------ Renderer (orthografisch, z-Puffer, Kanten)
def cam(view, up):
    w = np.array(view, float); w /= np.linalg.norm(w)
    u = np.cross(np.array(up, float), w); u /= np.linalg.norm(u)
    return np.vstack([u, np.cross(w, u), w])


def render(items, R, s, bounds, bg=(1, 1, 1)):
    umin, umax, vmin, vmax = bounds
    W, H = int((umax - umin) * s) + 1, int((vmax - vmin) * s) + 1
    zbuf = np.full(H * W, -1e9); cbuf = np.tile(np.array(bg, float), (H * W, 1))
    light = np.array([0.35, 0.55, 0.76]); light /= np.linalg.norm(light)
    for tri, col in items:
        P = (tri.reshape(-1, 3) @ R.T).reshape(-1, 3, 3)
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nn = np.linalg.norm(n, axis=1)
        P, n = P[nn > 1e-12], n[nn > 1e-12] / nn[nn > 1e-12, None]
        shade = 0.30 + 0.45 * np.abs(n @ light) + 0.25 * np.abs(n[:, 2])
        uv = np.stack([(P[..., 0] - umin) * s, (vmax - P[..., 1]) * s, P[..., 2]], -1)
        e = np.max([np.linalg.norm(uv[:, i, :2] - uv[:, j, :2], axis=1) for i, j in ((0, 1), (0, 2), (1, 2))], axis=0)
        ns = np.clip(np.ceil(e * 1.5).astype(int), 1, 400)
        for k in np.unique(ns):
            idx = np.where(ns == k)[0]
            ii, jj = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); m = ii + jj <= k
            a_, b_ = ii[m] / k, jj[m] / k
            A_, B_, C_ = uv[idx, 0], uv[idx, 1], uv[idx, 2]
            pts = (A_[:, None] + (B_ - A_)[:, None] * a_[None, :, None] + (C_ - A_)[:, None] * b_[None, :, None]).reshape(-1, 3)
            sh = np.repeat(shade[idx], len(a_))
            x = np.round(pts[:, 0]).astype(int); y = np.round(pts[:, 1]).astype(int)
            inb = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            fi, z, sh = y[inb] * W + x[inb], pts[inb, 2], sh[inb]
            np.maximum.at(zbuf, fi, z)
            win = z >= zbuf[fi] - 1e-9
            cbuf[fi[win]] = np.clip(np.array(col)[None, :3] * sh[win, None], 0, 1)
    img, zb = cbuf.reshape(H, W, 3), zbuf.reshape(H, W)
    z2 = np.where(zb < -1e8, np.nan, zb); dz = np.zeros((H, W))
    with np.errstate(invalid='ignore'):
        for dy, dx in ((0, 1), (1, 0)):
            a, b = z2[:H - dy, :W - dx], z2[dy:, dx:]
            d = np.abs(a - b); d = np.where(np.isnan(d), np.where(np.isnan(a) ^ np.isnan(b), 99.0, 0.0), d)
            dz[:H - dy, :W - dx] = np.maximum(dz[:H - dy, :W - dx], d)
    return img * np.where(dz > 6.0 / s, 0.25, 1.0)[..., None]


def to_px(p, R, s, bounds):
    q = np.asarray(p, float) @ R.T
    return (q[0] - bounds[0]) * s, (bounds[3] - q[1]) * s


def cyl(r, z0, z1, n=72):
    t = np.linspace(0, 2 * np.pi, n + 1)
    P0 = np.c_[r * np.cos(t), r * np.sin(t), np.full(n + 1, z0)]; P1 = P0.copy(); P1[:, 2] = z1
    tri = []
    for i in range(n):
        tri += [[P0[i], P0[i + 1], P1[i + 1]], [P0[i], P1[i + 1], P1[i]], [[0, 0, z0], P0[i + 1], P0[i]], [[0, 0, z1], P1[i], P1[i + 1]]]
    return np.array(tri)


def box(T, lo, hi):
    V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return apply(T, V[np.array(F)])


# ------------------------------------------------------------------ Auswertung
def main():
    os.makedirs(REN, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont
    res = {'quelle': 'Amazing Hand, Pollen Robotics (CC BY 4.0), cad/stl + Demo/AHSimulation/AH_Right', 'einheit': 'mm, Grad'}
    geoms = mjcf_geoms(MJ_R)
    inv = np.linalg.inv
    rnd = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

    # Fingerrahmen und Module
    F = {}
    for b, m, T, c, ch in geoms:
        if m == 'finger_frame_1':
            p = T[:3, 3]
            F['daumen' if p[0] > 10 else {24.5: 'zeige', -8.3: 'mittel', -40.5: 'ring'}[round(p[1], 1)]] = T
    chain_of = {'zeige': 'finger1', 'mittel': 'finger2', 'ring': 'finger3', 'daumen': 'finger4'}
    mods, hand = {k: [] for k in F}, {}
    for b, m, T, c, ch in geoms:
        if m in ('r_hand_plate', 'r_wrist_interface'):
            hand[m] = T; continue
        k = ([kk for kk, f in chain_of.items() if ch[0].startswith(f)][0] if ch else
             min(F, key=lambda kk: np.linalg.norm(F[kk][:3, 3] - T[:3, 3])))
        mods[k].append((m, inv(F[k]) @ T, c))
    TF1 = hand['r_hand_plate']
    res['T_F1_teil_zu_handgelenk'] = rnd(TF1, 4)

    def tilt(T):     # Neigung der Fingerachse (Teil +y) gegen die Handachse z; + = von der Daumenseite weg (−y)
        a = T[:3, 1]; return math.degrees(math.atan2(-a[1], a[2]))
    res['original'] = {k: {'ursprung': rnd(F[k][:3, 3]), 'fingerachse': rnd(F[k][:3, 1], 4), 'neigung': round(tilt(F[k]), 2)}
                       for k in F}
    res['original']['daumen_im_zeigefinger_rahmen'] = rnd(inv(F['zeige']) @ F['daumen'], 3)
    srv = [T for b, m, T, c, ch in geoms if m == 'scs0009' and not ch]
    res['original']['daumen_servos'] = [rnd(T[:3, 3]) for T in srv if T[2, 3] < 30]

    # Teile im Handgelenk-System
    parts = {}
    for n in ('R-Hand_Plate', 'R-Palm_Shell', 'R-Top_Shell', 'R-Wrist_Interface'):
        t = apply(TF1, load_stl(CAD_STL + '/Amazing Hand Parts - ' + n + '.stl')); parts[n] = t
        v = t.reshape(-1, 3)
        res.setdefault('teile', {})[n] = {'min': rnd(v.min(0), 1), 'max': rnd(v.max(0), 1), 'vol_cm3': round(volume(t) / 1000, 1)}
    Lp = load_stl(CAD_STL + '/Amazing Hand Parts - L-Hand_Plate.stl').reshape(-1, 3)
    Rp = load_stl(CAD_STL + '/Amazing Hand Parts - R-Hand_Plate.stl').reshape(-1, 3)
    res['links_ist_spiegelbild'] = 'L-Teile = R-Teile gespiegelt an Teil-x = %.1f (Hüllquader)' % ((Lp[:, 0].max() + Rp[:, 0].min()) / 2)

    # Lochbild Handgelenkteil (Unterseite) und SO-ARM_Interface
    holes = [d for d in section(parts['R-Wrist_Interface'], 2, 3.0) if d['circ']]
    res['handgelenk_lochbild'] = [{'d': round(2 * d['r'], 2), 'r': round(float(np.linalg.norm(d['c'])), 2),
                                  'winkel': round(math.degrees(math.atan2(d['c'][1], d['c'][0])), 1)} for d in holes]
    so = load_stl(CAD_STL + '/SO-ARM_Interface.stl')
    so_h = [d for d in section(so, 2, 105.0) if d['circ']]
    c0 = [d['c'] for d in so_h if abs(2 * d['r'] - 5.4) < 0.1][0]
    res['so_arm_lochbild'] = [{'d': round(2 * d['r'], 2), 'r': round(float(np.linalg.norm(d['c'] - c0)), 2),
                              'winkel': round(math.degrees(math.atan2(*(d['c'] - c0)[::-1])), 1)} for d in so_h]
    res['handplatte_beine'] = {f'z{h}': [[rnd(d['lo'], 1), rnd(d['hi'], 1)] for d in section(parts['R-Hand_Plate'], 2, h)
                                         if not d['circ'] and d['area'] > 5] for h in (20, 30)}

    # Symmetrische Anordnung
    G = Rx(-math.radians(tilt(F['mittel'])))
    G[1, 3] = -(G @ F['mittel'])[1, 3]
    # Anheben: Durch die 6°-Drehung kippt die Daumen-Servotasche; ihr tiefster Punkt soll TASCHE_BODEN erreichen
    # (sonst stößt sie durch den Boden der Handwurzel). Die ganze Hand (Finger + Daumen) geht dafür gemeinsam hoch.
    (tx0, tx1), (ty0, ty1), tz = TASCHE_LOKAL
    fl = min((G @ F['daumen'] @ np.array([x, y, tz, 1.0]))[2] for x in (tx0, tx1) for y in (ty0, ty1))
    DZ = max(0.0, math.ceil((TASCHE_BODEN - fl) * 10) / 10)
    G[2, 3] = DZ
    SY, SM = np.diag([1.0, -1, 1, 1]), np.diag([-1.0, 1, 1, 1])
    N = {'mittel': G @ F['mittel'], 'aussen_R': G @ F['zeige']}
    N['aussen_L'] = SY @ N['aussen_R'] @ SM
    N['daumen_R'] = G @ F['daumen']
    N['daumen_L'] = SY @ N['daumen_R'] @ SM
    res['symmetrisch'] = {
        'G_drehung_um_x': round(math.degrees(math.atan2(G[2, 1], G[1, 1])), 2), 'G_verschiebung_y': round(G[1, 3], 2),
        'G_anheben_z': DZ, 'tasche_boden_ohne_anheben': round(float(fl), 2),
        'rahmen': {k: {'ursprung': rnd(T[:3, 3]), 'neigung': round(tilt(T), 2), 'T': rnd(T, 4)} for k, T in N.items()},
        'abstand_aussen_mittel': round(float(np.linalg.norm(N['aussen_R'][:3, 3] - N['mittel'][:3, 3])), 2),
        'ring_alt_nach_G': {'ursprung': rnd((G @ F['ring'])[:3, 3]), 'neigung': round(tilt(G @ F['ring']), 2)},
        'daumen_servos_R': [rnd((G @ T)[:3, 3]) for T in srv if T[2, 3] < 30],
    }

    # Übergabe an Fusion (hand_build.py braucht kein numpy): Lagen, ein Fingermodul (Mittelfinger; alle vier sind gleich,
    # beim Zeigefinger sitzt Finger_Frame-2 im Modell 0,6 mm versetzt), Daumensitz im Modulrahmen.
    bb_diff = {}
    for m, sn in STEP_NAME.items():
        a = mesh(m).reshape(-1, 3); c = load_stl(f'{CAD_STL}/Amazing Hand Parts - {sn}.stl').reshape(-1, 3)
        bb_diff[sn] = round(float(max(np.abs(a.min(0) - c.min(0)).max(), np.abs(a.max(0) - c.max(0)).max())), 3)
    sitz_loecher = []
    for d in section(parts['R-Wrist_Interface'], 2, 16.5):
        if d['circ'] and abs(2 * d['r'] - 2.8) < 0.15 and abs(abs(d['c'][1]) - 30.5) > 0.2:
            L = inv(F['daumen']) @ np.array([d['c'][0], d['c'][1], 17.2, 1.0])
            sitz_loecher.append(rnd(L[:2], 2))
    SCH = schalen_konturen(apply(G, parts['R-Palm_Shell']), apply(G, parts['R-Top_Shell']))
    res['schalen_wand_mm'] = SCH['wand_mm']
    lay = {
        'quelle': res['quelle'], 'step_dir': os.path.relpath(EXT + '/cad/step', OUT), 'asset_dir': os.path.relpath(MJ_R + '/assets', OUT), 'asset_m_zu_mm': 1000.0,
        'T_F1': rnd(TF1, 9), 'G': rnd(G, 9), 'dz': DZ, 'rahmen': {k: rnd(T, 9) for k, T in N.items()},
        'original_rahmen': {k: rnd(T, 9) for k, T in F.items()},
        'step_name': STEP_NAME, 'step_rahmen_abweichung_mm': bb_diff,
        'modul': [{'mesh': m, 'T': rnd(Tl, 9), 'rgba': rnd(c, 3), 'step': STEP_NAME.get(m)} for m, Tl, c in mods['mittel']],
        'daumensitz': {'loecher_xy': sitz_loecher, 'auflage_z': 12.5, 'tasche': TASCHE_LOKAL,
                       'frame1_xy': [[-10.0, 10.0], [-15.0, 6.0]], 'frame2_xy': [[-10.0, 10.0], [-47.35, -38.4]],
                       'buchse': {'r': 6.0, 'z': [9.5, 13.5]}},
        # SCS0009 im eigenen Rahmen (aus dem Netz gemessen): Gehäuse, Befestigungslaschen, Getriebedom und Welle (Achse y)
        'servo_lokal': {'koerper': [[-6.05, 6.05], [-10.72, 10.72], [-5.95, 17.35]], 'laschen': [[-6.05, 6.05], [-7.68, -6.07], [-10.65, 21.85]],
                        'dom': {'r': 6.0, 'y': [-14.53, -10.72]}, 'welle': {'r': 2.0, 'y': [-17.73, -14.53]}},
        'wurzel_boden': WURZEL_BODEN, 'tasche_boden': TASCHE_BODEN,
        'schalen': SCH,                         # Wandkonturen bei z 14 fürs neue Unterteil der Schalen (hand_schalen.py)
    }
    res['symmetrisch']['daumensitz_loecher_lokal'] = sitz_loecher
    res['step_rahmen_abweichung_mm'] = bb_diff
    with open(os.path.join(OUT, 'hand_layout.json'), 'w', encoding='utf-8') as f:
        json.dump(lay, f, indent=1, ensure_ascii=False)

    # Baugruppen für Bilder
    def place(mod, T):
        return [(apply(T @ Tl, mesh(m)), np.array(c[:3])) for m, Tl, c in mod]
    PL, WR, COV = (0.33, 0.35, 0.38), (0.25, 0.25, 0.28), (0.95, 0.55, 0.15)
    orig = [(apply(hand['r_hand_plate'], mesh('r_hand_plate')), PL), (apply(hand['r_wrist_interface'], mesh('r_wrist_interface')), WR)]
    for k in mods:
        orig += place(mods[k], F[k])
    pg = apply(G @ TF1, mesh('r_hand_plate'))           # Vorschau-Platte: Zeigefinger-Hälfte von G·Platte, gespiegelt
    half = pg[pg[:, :, 1].mean(1) >= 0]
    sym_plate = np.vstack([half, half * np.array([1, -1, 1])])

    def proposal(side):
        it = [(sym_plate, PL), (cyl(33.5, 0, 12), WR)]
        it += place(mods['mittel'], N['mittel']) + place(mods['zeige'], N['aussen_R']) + place(mods['zeige'], N['aussen_L'])
        it += place(mods['daumen'], N['daumen_' + side])
        it.append((box(N['daumen_' + ('L' if side == 'R' else 'R')], (-11, -16, 3), (11, 7, 14)), COV))
        return it
    sets = [('Original (rechte Hand)', orig), ('Neu: Daumen rechts', proposal('R')), ('Neu: Daumen links', proposal('L'))]
    for n, s in sets:
        P = np.vstack([t.reshape(-1, 3) for t, c in s])
        res.setdefault('huelle', {})[n] = {'min': rnd(P.min(0), 1), 'max': rnd(P.max(0), 1)}
    # Größe zu Yusu
    pr = res['huelle']['Neu: Daumen rechts']
    res['groesse'] = {'yusu_mm': YUSU_H, 'soll_handlaenge': round(YUSU_H * HAND_LEN_K), 'soll_handbreite': round(YUSU_H * HAND_BR_K),
                      'ist_laenge_ab_flansch': pr['max'][2], 'ist_breite_platte': round(2 * float(np.abs(sym_plate[:, :, 1]).max()), 1),
                      'faktor_laenge': round(pr['max'][2] / (YUSU_H * HAND_LEN_K), 2)}

    try:
        font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
        small = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
    except Exception:
        font = small = None
    allP = np.vstack([np.vstack([t.reshape(-1, 3) for t, c in s]) for n, s in sets])
    rows = []
    for view, up, tag in (((1, 0, 0), (0, 0, 1), 'Handfläche'), ((-1, 0, 0), (0, 0, 1), 'Handrücken')):
        R = cam(view, up); Pp = allP @ R.T; s = 3.2
        bounds = (Pp[:, 0].min() - 8, Pp[:, 0].max() + 8, Pp[:, 1].min() - 8, Pp[:, 1].max() + 8)
        panels = []
        for n, it in sets:
            im = Image.fromarray((render(it, R, s, bounds) * 255).astype(np.uint8))
            cv = Image.new('RGB', (im.width, im.height + 36), 'white'); cv.paste(im, (0, 36))
            d = ImageDraw.Draw(cv)
            d.text((10, 6), f'{n} – {tag}', fill=(0, 0, 0), font=font)
            x0, y0 = to_px([0, 0, -5], R, s, bounds); x1, y1 = to_px([0, 0, 178], R, s, bounds)
            d.line([(x0, y0 + 36), (x1, y1 + 36)], fill=(210, 0, 0), width=1)
            if n.startswith('Neu'):
                free = 'L' if n.endswith('rechts') else 'R'
                cx, cy = to_px(N['daumen_' + free][:3, 3], R, s, bounds)
                tx, ty = cx - 40, cy + 36 - 40
                d.rectangle([tx - 3, ty - 2, tx + 80, ty + 19], fill=(255, 255, 255), outline=(190, 90, 0))
                d.text((tx, ty), 'Abdeckung', fill=(150, 70, 0), font=small)
            panels.append(cv)
        row = Image.new('RGB', (sum(p.width for p in panels), max(p.height for p in panels)), 'white'); x = 0
        for p in panels:
            row.paste(p, (x, 0)); x += p.width
        rows.append(row)
    big = Image.new('RGB', (max(r.width for r in rows), sum(r.height for r in rows) + 30), 'white'); y = 0
    for r in rows:
        big.paste(r, (0, y)); y += r.height
    ImageDraw.Draw(big).text((10, y + 6), 'Rote Linie = Handachse (Mitte Flansch). Vorschau: Platte = Zeigefinger-Hälfte des Originals gespiegelt, '
                             'Handwurzel als Scheibe, Abdeckung als Klotz (noch nicht konstruiert).', fill=(80, 80, 80), font=small)
    big.save(os.path.join(REN, 'Hand_vorschlag_symmetrisch.png'))
    with open(os.path.join(OUT, 'hand_analyse.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: res[k] for k in ('symmetrisch', 'groesse', 'huelle', 'handgelenk_lochbild', 'so_arm_lochbild', 'links_ist_spiegelbild')},
                     indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
