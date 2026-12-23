# The figure Calen and the site workers are built from: a stick skeleton whose joints
# a pose turns, and a clothed body lofted round it from measured cross-sections, about
# 1.8 m tall and seven and a half heads high. Every part is laid out standing at rest,
# painted there, and then bent: each cross-section turns with the joint it belongs to,
# or part way between two joints near an elbow or a knee, so limbs keep their thickness.
# Built in Blender's axes: z up, facing -y, in metres.
import math
import bpy, bmesh
from mathutils import Euler, Matrix, Vector

# Skeleton joints at rest, and the joint each one hangs from.
JOINTS = {'pelvis': (0, 0, 0.98), 'waist': (0, 0, 1.1), 'chest': (0, 0, 1.28), 'upper': (0, 0, 1.42), 'neckTop': (0, 0.012, 1.55)}
PARENT = {'waist': 'pelvis', 'chest': 'waist', 'upper': 'chest', 'neckTop': 'upper'}
for side, s in (('R', -1), ('L', 1)):
    JOINTS.update({f'shoulder{side}': (s * 0.185, 0.005, 1.425), f'elbow{side}': (s * 0.232, 0.015, 1.165), f'wrist{side}': (s * 0.246, -0.005, 0.915),
                   f'hip{side}': (s * 0.09, 0, 0.92), f'knee{side}': (s * 0.1, -0.008, 0.51), f'ankle{side}': (s * 0.104, 0.02, 0.1)})
    PARENT.update({f'shoulder{side}': 'upper', f'elbow{side}': f'shoulder{side}', f'wrist{side}': f'elbow{side}',
                   f'hip{side}': 'pelvis', f'knee{side}': f'hip{side}', f'ankle{side}': f'knee{side}'})

# ---- poses ----

# A pose turns joints by Euler angles (x, y, z) in radians, about Blender's axes as the
# parent joint carries them, and a turn at a joint swings everything that hangs from it.
# Facing -y, a positive x turn tips an upright bone forward and swings a hanging one back.

def pose_matrices(pose):
    """Each joint's posed rigid transform, by forward kinematics from the pelvis down `PARENT`.
    It carries a point riding that joint from where it sits at rest to where it sits posed."""
    G = {}
    for name in ['pelvis', *PARENT]:
        rest = Vector(JOINTS[name])
        turn = Euler(pose.get(name, (0, 0, 0)), 'XYZ').to_matrix().to_4x4()
        G[name] = G.get(PARENT.get(name), Matrix.Identity(4)) @ Matrix.Translation(rest) @ turn @ Matrix.Translation(-rest)
    return G

# How each part follows the skeleton: joints down it, each taking over from the last between two heights.
def chain(side, part):
    return {'torso': (('pelvis', 0, 0), ('waist', 1.0, 1.12), ('chest', 1.18, 1.3), ('upper', 1.32, 1.44)),
            'arm': (('upper', 0, 0), (f'shoulder{side}', 1.475, 1.4), (f'elbow{side}', 1.215, 1.115), (f'wrist{side}', 0.93, 0.9)),
            'leg': (('pelvis', 0, 0), (f'hip{side}', 0.97, 0.84), (f'knee{side}', 0.57, 0.45), (f'ankle{side}', 0.17, 0.1))}[part]

def bend(G, joints, centre):
    """The rigid transform of the cross-section centred at rest on `centre`: its joint's, or between two joints' near a bend."""
    M = G[joints[0][0]]
    for name, start, end in joints[1:]:
        t = max(0.0, min(1.0, (centre.z - start) / (end - start)))
        if t == 0: break
        if t == 1: M = G[name]; continue
        turn = M.to_quaternion().slerp(G[name].to_quaternion(), t).to_matrix().to_4x4()
        return Matrix.Translation((M @ centre).lerp(G[name] @ centre, t)) @ turn @ Matrix.Translation(-centre)
    return M

# ---- lofts ----

# A cross-section: where it sits along the part, its centre, and its half-width, front and back
# depth. Parts run down z, except the boot's foot, which runs along y with its "depth" upright.

def loft(rings, seg, along='z', square=2.2, cuts=(), sub=0, open_ends=False):
    """A bmesh skinned over `rings` of (at, cx, cy, width, front, back), smoothed by `sub` rings in between and
    cut at each of `cuts`, so paint changes on a clean line. Returns it with its rows of vertices."""
    rows = [tuple(map(float, r)) for r in rings]
    def between(a, b, c, d, t):
        f = lambda p0, p1, p2, p3: p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)))
        lo, hi = [min(x) for x in zip(b, c)], [max(x) for x in zip(b, c)]
        out = [f(*v) for v in zip(a, b, c, d)]
        out[0] = b[0] + (c[0] - b[0]) * t
        # Held near the two sections, so a cuff or hem stays crisp instead of ringing.
        return tuple(max(l - 0.004, min(h + 0.004, v)) if k else v for k, (v, l, h) in enumerate(zip(out, lo, hi)))
    full = []
    for i in range(len(rows) - 1):
        a, b, c, d = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        ts = {k / (sub + 1) for k in range(sub + 1)}
        if abs(c[0] - b[0]) > 1e-6: ts |= {t for t in ((q - b[0]) / (c[0] - b[0]) for q in cuts) if 0.02 < t < 0.98}
        full += [between(a, b, c, d, t) for t in sorted(ts)]
    full.append(rows[-1])
    bm = bmesh.new()
    verts = []
    for at, cx, cy, w, front, back in full:
        row = []
        for k in range(seg):
            # Spaced by how far the surface has turned, so every edge down the part is equally soft.
            c, s = math.cos(2 * math.pi * (k + 0.5) / seg), math.sin(2 * math.pi * (k + 0.5) / seg)
            deep = back if s > 0 else front
            th = math.atan2((abs(s) * deep) ** (1 / (2 - 2 / square)), (abs(c) * w) ** (1 / (2 - 2 / square)))
            u = math.copysign(math.cos(th) ** (2 / square), c) * w
            v = math.copysign(math.sin(th) ** (2 / square), s) * deep
            row.append(bm.verts.new((cx + u, cy + v, at) if along == 'z' else (cx + u, at, cy + v)))
        verts.append(row)
    for a, b in zip(verts, verts[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], b[k], b[j], a[j]))
    if not open_ends:
        for row in (verts[0], verts[-1]): bm.faces.new(row)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, verts

def bent(bm, verts, G, joints):
    """Bends a lofted part into the pose, each cross-section moving as one piece."""
    if G is None: return bm
    for row in verts:
        centre = sum((v.co for v in row), Vector()) / len(row)
        M = bend(G, joints, centre)
        for v in row: v.co = M @ v.co
    return bm

def painted(bm, paint):
    for f in bm.faces: f.material_index = paint(f.calc_center_median())

# ---- the clothed body ----

# (height, centre x, centre y, half-width, front, back). Loose work clothes over an average build.
TORSO = [(1.525, 0, 0.014, 0.066, 0.062, 0.064), (1.5, 0, 0.012, 0.078, 0.07, 0.074), (1.484, 0, 0.01, 0.112, 0.08, 0.086),
         (1.462, 0, 0.007, 0.162, 0.092, 0.097), (1.435, 0, 0.005, 0.186, 0.108, 0.11), (1.38, 0, 0.002, 0.188, 0.125, 0.122), (1.31, 0, 0, 0.181, 0.132, 0.122),
         (1.21, 0, 0, 0.17, 0.128, 0.112), (1.11, 0, 0, 0.162, 0.122, 0.106), (1.02, 0, 0, 0.168, 0.118, 0.116),
         (0.94, 0, 0, 0.174, 0.112, 0.128), (0.875, 0, 0.002, 0.158, 0.1, 0.12), (0.83, 0, 0.005, 0.1, 0.075, 0.09)]
VEST = [(1.492, 0, 0.01, 0.106, 0.09, 0.096), (1.47, 0, 0.007, 0.152, 0.106, 0.111), (1.437, 0, 0.005, 0.176, 0.124, 0.126), (1.38, 0, 0.002, 0.186, 0.141, 0.138),
        (1.31, 0, 0, 0.194, 0.15, 0.138), (1.21, 0, 0, 0.19, 0.148, 0.132), (1.11, 0, 0, 0.187, 0.145, 0.13), (0.99, 0, 0, 0.196, 0.142, 0.144), (0.93, 0, 0, 0.199, 0.14, 0.15)]

def arm_rings(s):
    return [(z, s * x, y, w, d, d) for z, x, y, w, d in (
        (1.468, 0.15, 0.006, 0.03, 0.04), (1.458, 0.16, 0.006, 0.046, 0.058), (1.43, 0.173, 0.005, 0.06, 0.07), (1.38, 0.187, 0.005, 0.063, 0.073),
        (1.31, 0.206, 0.008, 0.059, 0.068), (1.22, 0.224, 0.013, 0.052, 0.061), (1.165, 0.232, 0.015, 0.05, 0.057), (1.11, 0.237, 0.012, 0.052, 0.058),
        (1.03, 0.242, 0.006, 0.048, 0.054), (0.965, 0.245, 0.0, 0.044, 0.049), (0.95, 0.246, -0.002, 0.035, 0.041), (0.918, 0.246, -0.004, 0.034, 0.039), (0.914, 0.246, -0.004, 0.024, 0.029))]

def leg_rings(s):
    return [(z, s * x, y, w, f, b) for z, x, y, w, f, b in (
        (0.96, 0.084, 0.004, 0.084, 0.1, 0.112), (0.88, 0.087, 0.004, 0.09, 0.102, 0.112), (0.78, 0.091, 0.002, 0.086, 0.097, 0.1), (0.66, 0.096, -0.002, 0.077, 0.087, 0.086),
        (0.56, 0.099, -0.006, 0.071, 0.082, 0.076), (0.51, 0.1, -0.008, 0.069, 0.079, 0.074), (0.45, 0.101, -0.002, 0.067, 0.073, 0.077), (0.36, 0.102, 0.006, 0.068, 0.071, 0.081),
        (0.25, 0.103, 0.012, 0.066, 0.072, 0.074), (0.165, 0.104, 0.012, 0.07, 0.086, 0.074), (0.125, 0.104, 0.014, 0.071, 0.088, 0.072), (0.12, 0.104, 0.016, 0.052, 0.058, 0.056))]

# The boot: a shaft up inside the trouser hem, and a foot running from the heel (+y) to the toe cap, on a sole a little proud of it.
BOOT_SHAFT = [(0.165, 0, 0.02, 0.044, 0.048, 0.05), (0.13, 0, 0.02, 0.047, 0.056, 0.055), (0.07, 0, 0.018, 0.045, 0.06, 0.055)]
BOOT_FOOT = [(0.082, 0.058, 0.026, 0.028, 0.03), (0.068, 0.062, 0.038, 0.036, 0.038), (0.02, 0.066, 0.043, 0.04, 0.046), (-0.03, 0.062, 0.044, 0.036, 0.046),
             (-0.08, 0.054, 0.049, 0.028, 0.034), (-0.13, 0.05, 0.053, 0.024, 0.03), (-0.165, 0.045, 0.049, 0.022, 0.027), (-0.188, 0.034, 0.042, 0.018, 0.02), (-0.198, 0.018, 0.034, 0.01, 0.012)]

def limb(rings, joints, G, seg, paint, light=False, **kw):
    if light: rings = rings[:-2:3] + rings[-2:]
    bm, verts = loft(rings, seg, **kw)
    painted(bm, paint)
    return bent(bm, verts, G, joints)

def joined(parts):
    """One bmesh from several, keeping their paint."""
    out = bmesh.new()
    for bm in parts:
        me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free()
        out.from_mesh(me); bpy.data.meshes.remove(me)
    out.verts.index_update(); out.faces.index_update()
    return out

def clothed_body(G, paint, detail=1, cuts=()):
    """Torso, sleeves, trousers and boots posed by `G` (at rest when None), in one bmesh whose faces carry
    `paint(part, rest position)` as their material index. `detail` 0 is for figures a dozen pixels tall,
    1 for site crews and 2 for Calen. `cuts` are the heights where the paint changes."""
    light = detail == 0
    seg = (10, 6, 5) if light else (12, 10, 10) if detail == 1 else (40, 14, 12)
    sub = 1 if detail == 2 else 0
    named = lambda part: lambda c: paint(part, c)
    parts = [limb(TORSO, chain('', 'torso'), G, seg[0], named('torso'), light, square=2.35, cuts=cuts, sub=sub)]
    for side, s in (('R', -1), ('L', 1)):
        parts.append(limb(arm_rings(s), chain(side, 'arm'), G, seg[1], named('arm'), light, cuts=cuts, sub=sub))
        parts.append(limb(leg_rings(s), chain(side, 'leg'), G, seg[1], named('leg'), light, square=2.3, cuts=cuts, sub=sub))
        ankle = (None if G is None else G[f'ankle{side}'])
        x = s * 0.104
        foot = [(y, x + s * 0.012 * max(0, -y / 0.17), z, w, lo, hi) for y, z, w, lo, hi in (BOOT_FOOT[::3] if light else BOOT_FOOT)]
        sole = [(y + (0.006 if k == 0 else -0.006 if k == len(foot) - 1 else 0), cx, 0.014, w * 1.2, 0.015, 0.015) for k, (y, cx, z, w, lo, hi) in enumerate(foot)]
        boot = [loft([(z, x + cx, cy, w, f, b) for z, cx, cy, w, f, b in BOOT_SHAFT], seg[2])[0], loft(foot, seg[2], along='y', square=2.4, sub=sub)[0]]
        for bm in boot: painted(bm, named('boot'))
        if not light:
            boot.append(loft(sole, 4, along='y', square=5)[0])
            painted(boot[-1], named('sole'))
        for bm in boot:
            if ankle: bm.transform(ankle)
            parts.append(bm)
    return joined(parts)

def hand(side, detail=1):
    """A relaxed hand at rest beside the thigh, palm in: wrist, palm and half-curled fingers, with the thumb in front."""
    s = -1 if side == 'R' else 1
    x, y, _ = JOINTS[f'wrist{side}']
    seg, sub = (10, 0) if detail == 1 else (12, 1)
    palm = [(z, x - s * inn, y + cy, w, d, d) for z, inn, cy, w, d in (
        (0.94, 0, 0.0, 0.024, 0.029), (0.905, 0.0, 0.0, 0.024, 0.032), (0.87, 0.003, -0.003, 0.025, 0.042), (0.838, 0.005, -0.006, 0.024, 0.044),
        (0.806, 0.012, -0.009, 0.022, 0.041), (0.775, 0.021, -0.012, 0.02, 0.037), (0.76, 0.026, -0.013, 0.015, 0.03))]
    thumb = [(z, x - s * inn, y + cy, 0.0135, 0.0145, 0.0145) for z, inn, cy in ((0.89, 0.004, -0.03), (0.855, 0.01, -0.052), (0.82, 0.016, -0.062), (0.798, 0.018, -0.063))]
    return joined([loft(palm, seg, square=2.6, sub=sub)[0], loft(thumb, 6 if detail == 1 else 10)[0]])

# ---- the head and hard hat ----

HEAD = Vector((0, 0.012, 1.685))
# Drawn an eighth larger than life about the neck, so a face still reads at a few pixels.
HEAD_FIT = Matrix.Translation(JOINTS['neckTop']) @ Matrix.Scale(1.12, 4) @ Matrix.Translation(-Vector(JOINTS['neckTop']) - Vector((0, 0, 0.024)))
SKULL = [(1.805, 0, 0.012, 0.028, 0.034, 0.038), (1.79, 0, 0.012, 0.054, 0.066, 0.074), (1.762, 0, 0.012, 0.071, 0.088, 0.096), (1.73, 0, 0.012, 0.077, 0.1, 0.103), (1.7, 0, 0.012, 0.077, 0.099, 0.102),
         (1.668, 0, 0.01, 0.075, 0.1, 0.094), (1.636, 0, 0.004, 0.069, 0.097, 0.078), (1.606, 0, -0.008, 0.06, 0.086, 0.056), (1.585, 0, -0.028, 0.046, 0.066, 0.05), (1.572, 0, -0.045, 0.027, 0.04, 0.04)]
NECK = [(1.62, 0, 0.022, 0.054, 0.056, 0.052), (1.56, 0, 0.018, 0.053, 0.054, 0.052), (1.5, 0, 0.012, 0.06, 0.058, 0.058)]

def head(paint, detail=1):
    """The head and neck, painted by `paint(rest position)` before it is fitted: jaw, cheekbones and the back
    of the skull, and unless it is a light figure, a nose and ears."""
    seg = (8, 5) if detail == 0 else (12, 10) if detail == 1 else (24, 14)
    parts = [loft(SKULL if detail else SKULL[::3] + SKULL[-1:], seg[0], sub=1 if detail == 2 else 0)[0], loft(NECK, seg[1])[0]]
    if detail:
        nose = bmesh.new()
        v = [nose.verts.new(p) for p in ((0, -0.086, 1.708), (-0.017, -0.084, 1.66), (0.017, -0.084, 1.66), (0, -0.114, 1.667), (0, -0.088, 1.652))]
        for f in ((0, 1, 3), (0, 3, 2), (1, 4, 3), (4, 2, 3)): nose.faces.new([v[i] for i in f])
        parts.append(nose)
        for s in (-1, 1): parts.append(loft([(1.712, s * 0.079, 0.02, 0.006, 0.01, 0.012), (1.695, s * 0.082, 0.02, 0.009, 0.016, 0.018), (1.665, s * 0.08, 0.015, 0.008, 0.013, 0.013), (1.652, s * 0.077, 0.012, 0.005, 0.007, 0.007)], 6)[0])
    for bm in parts: painted(bm, paint)
    out = joined(parts)
    out.transform(HEAD_FIT)
    return out

# Heights up the shell of a hard hat from its rim, and its half-width, front and back there: steep sides, then a rounded crown.
SHELL = [(0, 0.104, 0.124, 0.132), (0.03, 0.102, 0.121, 0.129), (0.062, 0.095, 0.112, 0.12), (0.09, 0.081, 0.094, 0.102), (0.11, 0.059, 0.068, 0.075), (0.121, 0.032, 0.037, 0.041), (0.1245, 0.01, 0.012, 0.013)]
RIM = 1.742
HAT_FIT = HEAD_FIT @ Matrix.Translation((0, 0.05, RIM)) @ Matrix.Rotation(-0.07, 4, 'X') @ Matrix.Translation((0, -0.05, -RIM))

def ribbon(path, half, lift, sink=0.006):
    """A raised strip, `half` wide each side and `lift` proud, over a path that climbs the front, crosses the top and
    goes down the back: the ribs on a hat, and harness straps."""
    bm = bmesh.new()
    across = Vector((1, 0, 0))
    sections = []
    for i, p in enumerate(path):
        out = across.cross(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        sections.append([bm.verts.new(p + across * dx + out * up) for dx, up in ((-half, -sink), (-half * 0.8, lift), (half * 0.8, lift), (half, -sink))])
    for a, b in zip(sections, sections[1:]):
        for k in range(3): bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
    for row in (sections[0], sections[-1]): bm.faces.new(row)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def hard_hat(detail=1):
    """A cap-style hard hat: the shell with its raised crown ridge, a gutter all round that
    reaches out into a short peak over the brow, tipped up a touch at the front."""
    seg = (10, 14, 24)[detail]
    rows = SHELL if detail else SHELL[::2]
    shell, _ = loft([(RIM + h, 0, 0.012, w, f, b) for h, w, f, b in rows], seg, square=2.1, sub=1 if detail == 2 else 0)
    parts = [shell]
    brim = bmesh.new()
    n = seg if detail == 0 else seg + 8
    loops = []
    for reach, z in ((-0.004, 0.008), (1, 0.004), (1, -0.005), (-0.012, -0.004)) if detail else ((-0.004, 0.012), (1, 0), (-0.012, -0.004)):
        loop = []
        for k in range(n):
            th = 2 * math.pi * (k + 0.5) / n
            c, s = math.cos(th), math.sin(th)
            peak = max(0.0, -s) ** 2.5
            out = 0.012 + 0.042 * peak if reach == 1 else reach
            depth = 0.132 if s > 0 else 0.124
            loop.append(brim.verts.new(((0.104 + (0.012 + 0.012 * peak if reach == 1 else reach)) * c, 0.012 + (depth + out) * s, RIM + z - (0.012 * peak if reach == 1 else 0))))
        loops.append(loop)
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for k in range(n):
            j = (k + 1) % n
            brim.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(brim, faces=brim.faces)
    parts.append(brim)
    if detail:
        # Three ribs over the crown, the middle one tallest.
        for x, lift, w in ((0, 0.0075, 0.014), (-0.036, 0.004, 0.008), (0.036, 0.004, 0.008)):
            arch = [(h, math.sqrt(1 - (x / wd) ** 2), f, b) for h, wd, f, b in SHELL[1:-1] if abs(x) < wd * 0.93]
            path = [Vector((x, 0.012 - f * r, RIM + h)) for h, r, f, _ in arch] + [Vector((x, 0.012 + b * r, RIM + h)) for h, r, _, b in reversed(arch)]
            parts.append(ribbon(path, w, lift))
    out = joined(parts)
    out.transform(HAT_FIT)
    return out

def rider(G, joint):
    """The transform that carries a part riding `joint` from rest into the pose; identity at rest."""
    return G[joint] if G else Matrix.Identity(4)
