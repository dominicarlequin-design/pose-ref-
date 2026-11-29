"""Pack the CC0 MakeHuman base body, macro shape targets, skeleton and skin weights
into a compact binary (body.bin) + JSON (body.json) for Pose Ref.

Usage: python3 tools/pack_makehuman.py <makehuman/data dir> <out dir>
"""
import json, os, sys, struct
import numpy as np

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
KEEP_GROUPS = {"body", "helper-l-eye", "helper-r-eye"}

# ---- base mesh ----
verts, faces, cur = [], [], None
with open(os.path.join(DATA, "3dobjs/base.obj")) as f:
    for line in f:
        if line.startswith("v "):
            verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            cur = line.split()[1].strip()
        elif line.startswith("f ") and cur in KEEP_GROUPS:
            idx = [int(p.split("/")[0]) - 1 for p in line.split()[1:]]
            faces.append((idx, cur))
verts = np.array(verts, dtype=np.float64)

skel = json.load(open(os.path.join(DATA, "rigs/default.mhskel")))
wts = json.load(open(os.path.join(DATA, "rigs/default_weights.mhw")))["weights"]

used = set()
for idx, _ in faces:
    used.update(idx)
for vl in skel["joints"].values():
    used.update(vl)
used = sorted(used)
remap = {o: i for i, o in enumerate(used)}
N = len(used)

tris, eye_flag = [], np.zeros(N, np.uint8)
for idx, g in faces:
    r = [remap[i] for i in idx]
    for k in range(1, len(r) - 1):
        tris += [r[0], r[k], r[k + 1]]
    if g != "body":
        for i in r:
            eye_flag[i] = 1
# vertices only used by joints never get drawn; that's fine
base = verts[used].astype(np.float32)

# ---- targets ----
def load_target(path):
    d = np.zeros((len(verts), 3))
    with open(path) as f:
        for line in f:
            if line[0] == "#" or not line.strip():
                continue
            p = line.split()
            d[int(p[0])] = [float(p[1]), float(p[2]), float(p[3])]
    return d[used]

T = os.path.join(DATA, "targets/macrodetails")
names, arrs = [], []
for g in ("female", "male"):
    for a in ("baby", "child", "young"):
        for m in ("minmuscle", "averagemuscle", "maxmuscle"):
            for w in ("minweight", "averageweight", "maxweight"):
                names.append(f"u-{g}-{a}-{m}-{w}")
                arrs.append(load_target(f"{T}/universal-{g}-{a}-{m}-{w}.target"))
for g in ("female", "male"):
    for a in ("baby", "child", "young"):
        names.append(f"r-{g}-{a}")
        arrs.append(sum(load_target(f"{T}/{r}-{g}-{a}.target") for r in ("african", "asian", "caucasian")) / 3)
M = np.stack(arrs)  # (K, N, 3)
mx = float(np.abs(M).max())
scale = mx / 32000.0
Q = np.round(M / scale).astype(np.int16)

# ---- bones (parent-first order) ----
bones = skel["bones"]
order, seen = [], set()
def visit(n):
    if n in seen:
        return
    p = bones[n]["parent"]
    if p:
        visit(p)
    seen.add(n)
    order.append(n)
for n in bones:
    visit(n)
bidx = {n: i for i, n in enumerate(order)}
joints = {k: [remap[i] for i in v] for k, v in skel["joints"].items()}
bone_meta = [{"name": n, "parent": bidx[bones[n]["parent"]] if bones[n]["parent"] else -1,
              "head": bones[n]["head"], "tail": bones[n]["tail"]} for n in order]

# ---- skin weights: top 4 per vertex ----
W = [[] for _ in range(N)]
for bn, lst in wts.items():
    if bn not in bidx:
        continue
    for vi, w in lst:
        if vi in remap:
            W[remap[vi]].append((w, bidx[bn]))
si = np.zeros((N, 4), np.uint8 if len(order) < 256 else np.uint16)
sw = np.zeros((N, 4), np.uint8)
head_bone = bidx["head"]
for i, l in enumerate(W):
    l.sort(reverse=True)
    l = l[:4] or [(1.0, head_bone)]
    tot = sum(w for w, _ in l)
    q = [int(round(255 * w / tot)) for w, _ in l]
    q[0] += 255 - sum(q)
    for k, (w, b) in enumerate(l):
        si[i, k] = b
        sw[i, k] = q[k]

# ---- write ----
tri = np.array(tris, np.uint16 if N < 65536 else np.uint32)
parts = [("base", base), ("index", tri), ("morph", Q), ("skinIndex", si), ("skinWeight", sw), ("eye", eye_flag)]
meta = {"license": "MakeHuman assets, CC0 1.0 (makehumancommunity/makehuman)", "units": "decimeters",
        "vertexCount": N, "morphNames": names, "morphScale": scale, "bones": bone_meta, "joints": joints, "layout": []}
off = 0
blob = bytearray()
for name, arr in parts:
    while len(blob) % 4:
        blob.append(0)
    off = len(blob)
    b = np.ascontiguousarray(arr).tobytes()
    blob += b
    meta["layout"].append({"name": name, "offset": off, "bytes": len(b), "dtype": str(arr.dtype)})
import base64
json.dump({"format": "pose-ref body v1", "encoding": "base64", "data": base64.b64encode(bytes(blob)).decode()},
          open(os.path.join(OUT, "body-data.json"), "w"), separators=(",", ":"))
json.dump(meta, open(os.path.join(OUT, "body.json"), "w"), separators=(",", ":"))
print("verts", N, "tris", len(tris) // 3, "morphs", len(names), "bones", len(order), "bin MB", round(len(blob) / 1e6, 2), "max delta", round(mx, 3))

# ---- adult bust targets (sparse): female, young (adult) only ----
B = os.path.join(DATA, "targets/breast")
bnames, bidx, bdel = [], [], []
for m in ("minmuscle", "averagemuscle", "maxmuscle"):
    for w in ("minweight", "averageweight", "maxweight"):
        for c in ("mincup", "averagecup", "maxcup"):
            for fm in ("minfirmness", "averagefirmness", "maxfirmness"):
                path = f"{B}/female-young-{m}-{w}-{c}-{fm}.target"
                if not os.path.exists(path):
                    continue
                d = load_target(path)
                nz = np.nonzero(np.abs(d).sum(1) > 1e-6)[0]
                bnames.append(f"{m}-{w}-{c}-{fm}")
                bidx.append(nz.astype(np.uint16))
                bdel.append(d[nz])
for nm, path in (("buttocks-decr", "targets/buttocks/buttocks-volume-decr.target"), ("buttocks-incr", "targets/buttocks/buttocks-volume-incr.target")):
    d = load_target(os.path.join(DATA, path)); nz = np.nonzero(np.abs(d).sum(1) > 1e-6)[0]
    bnames.append(nm); bidx.append(nz.astype(np.uint16)); bdel.append(d[nz])
bmax = max(float(np.abs(x).max()) for x in bdel)
bscale = bmax / 32000.0
out = {"license": meta["license"], "scale": bscale, "names": bnames, "targets": [
    {"idx": base64.b64encode(i.tobytes()).decode(), "d": base64.b64encode(np.round(x / bscale).astype(np.int16).tobytes()).decode()} for i, x in zip(bidx, bdel)]}
json.dump(out, open(os.path.join(OUT, "breast-data.json"), "w"), separators=(",", ":"))
print("bust targets", len(bnames), "KB", round(os.path.getsize(os.path.join(OUT, "breast-data.json")) / 1e3))

# ---- face and neck sliders (sparse; left/right pairs merged) ----
FACE = {
 # key: (decr, incr) target names relative to targets/, "*" = both l- and r-
 "head-width": ("head/head-scale-horiz-decr", "head/head-scale-horiz-incr"),
 "head-length": ("head/head-scale-vert-decr", "head/head-scale-vert-incr"),
 "head-depth": ("head/head-scale-depth-decr", "head/head-scale-depth-incr"),
 "head-fat": ("head/head-fat-decr", "head/head-fat-incr"),
 "forehead-height": ("forehead/forehead-scale-vert-decr", "forehead/forehead-scale-vert-incr"),
 "forehead-slope": ("forehead/forehead-trans-backward", "forehead/forehead-trans-forward"),
 "temples": ("forehead/forehead-temple-decr", "forehead/forehead-temple-incr"),
 "eye-size": ("eyes/*-eye-scale-decr", "eyes/*-eye-scale-incr"),
 "eye-spacing": ("eyes/*-eye-trans-in", "eyes/*-eye-trans-out"),
 "eye-height": ("eyes/*-eye-trans-down", "eyes/*-eye-trans-up"),
 "eye-open": ("eyes/*-eye-height2-decr", "eyes/*-eye-height2-incr"),
 "eye-tilt": ("eyes/*-eye-corner2-down", "eyes/*-eye-corner2-up"),
 "eye-fold": ("eyes/*-eye-eyefold-down", "eyes/*-eye-eyefold-up"),
 "epicanthus": ("eyes/*-eye-epicanthus-out", "eyes/*-eye-epicanthus-in"),
 "eye-bags": ("eyes/*-eye-bag-decr", "eyes/*-eye-bag-incr"),
 "brow-height": ("eyebrows/eyebrows-trans-down", "eyebrows/eyebrows-trans-up"),
 "brow-angle": ("eyebrows/eyebrows-angle-down", "eyebrows/eyebrows-angle-up"),
 "nose-size": ("nose/nose-volume-decr", "nose/nose-volume-incr"),
 "nose-width": ("nose/nose-scale-horiz-decr", "nose/nose-scale-horiz-incr"),
 "nose-length": ("nose/nose-scale-vert-decr", "nose/nose-scale-vert-incr"),
 "nose-depth": ("nose/nose-scale-depth-decr", "nose/nose-scale-depth-incr"),
 "nose-hump": ("nose/nose-hump-decr", "nose/nose-hump-incr"),
 "nose-tip": ("nose/nose-point-down", "nose/nose-point-up"),
 "nostrils": ("nose/nose-nostrils-width-decr", "nose/nose-nostrils-width-incr"),
 "mouth-width": ("mouth/mouth-scale-horiz-decr", "mouth/mouth-scale-horiz-incr"),
 "upper-lip": ("mouth/mouth-upperlip-volume-decr", "mouth/mouth-upperlip-volume-incr"),
 "lower-lip": ("mouth/mouth-lowerlip-volume-decr", "mouth/mouth-lowerlip-volume-incr"),
 "mouth-corners": ("mouth/mouth-angles-down", "mouth/mouth-angles-up"),
 "cupids-bow": ("mouth/mouth-cupidsbow-decr", "mouth/mouth-cupidsbow-incr"),
 "mouth-height": ("mouth/mouth-trans-down", "mouth/mouth-trans-up"),
 "jaw-width": ("chin/chin-bones-decr", "chin/chin-bones-incr"),
 "chin-width": ("chin/chin-width-decr", "chin/chin-width-incr"),
 "chin-height": ("chin/chin-height-decr", "chin/chin-height-incr"),
 "chin-forward": ("chin/chin-prominent-decr", "chin/chin-prominent-incr"),
 "jaw-forward": ("chin/chin-prognathism-decr", "chin/chin-prognathism-incr"),
 "chin-cleft": ("chin/chin-cleft-decr", "chin/chin-cleft-incr"),
 "cheekbones": ("cheek/*-cheek-bones-decr", "cheek/*-cheek-bones-incr"),
 "cheek-fullness": ("cheek/*-cheek-volume-decr", "cheek/*-cheek-volume-incr"),
 "cheek-hollows": ("cheek/*-cheek-inner-decr", "cheek/*-cheek-inner-incr"),
 "cheek-height": ("cheek/*-cheek-trans-down", "cheek/*-cheek-trans-up"),
 "ear-size": ("ears/*-ear-scale-decr", "ears/*-ear-scale-incr"),
 "ear-out": ("ears/*-ear-wing-decr", "ears/*-ear-wing-incr"),
 "ear-angle": ("ears/*-ear-rot-backward", "ears/*-ear-rot-forward"),
 "ear-lobes": ("ears/*-ear-lobe-decr", "ears/*-ear-lobe-incr"),
 "neck-width": ("neck/neck-scale-horiz-decr", "neck/neck-scale-horiz-incr"),
 "neck-length": ("neck/neck-scale-vert-decr", "neck/neck-scale-vert-incr"),
 "double-chin": ("neck/neck-double-decr", "neck/neck-double-incr"),
}
for shape in ("oval", "round", "square", "rectangular", "triangular", "invertedtriangular", "diamond"):
    FACE["shape-" + shape] = (None, "head/head-" + shape)
T = os.path.join(DATA, "targets")
def tgt(rel):
    if rel is None: return None
    if "*" in rel:
        return load_target(os.path.join(T, rel.replace("*", "l") + ".target")) + load_target(os.path.join(T, rel.replace("*", "r") + ".target"))
    return load_target(os.path.join(T, rel + ".target"))
fnames, fd = [], []
for key, (dn, up) in FACE.items():
    for suffix, rel in (("-", dn), ("+", up)):
        d = tgt(rel)
        if d is None: continue
        fnames.append(key + suffix); fd.append(d)
fsc = max(float(np.abs(x).max()) for x in fd) / 32000.0
ftargets = []
for d in fd:
    nz = np.nonzero(np.abs(d).sum(1) > 1e-6)[0]
    ftargets.append({"idx": base64.b64encode(nz.astype(np.uint16).tobytes()).decode(), "d": base64.b64encode(np.round(d[nz] / fsc).astype(np.int16).tobytes()).decode()})
json.dump({"license": meta["license"], "scale": fsc, "names": fnames, "targets": ftargets}, open(os.path.join(OUT, "face-data.json"), "w"), separators=(",", ":"))
print("face targets", len(fnames), "KB", round(os.path.getsize(os.path.join(OUT, "face-data.json")) / 1e3))
