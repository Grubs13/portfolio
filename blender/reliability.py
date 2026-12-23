# Putting a channel head back on, about 0.9 units per metre, framed like the site
# photo of the exchangers under the pipe rack. The shell flange is bare and turned to
# the camera, and Calen (the `cast` in sceneModel.ts) kneels at the anchor beside it
# with his flashlight along the gasket seat. The channel head hangs from the monorail's
# chain fall in front, swung round so its own flange face shows while the crew steady it
# and wipe the seat down. Insulated shells with gored heads, mitred lines up to the rack
# and grey-green columns stand behind; hoses cross the gravel in front.
import math
from mathutils import Vector
S = 0.9
YAW = -1.62
# People and their clutter at the character's scale.
SET_SCALE = 1.6

# The bay: u runs back along the shells from the open flange face, w across them toward the right of the picture.
F = Vector((-0.26, 0, -0.97)).normalized()
N = Vector((-F.z, 0, F.x))
FACE = Vector((-2.25, 1.62, -0.25))
R, T_FLANGE, LENGTH = 1.0, 0.17, 6.2
def W(u, y, w): return Vector((FACE.x, y, FACE.z)) + F * u + N * w
def xz(u, w): return (W(u, 0, w).x, W(u, 0, w).z)

# Where the channel head hangs, and the way its open face looks.
HANG_U = -3.7
LOOK = Vector((0.5, 0, 0.87)).normalized()

def pad(K, paint, u0, w0, u1, w1, y):
    """Ground cover laid square to the bay."""
    c = W((u0 + u1) / 2, y - 0.02, (w0 + w1) / 2)
    K.box(paint, tuple(c), (u1 - u0, 0.04, w1 - w0), yaw_of(F))
    pts = [W(u, 0, w) for u in (u0, u1) for w in (w0, w1)]
    K.site.cover(Vector((min(p.x for p in pts), 0, min(p.z for p in pts))), Vector((max(p.x for p in pts), y, max(p.z for p in pts))), paint)

def insulated_shell(K, u, w, r, length, y, riser):
    """A closed neighbour: a jacketed shell on concrete piers, gored heads both ends, and a mitred line
    off its near end that dips, turns and climbs to the rack at `riser`."""
    a, b = W(u, y, w), W(u + length, y, w)
    K.rod('jacket', a, b, r, 28)
    for k in range(1, round(length / 0.8)):
        q = a.lerp(b, k / round(length / 0.8))
        K.rod('jacketBand', q - F * 0.018, q + F * 0.018, r + 0.012, 28)
    gored_head(K, a, -F, r, r * 0.55)
    gored_head(K, b, F, r, r * 0.55)
    for f in (0.2, 0.8):
        q = a.lerp(b, f)
        h = y - r * 0.6
        K.box('concrete', (q.x, h / 2, q.z), (0.6, h, r * 1.7), yaw_of(F), 0.03)
        K.box('steelDark', (q.x, h + 0.06, q.z), (0.42, 0.14, r * 1.6), yaw_of(F))
    s = r * 0.26
    mitred(K, [W(u + 1.0, y + r * 0.9, w), W(u + 1.0, riser, w), W(u + 6.5, riser, w)], s)
    mitred(K, [W(u + 2.6, y - r * 0.8, w), W(u + 2.6, 0.42, w), W(u + 2.6, 0.42, w + r * 1.45), W(u + 2.6, riser - 0.9, w + r * 1.45), W(u + 7.0, riser - 0.9, w + r * 1.45)], s * 0.8)
    K.foot(min(a.x, b.x) - r, min(a.z, b.z) - r, max(a.x, b.x) + r, max(a.z, b.z) + r, y + r)

def layout(K):
    rnd = K.rnd
    K.cyl('fieldGreen', (0, -0.02, 0), 74.6, 0.04, 48)
    K.site.cover(Vector((-74, 0, -74)), Vector((74, 0.02, 74)), 'fieldGreen')
    K.ground('gravel', -46, -44, 44, 42)
    K.ground('road', -46, 20, 44, 24, 0.06)
    K.fence([(-46, -44), (44, -44), (44, 42), (-46, 42), (-46, -44)], 0.9)
    pad(K, 'concrete', -0.3, -10.2, 9.0, 5.6, 0.06)

    # The open exchanger, its insulated neighbours, and one more down the row with its bundle out.
    shell_exchanger(K, FACE, F, LENGTH, R, T_FLANGE, 'open')
    insulated_shell(K, 0.9, -3.5, 1.02, 5.4, 1.9, 5.7)
    insulated_shell(K, 2.0, -6.4, 1.02, 5.0, 1.9, 5.7)
    insulated_shell(K, 1.7, 3.7, 0.95, 4.8, 1.75, 5.7)
    far = W(0, FACE.y, -11.0)
    shell_exchanger(K, far, F, LENGTH, R, T_FLANGE, 'open')
    rb = R * 0.62
    bundle_extractor(K, W(-9.0, 0, -11.0), W(-1.6, 0, -11.0), 0.8, rb * 1.6)
    channel_head(K, W(-3.0, R + 0.32, -14.6), -F, R, T_FLANGE)
    pulled_bundle(K, W(-8.4, 0.8 + rb, -11.0), W(-2.2, 0.8 + rb, -11.0), rb)

    # The monorail: goalposts straddling the shell, the beam running out past the flange.
    for u in (2.1, 5.6):
        for w in (-1.75, 1.75): h_column(K, W(u, 0, w), 5.9, 0.36, yaw_of(F))
        i_beam(K, W(u, 5.7, -2.1), W(u, 5.7, 2.1), 0.4)
        for e in (-1, 1): K.beam('columnGreen', W(u, 4.6, e * 1.75), W(u, 5.5, e * 0.8), 0.14)
    i_beam(K, W(-5.0, 5.3, 0), W(6.2, 5.3, 0), 0.4, 'safetyYellow')

    # The channel head on its chain fall.
    hang = W(HANG_U, 0, 0)
    hook = chain_fall(K, W(HANG_U, 5.0, 0), 3.55, -N)
    length = T_FLANGE * 3 + R * 1.1
    lugs = channel_head(K, Vector((hang.x, 1.72, hang.z)) + LOOK * length * 0.5, -LOOK, R, T_FLANGE, cribbed=False)
    slings(K, hook, lugs, 'tankOrange')
    hand = hang - Vector((LOOK.z, 0, -LOOK.x)) * 2.35 + LOOK * 1.3 + UP * 1.75
    K.rod('hoseGreen', lugs[0], hand, 0.022, 4)

    # Lines crossing overhead: the rack behind with its big insulated headers, and a rust-brown line along it.
    K.pipe_rack(xz(9.2, -22), xz(9.2, 20), width=3.4, tiers=(4.6, 5.8), bent=5.4, seed=21)
    for w0, y, r in ((7.6, 6.9, 0.62), (9.2, 7.1, 0.8), (10.9, 6.8, 0.5)):
        mitred(K, [W(w0, y, -22), W(w0, y, 20)], r)
    mitred(K, [W(7.4, 5.2, -9), W(7.4, 5.2, -4.9), W(7.4, 2.6, -4.9), W(4.0, 2.6, -4.9)], 0.2, 'rustLight', 'rustDark')
    gate_valve(K, W(5.4, 2.6, -4.9), F, 0.17)
    gate_valve(K, W(3.1, 0.44, -2.02), F, 0.16, UP, 'steelDark')
    for w in (-8.2, 6.4):
        h_column(K, W(1.0, 0, w), 6.0, 0.4, yaw_of(F))
        i_beam(K, W(1.0, 5.8, w), W(7.4, 5.8, w), 0.36)

    # The gravel in front: the sump, junction box, and the job's own laydown.
    x, z = xz(-5.6, -5.4)
    culvert_sump(K, x, z, 0.85, 1.6)
    junction_box(K, W(-1.6, 0, 6.8), -F)
    stud_rack(K, W(-1.7, 0, -2.8), yaw_of(N) + 0.25)
    x, z = xz(-3.4, 3.2)
    gasket_pack(K, (x, 0.05, z), yaw_of(F) + 0.25, R * 0.8)
    for u, w in ((-7.2, 3.6), (-8.4, -1.6), (-1.0, -4.7), (-4.6, 5.2)): delineator(K, *xz(u, w))
    # Calen's own patch: nothing is dropped where he kneels or between him and the camera.
    K.foot(-1.2, -1.2, 1.2, 1.2, 3.0)
    K.foot(0, 0, 4.5, 4.5, 0.5)
    # The gravel in front stays open, so the crew reads against it.
    K.foot(-7, 5.6, 6, 13, 0.3)

    # Past the rack: the grey column with its yellow caged ladder, the rusted orange one beside it, and steel.
    K.vessel(*xz(17, -6.5), 1.9, 21, 'casing', platforms=(0.3, 0.55, 0.8, 0.98), davit=True)
    K.vessel(*xz(16, -12.5), 1.7, 17, 'columnOrange', platforms=(0.35, 0.7, 0.98))
    K.vessel(*xz(18, 3), 1.5, 15, platforms=(0.4, 0.75, 0.98))
    x, z = xz(17, 11)
    K.structure(x - 4, z - 4, x + 4, z + 4, (4.0, 8.0, 12.0))
    K.pipe_rack(xz(24, -26), xz(24, 24), width=5.0, tiers=(4.4, 5.6, 6.8), bent=5.4, seed=22, fans=3)
    K.pumps(*xz(13.5, -20), 6, 2.2)
    scaffold(K, W(10.8, 0, -17), yaw_of(N), 3, 1.4, 2, [1, 2])

    # The turnaround camp on the near side, for the wide screens.
    hydraulic_crane(K, W(-7.0, 0, -22), yaw_of(N), W(-5.0, 8.5, -11.5), 4.6, 0.95)
    for u, w in ((-10, -9), (-3, 13)): light_tower(K, *xz(u, w))
    for k, paint in enumerate(('canBlue', 'canRed', 'canGreen', 'stackGrey')):
        x, z = xz(-23, -14 + k * 6.6)
        K.box(paint, (x, 1.3, z), (6.0, 2.6, 2.4), yaw_of(N), 0.05)
        K.foot(x - 3.5, z - 2.5, x + 3.5, z + 2.5, 2.6)
    x, z = xz(-12, 17)
    K.sprung_dome(x, z, 7.0, 2.4, yaw_of(N), 'tube')
    for i in range(6):
        K.building(-30 + i * 6.5, 26, -25 + i * 6.5, 29, 2.4, 'tube', 'flat', doors=1, windows=2, louvres=0, vents=1)
    for i in range(8):
        K.box(rnd.choice(['carSilver', 'tube', 'carBlue', 'carRed', 'black']), (12 + i * 3.2, 0.8, 31), (1.6, 1.0, 3.6), 0, 0.08)

def dress(P, site, rnd):
    stats = {'people': 0, 'clutter': 0}
    hang = W(HANG_U, 0, 0)
    across = Vector((LOOK.z, 0, -LOOK.x))
    # The head crew: one each side with hands on the flange, one kneeling to wipe its seat, one on the
    # chain fall, one on a tag line, and the lead watching from clear of the load.
    for p, look, vest, pose in ((hang - across * 1.62 - LOOK * 0.1, across, 'hiVis', 'carry'),
                                (hang - across * 2.9 + LOOK * 1.5, across - LOOK * 0.4, 'tankOrange', 'carry'),
                                (hang + LOOK * 1.15 + across * 1.75, -across - LOOK * 0.2, 'tankOrange', 'kneel'),
                                (W(-1.2, 0, -2.3), -F * 0.8 + N, 'hiVis', 'point'),
                                (W(-7.6, 0, 1.6), F - N * 0.3, 'hiVis', 'stand')):
        site.claim(p.x, p.z, 0.35 * SET_SCALE)
        person(P, p.x, 0, p.z, math.atan2(look.x, look.z), vest, pose, rnd)
        stats['people'] += 1
    for u, w, n, spread in ((-9, -15, 4, 2.5), (-17, 3, 4, 3), (13, 8, 3, 3), (-3, 16, 4, 3)):
        stats['people'] += crew(P, site, *xz(u, w), n, spread, rnd)
    for u, w, n, spread in ((-7, -14, 5, 3), (3, 13, 6, 4), (-17, 8, 8, 5), (-16, -4, 6, 4)):
        stats['clutter'] += clutter(P, site, *xz(u, w), n, spread, rnd)
    for u0, w0, u1, w1, paint in ((-5.8, -4.5, 1.2, -1.9, 'hoseGreen'), (-7.0, -5.0, -2.0, 5.6, 'safetyYellow')):
        hose(P, *xz(u0, w0), *xz(u1, w1), rnd, paint, 0.05)
    for _ in range(40):
        stain(P, site, rnd.uniform(-30, 30), rnd.uniform(-25, 25), rnd.uniform(0.3, 1.2), rnd, rnd.choice(['roadEdge', 'gravelDark', 'ballast']))
    stats['stones'] = stones(P, site, 2600, rnd)
    stats.update(dress_ground(P, site, rnd, tufts=1400, flowers=160, bushes=40, skids=8))
    stats['deckCrew'] = dress_decks(P, site, rnd, 10)
    return stats
