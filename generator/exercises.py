"""Pose functions for every exercise in the plan. Each returns a full-body pose for time t (seconds)."""
import math
from rig import *

sin, cos, pi = math.sin, math.cos, math.pi
KNEE_Y = 0.06       # knee-joint height when kneeling
SUP_Y = 0.125       # spine height when lying on the back
HAND_Y = 0.035      # wrist height with the palm flat on the floor


def FLAT_HAND(s):
    return hand_R((0, 0, 1), (0, -1, 0), s)


def hang(s):
    return {'t': ('sh', v(0.05 * s, -0.53, 0.03)), 'pole': ('chest', v(0.25 * s, 0, -1))}


def on_hips(s):
    return {'t': ('pelvis', v(s * 0.205, 0.11, 0.03)), 'pole': ('pelvis', v(s, 0, -0.7))}


def planted(s, x=0.11, z=0.0, yaw=0.0):
    a = math.radians(yaw * s)
    return {'t': ('world', v(s * x, ANKLE_H, z)), 'end': flat(s * yaw),
            'pole': ('world', v(sin(a), 0, cos(a)))}


def base(y=STAND_Y, x=0.11, yaw=0.0):
    return {'pelvis_pos': v(0, y, 0), 'pelvis_R': euler(), 'abd': (0, 0, 0), 'chest': (0, 0, 0), 'neck': (0, 0, 0),
            'armL': hang(1), 'armR': hang(-1), 'legL': planted(1, x, 0, yaw), 'legR': planted(-1, x, 0, yaw)}


SIDES = (('L', 1), ('R', -1))

# ------------------------------------------------------------------ standing

def march(t, T=1.6):
    ph = 2 * pi * t / T
    sn = sin(ph)
    p = base()
    p['pelvis_pos'] = v(0, STAND_Y - 0.014 + 0.008 * cos(2 * ph), 0)
    p['chest'] = (0, 6 * sn, 0)
    for k, s in SIDES:
        a = max(0.0, s * sn) ** 2
        p['leg' + k] = {'t': ('world', v(s * 0.11, ANKLE_H + 0.30 * a, 0.25 * a)),
                        'end': ('mix', 1 - a, flat()), 'pole': ('world', v(0, 0.2, 1))}
        p['arm' + k] = {'fk': {'flex': 8 - s * 34 * sn, 'abd': 7, 'elbow': 80}}
    return p


def arm_circles(t, T=2.4):
    w = 720 * t / T
    p = base(x=0.14)
    for k, s in SIDES:
        p['arm' + k] = {'fk': {'R': Rx(w) @ Rz(s * 68) @ Ry(s * w), 'elbow': 4}}
    return p


def good_morning(t, T=3.4):
    u = seq(t, [(0, 0), (0.3, 0), (1.6, 1), (1.9, 1), (3.0, 0), (3.4, 0)])
    p = base(x=0.12)
    p['pelvis_pos'] = v(0, STAND_Y - 0.045 * u, -0.15 * u)
    p['pelvis_R'] = euler(58 * u)
    p['abd'] = (-2 * u, 0, 0)
    p['neck'] = (-18 * u, 0, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('chest', v(s * 0.13, 0.40, -0.09)), 'pole': ('chest', v(s, 0.05, -0.25))}
    return p


def squat_like(u, depth_y, back, lean, stance=0.17, yaw=14):
    p = base(x=stance, yaw=yaw)
    p['pelvis_pos'] = v(0, STAND_Y + (depth_y - STAND_Y) * u, -back * u)
    p['pelvis_R'] = euler(lean * u)
    p['abd'] = (-4 * u, 0, 0)
    p['chest'] = (-6 * u, 0, 0)
    p['neck'] = (-14 * u, 0, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': [(1 - u, 'sh', v(0.05 * s, -0.53, 0.03)), (u, 'sh', v(-0.03 * s, -0.04, 0.50))],
                        'pole': ('world', v(s * 0.6, -0.4, -0.7))}
    return p


def squat(t, T=3.2):
    u = seq(t, [(0, 0), (0.2, 0), (1.5, 1), (1.75, 1), (2.8, 0), (3.2, 0)])
    return squat_like(u, 0.47, 0.27, 42)


def chair_squat(t, T=3.8):
    u = seq(t, [(0, 0), (0.2, 0), (1.6, 1), (2.2, 1), (3.4, 0), (3.8, 0)])
    return squat_like(u, 0.58, 0.28, 32)


def reverse_lunge(t, T=5.6):
    half = T / 2
    tt = t % half
    S = base()
    S['armL'], S['armR'] = on_hips(1), on_hips(-1)
    B = base()
    B['armL'], B['armR'] = on_hips(1), on_hips(-1)
    B['pelvis_pos'] = v(0, 0.535, -0.27)
    B['pelvis_R'] = euler(8)
    B['neck'] = (-6, 0, 0)
    B['legR'] = {'t': ('world', v(-0.11, ANKLE_TUCK, -0.66)), 'end': TUCK_R, 'pole': ('world', v(0, 0, 1))}
    C = base()
    C['armL'], C['armR'] = on_hips(1), on_hips(-1)
    C['pelvis_pos'] = v(0, 0.86, -0.08)
    C['pelvis_R'] = euler(4)
    C['legR'] = {'t': ('world', v(-0.11, 0.24, -0.34)), 'pole': ('world', v(0, 0, 1)),
                 'end': foot_R((0, -0.5, 0.87), (0, 0.87, 0.5))}
    if tt < 0.2:
        p = S
    elif tt < 1.3:
        p = bez(S, C, B, ss((tt - 0.2) / 1.1))
    elif tt < 1.55:
        p = B
    elif tt < 2.5:
        p = bez(B, C, S, ss((tt - 1.55) / 0.95))
    else:
        p = S
    return mirror(p) if t >= half else p


def step_jack(t, T=2.4):
    half = T / 2
    tt = t % half
    u = seq(tt, [(0, 0), (0.05, 0), (0.6, 1), (0.68, 1), (1.15, 0), (1.2, 0)])
    b = 4 * u * (1 - u)
    p = base()
    p['pelvis_pos'] = v(-0.095 * u, STAND_Y - 0.03 * u, 0)
    p['legR'] = {'t': ('world', v(-0.11 - 0.29 * u, ANKLE_H + 0.035 * b, 0)), 'end': flat(-12 * u),
                 'pole': ('world', v(-0.25 * u, 0, 1))}
    for k, s in SIDES:
        p['arm' + k] = {'fk': {'abd': 8 + 150 * u, 'elbow': 14, 'flex': 4}}
    return mirror(p) if t >= half else p


def shadow_boxing(t, T=2.6):
    j = seq(t, [(0, 0), (0.15, 0), (0.42, 1), (0.52, 1), (0.85, 0), (T, 0)])
    c = seq(t, [(0, 0), (1.05, 0), (1.38, 1), (1.5, 1), (1.95, 0), (T, 0)])
    bob = 0.008 * sin(2 * pi * t / (T / 2))
    yawp = -28 - 5 * j + 36 * c
    yawc = -6 * j + 18 * c
    p = base()
    p['pelvis_pos'] = v(0, 0.855 + bob - 0.012 * c, 0.03 * j + 0.05 * c)
    p['pelvis_R'] = euler(4, yawp, 0)
    p['abd'] = (2, yawc / 2, 0)
    p['chest'] = (2, yawc / 2, 0)
    p['neck'] = (0, -(yawp + yawc) * 0.85, 0)
    p['legL'] = {'t': ('world', v(0.14, ANKLE_H, 0.20)), 'end': flat(-8), 'pole': ('world', v(0.1, 0, 1))}
    p['legR'] = {'t': ('world', v(-0.15, ANKLE_H + 0.035 * c, -0.22)),
                 'end': slerpR(flat(-45), foot_R((-0.15, -0.35, 0.92)), c),
                 'pole': ('world', v(-0.6 + 0.5 * c, 0, 1))}
    p['armL'] = {'t': [(1 - j, 'chest', v(0.11, 0.30, 0.19)), (j, 'sh', v(-0.10, 0.03, 0.535))],
                 'pole': ('chest', v(0.45, -1, -0.1))}
    p['armR'] = {'t': [(1 - c, 'chest', v(-0.10, 0.29, 0.16)), (c, 'sh', v(0.10, 0.03, 0.535))],
                 'pole': ('chest', v(-0.45, -1, -0.1))}
    return p


def wall_sit(t, T=7.0):
    u = seq(t, [(0, 0), (0.3, 0), (1.8, 1), (5.2, 1), (6.6, 0), (T, 0)])
    hold = seq(t, [(0, 0), (1.8, 0), (2.2, 1), (4.8, 1), (5.2, 0), (T, 0)])
    top = ANKLE_H + math.sqrt(LEG ** 2 - 0.42 ** 2) - 0.004
    p = base()
    p['pelvis_pos'] = v(0, top + (0.49 - top) * u, 0)
    p['chest'] = (1.3 * hold * sin(2 * pi * t / 1.5), 0, 0)
    for k, s in SIDES:
        p['leg' + k] = {'t': ('world', v(s * 0.12, ANKLE_H, 0.42)), 'end': flat(), 'pole': ('world', v(0, 0.3, 1))}
        p['arm' + k] = {'t': ('sh', v(0.06 * s, -0.52, 0.05)), 'pole': ('chest', v(0.4 * s, 0, -1))}
    return p

# ------------------------------------------------------------------ prone / plank family

def prone_line(sh_y, toe_z=0.0, base_y=ANKLE_TUCK, leg=LEG):
    L = leg + TORSO
    phi = math.asin((sh_y - base_y) / L)
    P = v(0, base_y + leg * sin(phi), toe_z + leg * cos(phi))
    return P, euler(90 - math.degrees(phi)), toe_z + L * cos(phi)


def plank_base(sh_y, feet_x=0.09, toe_z=0.0):
    p = base()
    P, R, sz = prone_line(sh_y, toe_z)
    p['pelvis_pos'], p['pelvis_R'] = P, R
    p['neck'] = (-14, 0, 0)
    for k, s in SIDES:
        p['leg' + k] = {'t': ('world', v(s * feet_x, ANKLE_TUCK, toe_z)), 'end': TUCK_R}
    return p, sz


def _pushup(t, top, bottom, hand_y, hz, pole, T=3.2):
    u = seq(t, [(0, 0), (0.25, 0), (1.55, 1), (1.8, 1), (2.9, 0), (T, 0)])
    p, sz = plank_base(top + (bottom - top) * u)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * 0.27, hand_y, hz)), 'pole': ('world', v(s * pole[0], pole[1], pole[2])),
                        'end': FLAT_HAND(s)}
    return p


PUSH_TOP, PUSH_BOTTOM = 0.565, 0.215
PUSH_HZ = plank_base(PUSH_BOTTOM)[1] - 0.02


def pushup(t, T=3.2):
    return _pushup(t, PUSH_TOP, PUSH_BOTTOM, HAND_Y, PUSH_HZ, (0.55, 0.15, -0.8))


INC_TOP, INC_BOTTOM, SEAT = 1.0, 0.63, 0.45
INC_HZ = plank_base(INC_BOTTOM)[1] - 0.07


def incline_pushup(t, T=3.2):
    p = _pushup(t, INC_TOP, INC_BOTTOM, SEAT + HAND_Y, INC_HZ, (0.55, -0.25, -0.75))
    p['neck'] = (-8, 0, 0)
    return p


def knee_pushup(t, T=3.2, top=0.555, bottom=0.20):
    u = seq(t, [(0, 0), (0.25, 0), (1.55, 1), (1.8, 1), (2.9, 0), (T, 0)])
    L = THIGH + TORSO

    def line(sh):
        phi = math.asin((sh - KNEE_Y) / L)
        return v(0, KNEE_Y + THIGH * sin(phi), THIGH * cos(phi)), euler(90 - math.degrees(phi)), L * cos(phi)
    P, R, sz = line(top + (bottom - top) * u)
    hz = line(bottom)[2] - 0.02
    p = base()
    p['pelvis_pos'], p['pelvis_R'] = P, R
    p['neck'] = (-14, 0, 0)
    a = math.radians(40)
    for k, s in SIDES:
        K = v(s * 0.09, KNEE_Y, 0)
        p['leg' + k] = {'t': ('world', K + SHIN * v(0, sin(a), -cos(a))), 'pole': ('pos', K)}
        p['arm' + k] = {'t': ('world', v(s * 0.27, HAND_Y, hz)), 'pole': ('world', v(s * 0.55, 0.15, -0.8)),
                        'end': FLAT_HAND(s)}
    return p


def plank(t, T=4.0):
    br = sin(2 * pi * t / T)
    p, sz = plank_base(UPPER + 0.05 + 0.003 * br)
    p['chest'] = (0.8 * br, 0, 0)
    p['neck'] = (-10, 0, 0)
    for k, s in SIDES:
        E = v(s * SH_X, 0.05, sz)
        p['arm' + k] = {'t': ('world', v(s * 0.15, 0.04, sz + 0.255)), 'pole': ('pos', E), 'end': FLAT_HAND(s)}
    return p


def shoulder_taps(t, T=4.4):
    half = T / 2
    tt = t % half
    u = seq(tt, [(0, 0), (0.25, 0), (0.9, 1), (1.25, 1), (1.9, 0), (half, 0)])
    p, sz = plank_base(PUSH_TOP, feet_x=0.2)
    p['pelvis_pos'] = p['pelvis_pos'] + v(0.025 * u, 0, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * 0.24, HAND_Y, sz)), 'pole': ('world', v(s * 0.75, 0.1, -0.65)),
                        'end': FLAT_HAND(s)}
    tap = shoulder_pos(p, 1) + v(-0.05, -0.10, -0.03)
    start = v(-0.24, HAND_Y, sz)
    p['armR'] = {'t': ('world', start + (tap - start) * u + v(0, 0.03 * 4 * u * (1 - u), 0)),
                 'pole': ('world', v(-0.85, 0.1, -0.5)),
                 'end': slerpR(FLAT_HAND(-1), hand_R((1, 0, 0.25), (0, 1, 0), -1), u)}
    return mirror(p) if t >= half else p


def mountain_climber(t, T=2.0):
    half = T / 2
    tt = t % half
    u = seq(tt, [(0, 0), (0.05, 0), (0.5, 1), (0.56, 1), (0.97, 0), (half, 0)])
    b = 4 * u * (1 - u)
    p, sz = plank_base(PUSH_TOP, feet_x=0.10)
    p['pelvis_pos'] = p['pelvis_pos'] + v(0, 0.03 * u, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * 0.24, HAND_Y, sz)), 'pole': ('world', v(s * 0.75, 0.1, -0.65)),
                        'end': FLAT_HAND(s)}
    a, bb = v(-0.10, ANKLE_TUCK, 0), v(-0.09, 0.27, 0.62)
    p['legR'] = {'t': ('world', a + (bb - a) * u + v(0, 0.05 * b, 0)), 'end': ('mix', 1 - u, TUCK_R),
                 'pole': ('world', v(0, -0.4, 1))}
    return mirror(p) if t >= half else p


def superman(t, T=3.2):
    u = seq(t, [(0, 0), (0.3, 0), (1.2, 1), (2.0, 1), (2.9, 0), (T, 0)])
    p = base()
    p['pelvis_pos'] = v(0, 0.14, 0)
    p['pelvis_R'] = euler(90)
    p['abd'] = (-11 * u, 0, 0)
    p['chest'] = (-13 * u, 0, 0)
    p['neck'] = (-6 - 6 * u, 0, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('sh', v(s * (0.15 + 0.03 * u), -0.07 + 0.11 * u, 0.50)),
                        'pole': ('world', v(s, 0.25, 0)), 'end': hand_R((s * 0.3, 0, 1), (0, -1, 0), s)}
        p['leg' + k] = {'t': ('world', v(s * (0.12 + 0.02 * u), 0.06 + 0.17 * u, -0.815 + 0.02 * u)), 'end': POINT_R}
    return p

# ------------------------------------------------------------------ quadruped

def quad_pose(abd=0.0, chest=0.0, neck=-8.0, sh_y=0.575):
    p = base()
    p['pelvis_pos'] = v(0, KNEE_Y + THIGH, 0)
    p['abd'], p['chest'], p['neck'] = (abd, 0, 0), (chest, 0, 0), (neck, 0, 0)
    lo, hi = 30.0, 120.0
    for _ in range(40):
        mid = (lo + hi) / 2
        p['pelvis_R'] = euler(mid)
        if shoulder_pos(p, 1)[1] > sh_y:
            lo = mid
        else:
            hi = mid
    for k, s in SIDES:
        K = v(s * HIP_W, KNEE_Y, 0)
        p['leg' + k] = {'t': ('world', v(s * HIP_W, 0.05, -SHIN)), 'pole': ('pos', K), 'end': POINT_R}
    return p


QUAD_HZ = shoulder_pos(quad_pose(), 1)[2]


def quad_arms(p):
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * SH_X, HAND_Y, QUAD_HZ)), 'pole': ('world', v(s * 0.4, 0, -1)),
                        'end': FLAT_HAND(s)}
    return p


def cat_cow(t, T=4.4):
    c = seq(t, [(0, 0), (0.3, 0), (2.0, 1), (2.5, 1), (4.1, 0), (T, 0)])
    return quad_arms(quad_pose(abd=-12 + 32 * c, chest=-10 + 28 * c, neck=-24 + 54 * c))


def bird_dog(t, T=6.4):
    half = T / 2
    tt = t % half
    u = seq(tt, [(0, 0), (0.2, 0), (1.3, 1), (2.1, 1), (3.0, 0), (half, 0)])
    p = quad_arms(quad_pose(neck=-6))
    sh, hip = shoulder_pos(p, -1), hip_pos(p, 1)
    a = v(-SH_X, HAND_Y, QUAD_HZ)
    p['armR']['t'] = ('world', a + (sh + v(0, 0.02, 0.53) - a) * u)
    a = v(HIP_W, 0.05, -SHIN)
    p['legL'] = {'t': ('world', a + (hip + v(0, 0.0, -0.822) - a) * u), 'pole': ('pelvis', v(0, 0, 1)),
                 'end': slerpR(POINT_R, foot_R((0, -1, 0), (0, 0, 1)), u)}
    return mirror(p) if t >= half else p

# ------------------------------------------------------------------ supine

SUP_R = Ry(180) @ Rx(-90)


def glute_bridge(t, T=3.2):
    u = seq(t, [(0, 0), (0.3, 0), (1.3, 1), (2.0, 1), (2.9, 0), (T, 0)])
    th = 24 * u
    a = math.radians(th)
    p = base()
    p['pelvis_pos'] = v(0, SUP_Y + TORSO * sin(a), TORSO - TORSO * cos(a))
    p['pelvis_R'] = Ry(180) @ Rx(-90 - th)
    p['neck'] = (-10 + 0.9 * th, 0, 0)
    for k, s in SIDES:
        p['leg' + k] = {'t': ('world', v(-s * 0.11, ANKLE_H, -0.40)), 'end': foot_R((0, 0, -1)),
                        'pole': ('world', v(0, 1, -0.15))}
        p['arm' + k] = {'t': ('world', v(-s * 0.31, 0.04, -0.03)), 'pole': ('world', v(-s, 0.4, 0)),
                        'end': hand_R((0, 0, -1), (0, -1, 0), s)}
    return p


def dead_bug(t, T=6.4):
    half = T / 2
    tt = t % half
    u = seq(tt, [(0, 0), (0.2, 0), (1.4, 1), (1.8, 1), (3.0, 0), (half, 0)])
    p = base()
    p['pelvis_pos'] = v(0, SUP_Y, 0)
    p['pelvis_R'] = SUP_R
    p['neck'] = (-10, 0, 0)
    for k, s in SIDES:
        moving_arm = (k == 'R')
        ang = math.radians(80 * u) if moving_arm else 0.0
        p['arm' + k] = {'t': ('sh', 0.535 * v(0, cos(ang), sin(ang))), 'pole': ('world', v(0, -0.6, -0.8))}
        w = u if k == 'L' else 0.0
        p['leg' + k] = {'t': ('hip', v(0, 0.44, -0.40) * (1 - w) + v(0, 0.085, -0.815) * w),
                        'pole': ('world', v(0, 1, -0.4))}
    return mirror(p) if t >= half else p

# ------------------------------------------------------------------ side plank (knees down)

RB_SIDE = np.column_stack([v(0, 1, 0), v(0, 0, 1), v(1, 0, 0)])   # lying on the right side, facing +X, head toward +Z


def _side_pose(phi):
    p = base()
    Rp = Rx(-phi) @ RB_SIDE
    K = v(0, KNEE_Y, 0)
    p['pelvis_R'] = Rp
    p['pelvis_pos'] = K - Rp @ v(-HIP_W, -THIGH, 0)
    lo, hi = -50.0, 25.0
    for _ in range(40):
        mid = (lo + hi) / 2
        p['abd'] = (0, 0, mid)
        p['chest'] = (0, 0, mid)
        if shoulder_pos(p, -1)[1] > UPPER + 0.05:
            lo = mid
        else:
            hi = mid
    p['neck'] = (0, 0, -0.6 * mid)
    return p, K


_SIDE_UP = _side_pose(24)[0]
_SIDE_E = shoulder_pos(_SIDE_UP, -1) * v(1, 0, 1) + v(0, 0.05, 0)


def side_plank(t, T=5.6):
    u = seq(t, [(0, 0), (0.4, 0), (1.5, 1), (4.0, 1), (5.0, 0), (T, 0)])
    p, K = _side_pose(9 + 15 * u)
    E = _SIDE_E
    p['armR'] = {'t': ('world', E + v(0.26, -0.008, 0.02)), 'pole': ('pos', E), 'end': hand_R((1, 0, 0), (0, -1, 0), -1)}
    p['armL'] = {'t': ('pelvis', v(0.205, 0.11, 0.03)), 'pole': ('pelvis', v(1, 0, -0.6))}
    p['legR'] = {'t': ('world', K + v(-SHIN, 0, 0)), 'pole': ('pos', K)}
    p['legL'] = {'t': ('world', K + v(-SHIN, 0.11, 0)), 'pole': ('pos', K + v(0.02, 0.125, 0))}
    return p

# ------------------------------------------------------------------ floor-to-stand combos

def _stand_pose():
    return base(x=0.10)


def _fold_pose(pelvis, pitch, bend, hand_x, hand_z):
    p = base(x=0.10)
    p['pelvis_pos'] = v(*pelvis)
    p['pelvis_R'] = euler(pitch)
    p['abd'], p['chest'], p['neck'] = (bend, 0, 0), (bend, 0, 0), (-12, 0, 0)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * hand_x, HAND_Y, hand_z)), 'pole': ('world', v(s * 0.6, 0.2, -0.75)),
                        'end': FLAT_HAND(s)}
    return p


def _plank_pose(toe_z, hand_x, hand_z, feet_x=0.10):
    p, sz = plank_base(PUSH_TOP, feet_x=feet_x, toe_z=toe_z)
    for k, s in SIDES:
        p['arm' + k] = {'t': ('world', v(s * hand_x, HAND_Y, hand_z)), 'pole': ('world', v(s * 0.6, 0.2, -0.75)),
                        'end': FLAT_HAND(s)}
    return p, sz


WALK_TOE_Z = 0.106
WALK_HZ = plank_base(PUSH_TOP, toe_z=WALK_TOE_Z)[1]


def _steps(s, sched, z0):
    """sched: list of (s_start, s_end, z_after). Returns (z, lift)."""
    z, lift = z0, 0.0
    for a, b, zn in sched:
        if s >= b:
            z = zn
        elif s > a:
            u = ss((s - a) / (b - a))
            lift = 4 * u * (1 - u)
            z = z + (zn - z) * u
            break
        else:
            break
    return z, lift


def walkout(t, T=7.6):
    S = _stand_pose()
    F = _fold_pose((0, 0.78, -0.10), 125, 15, 0.16, 0.30)
    # control pose chosen so the Bezier midpoint is a hips-high pike (hips 0.80 m, torso pointing down)
    Kc = _fold_pose((0, 0.995, 0.48), 145, -7.5, 0.2, 0.9)
    for k, s in SIDES:
        Kc['leg' + k] = {'t': ('world', v(s * 0.10, 0.1135, 0.047)), 'end': slerpR(flat(), TUCK_R, 0.5)}
    Pk, _ = _plank_pose(WALK_TOE_Z, 0.22, WALK_HZ)
    if t < 0.3:
        return S
    if t < 1.5:
        return blend(S, F, ss((t - 0.3) / 1.2))
    if t < 6.2:
        if t < 3.7:
            s = (t - 1.5) / 2.2
        elif t < 4.2:
            s = 1.0
        else:
            s = 1 - (t - 4.2) / 2.0
        s = 0.5 - 0.5 * cos(pi * min(1.0, max(0.0, s)))
        p = bez(F, Kc, Pk, s)
        d = WALK_HZ - 0.30
        sched = {'R': [(0, 1 / 6, 0.30 + 0.27 * d), (2 / 6, 3 / 6, 0.30 + 0.66 * d), (4 / 6, 5 / 6, WALK_HZ)],
                 'L': [(1 / 6, 2 / 6, 0.30 + 0.46 * d), (3 / 6, 4 / 6, 0.30 + 0.85 * d), (5 / 6, 1.0, WALK_HZ)]}
        for k, sd in SIDES:
            z, lift = _steps(s, sched[k], 0.30)
            x = 0.16 + 0.06 * s
            p['arm' + k] = {'t': ('world', v(sd * x, HAND_Y + 0.05 * lift, z)), 'pole': ('world', v(sd * 0.6, 0.2, -0.75)),
                            'end': FLAT_HAND(sd)}
        return p
    if t < 7.3:
        return blend(F, S, ss((t - 6.2) / 1.1))
    return S


THRUST_HZ = 0.40
BUMP = 0.16
THRUST_TOE_Z = THRUST_HZ - (plank_base(PUSH_TOP)[1])


def _hands_down(p, w, hand_x, hand_z):
    """Arms go from hanging (w=0) to palms flat on the floor (w=1). A floor target the arm cannot
    reach yet is pulled in along the line from the shoulder, so the hands reach down instead of
    stopping short in mid-air, and they land only once the body is low enough."""
    reach = 0.97 * (UPPER + FORE)
    for k, s in SIDES:
        sh = shoulder_pos(p, s)
        F = v(s * hand_x, HAND_Y, hand_z)
        d = F - sh
        n = float(np.linalg.norm(d))
        plant = ss((1.3 * reach - n) / (0.3 * reach))   # palm turns flat as the floor comes in reach
        if n > reach:
            F = sh + d * (reach / n)
        F = F + v(0, 0.17 * (1 - plant), 0)              # fingers that still point down stay above the floor
        hangp = sh + v(0.05 * s, -0.53, 0.03)
        tgt = hangp + (F - hangp) * w
        p['arm' + k] = {'t': ('world', tgt), 'pole': ('world', v(s * 0.6, 0.2, -0.75)),
                        'end': ('mix', w * plant, FLAT_HAND(s))}
    return p


def squat_thrust(t, T=4.6):
    A = _stand_pose()
    B = _fold_pose((0, 0.45, -0.20), 65, 15, 0.22, THRUST_HZ)
    C, _ = _plank_pose(THRUST_TOE_Z, 0.22, THRUST_HZ)
    knee_fwd = ('world', v(0, 0.25, 1))
    for P in (A, B):
        for k, s in SIDES:
            P['leg' + k]['pole'] = knee_fwd
    if t < 0.25:
        return A
    if t < 1.05 or t >= 3.3:
        u = ss((t - 0.25) / 0.8) if t < 1.05 else 1 - ss((t - 3.3) / 0.9)
        if u <= 0:
            return A
        p = blend(A, B, u)
        return _hands_down(p, ss(min(1.0, u / 0.85)), 0.22, THRUST_HZ)
    # squat -> step back one foot, then the other -> plank -> step in again (reverse order)
    if t < 1.9:
        s = (t - 1.05) / 0.85
    elif t < 2.4:
        s = 1.0
    else:
        s = 1 - (t - 2.4) / 0.9
    s = min(1.0, max(0.0, s))
    p = blend(B, C, ss(s))
    p['pelvis_pos'] = p['pelvis_pos'] + v(0, BUMP * 4 * ss(s) * (1 - ss(s)), 0)
    for k, sd, (a, b) in (('R', -1, (0.0, 0.55)), ('L', 1, (0.45, 1.0))):
        u = ss((s - a) / (b - a))
        lift = 4 * u * (1 - u)
        p0, p1 = v(sd * 0.10, ANKLE_H, 0), v(sd * 0.10, ANKLE_TUCK, THRUST_TOE_Z)
        q = ss((u - 0.9) / 0.1)      # the knee keeps pointing forward until the foot is well back
        p['leg' + k] = {'t': ('world', p0 + (p1 - p0) * u + v(0, 0.08 * lift, 0)),
                        'end': slerpR(flat(), TUCK_R, u), 'pole': ('world', v(0, 0.25 - 1.25 * q, 1 - 0.7 * q))}
    # hips ride up while the feet pass under them; tip the trunk forward just enough that the
    # shoulders stay within arm's reach of the planted hands
    reach = 0.985 * (UPPER + FORE)
    H = v(0.22, HAND_Y, THRUST_HZ)
    R0 = p['pelvis_R']

    def far(a):
        p['pelvis_R'] = euler(a) @ R0
        return float(np.linalg.norm(H - shoulder_pos(p, 1))) - reach

    lo, hi = 0.0, 45.0
    if far(lo) > 0:
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if far(mid) > 0 else (lo, mid)
    far(hi if far(lo) > 0 else lo)
    for k, sd in SIDES:
        p['arm' + k] = {'t': ('world', v(sd * 0.22, HAND_Y, THRUST_HZ)), 'pole': ('world', v(sd * 0.6, 0.2, -0.75)),
                        'end': FLAT_HAND(sd)}
    return p


# slug -> (title, duration, function, props [(kind, translation, yaw)], camera azimuth)
EXERCISES = {
    'march': ('March in place', 1.6, march, [], 55),
    'arm-circles': ('Arm circles', 2.4, arm_circles, [], 30),
    'good-morning': ('Good morning (hip hinge)', 3.4, good_morning, [], 78),
    'cat-cow': ('Cat-cow', 4.4, cat_cow, [('mat', (0, 0, 0.1), 0)], 80),
    'incline-pushup': ('Incline push-up', 3.2, incline_pushup, [('bench', (0, 0, INC_HZ - 0.09), 0)], 80),
    'knee-pushup': ('Knee push-up', 3.2, knee_pushup, [('mat', (0, 0, 0.35), 0)], 78),
    'pushup': ('Push-up', 3.2, pushup, [('mat', (0, 0, 0.62), 0)], 78),
    'chair-squat': ('Chair squat', 3.8, chair_squat, [('chair', (0, 0, -0.13), 180)], 68),
    'squat': ('Squat', 3.2, squat, [], 62),
    'reverse-lunge': ('Reverse lunge', 5.6, reverse_lunge, [], 78),
    'glute-bridge': ('Glute bridge', 3.2, glute_bridge, [('mat', (0, 0, 0.1), 0)], 82),
    'wall-sit': ('Wall sit', 7.0, wall_sit, [('wall', (0, 0, -0.13), 0)], 66),
    'superman': ('Superman', 3.2, superman, [('mat', (0, 0, 0.05), 0)], 74),
    'bird-dog': ('Bird-dog', 6.4, bird_dog, [('mat', (0, 0, 0.1), 0)], 72),
    'plank': ('Forearm plank', 4.0, plank, [('mat', (0, 0, 0.62), 0)], 78),
    'dead-bug': ('Dead bug', 6.4, dead_bug, [('mat', (0, 0, 0.1), 0)], 68),
    'side-plank': ('Side plank (knees down)', 5.6, side_plank, [('mat', (0, 0, 0.35), 0)], 72),
    'shoulder-taps': ('Shoulder taps', 4.4, shoulder_taps, [('mat', (0, 0, 0.62), 0)], 48),
    'step-jack': ('Step jack', 2.4, step_jack, [], 22),
    'shadow-boxing': ('Shadow boxing', 2.6, shadow_boxing, [], 48),
    'mountain-climber': ('Mountain climber', 2.0, mountain_climber, [('mat', (0, 0, 0.62), 0)], 80),
    'walkout': ('Walkout', 7.6, walkout, [('mat', (0, 0, 0.72), 0)], 80),
    'squat-thrust': ('Squat thrust (no jump)', 4.6, squat_thrust, [('mat', (0, 0, -0.25), 0)], 80),
}
