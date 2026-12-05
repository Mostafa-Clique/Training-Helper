"""Bake every exercise to site/glb/*.glb, validate each file by reading it back, write src/manifest.json
and render contact sheets to build/sheets/ for a visual check.

Usage: python3 generator/build.py [slug ...]   (no arguments = all exercises + manifest)
"""
import json, math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as Rot
import rig
from exercises import EXERCISES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'site', 'glb')
SHEETS = os.path.join(ROOT, 'build', 'sheets')
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHEETS, exist_ok=True)

CT = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4)}
NC = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}


def read_glb(path):
    data = open(path, 'rb').read()
    magic, ver, total = struct.unpack_from('<III', data, 0)
    assert magic == 0x46546C67 and ver == 2 and total == len(data), 'bad header'
    jl, jt = struct.unpack_from('<II', data, 12)
    assert jt == 0x4E4F534A and jl % 4 == 0
    doc = json.loads(data[20:20 + jl])
    bl, bt = struct.unpack_from('<II', data, 20 + jl)
    assert bt == 0x004E4942 and bl % 4 == 0 and 28 + jl + bl == total
    binb = data[28 + jl:]
    assert doc['buffers'][0]['byteLength'] == bl

    def acc(i):
        a = doc['accessors'][i]
        vw = doc['bufferViews'][a['bufferView']]
        dt, sz = CT[a['componentType']]
        n = NC[a['type']]
        off = vw['byteOffset'] + a.get('byteOffset', 0)
        assert off % sz == 0 and a['count'] * n * sz <= vw['byteLength']
        assert vw['byteOffset'] + vw['byteLength'] <= bl
        arr = np.frombuffer(binb, dt, a['count'] * n, off)
        return arr.reshape(-1, n) if n > 1 else arr
    return doc, acc


def validate(doc, acc):
    for m in doc['meshes']:
        for p in m['primitives']:
            pos = acc(p['attributes']['POSITION'])
            nrm = acc(p['attributes']['NORMAL'])
            idx = acc(p['indices'])
            a = doc['accessors'][p['attributes']['POSITION']]
            assert np.allclose(a['min'], pos.min(axis=0), atol=1e-6) and np.allclose(a['max'], pos.max(axis=0), atol=1e-6)
            assert len(pos) == len(nrm) and idx.max() < len(pos) and len(idx) % 3 == 0
            assert np.allclose(np.linalg.norm(nrm, axis=1), 1, atol=1e-3), 'normals not unit'
            assert doc['bufferViews'][a['bufferView']].get('target') == 34962
            assert doc['bufferViews'][doc['accessors'][p['indices']]['bufferView']].get('target') == 34963
            assert 0 <= p['material'] < len(doc['materials'])
    an = doc['animations'][0]
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]
        ti = doc['accessors'][s['input']]
        t = acc(s['input'])
        assert 'min' in ti and 'max' in ti and np.all(np.diff(t) > 0) and t[0] == 0
        o = acc(s['output'])
        assert len(o) == len(t)
        if ch['target']['path'] == 'rotation':
            assert o.shape[1] == 4 and np.allclose(np.linalg.norm(o, axis=1), 1, atol=1e-4)
        assert 0 <= ch['target']['node'] < len(doc['nodes'])
    seen = set()

    def walk(i):
        assert i not in seen
        seen.add(i)
        for c in doc['nodes'][i].get('children', []):
            walk(c)
    for r in doc['scenes'][0]['nodes']:
        walk(r)
    assert len(seen) == len(doc['nodes'])


class Player:
    """Evaluates the GLB the way a viewer would: sample channels, compose TRS down the hierarchy."""

    def __init__(self, path):
        self.doc, self.acc = read_glb(path)
        validate(self.doc, self.acc)
        d = self.doc
        self.parent = {}
        for i, n in enumerate(d['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        an = d['animations'][0]
        self.channels = [(ch['target']['node'], ch['target']['path'], self.acc(an['samplers'][ch['sampler']]['input']),
                          self.acc(an['samplers'][ch['sampler']]['output'])) for ch in an['channels']]
        self.duration = max(float(c[2][-1]) for c in self.channels)
        self.prims = []
        for i, n in enumerate(d['nodes']):
            if 'mesh' in n:
                for p in d['meshes'][n['mesh']]['primitives']:
                    col = d['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]
                    self.prims.append((i, self.acc(p['attributes']['POSITION']).astype(float),
                                       self.acc(p['indices']).reshape(-1, 3).astype(int), np.array(col), n['name']))

    def world(self, t):
        d = self.doc
        T = {i: np.array(n.get('translation', [0, 0, 0]), float) for i, n in enumerate(d['nodes'])}
        Q = {i: np.array(n.get('rotation', [0, 0, 0, 1]), float) for i, n in enumerate(d['nodes'])}
        for node, path, times, out in self.channels:
            k = int(np.searchsorted(times, t, side='right')) - 1
            k = max(0, min(k, len(times) - 2))
            u = (t - times[k]) / (times[k + 1] - times[k])
            u = min(1.0, max(0.0, u))
            if path == 'translation':
                T[node] = out[k] * (1 - u) + out[k + 1] * u
            else:
                a, b = out[k].astype(float), out[k + 1].astype(float)
                if np.dot(a, b) < 0:
                    b = -b
                q = a * (1 - u) + b * u
                Q[node] = q / np.linalg.norm(q)
        Wm = {}

        def get(i):
            if i in Wm:
                return Wm[i]
            R = Rot.from_quat(Q[i]).as_matrix()
            if i in self.parent:
                Rp, Tp = get(self.parent[i])
                Wm[i] = (Rp @ R, Tp + Rp @ T[i])
            else:
                Wm[i] = (R, T[i])
            return Wm[i]
        for i in range(len(d['nodes'])):
            get(i)
        return Wm

    def triangles(self, t):
        Wm = self.world(t)
        tris, cols, body = [], [], []
        for node, V, F, col, name in self.prims:
            R, T = Wm[node]
            Vw = V @ R.T + T
            tris.append(Vw[F])
            cols.append(np.repeat(col[None], len(F), axis=0))
            body.append(np.full(len(F), not name.startswith('prop_')))
        return np.vstack(tris), np.vstack(cols), np.concatenate(body)


def render(tri, col, az, el, centre, half, size):
    a, e = math.radians(az), math.radians(el)
    cam = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    right = np.cross([0, 1, 0], cam)
    right /= np.linalg.norm(right)
    up = np.cross(cam, right)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    n[ok] /= ln[ok, None]
    facing = (n @ cam) > 0
    light = np.array([0.35, 0.8, 0.5])
    light /= np.linalg.norm(light)
    shade = 0.42 + 0.58 * np.clip(n @ light, 0, 1)
    depth = tri.mean(axis=1) @ cam
    img = Image.new('RGB', (size, size), (232, 236, 233))
    dr = ImageDraw.Draw(img)
    s = size / (2 * half)
    gy = (centre[1] - 0.0) * s + size / 2
    dr.line([(0, gy), (size, gy)], fill=(170, 178, 174), width=1)
    order = np.argsort(depth)
    P = tri - centre
    X = P @ right * s + size / 2
    Y = -(P @ up) * s + size / 2
    for i in order:
        if not (facing[i] and ok[i]):
            continue
        c = np.clip(col[i] ** (1 / 2.2) * shade[i], 0, 1)
        dr.polygon([(X[i, 0], Y[i, 0]), (X[i, 1], Y[i, 1]), (X[i, 2], Y[i, 2])],
                   fill=tuple(int(255 * x) for x in c))
    return img


def main(only=None, sheet=True):
    manifest = []
    for slug, (title, dur, fn, props, az) in EXERCISES.items():
        if only and slug not in only:
            continue
        times, frames, worst = rig.bake(fn, dur)
        path = os.path.join(OUT, slug + '.glb')
        size = rig.write_glb(path, title, times, frames, props)
        pl = Player(path)
        assert abs(pl.duration - dur) < 1e-6
        # bounds + floor check over the loop (body only)
        lo, hi, miny = np.full(3, 1e9), np.full(3, -1e9), 1e9
        ts = np.linspace(0, dur, 16, endpoint=False)
        for t in ts:
            tri, col, body = pl.triangles(t)
            pts = tri[body].reshape(-1, 3)
            lo, hi = np.minimum(lo, pts.min(axis=0)), np.maximum(hi, pts.max(axis=0))
            miny = min(miny, pts[:, 1].min())
        # loop seam: pose just before the end vs start
        Wa, Wb = pl.world(dur - 1 / 30), pl.world(0.0)
        seam = max(np.linalg.norm(Wa[i][1] - Wb[i][1]) for i in Wa)
        centre = (lo + hi) / 2
        half = float(max(hi - lo) / 2 * 1.12 + 0.05)
        miss = {k: round(m * 1000) for k, m in worst.items() if m > 0.004}
        print(f'{slug:17s} {size/1024:6.0f} KB  T={dur:.1f}s  minY={miny*100:6.1f}cm  seam={seam*100:4.1f}cm  miss(mm)={miss}')
        manifest.append({'slug': slug, 'title': title, 'duration': dur, 'az': az,
                         'centre': [round(float(x), 3) for x in centre], 'radius': round(half, 3)})
        if sheet:
            n = 6
            cell = 300
            sheet_img = Image.new('RGB', (cell * n, cell * 2), 'white')
            for j in range(n):
                t = dur * j / n
                tri, col, _ = pl.triangles(t)
                sheet_img.paste(render(tri, col, az, 12, centre, half, cell), (cell * j, 0))
                sheet_img.paste(render(tri, col, az - 65, 25, centre, half, cell), (cell * j, cell))
            sheet_img.save(os.path.join(SHEETS, slug + '.png'))
    if not only:
        json.dump(manifest, open(os.path.join(ROOT, 'src', 'manifest.json'), 'w'), indent=1)
    return manifest


if __name__ == '__main__':
    main(only=set(sys.argv[1:]) or None)
