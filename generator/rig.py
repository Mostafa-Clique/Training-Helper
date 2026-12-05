"""Mannequin rig: skeleton, pose solver (IK/FK), mesh builder and GLB writer.
Coordinates: Y up, figure faces +Z, figure's left is +X. Units: metres. Figure height 1.72 m.
"""
import json, math, struct
import numpy as np
from scipy.spatial.transform import Rotation as Rot

# ---------- dimensions (172 cm adult male, stocky build) ----------
ANKLE_H = 0.075
SHIN = 0.415
THIGH = 0.42
HIP_W = 0.10
LUMBAR = 0.10      # pelvis origin (hip centre) -> lumbar joint
THOR = 0.17        # lumbar -> thoracic joint
NECK_Y = 0.26      # thoracic -> neck joint
SH_X, SH_Y = 0.20, 0.21   # thoracic -> shoulder joint
UPPER, FORE = 0.29, 0.26
TORSO = LUMBAR + THOR + SH_Y      # hip centre -> shoulder line (0.48)
LEG = 0.83                        # hip -> ankle when "straight"
STAND_Y = ANKLE_H + LEG


def v(*a):
    return np.array(a, dtype=float)


def unit(a):
    a = np.asarray(a, float)
    n = np.linalg.norm(a)
    return a / n if n > 1e-12 else a


def Rx(d):
    return Rot.from_euler('x', d, degrees=True).as_matrix()


def Ry(d):
    return Rot.from_euler('y', d, degrees=True).as_matrix()


def Rz(d):
    return Rot.from_euler('z', d, degrees=True).as_matrix()


def euler(pitch=0.0, yaw=0.0, roll=0.0):
    """pitch + = lean forward (Y toward Z); yaw + = turn to figure's left; roll + = tilt to figure's right."""
    return Ry(yaw) @ Rx(pitch) @ Rz(roll)


def slerpR(A, B, u):
    ra, rb = Rot.from_matrix(A), Rot.from_matrix(B)
    d = ra.inv() * rb
    return (ra * Rot.from_rotvec(d.as_rotvec() * u)).as_matrix()


def lerp(a, b, u):
    return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u


def ss(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def seq(t, pts):
    """Piecewise smoothstep through (time, value) points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, a), (t1, b) in zip(pts, pts[1:]):
        if t <= t1:
            u = ss((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return a * (1 - u) + b * u
    return pts[-1][1]


def hand_R(fingers, palm, s):
    """World rotation for a hand: fingers direction, palm-facing direction, s=+1 left / -1 right."""
    y = -unit(fingers)
    pn = np.asarray(palm, float)
    pn = unit(pn - np.dot(pn, y) * y)
    x = -s * pn
    z = np.cross(x, y)
    return np.column_stack([x, y, z])


def foot_R(toe, up=(0, 1, 0)):
    z = unit(toe)
    up = np.asarray(up, float)
    y = unit(up - np.dot(up, z) * z)
    x = np.cross(y, z)
    return np.column_stack([x, y, z])


def flat(yaw=0.0):
    a = math.radians(yaw)
    return foot_R((math.sin(a), 0, math.cos(a)))


TUCK_A = 50.0
_ta = math.radians(TUCK_A)
TUCK_R = foot_R((0, -math.sin(_ta), math.cos(_ta)), (0, math.cos(_ta), math.sin(_ta)))
ANKLE_TUCK = 0.178          # ankle height when up on the toes
POINT_R = foot_R((0, 0, -1), (0, -1, 0))   # prone, toes pointed back, top of foot on floor

# ---------- pose spec helpers ----------

def as_list(spec):
    if spec is None:
        return None
    if isinstance(spec, tuple) and isinstance(spec[0], str):
        return [(1.0, spec[0], np.asarray(spec[1], float))]
    return list(spec)


def norm_end(e):
    if e is None:
        return 0.0, None
    if isinstance(e, tuple):
        return float(e[1]), e[2]
    return 1.0, e


def blend_end(a, b, u):
    wa, Ra = norm_end(a)
    wb, Rb = norm_end(b)
    w = wa * (1 - u) + wb * u
    if Ra is None and Rb is None:
        return None
    if Ra is None:
        R = Rb
    elif Rb is None:
        R = Ra
    else:
        R = slerpR(Ra, Rb, u)
    return ('mix', w, R)


def blend_limb(a, b, u):
    if 'fk' in a or 'fk' in b:
        assert 'fk' in a and 'fk' in b, 'cannot blend FK with IK'
        fa, fb = a['fk'], b['fk']
        fk = {k: fa.get(k, 0.0) * (1 - u) + fb.get(k, 0.0) * u for k in set(fa) | set(fb)}
        return {'fk': fk, 'end': blend_end(a.get('end'), b.get('end'), u)}
    out = {}
    out['t'] = [(w * (1 - u), sp, vec) for w, sp, vec in as_list(a['t'])] + \
               [(w * u, sp, vec) for w, sp, vec in as_list(b['t'])]
    pa, pb = as_list(a.get('pole')), as_list(b.get('pole'))
    if pa is None and pb is None:
        out['pole'] = None
    else:
        pa = pa or [(1.0, '_default', v(0, 0, 0))]
        pb = pb or [(1.0, '_default', v(0, 0, 0))]
        out['pole'] = [(w * (1 - u), sp, vec) for w, sp, vec in pa] + [(w * u, sp, vec) for w, sp, vec in pb]
    out['end'] = blend_end(a.get('end'), b.get('end'), u)
    return out


LIMBS = ('armL', 'armR', 'legL', 'legR')


def blend(a, b, u):
    if u <= 0:
        return a
    if u >= 1:
        return b
    out = {'pelvis_pos': lerp(a['pelvis_pos'], b['pelvis_pos'], u),
           'pelvis_R': slerpR(a['pelvis_R'], b['pelvis_R'], u)}
    for k in ('abd', 'chest', 'neck'):
        out[k] = tuple(lerp(a[k], b[k], u))
    for k in LIMBS:
        out[k] = blend_limb(a[k], b[k], u)
    return out


def bez(p0, pc, p1, u):
    """Quadratic Bezier through pose space (pc is a control pose)."""
    return blend(blend(p0, pc, u), blend(pc, p1, u), u)


def keys(t, ks):
    """Smoothstep between key poses [(time, pose), ...]."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1:
            return blend(a, b, ss((t - t0) / (t1 - t0)))
    return ks[-1][1]


_M = np.diag([-1.0, 1.0, 1.0])


def _mR(R):
    return _M @ R @ _M


def _mlimb(l):
    out = {}
    if 'fk' in l:
        fk = dict(l['fk'])
        if 'R' in fk:
            fk['R'] = _mR(fk['R'])
        out['fk'] = fk
    else:
        out['t'] = [(w, sp, vec * v(-1, 1, 1)) for w, sp, vec in as_list(l['t'])]
        p = as_list(l.get('pole'))
        out['pole'] = None if p is None else [(w, sp, vec * v(-1, 1, 1)) for w, sp, vec in p]
    e = l.get('end')
    if e is None:
        out['end'] = None
    elif isinstance(e, tuple):
        out['end'] = ('mix', e[1], _mR(e[2]))
    else:
        out['end'] = _mR(e)
    return out


def mirror(p):
    out = {'pelvis_pos': p['pelvis_pos'] * v(-1, 1, 1), 'pelvis_R': _mR(p['pelvis_R'])}
    for k in ('abd', 'chest', 'neck'):
        a = p[k]
        out[k] = (a[0], -a[1], -a[2])
    out['armL'], out['armR'] = _mlimb(p['armR']), _mlimb(p['armL'])
    out['legL'], out['legR'] = _mlimb(p['legR']), _mlimb(p['legL'])
    return out


# ---------- solver ----------

def ik2(a, t, l1, l2, pole, is_arm):
    d = t - a
    dist = np.linalg.norm(d)
    dirn = d / dist if dist > 1e-9 else v(0, -1, 0)
    dc = min(max(dist, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9995)
    x = (l1 * l1 - l2 * l2 + dc * dc) / (2 * dc)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    p = pole - np.dot(pole, dirn) * dirn
    if np.linalg.norm(p) < 1e-6:
        p = np.cross(dirn, v(1, 0, 0))
        if np.linalg.norm(p) < 1e-6:
            p = np.cross(dirn, v(0, 0, 1))
    p = unit(p)
    joint = a + dirn * x + p * h
    end = a + dirn * dc
    hinge = unit(np.cross(dirn, p) if is_arm else np.cross(p, dirn))

    def frame(bd):
        y = -unit(bd)
        z = np.cross(hinge, y)
        return np.column_stack([hinge, y, z])
    return frame(joint - a), frame(end - joint), joint, end


BONES = ['pelvis', 'abdomen', 'chest', 'head',
         'upperArmL', 'foreArmL', 'handL', 'upperArmR', 'foreArmR', 'handR',
         'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
PARENT = {'pelvis': None, 'abdomen': 'pelvis', 'chest': 'abdomen', 'head': 'chest',
          'upperArmL': 'chest', 'foreArmL': 'upperArmL', 'handL': 'foreArmL',
          'upperArmR': 'chest', 'foreArmR': 'upperArmR', 'handR': 'foreArmR',
          'thighL': 'pelvis', 'shinL': 'thighL', 'footL': 'shinL',
          'thighR': 'pelvis', 'shinR': 'thighR', 'footR': 'shinR'}
REST_T = {'pelvis': v(0, STAND_Y, 0), 'abdomen': v(0, LUMBAR, 0), 'chest': v(0, THOR, 0), 'head': v(0, NECK_Y, 0),
          'upperArmL': v(SH_X, SH_Y, 0), 'foreArmL': v(0, -UPPER, 0), 'handL': v(0, -FORE, 0),
          'upperArmR': v(-SH_X, SH_Y, 0), 'foreArmR': v(0, -UPPER, 0), 'handR': v(0, -FORE, 0),
          'thighL': v(HIP_W, 0, 0), 'shinL': v(0, -THIGH, 0), 'footL': v(0, -SHIN, 0),
          'thighR': v(-HIP_W, 0, 0), 'shinR': v(0, -THIGH, 0), 'footR': v(0, -SHIN, 0)}


def torso_frames(pose):
    P = np.asarray(pose['pelvis_pos'], float)
    Rp = pose['pelvis_R']
    Ra = Rp @ euler(*pose['abd'])
    Rc = Ra @ euler(*pose['chest'])
    Rh = Rc @ euler(*pose['neck'])
    lum = P + Rp @ v(0, LUMBAR, 0)
    tho = lum + Ra @ v(0, THOR, 0)
    neck = tho + Rc @ v(0, NECK_Y, 0)
    return P, Rp, Ra, Rc, Rh, lum, tho, neck


def shoulder_pos(pose, s):
    P, Rp, Ra, Rc, Rh, lum, tho, neck = torso_frames(pose)
    return tho + Rc @ v(s * SH_X, SH_Y, 0)


def hip_pos(pose, s):
    return np.asarray(pose['pelvis_pos'], float) + pose['pelvis_R'] @ v(s * HIP_W, 0, 0)


def solve(pose):
    """Returns world (R, pos) for every bone."""
    P, Rp, Ra, Rc, Rh, lum, tho, neck = torso_frames(pose)
    W = {'pelvis': (Rp, P), 'abdomen': (Ra, lum), 'chest': (Rc, tho), 'head': (Rh, neck)}
    miss = {}
    W['_miss'] = miss
    I = np.eye(3)
    for side, s in (('L', 1), ('R', -1)):
        sh = tho + Rc @ v(s * SH_X, SH_Y, 0)
        hip = P + Rp @ v(s * HIP_W, 0, 0)
        frames = {'world': (I, v(0, 0, 0)), 'chest': (Rc, tho), 'pelvis': (Rp, P)}

        def point(spec, origin_frames):
            tot = v(0, 0, 0)
            for w, sp, vec in as_list(spec):
                R, o = origin_frames[sp]
                tot = tot + w * (R @ vec + o)
            return tot

        def direction(spec, origin_frames, root, default):
            if spec is None:
                spec = default
            tot = v(0, 0, 0)
            for w, sp, vec in as_list(spec):
                if sp == '_default':
                    sp, vec = as_list(default)[0][1:]
                if sp == 'pos':
                    tot = tot + w * unit(vec - root)
                else:
                    R, _ = origin_frames[sp]
                    tot = tot + w * unit(R @ vec)
            return tot

        # arm
        arm = pose['arm' + side]
        fa = dict(frames)
        fa['sh'] = (I, sh)
        if 'fk' in arm:
            f = arm['fk']
            Rl = f['R'] if 'R' in f else Rz(s * f.get('abd', 0)) @ Rx(-f.get('flex', 0)) @ Ry(s * f.get('twist', 0))
            Ru = Rc @ Rl
            Rf = Ru @ Rx(-f.get('elbow', 0))
            elbow = sh + Ru @ v(0, -UPPER, 0)
            wrist = elbow + Rf @ v(0, -FORE, 0)
        else:
            tgt = point(arm['t'], fa)
            pole = direction(arm.get('pole'), fa, sh, ('chest', v(0.3 * s, 0, -1)))
            Ru, Rf, elbow, wrist = ik2(sh, tgt, UPPER, FORE, pole, True)
            miss['arm' + side] = float(np.linalg.norm(wrist - tgt))
        w, Re = norm_end(arm.get('end'))
        Rhd = Rf if Re is None or w <= 0 else (Re if w >= 1 else slerpR(Rf, Re, w))
        W['upperArm' + side] = (Ru, sh)
        W['foreArm' + side] = (Rf, elbow)
        W['hand' + side] = (Rhd, wrist)
        # leg
        leg = pose['leg' + side]
        fl = dict(frames)
        fl['hip'] = (I, hip)
        tgt = point(leg['t'], fl)
        pole = direction(leg.get('pole'), fl, hip, ('pelvis', v(0, 0, 1)))
        Rt, Rs, knee, ankle = ik2(hip, tgt, THIGH, SHIN, pole, False)
        miss['leg' + side] = float(np.linalg.norm(ankle - tgt))
        w, Re = norm_end(leg.get('end'))
        Rft = Rs if Re is None or w <= 0 else (Re if w >= 1 else slerpR(Rs, Re, w))
        W['thigh' + side] = (Rt, hip)
        W['shin' + side] = (Rs, knee)
        W['foot' + side] = (Rft, ankle)
    return W


def local_pose(W):
    """World frames -> local quaternions (xyzw) per bone + pelvis translation."""
    q = {}
    for b in BONES:
        R = W[b][0]
        par = PARENT[b]
        Rl = R if par is None else W[par][0].T @ R
        q[b] = Rot.from_matrix(Rl).as_quat()
    return q, W['pelvis'][1]


# ---------- meshes ----------

def _normals(V, F):
    N = np.zeros_like(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(b - a, c - a)
    for i in range(3):
        np.add.at(N, F[:, i], fn)
    n = np.linalg.norm(N, axis=1, keepdims=True)
    n[n < 1e-12] = 1
    return N / n


def _orient(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cen = V.mean(axis=0)
    vol = np.einsum('ij,ij->i', a - cen, np.cross(b - cen, c - cen)).sum()
    return F[:, ::-1].copy() if vol < 0 else F


def loft(sections, n=16):
    """sections: (y, rx, rz, cx, cz); rx==0 -> pole. Returns V, F (outward CCW)."""
    V, rings = [], []
    for (y, rx, rz, cx, cz) in sections:
        if rx <= 1e-7:
            rings.append([len(V)])
            V.append((cx, y, cz))
        else:
            ring = []
            for k in range(n):
                a = 2 * math.pi * k / n
                ring.append(len(V))
                V.append((cx + rx * math.cos(a), y, cz + rz * math.sin(a)))
            rings.append(ring)
    F = []
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1 and len(r1) == 1:
            continue
        if len(r0) == 1:
            for k in range(n):
                F.append((r0[0], r1[k], r1[(k + 1) % n]))
        elif len(r1) == 1:
            for k in range(n):
                F.append((r0[k], r1[0], r0[(k + 1) % n]))
        else:
            for k in range(n):
                A, B, C, D = r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]
                F.append((A, D, C))
                F.append((A, C, B))
    V = np.array(V, float)
    F = _orient(V, np.array(F, int))
    return V, F


def ellipsoid(c, r, n=16, m=10):
    secs = []
    for j in range(m + 1):
        th = math.pi * j / m
        s = math.sin(th)
        secs.append((c[1] - r[1] * math.cos(th), r[0] * s if 0 < j < m else 0.0, r[2] * s, c[0], c[2]))
    return loft(secs, n)


def limb(y0, y1, r0, r1, n=14, sx=1.0, sz=1.0, cz0=0.0, cz1=0.0, bulge=None, cap0=True, cap1=True, m=6):
    """Tapered rounded segment from y0 (top) down to y1."""
    secs = []
    if cap0:
        for th in (0, 35, 65):
            a = math.radians(th)
            secs.append((y0 + r0 * 0.85 * math.cos(a), r0 * sx * math.sin(a), r0 * sz * math.sin(a), 0, cz0))
    for k in range(m + 1):
        u = k / m
        r = r0 + (r1 - r0) * u
        if bulge:
            r += bulge(u)
        secs.append((y0 + (y1 - y0) * u, r * sx, r * sz, 0, cz0 + (cz1 - cz0) * u))
    if cap1:
        for th in (65, 35, 0):
            a = math.radians(th)
            secs.append((y1 - r1 * 0.85 * math.cos(a), r1 * sx * math.sin(a), r1 * sz * math.sin(a), 0, cz1))
    secs.sort(key=lambda s: s[0])
    return loft(secs, n)


def box(c, size):
    c = np.asarray(c, float)
    h = np.asarray(size, float) / 2
    V, F = [], []
    for ax in range(3):
        for sgn in (-1, 1):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            base = len(V)
            for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3)
                p[ax] = sgn * h[ax]
                p[u] = du * h[u]
                p[w] = dw * h[w]
                V.append(c + p)
            if sgn > 0:
                F += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
            else:
                F += [(base, base + 2, base + 1), (base, base + 3, base + 2)]
    return np.array(V), np.array(F, int)


def srgb(hexstr):
    h = hexstr.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]


MATERIALS = {
    'skin': ('#C48C66', 0.75), 'shirt': ('#E8590C', 0.85), 'shorts': ('#33414F', 0.85),
    'shoe': ('#F1F1EC', 0.7), 'sole': ('#2A2F33', 0.9), 'hair': ('#221C18', 0.9), 'eye': ('#1A1614', 0.5),
    'mat': ('#4F9483', 0.95), 'wood': ('#B98F5F', 0.8), 'wall': ('#C9D0CE', 0.95),
}


def build_meshes():
    """bone -> list of (material, V, F). Left/right limbs share geometry."""
    M = {}
    # pelvis (origin = hip centre)
    M['pelvis'] = [('shorts', *loft([
        (-0.135, 0, 0, 0, 0.0), (-0.115, 0.10, 0.075, 0, 0.0), (-0.07, 0.165, 0.115, 0, 0.0),
        (0.0, 0.188, 0.128, 0, 0.005), (0.07, 0.188, 0.135, 0, 0.015), (0.12, 0.17, 0.125, 0, 0.02),
        (0.15, 0.10, 0.08, 0, 0.02), (0.16, 0, 0, 0, 0.02)], 24))]
    # abdomen (origin = lumbar joint)
    M['abdomen'] = [('shirt', *loft([
        (-0.075, 0, 0, 0, 0.01), (-0.06, 0.10, 0.08, 0, 0.012), (-0.02, 0.172, 0.13, 0, 0.02),
        (0.04, 0.19, 0.152, 0, 0.032), (0.10, 0.19, 0.15, 0, 0.03), (0.16, 0.18, 0.135, 0, 0.018),
        (0.205, 0.15, 0.105, 0, 0.01), (0.225, 0.08, 0.06, 0, 0.01), (0.235, 0, 0, 0, 0.01)], 24))]
    # chest (origin = thoracic joint)
    M['chest'] = [('shirt', *loft([
        (-0.06, 0, 0, 0, 0.01), (-0.045, 0.10, 0.07, 0, 0.01), (-0.01, 0.168, 0.118, 0, 0.012),
        (0.06, 0.188, 0.128, 0, 0.012), (0.13, 0.196, 0.126, 0, 0.008), (0.19, 0.19, 0.112, 0, 0.002),
        (0.235, 0.15, 0.092, 0, 0.0), (0.262, 0.085, 0.066, 0, 0.0), (0.272, 0, 0, 0, 0.0)], 24))]
    # head (origin = neck joint)
    hc = (0.0, 0.165, 0.012)
    hv, hf = ellipsoid((0, 0.185, 0.002), (0.085, 0.106, 0.105), 24, 16)
    cen = hv[hf].mean(axis=1)
    keep = (cen[:, 1] - 0.185) > 0.028 + 0.8 * (cen[:, 2] - 0.002)
    used = np.unique(hf[keep])
    remap = -np.ones(len(hv), int)
    remap[used] = np.arange(len(used))
    hair = (hv[used], remap[hf[keep]])
    M['head'] = [
        ('skin', *limb(0.085, -0.03, 0.05, 0.055, n=14, m=3)),
        ('skin', *ellipsoid(hc, (0.08, 0.115, 0.098), 22, 14)),
        ('skin', *ellipsoid((0, 0.15, 0.108), (0.014, 0.024, 0.02), 8, 6)),
        ('skin', *ellipsoid((0.081, 0.158, 0.005), (0.012, 0.028, 0.018), 8, 6)),
        ('skin', *ellipsoid((-0.081, 0.158, 0.005), (0.012, 0.028, 0.018), 8, 6)),
        ('eye', *ellipsoid((0.031, 0.178, 0.094), (0.011, 0.008, 0.008), 8, 6)),
        ('eye', *ellipsoid((-0.031, 0.178, 0.094), (0.011, 0.008, 0.008), 8, 6)),
        ('hair', *hair),
    ]
    # arm
    M['upperArm'] = [
        ('shirt', *ellipsoid((0, -0.005, 0), (0.07, 0.072, 0.07), 14, 8)),
        ('shirt', *limb(-0.01, -0.135, 0.064, 0.058, cap0=False, m=3)),
        ('skin', *limb(-0.10, -0.29, 0.053, 0.044, m=4)),
    ]
    M['foreArm'] = [('skin', *limb(0.0, -0.26, 0.046, 0.032, bulge=lambda u: 0.006 * math.sin(math.pi * min(1, u * 1.6)), m=5))]
    M['hand'] = [
        ('skin', *ellipsoid((0, -0.085, 0.004), (0.017, 0.092, 0.046), 12, 8)),
        ('skin', *ellipsoid((0, -0.058, 0.048), (0.013, 0.036, 0.016), 8, 6)),
    ]
    # leg
    M['thigh'] = [
        ('shorts', *limb(0.02, -0.21, 0.102, 0.088, n=16, m=4)),
        ('skin', *limb(-0.17, -0.42, 0.082, 0.06, n=16, m=4)),
    ]
    M['shin'] = [('skin', *limb(0.0, -0.415, 0.06, 0.037, n=14, cz0=0.0, cz1=0.0,
                                bulge=lambda u: 0.012 * math.sin(math.pi * min(1, u * 1.7)) if u < 0.6 else 0.0, m=6))]
    # foot: loft along length then swap axes; origin = ankle
    secs = [(-0.078, 0, 0, 0, -0.04), (-0.07, 0.03, 0.03, 0, -0.04), (-0.04, 0.043, 0.046, 0, -0.03),
            (0.0, 0.047, 0.048, 0, -0.03), (0.06, 0.05, 0.04, 0, -0.038), (0.12, 0.052, 0.03, 0, -0.047),
            (0.165, 0.045, 0.024, 0, -0.053), (0.19, 0.03, 0.018, 0, -0.058), (0.2, 0, 0, 0, -0.06)]
    fv, ff = loft(secs, 14)
    fv = np.column_stack([fv[:, 0], fv[:, 2], fv[:, 1]])
    fv[:, 1] = np.maximum(fv[:, 1], -ANKLE_H)
    ff = _orient(fv, ff)
    sv, sf = box((0, -ANKLE_H + 0.004, 0.06), (0.085, 0.012, 0.25))
    M['foot'] = [('shoe', fv, ff), ('sole', sv, sf), ('skin', *ellipsoid((0, 0.0, 0), (0.04, 0.04, 0.042), 10, 6))]
    return M


MESH_OF = {'pelvis': 'pelvis', 'abdomen': 'abdomen', 'chest': 'chest', 'head': 'head'}
for _s in 'LR':
    MESH_OF.update({'upperArm' + _s: 'upperArm', 'foreArm' + _s: 'foreArm', 'hand' + _s: 'hand',
                    'thigh' + _s: 'thigh', 'shin' + _s: 'shin', 'foot' + _s: 'foot'})


def prop_mesh(kind):
    if kind == 'mat':
        return [('mat', *box((0, 0.006, 0), (0.72, 0.012, 1.95)))]
    if kind == 'wall':
        return [('wall', *box((0, 1.05, -0.03), (1.5, 2.1, 0.06)))]
    if kind == 'chair':   # seat top at y=0.45, seat spans z 0..0.42 (front edge at z=0), back rest at far side
        parts = [box((0, 0.43, 0.21), (0.46, 0.04, 0.42))]
        for x in (-0.2, 0.2):
            for z in (0.03, 0.39):
                parts.append(box((x, 0.205, z), (0.04, 0.41, 0.04)))
        parts.append(box((0, 0.74, 0.40), (0.46, 0.30, 0.03)))
        for x in (-0.2, 0.2):
            parts.append(box((x, 0.67, 0.40), (0.04, 0.48, 0.04)))
        return [('wood', V, F) for V, F in parts]
    if kind == 'bench':   # sturdy bench / sofa-arm stand-in: top at y=0.45, front edge at z=0
        parts = [box((0, 0.425, 0.19), (0.95, 0.05, 0.38))]
        for x in (-0.44, 0.44):
            parts.append(box((x, 0.20, 0.19), (0.05, 0.40, 0.36)))
        parts.append(box((0, 0.12, 0.19), (0.83, 0.04, 0.06)))
        return [('wood', V, F) for V, F in parts]
    raise ValueError(kind)


# ---------- GLB writer ----------

class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accessors = [], []

    def _view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        off = len(self.bin)
        self.bin += data
        vw = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target:
            vw['target'] = target
        self.views.append(vw)
        return len(self.views) - 1

    def acc(self, arr, typ, comp, target=None, minmax=False):
        dt = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[comp]
        a = np.ascontiguousarray(np.asarray(arr).astype(dt))
        vw = self._view(a.tobytes(), target)
        d = {'bufferView': vw, 'componentType': comp, 'count': int(a.shape[0]), 'type': typ}
        if minmax:
            a2 = a.reshape(a.shape[0], -1)
            d['min'] = [float(x) for x in a2.min(axis=0)]
            d['max'] = [float(x) for x in a2.max(axis=0)]
        self.accessors.append(d)
        return len(self.accessors) - 1


def write_glb(path, name, times, frames, props=(), fps_note=None):
    """frames: list of (quats dict, pelvis translation). props: list of (kind, translation, yaw_deg)."""
    g = GLB()
    mat_names = list(MATERIALS)
    materials = []
    for mname in mat_names:
        hx, rough = MATERIALS[mname]
        materials.append({'name': mname, 'pbrMetallicRoughness': {
            'baseColorFactor': srgb(hx) + [1.0], 'metallicFactor': 0.0, 'roughnessFactor': rough}})

    def add_mesh(mname, parts):
        bymat = {}
        for mat, V, F in parts:
            N = _normals(V, F)
            if mat in bymat:
                V0, N0, F0 = bymat[mat]
                bymat[mat] = (np.vstack([V0, V]), np.vstack([N0, N]), np.vstack([F0, F + len(V0)]))
            else:
                bymat[mat] = (V, N, F)
        prims = []
        for mat, (V, N, F) in bymat.items():
            assert len(V) < 65535
            prims.append({'attributes': {'POSITION': g.acc(V, 'VEC3', 5126, 34962, True),
                                         'NORMAL': g.acc(N, 'VEC3', 5126, 34962)},
                          'indices': g.acc(F.reshape(-1), 'SCALAR', 5123, 34963),
                          'material': mat_names.index(mat), 'mode': 4})
        return {'name': mname, 'primitives': prims}

    meshes, mesh_idx = [], {}
    for mname, parts in build_meshes().items():
        mesh_idx[mname] = len(meshes)
        meshes.append(add_mesh(mname, parts))

    nodes = [{'name': 'Exercise', 'children': []}]
    nidx = {}
    q0, t0 = frames[0]
    for b in BONES:
        nidx[b] = len(nodes)
        nd = {'name': b, 'mesh': mesh_idx[MESH_OF[b]],
              'translation': [float(x) for x in (t0 if b == 'pelvis' else REST_T[b])],
              'rotation': [float(x) for x in q0[b]]}
        nodes.append(nd)
    for b in BONES:
        par = PARENT[b]
        parent_node = nodes[0] if par is None else nodes[nidx[par]]
        parent_node.setdefault('children', []).append(nidx[b])
    for i, (kind, tr, yaw) in enumerate(props):
        mi = len(meshes)
        meshes.append(add_mesh('prop_' + kind, prop_mesh(kind)))
        nd = {'name': f'prop_{kind}_{i}', 'mesh': mi, 'translation': [float(x) for x in tr]}
        if yaw:
            nd['rotation'] = [float(x) for x in Rot.from_euler('y', yaw, degrees=True).as_quat()]
        nodes[0]['children'].append(len(nodes))
        nodes.append(nd)

    tacc = g.acc(np.asarray(times, float), 'SCALAR', 5126, None, True)
    samplers, channels = [], []
    for b in BONES:
        Q = np.array([f[0][b] for f in frames])
        for i in range(1, len(Q)):
            if np.dot(Q[i], Q[i - 1]) < 0:
                Q[i] = -Q[i]
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        samplers.append({'input': tacc, 'output': g.acc(Q, 'VEC4', 5126), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': nidx[b], 'path': 'rotation'}})
    T = np.array([f[1] for f in frames])
    samplers.append({'input': tacc, 'output': g.acc(T, 'VEC3', 5126), 'interpolation': 'LINEAR'})
    channels.append({'sampler': len(samplers) - 1, 'target': {'node': nidx['pelvis'], 'path': 'translation'}})

    while len(g.bin) % 4:
        g.bin.append(0)
    doc = {'asset': {'version': '2.0', 'generator': 'claude-exercise-rig 1.0'},
           'scene': 0, 'scenes': [{'name': name, 'nodes': [0]}], 'nodes': nodes, 'meshes': meshes,
           'materials': materials, 'accessors': g.accessors, 'bufferViews': g.views,
           'buffers': [{'byteLength': len(g.bin)}],
           'animations': [{'name': name, 'samplers': samplers, 'channels': channels}]}
    js = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(g.bin)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack('<II', len(g.bin), 0x004E4942))
        f.write(g.bin)
    return total


def bake(func, duration, fps=30):
    n = int(round(duration * fps))
    times = [i / fps for i in range(n + 1)]
    frames = []
    worst = {}
    for t in times:
        W = solve(func(t if t < duration else 0.0))
        for k, m in W['_miss'].items():
            worst[k] = max(worst.get(k, 0.0), m)
        frames.append(local_pose(W))
    return times, frames, worst
