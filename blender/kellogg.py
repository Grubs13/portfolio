# The Carseland Kellogg primary reformer, massed after the plant's CAD model and
# finished after the site photos. Everything is in metres in the unit's own frame:
# X runs along the gable end, Y is up and Z comes out of the gable toward the
# viewer, so the box runs back along -Z behind it. From the scenes' camera at yaw 0
# the gable end faces front-left and the long burner wall front-right, with the
# convection section and the stack stepping away to the left. Needs plantkit.py.
import math
from mathutils import Matrix, Vector

# The box: width across the gable, length, and its levels.
WIDTH, LENGTH = 20.0, 30.0
FLOOR, WALK1, WALK2, SHED, EAVE, RIDGE = 1.3, 6.6, 12.6, 13.7, 17.4, 21.4
WALK = 1.9

class Frame:
    """Places metre-scale parts of a unit into the scene: `s` units per metre, turned by `yaw` about `(ox, oz)`."""
    def __init__(self, K, ox, oz, yaw, s):
        self.K, self.s, self.yaw = K, s, yaw
        self.M = Matrix.Translation((ox, 0, oz)) @ Matrix.Rotation(yaw, 4, 'Y') @ Matrix.Diagonal((s, s, s, 1))

    def at(self, x, y, z): return self.M @ Vector((x, y, z))

    def slab(self, paint, a, b, bevel=0.0):
        c = self.at(*((a[i] + b[i]) / 2 for i in range(3)))
        self.K.box(paint, c, [max(abs(b[i] - a[i]) * self.s, 1e-3) for i in range(3)], self.yaw, bevel)

    def rod(self, paint, a, b, r, seg=8): self.K.rod(paint, self.at(*a), self.at(*b), r * self.s, seg)
    def beam(self, paint, a, b, w): self.K.beam(paint, self.at(*a), self.at(*b), w * self.s)

    def pipe(self, paint, pts, r, seg=10):
        """A run of pipe through `pts`, with a ball at each turn so the elbows close."""
        for a, b in zip(pts, pts[1:]): self.rod(paint, a, b, r, seg)
        for p in pts[1:-1]: self.K.ball(paint, self.at(*p), r * self.s * 1.02, 1)

    def mesh(self, paint, verts, faces): self.K.P.add(paint, False, verts, faces, self.M)

    def rail(self, a, b, paint='safetyYellow', h=1.25, posts=2.7, r=0.09):
        a, b = Vector(a), Vector(b)
        n = max(1, round((b - a).length / posts))
        up = Vector((0, h, 0))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            self.rod(paint, p, p + up, r, 4)
        self.rod(paint, a + up, b + up, r, 4)

    def flight(self, a, b, across, width=1.3, paint='safetyYellow'):
        """A straight stair from `a` up to `b`, `across` the unit direction over its width."""
        a, b, w = Vector(a), Vector(b), Vector(across) * width
        n = max(3, round(abs(b.y - a.y) / 0.42))
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            q = p + w
            t = (b - a) / n * 0.32
            t.y = 0.05
            self.slab('galvanized', [min(p[k], q[k]) - abs(t[k]) for k in range(3)], [max(p[k], q[k]) + abs(t[k]) for k in range(3)])
        for o in (Vector((0, 0, 0)), w):
            self.beam('steelDark', a + o, b + o, 0.24)
            up = Vector((0, 1.15, 0))
            self.rod(paint, a + o + up, b + o + up, 0.09, 4)
            for i in range(0, n + 1, 5): self.rod(paint, a.lerp(b, i / n) + o, a.lerp(b, i / n) + o + up, 0.08, 4)

    def walkway(self, a, b, y, sides, paint='safetyYellow'):
        """Grating between corners `a` and `b` in XZ at height `y`, with rails on `sides` ('nsew': -Z, +Z, +X, -X)."""
        (x0, z0), (x1, z1) = a, b
        self.slab('galvanized', (x0, y - 0.18, z0), (x1, y, z1))
        self.slab('steelDark', (x0, y - 0.4, z0), (x1, y - 0.18, z1))
        p, q = self.at(x0, y, z0), self.at(x1, y, z1)
        self.K.site.decks.append((Vector((min(p.x, q.x), p.y - 0.05, min(p.z, q.z))), Vector((max(p.x, q.x), p.y, max(p.z, q.z)))))
        for side, u, v in (('n', (x0, z0), (x1, z0)), ('s', (x0, z1), (x1, z1)), ('w', (x0, z0), (x0, z1)), ('e', (x1, z0), (x1, z1))):
            if side in sides: self.rail((u[0], y, u[1]), (v[0], y, v[1]), paint)

    def foot(self, x0, z0, x1, z1, top):
        pts = [self.at(x, 0, z) for x in (x0, x1) for z in (z0, z1)]
        self.K.foot(min(p.x for p in pts), min(p.z for p in pts), max(p.x for p in pts), max(p.z for p in pts), top * self.s)

def kellogg_reformer(K, ox, oz, yaw, s, opening=None):
    """The whole unit with its box's front-left corner at `(ox, oz)`. `opening` (z0, z1) takes the
    roof off between those lines, over the harps being changed. Returns its frame."""
    F = Frame(K, ox, oz, yaw, s)
    radiant_box(F)
    penthouse(F, opening)
    convection(F)
    stack_and_fan(F)
    red_structure(F)
    F.foot(-1.5, -LENGTH - 2, WIDTH + 3.5, 3, RIDGE)
    F.foot(-16, -27, -1, 2, 19)
    F.foot(-28, -14, -14, 8, 14)
    F.foot(2, -46, 18, -32, 40)
    return F

def radiant_box(F):
    W, L = WIDTH, LENGTH
    for x in (1.0, 7.0, 13.0, 19.0):
        for z in (-1.0, -8.0, -15.0, -22.0, -29.0):
            F.slab('concrete', (x - 0.7, 0, z - 0.7), (x + 0.7, FLOOR - 0.3, z + 0.7))
    F.slab('steelDark', (0, FLOOR - 0.5, -L), (W, FLOOR, 0))
    F.slab('radiantTan', (0.1, FLOOR, -0.6), (W - 0.1, WALK2, 0))
    F.slab('radiantRust', (0, FLOOR, -L), (W, WALK2, -0.3))
    # The gable end's stiffeners: ten bays of panel in three rows below the first walkway and three above.
    for i in range(11):
        x = W * i / 10
        F.slab('radiantTan', (x - 0.14, FLOOR, 0), (x + 0.14, WALK2, 0.42))
    for y in (FLOOR + 0.15, 3.1, 4.8, WALK1 - 0.4, 8.5, 10.4):
        F.slab('radiantTan', (0, y - 0.13, 0), (W, y + 0.13, 0.36))
    # The long wall's stiffeners, a column each side of every burner.
    n = 11
    bay = L / n
    for i in range(n + 1):
        z = -L * i / n
        F.slab('rustDark', (W, FLOOR, z - 0.15), (W + 0.42, WALK2, z + 0.15))
    for y in (4.9, 8.5, 10.4):
        F.slab('rustDark', (W, y - 0.13, -L), (W + 0.36, y + 0.13, 0))
    # Tunnel burners along the foot, each a rusted box standing off the wall with its fuel drop beside it.
    for i in range(n):
        z = -bay * (i + 0.5)
        F.slab('rustLight', (W + 0.3, FLOOR + 0.35, z - 0.72), (W + 1.3, FLOOR + 2.85, z + 0.72), 0.03)
        F.slab('rustDark', (W + 1.3, FLOOR + 0.75, z - 0.42), (W + 1.36, FLOOR + 1.7, z + 0.42))
        F.pipe('stainless', [(W + 0.95, 5.5, z + 1.06), (W + 0.95, FLOOR + 0.8, z + 1.06), (W + 0.95, FLOOR + 0.8, z + 0.6)], 0.13, 6)
    F.rod('stainless', (W + 0.95, 5.5, -L), (W + 0.95, 5.5, -0.5), 0.24, 10)
    # The burner walkway at the foot, low on thin posts, with a short stair at the near corner.
    F.walkway((W + 0.3, -L), (W + 3.2, 0.2), FLOOR, 'en')
    for i in range(n + 1): F.rod('galvanized', (W + 3.0, 0, -L * i / n), (W + 3.0, FLOOR, -L * i / n), 0.09, 4)
    F.flight((W + 0.6, 0, 2.6), (W + 0.6, FLOOR, 0.2), (1, 0, 0))
    # The two walkway levels round both faces.
    for y in (WALK1, WALK2):
        F.walkway((-0.4, 0.3), (W + WALK, WALK), y, 's')
        F.walkway((W + 0.3, -L - 0.6), (W + WALK, 0.3), y, 'en')
        for i in range(n):
            z = -bay * (i + 0.5)
            F.beam('steelDark', (W + 0.3, y - 1.4, z), (W + WALK - 0.1, y - 0.3, z), 0.13)
    # Raking struts under the upper gable walkway, and the green mesh hung along its rail.
    for x in (1.0, 3.6, 6.2, 8.8, 11.4, 14.0): F.beam('steelDark', (x, 9.2, 0.35), (x, WALK2 - 0.35, WALK), 0.2)
    for a, b in ((1.0, 6.4), (6.7, 12.2), (12.8, 17.8)):
        F.slab('greenMesh', (a, WALK2 + 0.1, WALK + 0.06), (b, WALK2 + 1.15, WALK + 0.14))
    # Stairs climb the gable: grade to the first walkway, then on to the second.
    F.flight((11.0, 0, WALK + 0.2), (W + 0.2, WALK1, WALK + 0.2), (0, 0, 1), 1.4)
    F.walkway((W - 0.6, WALK), (W + WALK, WALK + 1.8), WALK1, 'es')
    F.flight((8.6, WALK1, WALK + 0.2), (18.6, WALK2, WALK + 0.2), (0, 0, 1), 1.4)
    F.walkway((18.2, WALK), (W + WALK, WALK + 1.8), WALK2, 'es')
    F.walkway((6.6, WALK), (8.8, WALK + 1.8), WALK1, 'ws')
    # The crossover bundle dropping down the left corner and running out along the first walkway.
    for k in range(4):
        x, y = -1.9 + k * 0.42, 5.4 - k * 0.42
        F.pipe('insulation', [(x, EAVE - 0.6, 0.9), (x, y, 0.9), (10.5 + k * 2.6, y, 0.9)], 0.17, 8)
    F.flight((-5.4, 0, 1.0), (-0.9, 3.4, 1.0), (0, 0, 1))
    F.walkway((-1.2, 0.2), (1.4, 2.4), 3.4, 'se')

def roof_y(x, lift=0.0):
    return EAVE + (RIDGE - EAVE) * (1 - abs(x - WIDTH / 2) / (WIDTH / 2 + 1.0)) + lift

def penthouse(F, opening):
    """The corrugated penthouse over the harps: cream sheets hung clear of the walkway, a dark low
    gable roof with its ridge vent and five vent pipes."""
    W, L = WIDTH, LENGTH
    x0, x1, mid = -1.0, W + 1.0, W / 2
    # Gable sheeting, down to the walkway, as one five-sided plate at each end.
    for z in (0.0, -L):
        plate = [(0, WALK2, z), (W, WALK2, z), (W, roof_y(W), z), (mid, RIDGE, z), (0, roof_y(0), z)]
        verts = plate + [(x, y, z - 0.25) for x, y, _ in plate]
        n = len(plate)
        F.mesh('corrugated', verts, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
    # The long sides hang from the eave and stop short, so the headers and pigtails show under them.
    for x in (0.0, W):
        out = 0.35 if x else -0.35
        F.slab('corrugated', (x + out - 0.12, SHED, -L), (x + out + 0.12, roof_y(x), 0))
        F.slab('steelDark', (x - 0.1, WALK2, -L + 0.3), (x + 0.1, SHED + 0.2, -0.3))
        for i in range(12): F.slab('rustDark', (x - 0.16, WALK2, -L * i / 11 - 0.12), (x + 0.16, SHED + 0.2, -L * i / 11 + 0.12))
    # The inlet header along the burner side, its loops into the box, and the downcomer at the far end.
    F.pipe('stainless', [(W + 1.0, 11.4, -0.8), (W + 1.0, 11.4, -L - 1.2), (W + 1.0, 1.2, -L - 1.2)], 0.42, 12)
    for i in range(10):
        z = -1.8 - i * 2.8
        F.pipe('stainless', [(W + 1.0, 11.4, z), (W + 0.6, 12.3, z), (W + 0.1, 12.3, z)], 0.12, 6)
    # The round blue access port, floodlights and the davit on the gable.
    F.K.rod('casing', F.at(11.0, 15.0, 0.02), F.at(11.0, 15.0, 0.14), 1.25 * F.s, 20)
    F.K.rod('portTeal', F.at(11.0, 15.0, 0.12), F.at(11.0, 15.0, 0.3), 0.95 * F.s, 20)
    F.pipe('insulation', [(1.0, 14.6, 0.5), (9.0, 14.6, 0.5)], 0.2, 8)
    F.pipe('steelDark', [(14.6, WALK2, 0.4), (14.6, 16.6, 0.4), (17.8, 16.9, 0.4)], 0.13, 6)
    F.beam('steelDark', (14.6, 15.4, 0.4), (16.4, 16.8, 0.4), 0.16)
    F.rod('insulation', (-0.8, EAVE - 0.5, 0.5), (W + 0.6, EAVE + 0.3, 0.5), 0.17, 6)

    spans = [(-L - 0.8, 0.8)] if not opening else [(-L - 0.8, opening[0]), (opening[1], 0.8)]
    for z0, z1 in spans:
        for side in (-1, 1):
            eave = mid + side * (W / 2 + 1.0)
            v = [(mid, RIDGE + 0.12, z0), (mid, RIDGE + 0.12, z1), (eave, EAVE + 0.12, z1), (eave, EAVE + 0.12, z0)]
            v += [(x, y - 0.22, z) for x, y, z in v]
            F.mesh('roofDark', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        # The ridge vent, a dark slot under its own little gable.
        a, b = z0 + 0.8, z1 - 0.8
        F.slab('steelDark', (mid - 0.8, RIDGE - 0.3, a), (mid + 0.8, RIDGE + 0.9, b))
        for side in (-1, 1):
            v = [(mid, RIDGE + 1.75, a - 0.3), (mid, RIDGE + 1.75, b + 0.3), (mid + side * 1.7, RIDGE + 1.0, b + 0.3), (mid + side * 1.7, RIDGE + 1.0, a - 0.3)]
            v += [(x, y - 0.18, z) for x, y, z in v]
            F.mesh('roofDark', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    for i in range(5):
        z = -3.5 - i * 5.6
        if opening and opening[0] - 0.5 < z < opening[1] + 0.5: continue
        F.rod('rustLight', (mid, RIDGE + 1.4, z), (mid, RIDGE + 4.4, z), 0.24, 8)
    if opening: harp_deck(F, *opening)

def harp_deck(F, z0, z1):
    """What the open roof shows, after the burner row photos: rows of spring cans hanging from ochre
    beams, each on its rod down to a harp's riser with its blind flange, white-wrapped pigtails beside
    them, and grating between the rows."""
    W, mid = WIDTH, WIDTH / 2
    F.slab('insulation', (0.2, WALK2 - 0.1, z0), (W - 0.2, WALK2 + 0.05, z1))
    # Trusses stay up with the sheeting off.
    for k in range(4):
        z = z0 + (z1 - z0) * k / 3
        for side in (-1, 1):
            eave = mid + side * (W / 2 + 0.6)
            F.beam('redSteel', (mid, RIDGE - 0.1, z), (eave, EAVE - 0.05, z), 0.26)
        F.beam('redSteel', (0, EAVE - 0.1, z), (W, EAVE - 0.1, z), 0.2)
    for x in (-0.4, 5.0, 15.0, W + 0.4): F.beam('redSteel', (x, roof_y(x) - 0.1, z0), (x, roof_y(x) - 0.1, z1), 0.16)
    rows = max(2, round((z1 - z0) / 2.7))
    for r in range(rows):
        z = z0 + (z1 - z0) * (r + 0.5) / rows
        F.beam('beamOchre', (0.4, 16.3, z), (W - 0.4, 16.3, z), 0.42)
        F.rod('stainless', (0.6, WALK2 + 0.6, z - 0.75), (W - 0.6, WALK2 + 0.6, z - 0.75), 0.3, 8)
        F.slab('galvanized', (0.6, WALK2 + 0.12, z + 0.72), (W - 0.6, WALK2 + 0.24, z + 1.4))
        for k in range(11):
            x = 1.5 + k * 1.7
            F.rod('stainless', (x, 14.3, z), (x, 15.7, z), 0.38, 10)
            F.slab('carBlue', (x - 0.18, 14.6, z + 0.34), (x + 0.18, 15.3, z + 0.42))
            F.rod('steelDark', (x, WALK2 + 0.6, z), (x, 14.3, z), 0.1, 4)
            F.rod('black', (x, WALK2 + 0.05, z), (x, WALK2 + 0.55, z), 0.42, 8)
            F.pipe('insulation', [(x + 0.8, WALK2, z - 0.1), (x + 0.8, WALK2 + 1.5, z - 0.2), (x + 0.8, WALK2 + 0.7, z - 0.75)], 0.2, 6)

def convection(F):
    """The convection section left of the box: two bays of pale bolted coil modules on fired-steel
    bases, the silver crossover in the slot between them, the rust duct over the top into the box,
    and the ribbed duct behind running back to the fan."""
    z1, z0 = -1.0, -13.0
    for x in (-14.6, -9.6, -8.4, -3.4):
        for z in (z1 - 0.8, z0 + 0.8): F.slab('concrete', (x - 0.6, 0, z - 0.6), (x + 0.6, 1.0, z + 0.6))
    for a, b in ((-15.0, -9.3), (-8.7, -3.0)):
        F.slab('radiantTan', (a, 1.0, z0), (b, 5.0, z1))
        for k in range(4):
            x = a + (b - a) * k / 3
            F.slab('radiantTan', (x - 0.12, 1.0, z1), (x + 0.12, 5.0, z1 + 0.3))
        for y in (1.15, 3.9, 4.9): F.slab('radiantTan', (a, y - 0.12, z1), (b, y + 0.12, z1 + 0.28))
        for y0, y1 in ((5.2, 8.9), (9.2, 12.9)):
            F.slab('casing', (a, y0, z0), (b, y1, z1 + 0.35), 0.05)
            # Bolted panel joints, three across and two up.
            for k in (1, 2):
                x = a + (b - a) * k / 3
                F.slab('casingShade', (x - 0.08, y0 + 0.1, z1 + 0.35), (x + 0.08, y1 - 0.1, z1 + 0.42))
            F.slab('casingShade', (a + 0.1, (y0 + y1) / 2 - 0.08, z1 + 0.35), (b - 0.1, (y0 + y1) / 2 + 0.08, z1 + 0.42))
            for k in range(1, 5):
                z = z0 + (z1 - z0) * k / 5
                for x, o in ((a, -0.08), (b, 0.08)): F.slab('casingShade', (min(x, x + o), y0 + 0.1, z - 0.08), (max(x, x + o), y1 - 0.1, z + 0.08))
    # The header box across both bays, ribbed.
    F.slab('stackGrey', (-15.0, 13.1, z0), (-3.0, 15.2, z1))
    for k in range(9):
        x = -15.0 + 12.0 * k / 8
        F.slab('stackGrey', (x - 0.1, 13.1, z1), (x + 0.1, 15.2, z1 + 0.3))
    F.slab('stackGrey', (-15.1, 15.0, z0), (-2.9, 15.3, z1 + 0.35))
    # The crossover: a silver spool in the slot with its white return.
    F.pipe('stainless', [(-9.0, 11.6, 0.1), (-9.0, 6.4, 0.1)], 0.5, 12)
    F.pipe('insulation', [(-9.0, 11.6, 0.1), (-8.0, 11.6, 0.1), (-8.0, 5.8, 0.1), (-9.0, 5.8, 0.1), (-9.0, 2.0, 0.1)], 0.24, 8)
    # The transition: a casing block and the rust duct that carries flue gas over from the box.
    F.slab('radiantTan', (-9.2, 15.3, -6.5), (-4.6, 19.0, z1 - 0.2))
    for x in (-9.2, -6.9, -4.6): F.slab('radiantTan', (x - 0.13, 15.3, z1 - 0.2), (x + 0.13, 19.0, z1 + 0.1))
    for y in (15.6, 17.2, 18.9): F.slab('radiantTan', (-9.2, y - 0.13, z1 - 0.2), (-4.6, y + 0.13, z1 + 0.1))
    F.slab('radiantRust', (-12.6, 15.3, -12.8), (0.0, 19.6, -6.5))
    for k in range(8):
        x = -12.6 + 12.6 * k / 7
        F.slab('rustDark', (x - 0.12, 19.6, -12.8), (x + 0.12, 19.85, -6.5))
        if x > -4.6: F.slab('rustDark', (x - 0.12, 15.3, -6.5), (x + 0.12, 19.6, -6.25))
    # The big insulated elbow low down between the convection section and the box.
    F.pipe('jacket', [(-3.4, 5.6, -0.4), (-2.6, 5.8, -0.4), (-1.8, 6.9, -0.4), (0.0, 7.1, -0.4)], 0.62, 12)
    # The yellow platform on the corner and its caged ladder to grade.
    F.walkway((-16.6, -5.2), (-13.0, 0.6), 15.4, 'sew')
    p = F.at(-15.6, 0, 0.9)
    out = F.at(-15.6, 0, 1.9) - p
    out.normalize()
    F.K.ladder(p.x, p.z, 0.0, 16.6 * F.s, (out.x, out.z))
    # The ribbed duct behind, down from the header to the fan at grade.
    F.slab('radiantRust', (-14.0, 1.5, -26.0), (-3.5, 16.8, z0 - 0.6))
    for k in range(6):
        z = -26.0 + (z0 + 25.4) * k / 5
        for x, o in ((-14.0, -0.3), (-3.5, 0.3)): F.slab('rustDark', (min(x, x + o), 1.5, z - 0.12), (max(x, x + o), 16.8, z + 0.12))
        F.slab('rustDark', (-14.0, 16.8, z - 0.12), (-3.5, 17.1, z + 0.12))
    for k in range(5):
        x = -14.0 + 10.5 * k / 4
        F.slab('rustDark', (x - 0.12, 16.8, -26.0), (x + 0.12, 17.1, z0 - 0.6))

def stack_and_fan(F):
    """The concrete-coloured stack with its banded courses, crow's nest and ladders, the wedge of rust
    duct into its foot, and the induced-draft fan in its dark frame with the cream F.D. fan house in front."""
    K, s = F.K, F.s
    X, Z, R, H = -24.0, -9.0, 2.35, 46.0
    p = F.at(X, 0, Z)
    K.cyl('concrete', (p.x, 0, p.z), 3.6 * s, 0.5 * s, 20)
    K.cyl('stackTan', (p.x, 0.5 * s, p.z), 2.9 * s, 1.6 * s, 24, top=R * s)
    K.cyl('stackTan', (p.x, 0.5 * s, p.z), R * s, (H - 0.5) * s, 24)
    for y in range(6, int(H), 5): K.cyl('stackBand', (p.x, y * s, p.z), (R + 0.09) * s, 0.35 * s, 24)
    K.cyl('stackBand', (p.x, (H - 0.4) * s, p.z), (R + 0.14) * s, 0.6 * s, 24)
    K.cyl('black', (p.x, (H + 0.18) * s, p.z), (R - 0.3) * s, 0.06 * s, 20)
    for y, width in ((37.0, 1.5), (12.0, 0.9)):
        K.platform_ring(p.x, p.z, y * s, R * s, width * s, 16)
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            K.beam('steelDark', (p.x + math.cos(a) * R * s, (y - 2.6) * s, p.z + math.sin(a) * R * s), (p.x + math.cos(a) * (R + width - 0.1) * s, (y - 0.2) * s, p.z + math.sin(a) * (R + width - 0.1) * s), 0.16 * s)
    face = Vector((math.cos(0.35), 0, math.sin(0.35)))
    K.ladder(p.x + face.x * (R + 0.1) * s, p.z + face.z * (R + 0.1) * s, 12 * s, 38 * s, (face.x, face.z))
    left = Vector((math.cos(2.4), 0, math.sin(2.4)))
    K.ladder(p.x + left.x * (R + 0.1) * s, p.z + left.z * (R + 0.1) * s, 0, 12.6 * s, (left.x, left.z))
    # The wedge duct into the stack, narrowing toward it.
    v = [(X + 1.4, 12.5, Z - 1.6), (X + 1.4, 12.5, Z + 1.6), (X + 6.6, 7.2, Z + 2.0), (X + 6.6, 7.2, Z - 2.0),
         (X + 1.4, 1.6, Z - 1.6), (X + 1.4, 1.6, Z + 1.6), (X + 6.6, 1.6, Z + 2.0), (X + 6.6, 1.6, Z - 2.0)]
    F.mesh('radiantRust', v, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (3, 2, 6, 7), (0, 3, 7, 4), (0, 4, 5, 1)])
    for t in (0.33, 0.66, 1.0):
        x, y, d = X + 1.4 + 5.2 * t, 12.5 - 5.3 * t, 1.6 + 0.4 * t
        F.slab('rustDark', (x - 0.12, 1.6, Z + d - 0.05), (x + 0.12, y, Z + d + 0.2))
    # The fan casing and its inlet box in a dark frame against the convection section.
    F.K.rod('casing', F.at(-16.9, 3.4, Z + 1.7), F.at(-16.9, 3.4, Z - 1.7), 2.6 * s, 20)
    F.slab('radiantRust', (-17.6, 1.6, Z - 2.0), (-15.0, 5.6, Z + 2.0))
    for x in (-18.6, -15.4):
        for z in (-4.2, 0.4): F.slab('steelDark', (x - 0.2, 0, z - 0.2), (x + 0.2, 8.2, z + 0.2))
    F.walkway((-18.8, -4.4), (-15.2, 0.6), 8.2, 'swe')
    F.beam('steelDark', (-18.6, 0.2, 0.4), (-15.4, 8.0, 0.4), 0.2)
    F.K.dome('casing', F.at(-17.0, 4.6, -1.8), 1.5 * s, 1.3 * s, 14)
    F.K.cyl('casing', F.at(-17.0, 0.6, -1.8), 1.5 * s, 4.0 * s, 14)
    # The F.D. fan house, cream corrugated sheeting with its double doors.
    F.slab('corrugated', (-25.5, 0, 0.5), (-18.4, 5.6, 5.8), 0.04)
    F.slab('roofShade', (-25.8, 5.6, 0.2), (-18.1, 5.85, 6.1))
    F.slab('casingShade', (-22.6, 0.1, 5.8), (-20.2, 3.2, 5.9))
    F.slab('steelDark', (-21.44, 0.1, 5.88), (-21.36, 3.2, 5.94))
    F.slab('window', (-24.8, 3.8, 5.8), (-23.8, 4.8, 5.92))
    F.pipe('insulation', [(-24.0, 7.2, -5.5), (-19.4, 7.2, -5.5), (-19.4, 10.0, -5.5), (-13.8, 10.0, -5.5)], 0.32, 8)

def red_structure(F):
    """The red steel tower behind the box: the secondary reformer in a braced frame, silver risers up
    it, the white-panelled lift deck over the roof, and the vent pipes with their silencer above it all."""
    K, s = F.K, F.s
    x0, x1, z0, z1 = 4.0, 15.0, -44.0, -34.0
    levels = (7.0, 14.0, 21.0, 27.5)
    for x in (x0, x1):
        for z in (z0, z1):
            F.slab('concrete', (x - 0.8, 0, z - 0.8), (x + 0.8, 0.8, z + 0.8))
            F.beam('redSteel', (x, 0, z), (x, 34.0, z), 0.55)
    prev = 0.4
    for y in (*levels, 34.0):
        for z in (z0, z1): F.beam('redSteel', (x0, y, z), (x1, y, z), 0.42)
        for x in (x0, x1): F.beam('redSteel', (x, y, z0), (x, y, z1), 0.42)
        for z in (z0, z1): F.beam('redSteel', (x0, prev, z), (x1, y, z), 0.24)
        F.beam('redSteel', (x1, prev, z1), (x1, y, z0), 0.24)
        prev = y
    for y in levels[:3]: F.walkway((x0, z0), (x1 + 1.4, z1), y, 'se')
    # The secondary reformer: a refractory-lined shell with a coned foot and domed head.
    c = F.at(9.0, 0, -39.0)
    K.cyl('stackTan', (c.x, 1.0 * s, c.z), 3.4 * s, 13.0 * s, 24)
    K.dome('stackTan', (c.x, 14.0 * s, c.z), 3.4 * s, 2.4 * s, 24)
    K.cyl('stackBand', (c.x, 7.6 * s, c.z), 3.5 * s, 0.4 * s, 24)
    K.cyl('jacket', (c.x, 16.0 * s, c.z), 1.3 * s, 9.0 * s, 16)
    # The transfer line over from the box.
    F.pipe('jacket', [(9.0, 18.0, -39.0), (9.0, 18.0, -31.5), (9.0, 10.0, -31.5), (9.0, 10.0, -29.8)], 0.9, 14)
    # The lift deck with white windscreens, over the ridge.
    F.walkway((x0 - 2.4, z0 - 1.0), (x1 + 2.4, z1 + 3.4), 27.5, '')
    for a, b in (((x0 - 2.4, z1 + 3.4), (x1 + 2.4, z1 + 3.4)), ((x1 + 2.4, z0 - 1.0), (x1 + 2.4, z1 + 3.4)), ((x0 - 2.4, z0 - 1.0), (x0 - 2.4, z1 + 3.4))):
        n = 6
        for i in range(n):
            p = [a[k] + (b[k] - a[k]) * i / n for k in range(2)]
            q = [a[k] + (b[k] - a[k]) * (i + 0.9) / n for k in range(2)]
            F.slab('tube', (min(p[0], q[0]) - 0.06, 27.6, min(p[1], q[1]) - 0.06), (max(p[0], q[0]) + 0.06, 29.4, max(p[1], q[1]) + 0.06))
    K.windsock(*F.at(x1, 34.0, z1))
    # Vent risers and the silencer on top of the tallest.
    for k, (x, h) in enumerate(((5.6, 32.0), (7.0, 36.0), (10.8, 40.0))):
        F.rod('stainless', (x, 2.0, z0 - 0.9), (x, h, z0 - 0.9), 0.34, 8)
    F.K.cyl('stainless', F.at(10.8, 39.0, z0 - 0.9), 1.25 * s, 9.0 * s, 16)
    F.K.cyl('stainless', F.at(10.8, 48.0, z0 - 0.9), 0.8 * s, 5.0 * s, 14)
    F.K.cyl('stackBand', F.at(10.8, 38.6, z0 - 0.9), 0.7 * s, 0.6 * s, 12)

def harp(F, x0, x1, top, z, tubes=9, length=11.0):
    """A spent harp off its springs: a row of catalyst tubes on the outlet manifold, the riser up the
    middle, rigged to a yellow spreader. Returns the spreader's ends in scene units."""
    for k in range(tubes):
        x = x0 + (x1 - x0) * k / (tubes - 1)
        riser = k == tubes // 2
        F.rod('insulation' if riser else 'rustLight', (x, top - length, z), (x, top + (0.9 if riser else 0), z), 0.3 if riser else 0.21, 8)
        F.rod('black', (x, top - 0.1, z), (x, top + 0.25, z), 0.34, 8)
    F.rod('rustDark', (x0 - 0.6, top - length, z), (x1 + 0.6, top - length, z), 0.42, 10)
    F.beam('safetyYellow', (x0 - 0.8, top + 2.2, z), (x1 + 0.8, top + 2.2, z), 0.5)
    for x in (x0, (x0 + x1) / 2, x1): F.rod('black', (x, top + 0.2, z), (x, top + 2.2, z), 0.08, 4)
    return [F.at(x0 - 0.6, top + 2.4, z), F.at(x1 + 0.6, top + 2.4, z)]
