# Calen in turnaround PPE, after the reference photos: white hard hat with a teal
# strap and a Pelican headlamp over a navy toque, thick black frames, stubble,
# navy FR henley with the tan undershirt at the collar and hi-vis stripes down to a
# waist band, a chest harness carrying a radio and a gas detector, a name tag,
# navy cargo pants with hi-vis shin bands and tan work boots.
#
# He is built like the site workers in `detail.py`, from the same clothed body, head,
# hands and hard hat in `figure.py`, more finely divided and with his own clothing
# painted on by region. His gear rides the joints of the skeleton. No rig: each pose
# in `POSES` turns joints, the body and parts are built once per pose, and each
# pose's meshes are exported under an empty named `pose_<name>`, which the site
# shows one at a time. Built in Blender's axes: z up, facing -y. Run inside
# Blender with DIR set to this folder:
#   exec(open(f'{DIR}/character.py').read(), {'DIR': DIR})
import io, contextlib, math, os
import bpy, bmesh
from mathutils import Matrix, Vector

exec(open(f'{DIR}/figure.py').read(), globals())

COLORS = {
    'navy': 0x26325a, 'navyDark': 0x1d2747, 'hiVis': 0xd4f03a, 'reflective': 0xc5ccd6, 'skin': 0xe3b48d,
    'skinShade': 0xc99a76, 'stubble': 0xbf9373, 'hair': 0x4a3324, 'hardHat': 0xf2f1ea, 'headband': 0x56736e,
    'black': 0x17191f, 'lens': 0x9db9dc, 'undershirt': 0xcdbb9c, 'boots': 0xa97c4e, 'bootsDark': 0x7d5a39,
    'sole': 0x4a3a2c, 'lamp': 0xfff2c2, 'detectorLed': 0x5cff7a, 'steelDark': 0x30364a, 'tankRed': 0xc84a3a,
    'pipeBlue': 0x4a7fd0, 'tube': 0xe0e2e8, 'toque': 0x2b3f63, 'lip': 0xb97a66, 'eye': 0x3d5a80,
}

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def material(paint):
    name = f'calen_{paint}'
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    lin = [srgb_to_linear(((COLORS[paint] >> s) & 255) / 255) for s in (16, 8, 0)]
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*lin, 1)
    bsdf.inputs['Roughness'].default_value = 1
    m.diffuse_color = (*lin, 1)
    return m

def mesh_object(name, bm, collection, paints, smooth=True):
    """An object from a bmesh whose faces carry `material_index` into `paints`."""
    me = bpy.data.meshes.new(name)
    for f in bm.faces: f.smooth = smooth
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    for p in paints: ob.data.materials.append(material(p))
    return ob

# ---- body ----

BODY_PAINTS = ['navy', 'hiVis', 'reflective', 'boots', 'sole', 'navyDark', 'undershirt']
WAIST, CUFF, SHIN = (1.055, 1.125), (1.09, 1.15), (0.29, 0.36)

def banded(z, band):
    """A hi-vis band with a reflective centre, or None off it."""
    lo, hi = band
    edge = (hi - lo) * 0.3
    return None if not lo < z < hi else 'reflective' if lo + edge < z < hi - edge else 'hiVis'

def body_paint(part, c):
    """Which clothing covers a point of a body part at rest, as an index into `BODY_PAINTS`."""
    paint = 'navy'
    if part == 'boot': paint = 'boots'
    elif part == 'sole': paint = 'sole'
    elif part == 'arm': paint = banded(c.z, CUFF) or 'navy'
    elif part == 'leg': paint = banded(c.z, SHIN) or 'navyDark'
    else:
        paint = banded(c.z, WAIST) or ('navyDark' if c.z < 0.93 else 'navy')
    return BODY_PAINTS.index(paint)

# ---- poses ----

# Joint turns in `figure.py`'s format. `stand` sets his height.
POSES = {
    'stand': {'hipR': (0.03, 0.03, -0.16), 'hipL': (-0.1, -0.045, 0.24), 'kneeL': (0.14, 0, 0), 'ankleL': (-0.04, 0, 0),
              'shoulderR': (0.04, 0.1, 0), 'elbowR': (-0.28, 0, 0), 'shoulderL': (-0.02, -0.12, 0), 'elbowL': (-0.4, 0, 0)},
    # Kneeling on his right knee with the toes tucked, leaning in to a flange face: a
    # flashlight raised in his left hand, the right hand reaching forward palm out, the head down.
    'inspect': {
        'pelvis': (0.6, 0, 0), 'neckTop': (-0.15, 0, 0),
        'hipR': (-0.55, 0, 0.05), 'kneeR': (1.75, 0, 0), 'ankleR': (-0.2, 0, 0),
        'hipL': (-2.3, 0, -0.12), 'kneeL': (1.7, 0, 0),
        'shoulderL': (-1.95, 0, -0.3), 'elbowL': (-0.35, 0, 0), 'wristL': (0.15, 0, 0),
        'shoulderR': (-1.75, 0, 0.2), 'elbowR': (-0.1, 0, 0), 'wristR': (1.2, 0, 0),
    },
    # Seated at a desk: hips and knees at right angles, forearms forward to a keyboard and mouse.
    'sit': {
        'hipR': (-1.55, 0, 0.06), 'kneeR': (1.55, 0, 0), 'hipL': (-1.55, 0, -0.06), 'kneeL': (1.55, 0, 0),
        'shoulderR': (-0.5, 0, 0.12), 'elbowR': (-0.94, 0, 0), 'wristR': (0, 0, 1.3), 'shoulderL': (-0.5, 0, -0.12), 'elbowL': (-0.94, 0, 0), 'wristL': (0, 0, -1.3),
        'neckTop': (0.05, 0, 0),
    },
}

# ---- body ----

def chest(x, z, back=False):
    """How far the front (or back) of the torso stands out at `x` and `z`."""
    rows = TORSO[::-1]
    for (z0, _, _, *a), (z1, _, _, *b) in zip(rows, rows[1:]):
        if z <= z1:
            w, f, k = (p + (q - p) * (z - z0) / (z1 - z0) for p, q in zip(a, b))
            out = (k if back else f) * max(0.0, 1 - (abs(x) / w) ** 2.35) ** (1 / 2.35)
            return out if back else -out

def over_shoulder(lean, bottom, top, crest):
    """A path up the chest, over the shoulder and down the back, `lean(z)` out from the middle."""
    heights = [z for z in (1.1, 1.16, 1.22, 1.28, 1.34, 1.39, 1.425, 1.45, 1.47) if bottom <= z <= top]
    front, back = ([Vector((lean(z), chest(lean(z), z, side), z)) for z in heights] for side in (False, True))
    return front + [Vector((lean(crest), y, crest + rise)) for y, rise in ((-0.045, 0), (0.01, 0.006), (0.06, 0))] + back[::-1]

def body(collection, G=None):
    """The clothed body, with the henley's hi-vis stripes laid over each shoulder from the waist band."""
    edges = [lo + (hi - lo) * t for lo, hi in (WAIST, CUFF, SHIN) for t in (0, 0.3, 0.7, 1)]
    parts = [clothed_body(G, body_paint, 2, edges)]
    for s in (-1, 1):
        path = over_shoulder(lambda z: s * (0.09 - 0.012 * max(0.0, (z - 1.38) / 0.1)), 1.1, 1.47, 1.484)
        for paint, half, lift in (('hiVis', 0.027, 0.004), ('reflective', 0.011, 0.0065)):
            stripe = ribbon(path, half, lift)
            stripe.verts.ensure_lookup_table()
            painted(stripe, lambda c: BODY_PAINTS.index(paint))
            parts.append(bent(stripe, [stripe.verts[i:i + 4] for i in range(0, len(stripe.verts), 4)], G, chain('', 'torso')))
    return mesh_object('calen_body', joined(parts), collection, BODY_PAINTS, smooth=False)

# ---- head ----

HEAD_PAINTS = ['skin', 'stubble', 'hair', 'undershirt']

def head_paint(c):
    if c.z < 1.55: return HEAD_PAINTS.index('undershirt')
    if c.z > 1.6 and c.y > 0.045: return HEAD_PAINTS.index('hair')
    return HEAD_PAINTS.index('stubble' if c.z < 1.634 and c.y < 0.02 and abs(c.x) < 0.07 and (c.y < -0.03 or c.z > 1.6) else 'skin')

def shell_at(h):
    """The hard hat's half-width, front and back depth `h` above its rim."""
    for (h0, *a), (h1, *b) in zip(SHELL, SHELL[1:]):
        if h <= h1: return [p + (q - p) * (h - h0) / (h1 - h0) for p, q in zip(a, b)]

def hat_strap():
    """The headlamp's teal strap: high under the lamp in front, falling to the rim at the back."""
    bm, n = bmesh.new(), 28
    rows = []
    for up in (-0.012, 0.012):
        for lift in (0.001, 0.005):
            row = []
            for k in range(n):
                c, s = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
                h = 0.048 - 0.03 * s + up
                w, f, b = shell_at(max(0, h))
                row.append(bm.verts.new(((w + lift) * c, 0.012 + ((b if s > 0 else f) + lift) * s, RIM + h)))
            rows.append(row)
    for a, b in ((0, 1), (1, 3), (3, 2)):
        for k in range(n): bm.faces.new((rows[a][k], rows[a][(k + 1) % n], rows[b][(k + 1) % n], rows[b][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def head_parts(collection, hat=True):
    """His head: stubble along the jaw, brown hair at the back and sides, thick black frames, a navy toque edge
    and the white hard hat with its teal strap and headlamp. Without the hat, at his desk, his hair shows instead."""
    made = [mesh_object('calen_head', head(head_paint, 2), collection, HEAD_PAINTS, smooth=False)]

    def add(name, paint, bm, fit=HEAD_FIT):
        bm.transform(fit)
        made.append(mesh_object(name, bm, collection, [paint], smooth=False))
    def box(name, paint, c, size, fit=HEAD_FIT, tilt=0.0):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
        bmesh.ops.transform(b, matrix=Matrix.Translation(c) @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Diagonal((*size, 1)), verts=b.verts)
        add(name, paint, b, fit)

    # Thick black square frames with light lenses.
    for s in (-1, 1):
        box('frame', 'black', (s * 0.036, -0.092, 1.7), (0.061, 0.014, 0.046))
        box('lens', 'lens', (s * 0.036, -0.1, 1.7), (0.045, 0.004, 0.032))
        box('temple', 'black', (s * 0.08, -0.036, 1.708), (0.006, 0.11, 0.009))
    box('bridge', 'black', (0, -0.094, 1.708), (0.02, 0.01, 0.01))
    box('lip', 'lip', (0, -0.09, 1.625), (0.036, 0.008, 0.008))
    # Hair a finger deep over the skull: round the back and sides, and over the crown when his hat is off.
    hair, _ = loft([(z, x, y, w + 0.009, f + 0.007, b + 0.012) for z, x, y, w, f, b in SKULL[:7]], 24, sub=1)
    bald = [f for f in hair.faces if (c := f.calc_center_median()) and (c.z < 1.632 or (c.z < 1.752 and c.y < 0.03 and not (abs(c.x) > 0.06 and c.y > -0.028 and c.z > 1.69)))]
    bmesh.ops.delete(hair, geom=bald, context='FACES')
    if not hat:
        hair.transform(Matrix.Translation((0, 0, 0.008)))
        add('hair', 'hair', hair)
        return made
    add('hair', 'hair', hair)
    add('toque', 'toque', loft([(1.752, 0, 0.012, 0.09, 0.112, 0.114), (1.738, 0, 0.012, 0.09, 0.113, 0.114), (1.726, 0, 0.012, 0.084, 0.106, 0.108)], 20)[0])
    made.append(mesh_object('hat', hard_hat(2), collection, ['hardHat'], smooth=False))
    add('strap', 'headband', hat_strap(), HAT_FIT)
    box('lamp', 'black', (0, -0.112, RIM + 0.078), (0.058, 0.03, 0.044), HAT_FIT, -0.3)
    box('lampLens', 'lamp', (0, -0.129, RIM + 0.074), (0.032, 0.006, 0.026), HAT_FIT, -0.3)
    return made

# ---- hands and gear ----

def hand_parts(collection, side):
    """A relaxed hand, and his watch on the left wrist."""
    made = [mesh_object(f'calen_hand{side}', hand(side, 2), collection, ['skin'], smooth=False)]
    if side == 'L':
        x, y, _ = JOINTS['wristL']
        made.append(mesh_object('calen_watch', loft([(0.936, x, y, 0.031, 0.036, 0.036), (0.918, x, y, 0.031, 0.036, 0.036)], 14)[0], collection, ['reflective'], smooth=False))
    return [(f'wrist{side}', ob) for ob in made]

def flashlight(collection):
    """A black flashlight gripped in the left fist, its body along the hand and the lens past the fingertips."""
    x, y, _ = JOINTS['wristL']
    x, y = x - 0.034, y - 0.014
    made = []
    for name, paint, r1, r2, z0, z1 in (('flashlight', 'black', 0.016, 0.016, 0.7, 0.87), ('bezel', 'black', 0.025, 0.017, 0.655, 0.7), ('flashlightLens', 'lamp', 0.021, 0.021, 0.65, 0.656)):
        made.append(('wristL', mesh_object(name, loft([(z0, x, y, r1, r1, r1), (z1, x, y, r2, r2, r2)], 12, square=2)[0], collection, [paint], smooth=False)))
    return made

def gear(collection):
    """Chest harness with radio and gas detector, name tag, crest, henley buttons, cargo pockets and the hip radio."""
    made = []
    def add(name, paint, bm, joint):
        made.append((joint, mesh_object(name, bm, collection, [paint], smooth=False)))
    def box(name, paint, c, size, joint='chest', turn=0.0):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
        bmesh.ops.transform(b, matrix=Matrix.Translation(c) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Diagonal((*size, 1)), verts=b.verts)
        add(name, paint, b, joint)
    for s in (-1, 1):
        # Straps up the front beside the stripes, over the shoulder and down the back.
        lean = lambda z: s * (0.138 - 0.03 * max(0.0, (z - 1.3) / 0.17))
        path = over_shoulder(lean, 1.1, 1.45, 1.474)
        add('strap', 'black', ribbon(path, 0.019, 0.008), 'chest')
        # A cargo pocket on the outside of each thigh.
        flap = [(0.79, s * 0.176, 0.002, 0.012, 0.055, 0.055), (0.745, s * 0.183, 0.002, 0.014, 0.057, 0.057), (0.64, s * 0.178, 0.0, 0.014, 0.053, 0.053), (0.625, s * 0.172, 0.0, 0.008, 0.045, 0.045)]
        add('pocket', 'navyDark', loft(flap, 10, square=5)[0], 'hipR' if s < 0 else 'hipL')
    # The henley hangs loose past the belt.
    hem, rows = loft([(1.045, 0, 0, 0.169, 0.124, 0.115), (0.97, 0, 0, 0.185, 0.132, 0.137), (0.9, 0, 0, 0.187, 0.13, 0.142)], 28, square=2.35, open_ends=True)
    add('hem', 'navy', hem, 'pelvis')
    front = lambda x, z, off: (x, chest(x, z) - off, z)
    box('radio', 'black', front(-0.125, 1.4, 0.02), (0.05, 0.034, 0.085), turn=-0.45)
    box('antenna', 'steelDark', front(-0.14, 1.465, 0.012), (0.01, 0.01, 0.06))
    box('detector', 'black', front(0.132, 1.27, 0.022), (0.052, 0.036, 0.11), turn=0.55)
    box('screen', 'lens', front(0.142, 1.275, 0.04), (0.032, 0.006, 0.03), turn=0.55)
    box('button', 'tankRed', front(0.142, 1.235, 0.04), (0.026, 0.006, 0.02), turn=0.55)
    box('led', 'detectorLed', front(0.142, 1.312, 0.04), (0.022, 0.006, 0.01), turn=0.55)
    box('nameTag', 'tube', front(-0.062, 1.36, 0.003), (0.062, 0.006, 0.026), turn=-0.12)
    box('crest', 'pipeBlue', front(0.058, 1.365, 0.003), (0.042, 0.006, 0.03), turn=0.12)
    box('hipRadio', 'black', (-0.198, -0.03, 0.985), (0.036, 0.055, 0.105), 'pelvis')
    box('hipRadioFace', 'pipeBlue', (-0.218, -0.03, 0.985), (0.006, 0.04, 0.07), 'pelvis')
    for z in (1.44, 1.41, 1.38): box('button', 'hair', front(0, z, 0.002), (0.011, 0.006, 0.011))
    return made

def lowest(obs):
    return min((ob.matrix_world @ v.co).z for ob in obs for v in ob.data.vertices)

def posed(col, name):
    """Calen in pose `name`, under an empty `pose_<name>`. Each part is built at rest and carried
    by its joint's posed transform, and the pose is set on the ground where the standing pose stands."""
    pose = POSES[name]
    G = pose_matrices(pose) if pose else None
    riders = [*(('neckTop', ob) for ob in head_parts(col, hat=name != 'sit')), *hand_parts(col, 'R'), *hand_parts(col, 'L'), *gear(col)]
    if name == 'inspect': riders += flashlight(col)
    for joint, ob in riders: ob.data.transform(rider(G, joint))
    obs = [body(col, G), *(ob for _, ob in riders)]
    root = bpy.data.objects.new(f'pose_{name}', None)
    col.objects.link(root)
    for ob in obs: ob.parent = root
    return root, obs

def run(DIR):
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions):
        for x in list(coll): coll.remove(x)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    col = bpy.data.collections.new('calen'); bpy.context.scene.collection.children.link(col)
    obs = []
    ground = None
    for name in POSES:
        _, made = posed(col, name)
        low = lowest(made)
        if ground is None: ground = low
        for ob in made: ob.data.transform(Matrix.Translation((0, 0, ground - low)))
        obs += made
    os.makedirs(f'{DIR}/out', exist_ok=True)
    path = f'{DIR}/out/calen.glb'
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.objects: ob.select_set(True)
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_normals=False,
                                  export_texcoords=False, export_tangents=False, export_vertex_color='NONE',
                                  export_animations=False, export_apply=True, export_cameras=False, export_lights=False, export_yup=True)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    return {'objects': len(obs), 'tris': tris, 'bytes': os.path.getsize(path)}

result = run(DIR)
