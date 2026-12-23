# The Carseland reformer during the 2026 re-harp, seen as in the plant's CAD views:
# the gable end front-left with its stairs, the burner wall front-right, the
# convection section and stack stepping off to the left, and the red secondary
# reformer tower behind. The middle of the penthouse roof is off, showing the
# spring cans the harps hang from, and a crawler crane holds a spent harp above it.
import math
from mathutils import Vector
S = 0.46
SET_SCALE = 0.62
WORKER_DETAIL = 'light'
# The box's front-left corner, so its near corner stands just up-screen of Calen.
OX, OZ = -14.5, -5.0
OPENING = (-21.5, -8.5)

def layout(K):
    rnd = K.rnd
    K.cyl('fieldGreen', (0, -0.02, 0), 74.6, 0.04, 48)
    K.site.cover(Vector((-74, 0, -74)), Vector((74, 0.02, 74)), 'fieldGreen')
    K.ground('gravel', -52, -50, 42, 34)
    K.ground('concrete', -27, -26, -3.2, -2.6, 0.05)
    K.ground('road', -52, 0.6, 42, 5.2, 0.06)
    K.ground('road', 8.5, -50, 12.5, 34, 0.06)
    K.fence([(-52, -50), (42, -50), (42, 34), (-52, 34), (-52, -50)], 0.8)

    F = kellogg_reformer(K, OX, OZ, 0.0, S, OPENING)

    # The harp lift, from a crane standing off the burner wall's far end.
    ends = harp(F, 5.0, 15.0, 37.0, -14.0)
    mid = (ends[0] + ends[1]) / 2
    hook = crawler_crane(K, 5.6, -26.5, (mid.x, 28.0, mid.z), mid.y + 1.6, 0.85)
    slings(K, hook, ends)

    # The pipe rack coming in past the stack, and the unit packed in behind.
    K.pipe_rack((-50, -12.5), (-28.5, -12.5), width=2.4, tiers=(2.6, 3.4), bent=3.0, seed=7)
    K.pipe_rack((-46, -31), (2, -31), width=2.8, tiers=(2.4, 3.3, 4.2), bent=2.6, seed=8, fans=4)
    K.pipe_rack((3.5, -46), (3.5, -33), width=2.2, tiers=(2.4, 3.3), bent=2.6, seed=9)
    K.vessel(-22.5, -36, 1.05, 12.5, platforms=(0.3, 0.55, 0.8, 0.98), davit=True)
    K.vessel(-18.5, -36.5, 0.85, 9.5, 'columnOrange', platforms=(0.45, 0.98))
    K.vessel(-14.0, -36, 1.2, 14.5, platforms=(0.3, 0.55, 0.8, 0.98), davit=True)
    K.vessel(-29.0, -25, 0.7, 7.5, platforms=(0.5, 0.75, 0.98))
    K.vessel(-30.8, -24.6, 0.55, 6.4, platforms=(0.98,))
    K.vessel(7.2, -14.5, 1.5, 7.2, 'stackTan', platforms=(0.6, 0.98))
    K.structure(-8.5, -40, -3.5, -35.5, (2.6, 5.2, 7.8), paint='galvanized')
    K.drum((-6, 8.7, -37.7), 0.5, 4.0, True, 'jacket')
    K.exchanger_bank(-30.5, -18.5, 2, 0.42, 3.6, True, 2)
    K.tank(-40, -22, 3.0, 4.2, 'tube', 'cone')
    K.building(-44, -46, -28, -38, 4.6, 'corrugated', 'gable', doors=3, louvres=4)
    K.cooling_tower(-24, -47, 6, 3.6, 4.0, True, True)
    K.pumps(-34, -28.4, 12, 1.5)

    # The gravel lot in front of the burner wall: new harps on their stands, spent ones cribbed, signs and cones.
    for row, z in enumerate((-9.5, -6.6)):
        for k in range(3): K.box('timber', (0.6 + k * 2.6, 0.16, z), (0.3, 0.32, 2.2), 0, 0.02)
        for i in range(8):
            K.rod('stainless' if row == 0 else 'rustLight', (-0.2, 0.44, z - 0.95 + i * 0.27), (5.4, 0.44, z - 0.95 + i * 0.27), 0.1, 8)
        K.rod('rustDark' if row else 'stainless', (-0.3, 0.44, z - 1.1), (-0.3, 0.44, z + 1.1), 0.17, 10)
        K.foot(-0.6, z - 1.2, 5.6, z + 1.2, 0.8)
    for x, z in ((0.2, -1.0), (3.2, -0.6), (6.4, -1.4), (-16, -0.4), (-22, -0.2)): cone(K, x, z)
    for x, z in ((1.6, -2.6), (6.8, -4.6)): sign_post(K, x, z)
    # The turnaround camp across the road.
    K.sprung_dome(-26.0, 13.5, 9.0, 2.2, 0, 'tube')
    for i in range(5): K.building(-14 + i * 4.4, 13.5, -10.2 + i * 4.4, 16.0, 1.7, 'tube', 'flat', doors=1, windows=2, louvres=0, vents=1)
    for i in range(5):
        K.box(rnd.choice(['canBlue', 'canRed', 'canGreen', 'stackGrey']), (-12 + i * 3.4, 0.6, 20.5), (2.9, 1.2, 1.2), 0, 0.05)
        K.foot(-13.5 + i * 3.4, 19.8, -10.5 + i * 3.4, 21.2, 1.2)
    for i in range(6): K.box('portaBlue', (-20 + i * 0.9, 0.6, 9.4), (0.7, 1.2, 0.7), 0, 0.05)
    K.foot(-20.4, 9.0, -15.1, 9.8, 1.2)
    for x, z in ((-8.5, 7.6), (-24, 8.0), (16, -3)): light_tower(K, x, z)
    for k in range(6): K.box('timber', (17.5, 0.1 + k * 0.18, -9.0), (1.3, 0.17, 5.0), 0, 0.02)
    K.foot(16.8, -11.5, 18.2, -6.5, 1.2)
    K.building(17, -30, 27, -20, 3.4, 'corrugated', 'gable', doors=2, louvres=2)
    for i in range(12):
        x, z = 16 + (i % 3) * 5.0, 8.5 + (i // 3) * 3.2
        for k in range(3): K.rod(rnd.choice(['jacket', 'steel', 'rust', 'galvanized']), (x - 1.8, 0.2 + k * 0.26, z - 0.35 + k * 0.12), (x + 1.8, 0.2 + k * 0.26, z - 0.35 + k * 0.12), 0.13, 8)
        K.foot(x - 1.9, z - 0.6, x + 1.9, z + 0.6, 0.9)
    for x in range(-48, 40, 22): K.light_pole(x + 0.5, 6.0, 5.4)

def dress(P, site, rnd):
    stats = {'people': 0, 'clutter': 0}
    for x, z, n, spread in ((2.5, -4.6, 5, 2.2), (6.5, -8, 4, 2), (-8, 9.5, 6, 2.5), (4, 9.5, 6, 3), (-16, 6.8, 5, 2.5), (-24, 1.5, 3, 2), (14, 1, 4, 3)):
        stats['people'] += crew(P, site, x, z, n, spread, rnd)
    for x, z, n, spread in ((-4, 9.8, 8, 4), (6.8, -11.5, 5, 2.4), (-21, 7.5, 6, 3), (12, 10, 6, 4), (-32, 4, 5, 4), (20, -4, 6, 4)):
        stats['clutter'] += clutter(P, site, x, z, n, spread, rnd)
    for x0, z0, x1, z1, paint in ((-3, 1, 6, -3.4, 'hoseGreen'), (-1.6, -2.4, 7.4, -7, 'safetyYellow'), (-14, 8, -4, 7, 'black')):
        hose(P, x0, z0, x1, z1, rnd, paint)
    for _ in range(26): stain(P, site, rnd.uniform(-34, 24), rnd.uniform(-12, 24), rnd.uniform(0.3, 0.9), rnd, rnd.choice(['roadEdge', 'gravelDark']))
    stats['stones'] = stones(P, site, 1800, rnd)
    stats.update(dress_ground(P, site, rnd, tufts=900, flowers=120, bushes=30, skids=12))
    stats['deckCrew'] = dress_decks(P, site, rnd, 26)
    return stats
