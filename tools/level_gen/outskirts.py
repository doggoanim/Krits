"""Generates world/outskirts.tscn: the countryside round Chesburg, between its gate and the
desert. Re-running it overwrites the scene (see README).

Map (north is +Z, the old gate at (0, 0, 120) facing south). The valley is ringed by a
range of tall block peaks (rock in the north, sandstone round the basin) following an uneven
outline with bays; a far, higher, snowier range stands behind it.

     THE TWINS (two spires,   NW WOODS     | THE GATE-  |  NE MUSHROOM FOREST   TOADSTOOL
     a sky bridge between)    the Rise     | WOOD (in   |  giant mushrooms,     PEAK
                                           | Chesburg's |  a treetop walk      (bounce up it)
                                           | hill; the  |
                                           | old gate)  |
     ----------------------- MEADOW (y 0) ------------------------------------------------
     GREY PEAK (126 m, the    PLATEAU (y 4), farm                     |
     long climb)             GORGE: river (y -3.2), bridges, ladders  | LAKE: islands, a tower,
     ----------------------- HILLS (y 4): camp, crag -----------------| a ferry; its far shore
     WEST RIDGE (95 m,        PLAINS (y 0, dry): ruined tower, arch,    is the range's cliffs
     wind and loose rock)     old fort, mesas joined by plank bridges
     ----------------------- BASIN (y -3, sand) ------------------------------------------
     HOODOO FOREST            oasis, the great arch over the road, the high mesa and its lift
                              canyon pass -> the Desert Town

The road climbs and drops through the tiers on ramps; other ramps, stairs and ladders join
the tiers elsewhere. Every climb ends at a chest. The four mountains are clusters of rock
columns in the level's block style (rock.py) with routes of platforming up them (route.py),
each link checked against the player's reach; set ROUTE_TESTS=<file> to write those links out
for the harness to play."""
import os
import json
import math
import random
from tscn import Scene, Raw, SN, xf, vec3, vec2, color, poly_dist, ramp_angle, box_xf
from field import Field
from kit import Kit
import landforms as L
import rock as R
from route import Route
from gatewood import Gatewood
import gatewood as GW
from passages import Passages

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
OUT = os.path.join(ROOT, 'world', 'outskirts.tscn')
rng = random.Random(1207)
S = Scene('Outskirts')
F = Field(-440, 440, -480, 440)
K = Kit(S, F, seed=77)

NAT = 'res://assets/world/nature/'
TREES = [K.res(NAT + 'tree_chesburg_%d.glb' % i) for i in (1, 2, 3, 4, 5, 6, 7)]
DRY_TREES = [K.res(NAT + 'tree_chesburg_%d.glb' % i) for i in (4, 5)]
STUMPS = [K.res(NAT + 'tree_stump_1.glb'), K.res(NAT + 'tree_stump_2.glb')]
LOG = K.res(NAT + 'log.glb')
ROCKS = [K.res(NAT + 'rock_%d.glb' % i) for i in (1, 2, 3, 4, 5)]
GRASS_TUFTS = [K.res(NAT + 'grass1.glb'), K.res(NAT + 'grass2.glb')]
FLOWERS = [K.res(NAT + n) for n in ('blue_flower.glb', 'red_flower.glb', 'yellow_flower.glb', 'green_flower.glb')]
FLOWER_NAMES = ['BlueFlowers', 'RedFlowers', 'YellowFlowers', 'GreenFlowers']
BUSH = K.res(NAT + 'bush.glb')
BERRY = [K.res(NAT + 'berry_bush.glb'), K.res(NAT + 'blueberry_bush.glb')]
FENCE = K.res('res://assets/world/fence.glb')
WATER = K.res('res://world/water/water.tscn')
G, DRY, SAND, DIRT, ROCK, STONE = K.GRASS, K.DRY, K.SAND, K.DIRT, K.ROCK, K.STONE

# ================================================================== layout
XW, XE = -270.0, 250.0       # the tiers run this far, under the range
S_END = -300.0               # the basin's ground runs this far south, under the canyon
GORGE = (23.0, 37.0)         # z range of the river gorge
RIVER_Y = -3.2
BED_Y = -6.0
BANK_TOP = RIVER_Y + 0.55
BASIN_Y = -3.0
LAKE = (88.0, 236.0, -30.0, 76.0)        # x0, x1, z0, z1 of the lake (east of the gorge; its far end under the range)
LAKE_CUT = (87.0, 236.0, -30.0, 76.0)    # cut from the tiers 1 m wider, so their faces stay apart
HILL_OF_CHESBURG = (-48.0, 48.0, 118.0, 250.0)
POOL = (41.0, 59.0, -178.0, -162.0)      # the oasis pool
OX, OZ = 50.0, -170.0
SNOW = 104.0                 # snow on flat and gentle rock above this height
REGION = 'Chesburg Outskirts'

# Chesburg is a level of its own, shown here as a baked vista (world/vista,
# tools/vista/bake_vistas.gd) where it really stands. It meets this level at a VistaLink: the
# same point in both worlds, +Z pointing out of this one. The link is Chesburg's own gate, at
# the far end of a pass through the hill from ours, so its bowl of cliffs sits behind the hill
# and the range. (The Desert Town has no vista: the canyon is closed past its gate, as the
# town's is past its own, so the walk through hides the change of level.)
CHESBURG_LINK = (0.0, 0.0, 250.0)          # Chesburg's gate (its (-72, 2.95, 0.55)), facing north
# Chesburg's floor seen from here (x0, x1, z0, z1): nothing of ours may stand on it.
CHESBURG_FLOOR = (-82.5, 77.5, 245.0, 405.0)    # its town and lake, inside its cliffs

# The valley's edge, where the range's feet stand: round from Chesburg's hill (west side) to
# the canyon pass, behind it, and back up the east to the hill. Bays hold the mountains.
RANGE_LINE = R.smooth_open([
    (-48, 214), (-70, 238), (-100, 256), (-142, 256), (-178, 234), (-210, 204), (-224, 162), (-216, 132),
    (-242, 110), (-266, 72), (-258, 28), (-232, 4), (-244, -32), (-244, -84), (-228, -124), (-198, -152),
    (-178, -192), (-150, -234), (-100, -260), (-44, -266), (-25, -264), (-28, -318), (28, -318), (25, -264),
    (62, -262), (112, -250), (162, -224), (202, -186), (220, -140), (208, -96), (198, -60), (216, -24),
    (226, 30), (218, 78), (198, 104), (218, 132), (236, 170), (224, 210), (190, 238), (142, 250), (96, 242),
    (66, 228), (48, 214)])
VALLEY = [(48.0, 121.0), (-48.0, 121.0)] + RANGE_LINE   # closed: the hill's face is the rest of it
VALLEY_SIGN = R.loop_sign(VALLEY)

# Ramps: (x, z_top, z_bottom, y_top, y_bottom, width), each in a notch cut into the higher tier.
R_MEADOW = (3.0, 70.0, 86.0, 4.0, 0.0, 6.0)
R_MEADOW_W = (-78.0, 70.0, 86.0, 4.0, 0.0, 6.0)
R_HILLS = (9.0, 10.0, -6.0, 4.0, 0.0, 6.0)
R_HILLS_W = (-84.0, 10.0, -6.0, 4.0, 0.0, 6.0)
R_HILLS_E = (66.0, 10.0, -6.0, 4.0, 0.0, 6.0)
R_BASIN = (-8.0, -96.0, -110.0, 0.0, BASIN_Y, 6.0)
RAMPS = [R_MEADOW, R_MEADOW_W, R_HILLS, R_HILLS_W, R_HILLS_E, R_BASIN]   # R_BASIN: the only way down into the basin (see the rim)


def notch(r):
    x, zt, zb, yt, yb, w = r
    return (x - w / 2 - 0.6, x + w / 2 + 0.6, min(zt, zb), max(zt, zb))


def edge_line(z_mid, seed, x0, x1, wobble=3.0):
    """An irregular tier edge: (x0, x1, z) pieces 12-18 m wide."""
    r = random.Random(seed)
    out, x = [], x0
    while x < x1:
        x2 = min(x + r.uniform(12, 18), x1)
        out.append((x, x2, z_mid + r.uniform(-wobble, wobble)))
        x = x2
    return out


def pin(edges, x, z):
    """Moves the edge piece under `x` to `z`, so a ramp's foot lines up with the tier edge."""
    return [(a, b, z if a <= x <= b else ez) for (a, b, ez) in edges]


def edge_z(edges, x):
    for (x0, x1, z) in edges:
        if x0 <= x <= x1:
            return z
    return edges[-1][2]


def subtract(rects, hole):
    hx0, hx1, hz0, hz1 = hole
    out = []
    for (x0, x1, z0, z1) in rects:
        if hx1 <= x0 or hx0 >= x1 or hz1 <= z0 or hz0 >= z1:
            out.append((x0, x1, z0, z1))
            continue
        if z0 < hz0: out.append((x0, x1, z0, hz0))
        if hz1 < z1: out.append((x0, x1, hz1, z1))
        mz0, mz1 = max(z0, hz0), min(z1, hz1)
        if x0 < hx0: out.append((x0, hx0, mz0, mz1))
        if hx1 < x1: out.append((hx1, x1, mz0, mz1))
    return out


def tier_rects(edges, z_other, north_edge, holes=()):
    rects = [(x0, x1, z_other, ez) if north_edge else (x0, x1, ez, z_other) for (x0, x1, ez) in edges]
    for h in holes:
        rects = subtract(rects, h)
    return rects


PLATEAU_N = pin(pin(edge_line(87.0, 11, XW, LAKE[0]), R_MEADOW[0], R_MEADOW[2]), R_MEADOW_W[0], R_MEADOW_W[2])
HILLS_S = pin(pin(pin(edge_line(-3.0, 12, XW, LAKE[0]), R_HILLS[0], R_HILLS[2]), R_HILLS_W[0], R_HILLS_W[2]), R_HILLS_E[0], R_HILLS_E[2])
PLAINS_S = pin(edge_line(-110.0, 13, XW, XE, wobble=2.0), R_BASIN[0], R_BASIN[2])

T_MEADOW = subtract(subtract(subtract([(XW, XE, 60.0, 272.0)], HILL_OF_CHESBURG), LAKE_CUT), CHESBURG_FLOOR)
T_PLATEAU = tier_rects(PLATEAU_N, GORGE[1], True, [notch(R_MEADOW), notch(R_MEADOW_W)])
T_HILLS = tier_rects(HILLS_S, GORGE[0], False, [notch(R_HILLS), notch(R_HILLS_W), notch(R_HILLS_E)])
T_PLAINS = subtract(tier_rects(PLAINS_S, 12.0, False, [notch(R_BASIN)]), LAKE_CUT)
T_BASIN = subtract([(XW, XE, S_END, -100.0)], POOL)

# ================================================================== level-wide nodes
S.node('LevelEnvironment', type_='Node', props={'script': K.scr('level_environment'), 'config': K.res('res://world/outskirts_lighting.tres', 'Resource')})
S.node('Ambience', type_='Node', props={'script': K.scr('level_ambience'), 'stream': K.res('res://sounds/Ambience/grassland.ogg', 'AudioStream'), 'day_only': True})
S.node('AmbienceLayers', type_='Node', props={'script': K.scr('ambience_layers')})
S.node('TimeOfDay', type_='Node', props={'script': K.scr('time_of_day')})
S.node('Terrain', type_='Node3D', groups=['batch_terrain'])
for g in ('Ground', 'Road', 'Ramps', 'Gorge', 'Lake', 'Cliffs', 'Canyon', 'Mountains', 'Range', 'Backdrop', 'Landforms', 'Climbs'):
    # the far mountain ring is never inside the shadow range; its shadows only reached play with the sun low
    S.node(g, 'Terrain', type_='Node3D', props={'script': K.scr('shadowless')} if g == 'Backdrop' else None)
S.node('Bounds', type_='Node3D')
S.node('Spawnpoints', type_='Node3D')
S.node('Props', type_='Node3D')
for g in ('Trees', 'Plants', 'Desert', 'Interactives', 'Fences'):
    S.node(g, 'Props', type_='Node3D')
S.node('TreeVariation', 'Props/Trees', type_='Node', props={'script': K.scr('tree_variation')})

# ================================================================== the tiers
CAP = 0.25


def tier(rects, top, body, cap, name):
    """A tier: a rock body with a coloured top, so its cliffs read as stone."""
    for (x0, x1, z0, z1) in rects:
        if body is None:
            K.tiles(cap, x0, x1, z0, z1, -14, top, name)
        else:
            K.tiles(body, x0, x1, z0, z1, -14, top - CAP, name + 'Rock')
            K.tiles(cap, x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15, top - CAP, top, name)


tier(T_MEADOW, 0.0, None, G, 'Meadow')
tier(T_PLATEAU, 4.0, ROCK, G, 'Plateau')
tier(T_HILLS, 4.0, ROCK, G, 'Hills')
tier(T_PLAINS, 0.0, ROCK, DRY, 'Plains')
tier(T_BASIN, BASIN_Y, STONE, SAND, 'Basin')

for r in RAMPS:
    x, zt, zb, yt, yb, w = r
    assert ramp_angle((x, yb, zb), (x, yt, zt)) < 22, r
    mat = STONE if yb < -1 else ROCK
    K.ramp(mat, (x, yb, zb), (x, yt, zt), w)
    a, b, c, d = notch(r)
    K.block(mat, a, b, -14, yb - 0.2, c, d, parent='Terrain/Ramps', name='RampBed')
    F.reserve(a, b, c, d, pad=2.0)

# ================================================================== the gorge
GZ = (GORGE[0] + GORGE[1]) / 2
K.block(DIRT, XW, LAKE[0], -14, BED_Y, GORGE[0], GORGE[1], parent='Terrain/Gorge', name='GorgeBed')
for (z0, z1) in ((GORGE[1] - 1.6, GORGE[1]), (GORGE[0], GORGE[0] + 1.6)):   # narrow stone banks along the water
    K.block(ROCK, XW, LAKE[0], BED_Y, BANK_TOP, z0, z1, parent='Terrain/Gorge', name='Bank')
F.flood(XW, LAKE[0], GORGE[0], GORGE[1], RIVER_Y)   # the river
# stepping stones, so you can wade across downstream
for i, x in enumerate((-40, -37.5, -35, -32.6)):
    zz = GORGE[0] + 2.5 + i * 3.0
    K.block(ROCK, x - 0.9, x + 0.9, BED_Y, RIVER_Y + 0.35, zz - 0.9, zz + 0.9, parent='Terrain/Gorge', yaw=rng.uniform(0, 40), name='SteppingStone')
# the road's stone bridge at the plateau's height, on two tall piers
K.block(ROCK, -3.0, 3.0, 3.45, 4.15, GORGE[0] - 1.5, GORGE[1] + 1.5, parent='Terrain/Gorge', name='BridgeDeck')
for pz in (27.0, 33.0):
    K.block(ROCK, -2.4, 2.4, BED_Y, 3.5, pz - 0.9, pz + 0.9, parent='Terrain/Gorge', name='BridgePier')
S.node('BridgeRails', 'Terrain/Gorge', type_='Node3D')
for sx in (-1, 1):
    z = GORGE[0] - 1.2
    while z < GORGE[1] + 1.4:
        S.node('Rail', 'Terrain/Gorge/BridgeRails', instance=FENCE, props={'transform': xf((sx * 2.85, 4.15, z + 1.3), yaw=90)})
        z += 2.6
# a rope bridge upstream
K.plank_bridge((-70.0, 4.02, GORGE[0] - 0.4), (-70.0, 4.02, GORGE[1] + 0.4), width=2.2, parent='Terrain/Gorge', name='RopeBridge')
# the broken bridge downstream: its old piers stand alone, a hop apart (the middle one's taller)
BB_X = 52.0
for (zc, top) in ((26.2, 4.0), (30.0, 5.6), (33.8, 4.0)):
    L.pillar(K, BB_X, zc, 2.4, BED_Y, top, ROCK, None, 'Terrain/Gorge', name='OldPier')
for (z0, z1) in ((GORGE[0] + 0.15, GORGE[0] + 1.0), (GORGE[1] - 1.0, GORGE[1] - 0.15)):   # stubs of the old deck, past the tiers' lips
    K.block(ROCK, BB_X - 2.2, BB_X + 2.2, 3.4, 4.0, z0, z1, parent='Terrain/Gorge', name='OldDeck')
K.chest('ChestBrokenBridge', BB_X, 5.8, 30.0, 90, 'outskirts_broken_bridge_chest', 'health_potion', 2)
# ladders down both walls to the banks (and back up)
for x in (-22.0, 26.0, -104.0):
    K.ladder(x, BANK_TOP, GORGE[1] - 0.2, 180, 4.0 - BANK_TOP + 0.5)   # tier faces carry a 0.15 m lip at the top
    K.ladder(x + 9.0, BANK_TOP, GORGE[0] + 0.2, 0, 4.0 - BANK_TOP + 0.5)

# ================================================================== the lake
LX0, LX1, LZ0, LZ1 = LAKE
K.block(DIRT, LX0, LX1, -14, BED_Y, LZ0, LZ1, parent='Terrain/Lake', name='LakeBed')
BEACH = BANK_TOP
for (x0, x1, z0, z1) in [(87.0, 214.0, LZ0, -24.5), (87.0, 94.0, -24.5, GORGE[0] - 2.0), (87.0, 94.0, GORGE[1] + 2.0, LZ1),
                         (94.0, 212.0, 71.0, LZ1)]:   # the far shore is the range's cliffs, straight out of the water
    K.layer(STONE, SAND, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, BED_Y, BEACH, parent='Terrain/Lake', name='Beach', lip=0.0)
F.flood(LX0, LX1, LZ0, LZ1, RIVER_Y)   # the water
# stairs down to the beach from the plains (south) and the meadow (north); a ladder from the hills
L.stairs(K, (112.0, 0.0, LZ0 + 0.15), (112.0, BEACH, LZ0 + 5.15), 6.0, ROCK, 'Terrain/Lake')
L.stairs(K, (128.0, 0.0, LZ1), (128.0, BEACH, LZ1 - 5.0), 6.0, ROCK, 'Terrain/Lake')
K.ladder(LX0 + 0.2, BEACH, 8.0, 90, 4.0 - BEACH + 0.6, parent='Terrain/Lake')    # up the hills' east face
K.ladder(LX0 + 0.2, BEACH, 56.0, 90, 4.0 - BEACH + 0.6, parent='Terrain/Lake')   # up the plateau's
ISLE = -1.8
# Tower Isle, with a tall ruin and a spiral of ledges up it
K.layer(STONE, G, 122.0, 20.0, 16.0, 16.0, BED_Y, ISLE, parent='Terrain/Lake', name='TowerIsle')
tower_top = L.spiral_tower(K, 122.0, 20.0, ISLE, 11, ROCK, 'Terrain/Lake', start_face=2, name='LakeTower')
K.chest('ChestLakeTower', 122.0, tower_top + 0.2, 20.0, 0, 'outskirts_lake_chest', 'medium_backpack')
# Heron Isle to the north, a ferry between them, stepping stones from the north beach
K.layer(STONE, G, 118.0, 53.0, 16.0, 14.0, BED_Y, ISLE, parent='Terrain/Lake', name='HeronIsle')
K.mover(118.0, ISLE, 46.0 - 1.5 - 0.3, (0.0, 0.0, -(46.0 - 28.0 - 3.6)), period=10.0, pause=1.6, parent='Terrain/Lake', name='Ferry')
for (sx, sz) in ((118.6, 68.4), (117.4, 65.2), (118.2, 62.0)):
    L.pillar(K, sx, sz, 2.2, BED_Y, -2.35, STONE, None, 'Terrain/Lake', yaw=rng.uniform(0, 30), name='Stone')
# a path of stone pillars from the south beach out to Tower Isle
for i in range(9):
    t = i / 8
    px, pz = 104.0 + 12.0 * t + 3.0 * math.sin(t * 5.0), -23.0 + 32.0 * t
    L.pillar(K, px, pz, 2.2, BED_Y, -2.2 + 0.7 * math.sin(i * 1.3), STONE, None, 'Terrain/Lake', yaw=rng.uniform(0, 40), name='Stone')
LAKE_SPOT = (112.0, 0.0, -38.0)

# ================================================================== Chesburg's hill (the Gatewood) and the ranges round the edge
# Leaving Chesburg you come out inside its hill, in the walled-in Gatewood: a forest maze and a
# pit to cross before the old gate opens onto the valley (see gatewood.py).
GWOOD = Gatewood(K, {'trees': TREES, 'bush': BUSH, 'berry': BERRY, 'grass': GRASS_TUFTS, 'flowers': FLOWERS,
                     'flower_names': FLOWER_NAMES, 'rocks': ROCKS, 'log': LOG, 'stumps': STUMPS})
GWOOD.build()
C = 'Terrain/Cliffs'
# knobbly foot of the hill on its outer sides (the west one north of the climb)
for (sx, z0, z1) in ((-1, 176.0, 206.0), (1, 126.0, 206.0)):
    z = z0
    while z < z1:
        z2 = min(z + rng.uniform(9, 16), z1)
        d = rng.uniform(3, 7)
        x0, x1 = sorted((sx * 48.0, sx * (48.0 + d)))
        K.layer(ROCK, G, (x0 + x1) / 2, (z + z2) / 2, x1 - x0, z2 - z, -2.0, rng.uniform(5, 16), parent=C, name='HillFoot')
        z = z2

# the canyon pass at the basin's south end (it bends east past the gate)
B = BASIN_Y
CN = 'Terrain/Canyon'
K.block(STONE, -25.0, -5.5, -14, B + 34, -300, -250, parent=CN, name='CanyonWest')
K.block(STONE, 5.5, 25.0, -14, B + 30, -300, -273, parent=CN, name='CanyonEast')
K.block(STONE, 14.0, 25.0, -14, B + 30, -273, -250, parent=CN, name='CanyonEast')
K.block(STONE, -6.0, 16.0, -14, B + 34, -300, -281, parent=CN, name='CanyonEnd')
K.block(STONE, 5.5, 14.0, -14, B + 26, -266, -250, parent=CN, name='CanyonBendWall')
for i in range(7):
    x = rng.choice((-1, 1)) * rng.uniform(3.6, 5.0)
    z = rng.uniform(-264, -250)
    h = rng.uniform(0.8, 2.2)
    K.block(STONE, x - h * 0.6, x + h * 0.6, B - 0.2, B + h, z - h * 0.7, z + h * 0.7, parent=CN, yaw=rng.uniform(0, 60), name='Boulder')

# ================================================================== mountains you can climb
# Each is a cluster of rock columns (rock.Mountain) with a route of platforming up it
# (route.Route); the route settles each column's height as it gets onto its top, so the
# terraces are where the climb goes. A layout whose route doesn't work out is tried again with
# the next seed. Once every route is in, the columns nobody climbs get their heights, and side
# towers, needles, buttresses, roofs and fallen blocks grow on wherever they keep clear of all
# of them. Each climb ends at a chest.
M = 'Terrain/Mountains'
ROUTES = []
MOUNTAINS = []   # (mountain, name, rng)


def in_valley(x, z, margin=4.0):
    """Inside the valley's outline, at least `margin` from the range line."""
    if not R.contains(VALLEY, x, z):
        return False
    return all(math.hypot(x - px, z - pz) >= margin for (px, pz) in RANGE_LINE)


def big():
    """A roomy ledge (a mushroom's, a run-up's)."""
    return dict(size=6.4, aspect=1.2)


def climb(name, seed, spine, ground, cols, plan, cap="grass", dir=1, tries=80):
    """Tries layouts (cols(rng) -> column footprints round `spine`) until `plan(route)` gets
    up one. Returns (mountain, route, rng)."""
    for k in range(tries):
        r = random.Random(seed * 1000 + k)
        mtn = R.Mountain(spine[0], spine[1], cols(r), ground, 'rock', cap, SNOW)
        route = Route(K, name, mtn, r, parent=M, dir=dir)
        try:
            plan(route)
        except AssertionError as e:
            print('  %s layout %d: %s' % (name, k, e))
            continue
        print('%s: layout %d, top %.1f m, %d links, terraces at %s' % (name, k, mtn.top, len(route.links),
                                                                         ', '.join('%.0f' % c.y1 for c in route.settled)))
        ROUTES.append(route)
        MOUNTAINS.append((mtn, name, r))
        return mtn, route, r
    raise SystemExit('%s: no layout worked out' % name)


# Grey Peak, the long climb, on the plateau's west end (~126 m): ledges up a pillar of rock, a
# vine to its top, sheer steps, the Shoulder (a checkpoint), a long jump, loose blocks, a vine
# across a gap, the Eyrie (another checkpoint), an updraft up a cliff, a knife-edge, more loose
# rock and a last sheer step.
def grey_plan(g):
    g.start(0.0, 4.0)
    g.hops(4, rise=(1.1, 1.5))
    g.onto('vine', 9.0)
    g.hops(3)
    g.high(3.8)
    g.high(4.1)
    g.hops(2, size=(4.0, 4.6))
    g.checkpoint(g.onto('hop', 1.3), 'outskirts_grey_shoulder', 'Grey Peak Shoulder', REGION)
    g.hop(0.2, 1.6, size=3.6, aspect=2.2)
    g.long()
    g.crumbles(5)
    g.vine(6, leap=True)
    g.onto('vine', 6.0)
    g.hops(3)
    g.high(4.0)
    g.checkpoint(g.onto('hop', 1.2), 'outskirts_grey_eyrie', 'Grey Peak Eyrie', REGION)
    g.hops(1)
    g.onto('updraft', 26.0)
    g.hops(2)
    g.ridge(5)
    g.high(4.2)
    g.crumbles(4, rise=(0.6, 1.0))
    g.vine(7, leap=True)
    g.onto('hop', 1.3)
    g.top_out(126.0)


grey, g, rg = climb('GreyPeak', 41, (-178.0, 66.0), 4.0,
                    lambda r: R.massif(r, -178.0, 66.0, [(3, 34.0, 28.0, 58.0, (0.05, 0.16)), (3, 27.0, 22.0, 46.0, (0.16, 0.34)),
                                                         (3, 21.0, 17.0, 36.0, (0.34, 0.52)), (3, 16.0, 13.0, 27.0, (0.52, 0.72)),
                                                         (3, 13.0, 10.0, 19.0, (0.72, 0.95))],
                                       keep=lambda x, z: z > 42.0 and in_valley(x, z, 6.0)),
                    grey_plan)
GREY_FOOT = g.plats[0]


# The West Ridge above the plains (~95 m, long north to south): ledges, a long jump, a vine to
# a terrace, an updraft, loose rock, sheer steps, the Saddle (a checkpoint), a second updraft,
# the crest, a vine.
def ridge_plan(w):
    w.start(0.0, 0.0)
    w.hops(3)
    w.hop(0.3, 1.6, size=3.6, aspect=2.2)
    w.long()
    w.hop(1.0, 1.6)
    w.onto('vine', 8.0)
    w.hops(2)
    w.onto('updraft', 22.0)
    w.crumbles(5)
    w.high(3.6)
    w.high(4.0)
    w.checkpoint(w.onto('hop', 1.2), 'outskirts_ridge_saddle', 'West Ridge Saddle', REGION)
    w.hops(1)
    w.onto('updraft', 22.0)
    w.ridge(6)
    w.crumbles(4)
    w.vine(7, leap=True)
    w.top_out(95.0)


ridge, w, rw = climb('WestRidge', 52, (-184.0, -60.0), 0.0,
                     lambda r: R.massif(r, -184.0, -60.0, [(3, 18.0, 15.0, 58.0, (0.05, 0.18)), (3, 15.0, 13.0, 48.0, (0.18, 0.38)),
                                                          (2, 12.0, 10.0, 38.0, (0.38, 0.58)), (2, 10.0, 8.5, 30.0, (0.58, 0.78)),
                                                          (2, 8.0, 7.0, 22.0, (0.78, 0.95))],
                                        along=0.0, turn=22.0, aspect=(1.5, 2.4), keep=lambda x, z: -104.0 < z < -10.0 and in_valley(x, z, 6.0)),
                     ridge_plan, cap='dry', dir=-1)
RIDGE_FOOT = w.plats[0]


# The Twins in the north-west woods: up the west spire (~74 m) on giant mushrooms and vines,
# over a plank bridge in the sky to a ledge on the east one, and up that (~92 m) to the top.
TWIN_W, TWIN_E = (-164.0, 168.0), (-122.0, 210.0)


def twin_cols(spine, other):
    """The two spires keep to their own sides (a gap of air between them for the bridge)."""
    return lambda r: R.massif(r, spine[0], spine[1], [(2, 18.0, 15.0, 28.0, (0.05, 0.2)), (2, 14.0, 12.0, 23.0, (0.2, 0.42)),
                                                    (2, 11.0, 10.0, 18.0, (0.42, 0.65)), (3, 9.0, 7.5, 14.0, (0.65, 0.95))],
                              keep=lambda x, z: in_valley(x, z, 5.0) and math.hypot(x - other[0], z - other[1]) > 33.0)


def west_twin_plan(t):
    t.start(-0.4, 0.0)
    t.hops(2)
    t.hop(1.0, 1.6, **big())
    t.mushroom(8.0)
    t.onto('hop', 1.3)
    t.hops(2)
    t.vine(8)
    t.onto('vine', 6.0)
    t.hop(1.0, 1.6, **big())
    t.mushroom(8.5)
    t.hop(1.0, 1.6, **big())
    t.onto('mushroom', 8.0)
    t.hops(2)
    t.vine(7)
    t.top_out(74.0)


west_twin, t, rt = climb('WestTwin', 63, TWIN_W, 0.0, twin_cols(TWIN_W, TWIN_E), west_twin_plan)
TWIN_FOOT = t.plats[0]
west_top = t.summit()
west_twin.finalize(rt)   # now, so the bridge knows what's below it


def east_twin_plan(e):
    ex_, ez_ = e.M.cx, e.M.cz
    perch = e.perch(math.atan2(west_top.cz - ez_, west_top.cx - ex_), west_top.top, size=7.0)
    e.checkpoint(perch, 'outskirts_sky_bridge', 'The Sky Bridge', REGION)
    # the bridge: from the edge of the west spire's top to the edge of the perch, level
    ux, uz, dist = west_top.toward(perch)
    p0 = (west_top.cx + ux * (west_top.edge(ux, uz) - 0.3), west_top.top + 0.03, west_top.cz + uz * (west_top.edge(ux, uz) - 0.3))
    p1 = (perch.cx - ux * (perch.edge(-ux, -uz) - 0.3), west_top.top + 0.03, perch.cz - uz * (perch.edge(-ux, -uz) - 0.3))
    path = e._path((p0[0], p0[2], west_top.top + 0.1), (p1[0], p1[2], west_top.top + 0.1))
    assert not any(west_twin.inside(x, z, y + hh, 0.3) for (x, z, y) in path for hh in (0.3, 1.0) if not R.contains(west_top.pts, x, z)), 'the west spire is in the way of the bridge'
    e._do(K.plank_bridge, p0, p1, width=2.2, parent=e.parent, name='SkyBridge')
    e.cur = west_top
    e.walk_to(perch, path)
    e.cur = perch
    e.hops(2)
    e.vine(6, leap=True)
    e.onto('hop', 1.3)
    e.crumbles(3)
    e.top_out(92.0)


east_twin, e, re_ = climb('EastTwin', 64, TWIN_E, 0.0, twin_cols(TWIN_E, TWIN_W), east_twin_plan, dir=-1)


# Toadstool Peak beyond the mushroom forest (~82 m): giant mushrooms on its ledges bounce you
# up from one terrace to the next, between loose rock and vines.
def toad_plan(m):
    m.start(math.pi, 0.0)
    m.hops(2)
    m.hop(1.0, 1.6, **big())
    m.mushroom(8.5)
    m.onto('hop', 1.3)
    m.hops(2)
    m.hop(1.0, 1.6, **big())
    m.onto('mushroom', 8.5)
    m.crumbles(4)
    m.vine(6, leap=True)
    m.hop(1.0, 1.6, **big())
    m.mushroom(8.5)
    m.onto('hop', 1.2)
    m.hops(2)
    m.vine(8)
    m.hop(1.0, 1.6, **big())
    m.onto('mushroom', 8.0)
    m.top_out(82.0)


toad, m, rm = climb('ToadstoolPeak', 74, (184.0, 164.0), 0.0,
                    lambda r: R.massif(r, 184.0, 164.0, [(3, 24.0, 20.0, 40.0, (0.05, 0.18)), (3, 18.0, 15.0, 32.0, (0.18, 0.4)),
                                                         (2, 14.0, 12.0, 25.0, (0.4, 0.62)), (3, 10.0, 8.0, 17.0, (0.62, 0.95))],
                                       keep=lambda x, z: z > 84.0 and in_valley(x, z, 6.0)),
                    toad_plan, dir=-1)
TOAD_FOOT = m.plats[0]


def clear_of_routes(solid, margin=3.0):
    return all(r.keeps_clear(solid, margin) for r in ROUTES)


def extra_fits(grp):
    """An extra piece stays in the valley (off the gorge, the lake) and clear of every climb."""
    for b in grp.blocks:
        if b.y0 < 2.0 and not all(in_valley(x, z, 3.0) and F.zone_at(x, z) not in ('water',) for (x, z) in b.corners()):
            return False
    return clear_of_routes(grp, 1.5)


SUMMIT_LOOT = {'GreyPeak': ('ChestGreyPeak', 'outskirts_peak_chest', 'steel_sword', 1),
               'WestRidge': ('ChestWestRidge', 'outskirts_ridge_chest', 'round_shield', 1),
               'EastTwin': ('ChestTwinPeak', 'outskirts_nw_peak_chest', 'apprentice_staff', 1),
               'ToadstoolPeak': ('ChestToadstool', 'outskirts_toadstool_chest', 'spirit_elixir', 2)}
for (mtn, name, r) in MOUNTAINS:
    mtn.finalize(r)
for (mtn, name, r) in MOUNTAINS:
    n = mtn.add_extras(R.extras(r, mtn), extra_fits)
    print('%s: %d extra pieces' % (name, n))
for route in ROUTES:
    route.commit()
for (mtn, name, r) in MOUNTAINS:
    mtn.write(K, name, M)
for route in ROUTES:
    if route.name in SUMMIT_LOOT:
        nm, cid, loot, count = SUMMIT_LOOT[route.name]
        top = route.summit()
        K.chest(nm, top.cx, top.top + 0.2, top.cz, rng.uniform(0, 360), cid, loot, count)
# ================================================================== the Rise climb: shelves up the west wall of Chesburg's hill
for i in range(6):
    z0 = 124.0 + 6.0 * i
    K.layer(ROCK, G, -50.5, z0 + 2.0, 5.0, 4.0, -1.0, 1.6 * (i + 1), parent='Terrain/Climbs', name='Shelf')   # 2 m apart, 1.6 m up
    F.reserve(-56.0, -48.0, z0 - 1.0, z0 + 5.0)
K.layer(ROCK, G, -53.0, 166.0, 10.0, 12.0, -1.0, 11.2, parent='Terrain/Climbs', name='Alcove')
K.chest('ChestAlcove', -54.0, 11.4, 169.0, 90, 'outskirts_alcove_chest', 'greater_health_potion')
S.node('AlcoveTree', 'Props/Trees', instance=TREES[0], props={'transform': xf((-55.5, 11.2, 162.8), yaw=30, scale=0.8)})
K.ladder(-58.2, 0.0, 166.0, -90, 11.8)
F.reserve(-62.0, -48.0, 158.0, 175.0)

# ================================================================== the plateau: a ladder and boulder steps up its north face; the farm
ez = edge_z(PLATEAU_N, -30.0)
K.ladder(-30.0, 0.0, ez + 0.2, 0, 4.5)
ez2 = edge_z(PLATEAU_N, 32.0)
K.layer(ROCK, G, 32.0, ez2 + 4.5, 3.0, 3.0, -1.0, 1.7, parent='Terrain/Climbs', name='Boulder')
K.layer(ROCK, G, 32.25, ez2 + 1.4, 3.5, 2.4, -1.0, 3.2, parent='Terrain/Climbs', name='Boulder')
FX, FZ = 32.0, 60.0
for r in range(5):
    K.slab(K.NC_DIRT, FX, FZ - 8 + r * 4, 18, 2.4, 4.12, parent='Terrain/Ground', name='Furrow')
F.reserve(FX - 11, FX + 11, FZ - 11, FZ + 11)

# ================================================================== the hills: the crag and the camp
CGX, CGZ = -46.0, 8.0
K.layer(ROCK, G, CGX, CGZ, 10.0, 10.0, 3.0, 11.0, parent='Terrain/Climbs', name='Crag')
K.ladder(CGX + 5.2, 4.0, CGZ + 1.0, 90, 7.6)
K.chest('ChestCrag', CGX - 1.5, 11.2, CGZ - 1.0, 90, 'outskirts_crag_chest', 'shield_salve', 2)
S.node('CragTree', 'Props/Trees', instance=TREES[2], props={'transform': xf((CGX - 2.5, 11.0, CGZ + 2.5), yaw=40, scale=0.85)})
F.reserve(CGX - 7, CGX + 7, CGZ - 7, CGZ + 7)
CX, CZ = 18.0, 14.0
F.reserve(CX - 6, CX + 6, CZ - 7, CZ + 5)

# ================================================================== the plains: ruined tower, arch, old fort, mesas
LF = 'Terrain/Landforms'
RX, RZ = -34.0, -42.0
L.spiral_tower(K, RX, RZ, 0.0, 7, ROCK, LF, merlons=True, name='Ruin')
K.chest('ChestTower', RX, 14.2, RZ, 0, 'outskirts_tower_chest', 'glow_shard', 2)
for (x0, x1, z0, z1, h) in [(-9, -4, -8, -7, 3.2), (-1, 9, -8, -7, 2.0), (-9, -8, -8, 3, 3.8), (-9, -8, 5, 8, 1.2),
                            (8, 9, -8, -2, 2.6), (8, 9, 2, 8, 1.6), (-9, 2, 7, 8, 2.4), (5, 9, 7, 8, 0.9)]:
    K.block(ROCK, RX + x0, RX + x1, -0.5, h, RZ + z0, RZ + z1, parent=LF, name='RuinWall')
K.block(K.NC_ROCK, RX - 8, RX + 8, 0.0, 0.11, RZ - 7, RZ + 7, parent=LF, name='RuinFloor')
F.reserve(RX - 10, RX + 10, RZ - 9, RZ + 9)

AX, AZ = 13.0, -32.0   # a rock arch over the road, a vine wall up its west pillar
for sx in (-1, 1):
    K.block(ROCK, AX + sx * 6.5 - 1.4, AX + sx * 6.5 + 1.4, -1, 7.0, AZ - 1.4, AZ + 1.4, parent=LF, name='ArchPillar')
K.block(ROCK, AX - 8.2, AX + 8.2, 7.0, 8.6, AZ - 1.4, AZ + 1.4, parent=LF, name='ArchSpan')
K.block(K.NC_DRY, AX - 8.1, AX + 8.1, 8.57, 8.78, AZ - 1.3, AZ + 1.3, parent=LF, name='ArchCap')
K.vine_wall(AX - 6.5, 0.0, AZ + 1.46, 8.8, 0, parent=LF)
K.chest('ChestArch', AX, 8.85, AZ, 90, 'outskirts_arch_chest', 'old_coin', 3)
F.reserve(AX - 10, AX + 10, AZ - 3, AZ + 3)

# the old fort: walls you can walk along, corner towers, a breach in the south wall
FTX, FTZ, FW, FD = 40.0, -78.0, 28.0, 24.0
FT = 'Terrain/Landforms/Fort'
K.group(FT)
WALL_T, WALL_H, TOWER_H = 1.8, 4.0, 7.0
fx0, fx1, fz0, fz1 = FTX - FW / 2, FTX + FW / 2, FTZ - FD / 2, FTZ + FD / 2
walls = [(fx0, fx1, fz1 - WALL_T, fz1),                        # north
         (fx0, FTX - 3.0, fz0, fz0 + WALL_T), (FTX + 4.0, fx1, fz0, fz0 + WALL_T),   # south, with a breach
         (fx1 - WALL_T, fx1, fz0 + WALL_T, fz1 - WALL_T),      # east
         (fx0, fx0 + WALL_T, fz0 + WALL_T, FTZ - 2.8), (fx0, fx0 + WALL_T, FTZ + 2.8, fz1 - WALL_T)]   # west, with the gate
for (x0, x1, z0, z1) in walls:
    K.layer(STONE, None, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, -0.5, WALL_H, parent=FT, name='Wall')
for (dx, dz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    tx, tz = FTX + dx * (FW / 2 - 1.4), FTZ + dz * (FD / 2 - 1.4)
    K.layer(STONE, None, tx, tz, 4.4, 4.4, -0.5, TOWER_H, parent=FT, name='CornerTower')
    for mx, mz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        K.box(STONE, tx + mx * 1.8, tz + mz * 1.8, 0.8, 0.8, TOWER_H, TOWER_H + 0.8, parent=FT, name='Merlon')
    # a ladder from the wall walk (north / south walls) up the tower's inner side
    K.ladder(tx - dx * 2.33, WALL_H, FTZ + dz * (FD / 2 - WALL_T / 2), 90 if dx < 0 else -90, TOWER_H - WALL_H + 0.6, parent=FT)
L.stairs(K, (FTX - 6.0, 0.0, fz1 - WALL_T - 1.5), (FTX + 6.0, WALL_H, fz1 - WALL_T - 1.5), 3.0, STONE, FT)   # along the north wall, step off onto its walk
K.block(K.NC_ROCK, fx0 + 1, fx1 - 1, 0.0, 0.11, fz0 + 1, fz1 - 1, parent=FT, name='FortFloor')
K.chest('ChestFort', fx1 - 1.4, TOWER_H + 0.2, fz0 + 1.4, -45, 'outskirts_fort_chest', 'shield_restore')
F.reserve(fx0 - 2, fx1 + 2, fz0 - 2, fz1 + 2)

# the mesas east of the fort, the first two joined by a plank bridge; the third, down in the basin, has a lift
MA = (76.0, 98.0, -70.0, -46.0, 10.0)
MB = (110.0, 134.0, -96.0, -74.0, 15.0)
MC = (112.0, 142.0, -150.0, -124.0, 22.0)
for (x0, x1, z0, z1, top), base, nm in ((MA, 0.0, 'MesaA'), (MB, 0.0, 'MesaB'), (MC, BASIN_Y, 'MesaC')):
    K.layer(STONE, K.DRY, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, base - 2.0, top, parent=LF, name=nm)
    for _ in range(3):   # knobbly lower lobes
        side = rng.choice([0, 1, 2])
        bx = L.Box((x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2, top)
        fx, fz, half, (ax, az), (ox, oz) = bx.face(side)
        a = rng.uniform(-half * 0.6, half * 0.6)
        ln, out = rng.uniform(5, 9), rng.uniform(1.5, 3.0)
        sxz = (ln, 2 * out) if oz != 0 else (2 * out, ln)
        K.layer(STONE, K.DRY, fx + ax * a, fz + az * a, sxz[0], sxz[1], base - 2.0, top - rng.uniform(2.5, 5.0), yaw=rng.uniform(-12, 12), parent=LF, name=nm + 'Lobe')
for i, (zz, top) in enumerate([(-50.0, 1.8), (-54.5, 3.6), (-59.0, 5.4), (-63.5, 7.2), (-67.0, 8.6)]):   # ledges up Mesa A's west face
    K.box(STONE, MA[0] - 1.2, zz, 2.8, 2.8, top - 0.6, top, parent=LF, name='MesaLedge')
F.reserve(MA[0] - 4, MA[0], MA[2], MA[3])
K.plank_bridge((MA[1] - 0.5, MA[4], -66.0), (MB[0] + 0.5, MB[4], -78.0), width=2.0, parent=LF)
K.mover(MC[0] - 1.5 - 0.15, BASIN_Y + 0.3, -137.0, (0.0, MC[4] - BASIN_Y - 0.3, 0.0), period=14.0, pause=2.0, parent=LF, name='MesaLift')
K.chest('ChestMesa', 90.0, MA[4] + 0.2, -58.0, -90, 'outskirts_mesa_chest', 'shield_salve', 2)
K.chest('ChestHighMesa', 130.0, MC[4] + 0.2, -140.0, -90, 'outskirts_high_mesa_chest', 'spirit_elixir')

# ================================================================== the NE mushroom forest: bounce up to a treetop walk
NE = 'Terrain/Landforms/Canopy'
K.group(NE)
canopy = [(72.0, 124.0, 7.0, 5.0), (86.0, 133.0, 9.0, 4.4), (100.0, 126.0, 11.0, 4.4), (112.0, 139.0, 13.0, 4.4), (124.0, 152.0, 15.0, 6.0)]
for i, (px, pz, top, size) in enumerate(canopy):
    L.pillar(K, px, pz, size, -1.0, top, ROCK, G, NE, yaw=0.0, name='Stump')
    if i > 0:   # a plank bridge from the last one
        qx, qz, qtop, qs = canopy[i - 1]
        d = math.hypot(px - qx, pz - qz)
        ux, uz = (px - qx) / d, (pz - qz) / d
        K.plank_bridge((qx + ux * (qs / 2 - 0.3), qtop, qz + uz * (qs / 2 - 0.3)),
                       (px - ux * (size / 2 - 0.3), top, pz - uz * (size / 2 - 0.3)), width=1.8, parent=NE)
K.chest('ChestCanopy', 124.0, 15.2, 152.0, 180, 'outskirts_canopy_chest', 'glow_shard', 3)
# the giant mushrooms: one beside the first stump, more to find
for (mx, mz, sc) in ((66.5, 121.5, 2.6), (95.0, 150.0, 2.2), (60.0, 160.0, 2.4), (132.0, 118.0, 2.2), (80.0, 182.0, 2.8)):
    K.mushroom(mx, 0.0, mz, scale=sc, bounce=1.9, name='GiantMushroom')
for i in range(26):   # small ones
    for _ in range(30):
        mx, mz = rng.uniform(56, 144), rng.uniform(94, 198)
        s = F.flat(mx, mz, 1.6)
        if s:
            K.mushroom(mx, s[0], mz, scale=rng.uniform(0.8, 1.4))
            break

# ================================================================== the basin: oasis, the great arch, the hoodoo forest
BS = 'Terrain/Landforms/Basin'
K.group(BS)
K.block(DIRT, POOL[0] - 0.5, POOL[1] + 0.5, -14, BASIN_Y - 3.2, POOL[2] - 0.5, POOL[3] + 0.5, parent=BS, name='PoolBed')
for (x0, x1, z0, z1) in [(-10, 10, -9, -7.6), (-10, 10, 7.6, 9), (-10, -8.6, -7.6, 7.6), (8.6, 10, -7.6, 7.6)]:
    K.block(STONE, OX + x0, OX + x1, BASIN_Y - 3.4, BASIN_Y + 0.35, OZ + z0, OZ + z1, parent=BS, name='PoolRim')
F.flood(*POOL, BASIN_Y)
F.reserve(OX - 12, OX + 12, OZ - 11, OZ + 11)
# the great arch over the road: a spiral of ledges up its west leg
GAZ = -205.0
GA_TOP = BASIN_Y + 1.75 * 12
for sx in (-1, 1):
    K.box(STONE, sx * 14.0, GAZ, 5.0, 5.0, BASIN_Y - 1.0, GA_TOP - 1.6, parent=BS, name='GreatArchLeg')
K.block(STONE, -16.5, 16.5, GA_TOP - 1.6, GA_TOP, GAZ - 2.5, GAZ + 2.5, parent=BS, name='GreatArchSpan')
K.block(K.NC_SAND, -16.4, 16.4, GA_TOP - 0.03, GA_TOP + 0.18, GAZ - 2.4, GAZ + 2.4, parent=BS, name='GreatArchCap')
for i in range(11):
    fx, fz = L.SIDES[(1 + i) % 4]
    h = BASIN_Y + 1.75 * (i + 1)
    w, d = (4.4, 1.3) if fz != 0 else (1.3, 4.4)
    K.box(STONE, -14.0 + fx * 3.15, GAZ + fz * 3.15, w, d, h - 0.5, h, parent=BS, name='GreatArchLedge')
K.chest('ChestGreatArch', 0.0, GA_TOP + 0.2, GAZ, 0, 'outskirts_great_arch_chest', 'spirit_elixir')
F.reserve(-21, -7, GAZ - 6, GAZ + 6)
F.reserve(7, 21, GAZ - 6, GAZ + 6)
# the hoodoo forest: hop from pillar to pillar up to the Needle
hx, hz, ang = -64.0, -132.0, math.radians(215)
for i in range(12):
    top = BASIN_Y + 1.5 * (i + 1)
    L.pillar(K, hx, hz, 3.0, BASIN_Y - 1.0, top, STONE, None, BS, yaw=rng.uniform(0, 30), name='Hoodoo')
    K.box(STONE, hx, hz, 3.5, 3.5, top - 0.35, top, yaw=rng.uniform(0, 45), parent=BS, name='HoodooCap')
    ang += rng.uniform(-0.35, 0.25)
    hx, hz = hx + math.sin(ang) * 4.5, hz + math.cos(ang) * 4.5
NEEDLE = (hx + math.sin(ang) * 0.8, hz + math.cos(ang) * 0.8, BASIN_Y + 1.5 * 13)
L.pillar(K, NEEDLE[0], NEEDLE[1], 5.0, BASIN_Y - 1.0, NEEDLE[2], STONE, None, BS, name='Needle')
K.chest('ChestHoodoo', NEEDLE[0], NEEDLE[2] + 0.2, NEEDLE[1], 0, 'outskirts_hoodoo_chest', 'spirit_elixir')
for i in range(34):   # taller ones for the skyline, too tall to climb
    for _ in range(40):
        tx, tz = rng.uniform(-144, -46), rng.uniform(-246, -118)
        if F.flat(tx, tz, 4.0):
            s, h = rng.uniform(2.5, 5.0), rng.uniform(8, 22)
            K.box(STONE, tx, tz, s, s, BASIN_Y - 1, BASIN_Y + h, yaw=rng.uniform(0, 90), parent=BS, name='TallHoodoo')
            K.box(STONE, tx, tz, s + 0.8, s + 0.8, BASIN_Y + h - 0.6, BASIN_Y + h, yaw=rng.uniform(0, 90), parent=BS, name='TallHoodooCap')
            F.reserve_disc(tx, tz, s)
            break

# ================================================================== roads and paths
ROAD = [   # (points, y): the main road on the flat parts
    ([(0, 124), (0, 104), (3, 92), (3, 86.4)], 0.0),
    ([(3, 69.6), (3, 66), (-3, 52), (0, 41.5)], 4.0),
    ([(0, 18.5), (5, 13), (9, 10.4)], 4.0),
    ([(9, -6.4), (12, -10), (14, -24), (12, -46), (2, -70), (-8, -86), (-8, -95.6)], 0.0),
    ([(-8, -110.4), (-6, -140), (0, -170), (4, -200), (0, -230), (0, -258)], BASIN_Y),
]
PATHS = [   # (points, y, sandy): narrower dirt paths off the road (four of them out to the mountains' feet)
    ([(-4, 100), (-40, 104), (-70, 118), (-92, 140), (-114, 150), (TWIN_FOOT.cx, TWIN_FOOT.cz)], 0.0, False),
    ([(4, 100), (40, 104), (62, 116), (92, 110), (118, 106), (146, 138), (TOAD_FOOT.cx, TOAD_FOOT.cz)], 0.0, False),
    ([(-3, 52), (-40, 58), (-72, 66), (-104, 70), (GREY_FOOT.cx, GREY_FOOT.cz)], 4.0, False),
    ([(9, 8), (40, 6), (60, 10), (84, 8)], 4.0, False),
    ([(12, -50), (18, -70), (25, -78)], 0.0, False),
    ([(14, -24), (44, -36), (72, -50)], 0.0, False),
    ([(-6, -140), (-40, -136), (-60, -132)], BASIN_Y, True),
    ([(1, -172), (36, -170)], BASIN_Y, True),
    ([(-84, -6.4), (-84, -20), (-90, -36), (-122, -50), (RIDGE_FOOT.cx, RIDGE_FOOT.cz)], 0.0, False),
]
for pts, y in ROAD:
    for i in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        ln = math.hypot(bx - ax, bz - az)
        yaw = math.degrees(math.atan2(bx - ax, bz - az))
        sandy = y < -1
        w = 4.6 if sandy else 4.2
        K.slab(K.NC_SAND_DARK if sandy else K.NC_ROCK, (ax + bx) / 2, (az + bz) / 2, w, ln + w * 0.6, y + 0.13 + 0.004 * (i % 3), yaw=yaw, parent='Terrain/Road', name='RoadPiece')
        if sandy:
            K.slab(K.NC_SAND, (ax + bx) / 2, (az + bz) / 2, w + 1.4, ln + w * 0.4, y + 0.115, yaw=yaw, parent='Terrain/Road', name='Verge')
    F.reserve_line(pts, 4.5)
for pts, y, sandy in PATHS:
    for i in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        ln = math.hypot(bx - ax, bz - az)
        yaw = math.degrees(math.atan2(bx - ax, bz - az))
        K.slab(K.NC_SAND_DARK if sandy else K.NC_MUD, (ax + bx) / 2, (az + bz) / 2, 2.6, ln + 1.6, y + 0.12 + 0.003 * (i % 3), yaw=yaw, parent='Terrain/Road', name='PathPiece')
    F.reserve_line(pts, 2.6)

# ================================================================== the range round the valley, and the far peaks behind it
# Tall peaks of blocks stand along RANGE_LINE, their valley-side walls on it: rock in the north
# and the west (tallest behind the mountains), sandstone round the basin, each a broad wall with
# its own taller parts (a tower set back, twin tops, a needle by a shoulder...). Each is checked
# against every climbing route (a peak may never crowd a ledge or a jump). Lower knobs stand out
# into the valley where the ground is free; a far, higher range rings it all for the skyline,
# and an invisible wall behind the range is the last word on where the level ends.
RG, BG = 'Terrain/Range', 'Terrain/Backdrop'
rr = random.Random(88)


def range_style(x, z):
    """(body, cap, height range, snow line) of the range at (x, z)."""
    if z < -112:
        return 'sandstone', 'sand', (160, 240), SNOW + 30
    if x < -150 and -20 < z < 135:
        return 'rock', 'grass', (230, 290), SNOW     # behind Grey Peak
    if x < -150 or (x > 150 and z > 110):
        return 'rock', 'grass', (200, 270), SNOW     # behind the West Ridge, the Twins, Toadstool Peak
    if z > 200 and abs(x) < 110:
        return 'rock', 'grass', (140, 210), SNOW     # either side of Chesburg's hill
    return 'rock', 'grass', (180, 250), SNOW


def free_ground(x, z, r):
    """Open ground nobody has claimed, all round (x, z) out to r."""
    for k in range(13):
        a = k / 12 * math.tau
        px, pz = (x, z) if k == 12 else (x + math.cos(a) * r, z + math.sin(a) * r)
        c = F._cell(px, pz)
        if c is None or F.res[c] or F.zone_at(px, pz) in ('water', 'road', 'none', 'rock', 'stone') or not R.contains(VALLEY, px, pz):
            return False
    return True


def put_group(grp, parent, name, body, cap, snow, collide=True):
    for blk in grp.blocks:
        R.put(K, blk, parent, name, body, cap, snow, collide=collide)


def convex_overlap(a, b):
    """Two convex outlines overlap (separating-axis test)."""
    for poly in (a, b):
        for i in range(len(poly)):
            (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % len(poly)]
            nx, nz = z1 - z0, x0 - x1
            pa = [nx * x + nz * z for (x, z) in a]
            pb = [nx * x + nz * z for (x, z) in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def on_town_floor(grp):
    """Any block of grp standing on Chesburg's floor (it's beyond our range, and its vista
    shows there)."""
    (x0, x1, z0, z1) = CHESBURG_FLOOR
    floor = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return any(convex_overlap(blk.corners(), floor) for blk in grp.blocks)


count = 0
for (x, z, nx, nz, tx, tz) in R.stations(RANGE_LINE, VALLEY_SIGN, (24, 34), rr):
    body, cap, hts, snow = range_style(x, z)
    ground = BASIN_Y if z < -112 else 0.0
    for attempt in range(5):
        h = rr.uniform(*hts) * (1 - 0.1 * attempt)
        pk = R.range_peak(rr, x, z, nx, nz, tx, tz, h, rr.uniform(34.0, 44.0), ground, set_back=6.0 * attempt)
        if clear_of_routes(pk):
            if not on_town_floor(pk):
                put_group(pk, RG, 'Peak', body, cap, snow)
                count += 1
            break
foot = 0
for (x, z, nx, nz, tx, tz) in R.stations(RANGE_LINE, VALLEY_SIGN, (34, 58), rr, start=14):
    body, cap, _, snow = range_style(x, z)
    ground = BASIN_Y if z < -112 else (4.0 if F.height(x - nx * 8, z - nz * 8) == 4.0 else 0.0)
    h, r = rr.uniform(12, 34), rr.uniform(8, 14)
    cx, cz = x - nx * r * 0.6, z - nz * r * 0.6
    if not free_ground(x - nx * r * 1.2, z - nz * r * 1.2, r * 0.6):
        continue
    hl = R.hill(rr, cx, cz, tx, tz, h, r, ground)
    if clear_of_routes(hl) and not on_town_floor(hl):
        put_group(hl, RG, 'Foothill', body, cap, snow)
        foot += 1
far = [(-8.0 + 440.0 * math.cos(a * math.tau / 72), -20.0 + 470.0 * math.sin(a * math.tau / 72)) for a in range(73)]   # a wide, plain ring
for (x, z, nx, nz, tx, tz) in R.stations(far, R.loop_sign(far[:-1]), (55, 75), rr):
    body, cap, _, snow = range_style(x, z)
    h = rr.uniform(300, 480)
    pk = R.range_peak(rr, x, z, nx, nz, tx, tz, h, rr.uniform(120.0, 160.0), -4.0, depth=(80.0, 140.0), strata=0)
    if not on_town_floor(pk):
        put_group(pk, BG, 'FarPeak', body, cap, snow + 40, collide=False)
for (x0, x1, z0, z1) in subtract([(-600.0, 600.0, -640.0, 600.0)], CHESBURG_FLOOR):   # Chesburg has its own ground
    S.node('FarGround', BG, instance=K.NC_GRASS, props={'transform': box_xf(((x0 + x1) / 2, -8.0, (z0 + z1) / 2), (x1 - x0, 2.0, z1 - z0))})
# The last word on where the level ends: 28 m out behind the range, and round the north end of
# Chesburg's hill. Points pushed out from the range's first and last stretches land inside the
# hill (the corner where range and hill meet bends the other way), so those are left out and the
# loop goes straight on round the hill's north end instead.
BOUNDS = [(52.0, GW.Z_NORTH + 28.0), (-52.0, GW.Z_NORTH + 28.0)] + \
    [(x, z) for (x, z) in R.offset_loop(VALLEY, 28.0)[2:] if not (abs(x) < 50.0 and z > HILL_OF_CHESBURG[2])]
R.invisible_wall(K, BOUNDS, 700.0, 'Bounds')
F.reserve_outside(VALLEY)
print('range: %d peaks, %d foothills' % (count, foot))

# ================================================================== passages between the landmarks
# The way from one landmark to the next runs between banks, through a lane, a cutting or a
# canyon (see passages.py), and each landmark opens up again at its end: the Twins and Toadstool
# Peak through wooded lanes from the gate's meadow, Grey Peak through a cutting across the
# plateau, the road down off the hills through the Narrows to the arch, down off the plains
# through a sandstone slot (the Sandgate) and on through a dry wash to the great arch, and the
# West Ridge up a boulder gully. Paths joining one get a way in; set pieces keep their ground.
PASS = Passages(K, {'trees': TREES, 'dry_trees': DRY_TREES, 'bush': BUSH, 'wind': K.scr('foliage_wind')}, clear_of_routes)
PASS.avoid_lines([pts for pts, y in ROAD] + [pts for pts, y, sandy in PATHS])
PASS.build('TwinwoodLane', [(-36, 103.5), (-40, 104), (-70, 118), (-92, 140), (-114, 150), (-126, 154)], 6.5, 'lane')
PASS.build('ToadstoolGlen', [(44, 104.5), (62, 116), (92, 110), (118, 106), (146, 138), (149, 150)], 6.5, 'lane',
           keep=[(72.0, 124.0, 7.0), (66.5, 121.5, 5.0), (132.0, 118.0, 5.0)])   # the treetop walk's first stump, two giant mushrooms
PASS.build('GreyCut', [(-36, 57.5), (-40, 58), (-72, 66), (-104, 70), (-120, 68.5)], 6.5, 'cut')
PASS.build('Narrows', [(4, 14), (9, 10.4), (9, -6.4), (12, -10), (14, -24), (13.5, -27.5)], 6.5, 'cut', flare=1)
PASS.build('Sandgate', [(4, -66), (2, -70), (-8, -86), (-8, -95.6), (-8, -110.4), (-6.5, -128)], 6.0, 'slot')
PASS.build('DryWash', [(-6, -136), (-6, -140), (0, -170), (4, -196)], 7.0, 'wash')
PASS.build('BoulderGully', [(-84, -10), (-84, -20), (-90, -36), (-122, -50), (-136, -55)], 6.0, 'cut')
PASS.report()

# ================================================================== the basin's rim: one way in and out of it
# The basin (and the canyon to the desert beyond it) is closed off from the plains by a rim of
# sandstone along the plains' south edge, too tall to get onto from either side (well over a
# pound jump from the plains, the basin, or the high mesa's top), with one gap: the Sandgate's
# ramp. Each piece of the edge gets a block of rim standing across it, overlapping its
# neighbours; a few carry a crag on top. Blocks that would crowd a climbing route are left out
# (reported: each would be a way through).
RIM = 'Terrain/Landforms/Rim'
K.group(RIM)
rr_rim = random.Random(515)
RIM_GAP = (notch(R_BASIN)[0] - 0.6, notch(R_BASIN)[1] + 0.6)   # the Sandgate's ramp
RIM_HIGH = (MC[0] - 25.0, MC[1] + 25.0)    # near the high mesa (top 22 m): taller than it by a long way
rim_holes = []
for (ex0, ex1, ez) in PLAINS_S:
    parts = [(ex0 - 1.5, ex1 + 1.5)]
    if ex1 + 1.5 > RIM_GAP[0] and ex0 - 1.5 < RIM_GAP[1]:   # cut round the gap
        parts = [(a, b) for (a, b) in ((ex0 - 1.5, RIM_GAP[0]), (RIM_GAP[1], ex1 + 1.5)) if b - a > 0.5]
    for (a, b) in parts:
        top = rr_rim.uniform(90.0, 102.0) if b > RIM_HIGH[0] and a < RIM_HIGH[1] else rr_rim.uniform(54.0, 78.0)
        blk = R.Block((a + b) / 2, ez - 2.5, b - a, 13.0, BASIN_Y - 1.0, top, 0.0)
        if not clear_of_routes(R.Group([blk]), 2.0):
            rim_holes.append(((a + b) / 2, ez))
            continue
        K.layer(STONE, SAND, blk.cx, blk.cz, blk.sx, blk.sz, blk.y0, top, parent=RIM, name='Rim')
        F.reserve_box(blk.cx, blk.cz, blk.sx + 2.0, blk.sz + 2.0)
        if b - a > 8.0 and rr_rim.random() < 0.35:
            w, d = (b - a) * rr_rim.uniform(0.35, 0.6), rr_rim.uniform(5.0, 8.0)
            K.layer(STONE, SAND, blk.cx + rr_rim.uniform(-0.2, 0.2) * (b - a), blk.cz + rr_rim.uniform(-2.0, 2.0), w, d, top - 0.5,
                    top + rr_rim.uniform(3.0, 8.0), yaw=rr_rim.uniform(-20, 20), parent=RIM, name='RimCrag')
print('rim: %d holes left for climbing routes%s' % (len(rim_holes), (' at ' + str(rim_holes)) if rim_holes else ''))

# ================================================================== patches of colour on the ground
for i in range(240):
    x, z = rng.uniform(-250, 236), rng.uniform(-262, 256)
    s = F.flat(x, z, 5.0, zones=('grass', 'dry', 'sand'), ignore_reserved=True)
    if s is None or not F.inside(x, z) or s[0] > 4.5:
        continue
    y, zone = s
    if zone == 'grass':
        r = K.NC_DRY if z < 14 and rng.random() < 0.6 else (K.NC_MUD if rng.random() < 0.08 else K.NC_GRASS)
    elif zone == 'dry':
        r = K.NC_GRASS if z > -20 and rng.random() < 0.5 else (K.NC_SAND if z < -80 and rng.random() < 0.6 else K.NC_DRY)
    else:
        r = K.NC_SAND_DARK
    K.slab(r, x, z, rng.uniform(4, 11), rng.uniform(3, 8), y + 0.1 + 0.003 * (i % 5), yaw=rng.uniform(0, 90), parent='Terrain/Ground', name='Patch')

# ================================================================== low dunes in the basin
for i in range(44):
    for _ in range(40):
        x, z = rng.uniform(-230, 225), rng.uniform(-258, -114)
        s = F.flat(x, z, 6.0, zones=('sand',))
        if s:
            break
    else:
        continue
    w, d = rng.uniform(7, 15), rng.uniform(3, 6)
    yaw = rng.uniform(0, 180)
    for (k, (sw, sd, h)) in enumerate(((w, d, rng.uniform(0.35, 0.55)), (w * 0.6, d * 0.55, rng.uniform(0.75, 1.0)))):
        K.box(SAND, x, z, sw, sd, BASIN_Y - 1.0, BASIN_Y + h, yaw=yaw + k * rng.uniform(-6, 6), parent=LF, name='Dune')
    F.reserve_box(x, z, w + 2, d + 2, yaw)

# ================================================================== rock outcrops to hop on
for i in range(70):
    for _ in range(40):
        x, z = rng.uniform(-240, 228), rng.uniform(-255, 248)
        s = F.flat(x, z, 4.5)
        if s:
            break
    else:
        continue
    y, zone = s
    size, h = rng.uniform(3.0, 6.5), rng.uniform(1.0, 2.2)
    sandy = zone in ('sand', 'stone')
    body, cap = (STONE, None) if sandy else (ROCK, G if zone == 'grass' else K.DRY)
    yaw = rng.uniform(0, 90)
    K.layer(body, cap, x, z, size, size * rng.uniform(0.6, 1.0), y - 1.0, y + h, yaw=yaw, parent=LF, name='Outcrop')
    if rng.random() < 0.45:   # a smaller block on it, off to one side and turned
        ox, oz = rng.uniform(-0.25, 0.25) * size, rng.uniform(-0.25, 0.25) * size
        K.layer(body, cap, x + ox, z + oz, size * rng.uniform(0.35, 0.55), size * rng.uniform(0.3, 0.5), y + h - 0.5, y + h + rng.uniform(0.7, 1.4),
                yaw=yaw + rng.uniform(15, 45), parent=LF, name='Outcrop')
    F.reserve_disc(x, z, size / 2 + 1.0)

# ================================================================== water
S.node('Water', type_='Node3D')
WATER_SHADER = K.res('res://world/water/water.gdshader', 'Shader')
WATER_TEX = K.res('res://assets/textures/water.jpg', 'Texture2D')


def water_material(sx, sz):
    p = {'render_priority': 0, 'shader': WATER_SHADER, 'shader_parameter/albedo_texture': WATER_TEX,
         'shader_parameter/uv_tiling': vec2(sx / 20.0, sz / 20.0), 'shader_parameter/uv_scroll_speed': vec2(0.02, 0.0),
         'shader_parameter/shallow_color': color(0.302, 0.82, 0.929, 0.78), 'shader_parameter/deep_color': color(0.08, 0.47, 0.84, 0.92),
         'shader_parameter/wave_height': 0.08, 'shader_parameter/wave_scale': 1.3, 'shader_parameter/wave_speed': 0.1,
         'shader_parameter/fresnel_power': 3.0, 'shader_parameter/color_bands': 3.0, 'shader_parameter/sparkle_strength': 1.0,
         'shader_parameter/sparkle_density': 40.0, 'shader_parameter/sparkle_speed': 2.5, 'shader_parameter/sparkle_color': color(1, 1, 0.95),
         'shader_parameter/texture_strength': 0.2, 'shader_parameter/foam_color': color(1, 1, 1), 'shader_parameter/depth_color_range': 3.0,
         'shader_parameter/foam_width': 0.12, 'shader_parameter/foam_wobble': 0.55, 'shader_parameter/line_strength': 0.55,
         'shader_parameter/line_scale': 1.6, 'shader_parameter/line_speed': 0.35}
    return S.sub('ShaderMaterial', p)


def water_body(name, cx, cy, cz, sx, sz, area):
    mesh = S.sub('PlaneMesh', {'material': water_material(sx, sz), 'size': vec2(sx, sz), 'subdivide_width': int(sx / 2), 'subdivide_depth': max(2, int(sz / 2))})
    w = S.node(name, 'Water', instance=WATER, props={'transform': xf((cx, cy, cz)), 'mesh': mesh})
    S.node('WaterVolume', w, type_='Area3D', props={'script': K.scr('water/water_volume'), 'size': vec3(sx, 3.0, sz), 'fish_area': SN(area)})


water_body('River', (XW + LX0) / 2, RIVER_Y, GZ, LX0 - XW, GORGE[1] - GORGE[0] - 3.2, 'river')
water_body('Lake', (LX0 + 224.0) / 2, RIVER_Y, (LZ0 + LZ1) / 2, 224.0 - LX0, LZ1 - LZ0, 'lake')
water_body('OasisPool', OX, BASIN_Y - 0.6, OZ, POOL[1] - POOL[0], POOL[3] - POOL[2], 'lake')
for nm in ('River', 'Lake', 'OasisPool'):
    S.node(nm + 'Fish', 'Water', type_='Node', props={'script': K.scr('fish_jumps'), 'volume_path': Raw('NodePath("../%s/WaterVolume")' % nm)})

# ================================================================== plants and rocks
DESERT_PLANT = K.scr('desert_plant')
WIND = K.scr('foliage_wind')


def spot(x0, x1, z0, z1, radius=2.5, zones=None, tries=40):
    for _ in range(tries):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        s = F.flat(x, z, radius, zones)
        if s:
            return x, z, s[0], s[1]
    return None


def tree(x, z, y, dry=False, scale=None):
    r = rng.choice(DRY_TREES if dry else TREES)
    S.node('tree', 'Props/Trees', instance=r, props={'transform': xf((x, y + 0.03, z), yaw=rng.uniform(0, 360), scale=scale or rng.uniform(0.85, 1.3))})
    F.reserve_disc(x, z, 2.6)


def plant(r, x, z, y, scale=1.0, wind=True, sy=None, parent='Props/Plants'):
    sc = (scale, scale if sy is None else sy, scale)
    p = S.node('plant', parent, instance=r, props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360), scale=sc)})
    if wind:
        S.node('Wind', p, type_='Node', props={'script': WIND})
    return p


def clump(kind, x, z, y, n, spread, scale, sy=None, name='Grass'):
    """A few tufts or flowers sharing one Wind node. The clump's name tells FoliageWind what
    it is (grass / red flowers...), for how it bends and what it throws up when stepped in."""
    c = S.node(name, 'Props/Plants', type_='Node3D', props={'transform': xf((x, y, z))})
    for _ in range(n):
        r = rng.choice(kind)
        sc = rng.uniform(*scale)
        S.node('p', c, instance=r, props={'transform': xf((rng.uniform(-spread, spread), 0, rng.uniform(-spread, spread)), yaw=rng.uniform(0, 360),
                                                         scale=(sc, sc * (rng.uniform(*sy) if sy else 1.0), sc))})
    S.node('Wind', c, type_='Node', props={'script': WIND})
    F.reserve_disc(x, z, spread + 0.6)


def desert(kind, x, z, y, size, seed, lean=None):
    props = {'transform': xf((x, y, z), yaw=rng.uniform(0, 360)), 'script': DESERT_PLANT, 'kind': kind, 'plant_seed': seed, 'size': size}
    if lean is not None:
        props['lean'] = lean
    S.node('desert_plant', 'Props/Desert', type_='Node3D', props=props)


GREEN = ('grass',)
# trees: (x0, x1, z0, z1, count, dry)
for (x0, x1, z0, z1, n, dry) in [
        (-236, -52, 92, 252, 120, False),    # NW woods, round the Twins
        (52, 232, 92, 250, 90, False),       # NE forest, round Toadstool Peak
        (-50, 50, 88, 116, 8, False),        # by the gate
        (-262, 86, 40, 86, 64, False),       # plateau
        (-250, 86, 0, 21, 36, False),        # hills
        (-246, 236, -108, -6, 64, True),     # plains (and the mesa tops)
        (100, 140, 10, 62, 8, False)]:       # the lake isles
    placed = 0
    for _ in range(n * 6):
        if placed >= n:
            break
        p = spot(x0, x1, z0, z1, radius=2.6, zones=('grass', 'dry') if dry else GREEN, tries=1)
        if p:
            tree(p[0], p[1], p[2], dry=dry or p[3] == 'dry')
            placed += 1
for i in range(56):   # stumps and logs
    p = spot(-240, 232, -108, 250, radius=2.2, zones=('grass', 'dry'))
    if p:
        if i % 2:
            S.node('stump', 'Props/Trees', instance=rng.choice(STUMPS), props={'transform': xf((p[0], p[2], p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(0.6, 0.95))})
            F.reserve_disc(p[0], p[1], 1.6)
        else:
            S.node('log', 'Props/Plants', instance=LOG, props={'transform': xf((p[0], p[2] + 0.33, p[1]), yaw=rng.uniform(0, 180))})
            F.reserve_disc(p[0], p[1], 2.2)
for i in range(230):   # grass
    p = spot(-250, 232, -108, 252, radius=1.6, zones=('grass', 'dry'))
    if p:
        green = p[3] == 'grass'
        clump(GRASS_TUFTS, p[0], p[1], p[2], rng.randint(4, 7), 1.6, (0.9, 1.4) if green else (0.7, 1.1), sy=(1.6, 2.8) if green else (1.0, 1.8))
for i in range(130):   # flowers
    p = spot(-250, 232, -6, 252, radius=1.4, zones=GREEN)
    if p:
        fi = rng.randrange(len(FLOWERS))
        clump([FLOWERS[fi]], p[0], p[1], p[2], rng.randint(3, 5), 1.0, (0.9, 1.3), name=FLOWER_NAMES[fi])
for i in range(70):   # bushes
    p = spot(-250, 232, -6, 252, radius=1.8, zones=GREEN)
    if p:
        plant(rng.choice([BUSH] + BERRY), p[0], p[1], p[2], scale=rng.uniform(0.8, 1.3))
        F.reserve_disc(p[0], p[1], 1.6)
for i in range(240):   # rocks
    p = spot(-250, 236, -260, 252, radius=1.6)
    if p:
        S.node('rock', 'Props/Plants', instance=rng.choice(ROCKS), props={'transform': xf((p[0], p[2], p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 3.2))})
        F.reserve_disc(p[0], p[1], 1.4)
# the desert: scrub creeping onto the plains, cacti and prickly pear in the basin, palms by the water
for i in range(56):
    p = spot(-246, 236, -108, -20, radius=1.4, zones=('dry',))
    if p:
        desert(4, p[0], p[1], p[2], rng.uniform(0.35, 0.6), i)
for i in range(20):
    p = spot(-246, 236, -108, -60, radius=2.0, zones=('dry',))
    if p:
        desert(1, p[0], p[1], p[2], rng.uniform(2.6, 4.2), 100 + i)
        F.reserve_disc(p[0], p[1], 1.6)
for (kind, n, size, seed) in [(1, 72, (2.8, 5.2), 200), (2, 60, (0.35, 0.6), 300), (3, 50, (1.0, 1.0), 400), (4, 86, (0.35, 0.6), 600)]:
    for i in range(n):
        p = spot(-236, 230, -262, -112, radius=2.0 if kind == 1 else 1.4, zones=('sand',))
        if p:
            desert(kind, p[0], p[1], p[2], rng.uniform(*size), seed + i)
            F.reserve_disc(p[0], p[1], 1.6 if kind == 1 else 1.0)
for i in range(8):
    a = i / 8 * math.tau + rng.uniform(-0.2, 0.2)
    desert(0, OX + math.cos(a) * rng.uniform(11.5, 14), OZ + math.sin(a) * rng.uniform(10.5, 13), BASIN_Y, rng.uniform(6.0, 8.5), 500 + i, lean=rng.uniform(0.2, 0.6))

# fences along the road out of the gate, and round the farm
def fence_line(x0, z0, x1, z1, y=0.0):
    ln = math.hypot(x1 - x0, z1 - z0)
    n = max(1, round(ln / 2.6))
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0)) + 90
    for k in range(n):
        t = (k + 0.5) / n
        S.node('fence', 'Props/Fences', instance=FENCE, props={'transform': xf((x0 + (x1 - x0) * t, y, z0 + (z1 - z0) * t), yaw=yaw)})


for sx in (-1, 1):
    fence_line(sx * 3.6, 112, sx * 3.6, 101)
for (a, b) in [((FX - 11, FZ - 11), (FX + 11, FZ - 11)), ((FX + 11, FZ - 11), (FX + 11, FZ + 11)), ((FX + 11, FZ + 11), (FX - 11, FZ + 11)),
               ((FX - 11, FZ + 11), (FX - 11, FZ + 3)), ((FX - 11, FZ - 3), (FX - 11, FZ - 11))]:
    fence_line(a[0], a[1], b[0], b[1], y=4.0)
for r in range(5):
    for k in range(8):
        plant(BUSH, FX - 7.5 + k * 2.1, FZ - 8 + r * 4, 4.0, scale=0.45, sy=0.6, wind=False)

# ================================================================== interactives
PLAY = K.scr('play_prop')


def smash(x, y, z, kind):
    S.node('Smash', 'Props/Interactives', type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360)), 'script': PLAY, 'kind': kind})


S.node('CampFire', 'Props', type_='Node3D', props={'transform': xf((CX, 4.0, CZ)), 'script': K.scr('campfire')})
for (dx, dz, yaw) in [(1.9, 0, 90), (-1.9, 0, -90), (0, 1.9, 0)]:
    S.node('CampLog', 'Props/Interactives', type_='StaticBody3D', props={
        'transform': xf((CX + dx, 4.0, CZ + dz), yaw=yaw), 'script': K.scr('seat'), 'kind': 1, 'requires_fire': True,
        'fire_path': Raw('NodePath("../../CampFire")'), 'interact_radius': 1.6, 'prompt_text': 'Press E to sit', 'prompt_height': 1.2})
for (dx, dz, k) in [(3.6, -2.0, 1), (4.3, -1.2, 1), (3.9, -0.3, 2), (-3.4, -2.4, 0), (-3.9, -1.8, 0)]:
    smash(CX + dx, 4.0, CZ + dz, k)
for (dx, dz, k) in [(-6, -5, 0), (-5.2, -5.6, 0), (5.5, 5, 1), (6.2, 4.4, 2), (-6.5, 5.5, 1), (0.5, -5.5, 0)]:
    smash(RX + dx, 0.0, RZ + dz, k)
for (dx, dz, k) in [(-9, -7, 1), (-8.2, -7.4, 1), (-8.6, -6.3, 2), (8, 6, 0), (8.7, 5.4, 0), (2, 7, 1), (-2, -3, 0), (4, -8, 2)]:
    smash(FTX + dx, 0.0, FTZ + dz, k)
for i in range(6):
    a = i / 6 * math.tau + 0.4
    smash(OX + math.cos(a) * 11.0, BASIN_Y, OZ + math.sin(a) * 9.8, 0)
for (x, z) in [(-36.0, 23.9), (-35.2, 23.6), (32.0, 36.2), (-100.0, 36.1)]:   # pots left on the gorge banks
    smash(x, BANK_TOP, z, 0)
for (x, z) in [(116.0, 57.0), (116.8, 56.3), (125.0, 50.5)]:   # and on Heron Isle
    smash(x, ISLE, z, 0)

# ================================================================== enemies


def open_ground(x, z, radius=2.5, reach=16.0, zones=('grass', 'dry', 'sand')):
    """The nearest roomy spot of open ground (grass, dry grass or sand) to (x, z), so nothing
    starts out on a rooftop, a pillar or a slope."""
    for r in range(0, int(reach) + 1, 2):
        for k in range(max(1, r * 3)):
            a = k / max(1, r * 3) * math.tau
            px, pz = x + math.cos(a) * r, z + math.sin(a) * r
            s = F.flat(px, pz, radius, zones=zones, ignore_reserved=True)
            if s and F.inside(px, pz) and s[0] <= 4.5:   # down on the valley floor, not on a ledge
                return px, pz, s[0]
    raise ValueError('no open ground near (%s, %s)' % (x, z))


S.node('Enemies', type_='Node3D')
ENEMY = K.scr('world_enemy')
for (x, z, t) in [(-22, 98, 0), (24, 102, 0), (-90, 120, 0), (-120, 132, 0), (-75, 186, 1), (96, 110, 0), (120, 176, 0), (70, 140, 1),
                  (-26, 60, 0), (-70, 46, 1), (60, 70, 0), (-12, 6, 1), (36, 4, 0), (-110, 10, 1), (-18, -30, 2), (30, -58, 1),
                  (40, -74, 2), (-60, -80, 2), (-90, -100, 1), (100, -40, 1), (20, -130, 2), (-24, -160, 1), (70, -200, 2),
                  (-90, -200, 2), (100, -180, 1), (-40, -236, 2),
                  (-150, 118, 0), (-200, 128, 1), (-200, 20, 1), (-140, 30, 0), (-200, -130, 2), (-150, -170, 2),
                  (160, 118, 0), (196, 96, 1), (190, -120, 2), (150, -205, 1), (-180, 230, 0), (150, 230, 0)]:
    in_fort = fx0 < x < fx1 and fz0 < z < fz1   # the fort's yard is paved
    x, z, y = open_ground(x, z, zones=('grass', 'dry', 'sand', 'rock') if in_fort else ('grass', 'dry', 'sand'))
    S.node('Enemy', 'Enemies', type_='CharacterBody3D', props={'transform': xf((x, y + 0.62, z)), 'script': ENEMY, 'type': t})
GWOOD.enemies('Enemies', ENEMY)

# ================================================================== checkpoints, arrivals, gates
SPAWN = K.scr('spawnpoint')
for (nm, pos, sid, label) in [('CampSpawn', (CX - 1.5, 4.0, CZ - 6.0), 'outskirts_camp', 'Gorge Camp'),
                             ('PeakSpawn', (GREY_FOOT.cx, 4.0, GREY_FOOT.cz), 'outskirts_peak', 'Grey Peak Foot'),
                             ('LakeSpawn', LAKE_SPOT, 'outskirts_lake', 'Lakeside'),
                             ('FortSpawn', (FTX - FW / 2 - 6.0, 0.0, FTZ), 'outskirts_fort', 'Old Fort'),
                             ('OasisSpawn', (OX - 16, BASIN_Y, OZ + 6), 'outskirts_oasis', 'Dune Oasis')]:
    S.node(nm, 'Spawnpoints', type_='Area3D', props={'transform': xf(pos), 'script': SPAWN, 'spawn_id': SN(sid), 'display_name': label, 'region_name': REGION})
DSPAWN = K.scr('door_spawn')
S.node('FromChesburg', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, 0.3, 243.0)), 'script': DSPAWN, 'spawn_id': SN('from_chesburg')})   # under Chesburg's gate
S.node('GatewoodSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((GWOOD.start['x'] - 1.5, 0.0, GWOOD.start['z'] + 1.0)), 'script': SPAWN,
       'spawn_id': SN('outskirts_gatewood'), 'display_name': 'Gatewood Hollow', 'region_name': REGION})
S.node('FromDesert', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, BASIN_Y + 0.3, -252)), 'script': DSPAWN, 'spawn_id': SN('from_desert')})

S.node('Gates', type_='Node3D')
GATE = K.scr('region_gate')
GATE_LOOK = {   # Chesburg's stonework (its FieldGateArch), on both of the hill's gates
    'passage_width': 5.6, 'gatehouse_height': 32.055, 'tower_height': 34.87, 'wall_length_left': 12.3, 'wall_length_right': 11.38,
    'wall_height': 32.155, 'gate_color': color(0.784, 0.784, 0.784), 'gate_trim_color': color(0.698, 0.698, 0.698),
    'wall_color': color(0.784, 0.784, 0.784), 'wall_trim_color': color(0.698, 0.698, 0.698), 'roof_color': color(1, 0, 0),
    'banner_color': color(1, 0, 0), 'banner_top': 29.89, 'banner_size': vec2(4.015, 20.22), 'banner_offset': -1.48,
    'can_open': True, 'open_both_ways': True, 'show_mist': False}
# the old gate out of the Gatewood onto the valley (walkable ground both sides now)
S.node('GatewoodGate', 'Gates', type_='Node3D', props=dict({'transform': xf((0, 0, GW.GATE_Z), yaw=180), 'script': K.scr('town_gate')}, **GATE_LOOK))
# Chesburg's own gate at the top of the Gatewood: the real one (opening as you walk up) stands
# where its vista would draw it (Chesburg's FieldGateArch is kept out of the vista), and the
# RegionGate in its passage is the same spot as Chesburg's FieldGate.
# It has the white mist every gate out of a level has, hanging off its outside face; turned to
# face the Gatewood, that's the passage on Chesburg's side, so the open gate shows fog, not the
# town's vista beyond.
S.node('ChesburgTownGate', 'Gates', type_='Node3D', groups=['no_vista'],
       props={'transform': xf((0, 0, GW.CHESBURG_GATE_Z), yaw=180), 'script': K.scr('town_gate'),   # the script first: what follows are its properties
              **GATE_LOOK, 'show_mist': True})
S.node('ChesburgGate', 'Gates', type_='Area3D', props={'transform': xf((0, 0, GW.CHESBURG_GATE_Z)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/chesburg.tscn', 'target_spawn_id': SN('from_field'), 'width': 5.4})
QT = K.scr('quest_trigger')
for (nm, pos, size, pid, notice) in [('GatewoodArrival', (0.0, 0.0, 236.0), (26.0, 4.0, 4.0), 'gatewood', 'The Gatewood'),
                                     ('ValleyArrival', (0.0, 0.0, 113.0), (12.0, 4.0, 3.0), 'outskirts_valley', 'Chesburg Outskirts')]:
    qt = S.node(nm, 'Gates', type_='Area3D', props={'transform': xf(pos), 'script': QT, 'place_id': SN(pid), 'notice': notice})
    S.node('Shape', qt, type_='CollisionShape3D', props={'shape': S.sub('BoxShape3D', {'size': vec3(*size)}), 'transform': xf((0, size[1] / 2, 0))})
S.node('DesertGate', 'Gates', type_='Area3D', props={'transform': xf((0, BASIN_Y, -265.5)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/desert_town.tscn', 'target_spawn_id': SN('from_outskirts'), 'width': 11.0, 'height': 8.0})

# ================================================================== the way to the Desert Town
# The water spirits lead the player along these while they carry them (SpiritTrail /
# SpiritGuide): from Chesburg's gate down through the Gatewood, then the road all the way to
# the canyon gate. Through the maze it's one straight line, entrance to exit: the spirits
# point the way, they don't solve the maze. Once the old road's gate is open, its lane wins.
def trail_points(pts):
    return Raw('PackedVector3Array(%s)' % ', '.join('%g, %g, %g' % p for p in pts))


ROAD_WAY = [(x, y, z) for pts, y in ROAD for (x, z) in pts] + [(0.0, BASIN_Y, -265.0)]
MAZE_IN = sum(GWOOD._gap_x(GW.ENTRANCE_COL)) / 2
S.node('Trails', type_='Node3D')
S.node('SpiritTrail', 'Trails', type_='Node3D', props={'script': K.scr('spirit_trail'), 'points': trail_points(
    [(0.0, 0.0, 243.0), (MAZE_IN, 0.0, 234.0), (MAZE_IN, 0.0, GW.MAZE[3])] + GWOOD.hollow_way + [(0.0, 0.0, 130.0)] + ROAD_WAY)})
S.node('SpiritTrailShortcut', 'Trails', type_='Node3D', props={'script': K.scr('spirit_trail'), 'requires_flag': SN(GW.SHORTCUT_FLAG),
       'points': trail_points([(0.0, 0.0, 243.0), (36.0, 0.0, 236.0), (36.0, 0.0, 140.0), (18.0, 0.0, 133.0), (0.0, 0.0, 128.0)] + ROAD_WAY)})
# The Desert Town's dust (DustPlume) where the town stands, past the canyon: its own column at
# its spring, (0, 20, 0) there, is (5, 9, -335.5) here. It towers over the southern range.
S.node('DesertDust', type_='Node3D', groups=['no_vista'], props={'transform': xf((5.0, 9.0, -335.5)), 'script': K.scr('dust_plume')})

# ================================================================== Chesburg beyond, seen from here (see CHESBURG_LINK)
def vec2s(pts):
    return Raw('PackedVector2Array(%s)' % ', '.join('%.2f, %.2f' % p for p in pts))


S.node('Vistas', type_='Node3D')
S.node('ChesburgLink', 'Vistas', type_='Node3D', props={'transform': xf(CHESBURG_LINK), 'script': K.scr('vista/vista_link'),
       'link': SN('chesburg_gate'), 'other_level': 'res://world/chesburg.tscn'})
# our own ground: the valley, and the Gatewood in the hill
S.node('ValleyBounds', 'Vistas', type_='Node3D', props={'script': K.scr('vista/vista_bounds'), 'polygon': vec2s(VALLEY)})
S.node('HillBounds', 'Vistas', type_='Node3D', props={'script': K.scr('vista/vista_bounds'),
       'polygon': vec2s([(-48.0, 118.0), (48.0, 118.0), (48.0, GW.Z_NORTH), (-48.0, GW.Z_NORTH)])})   # all of it, up past Chesburg's gate
S.node('Chesburg', 'Vistas', type_='Node3D', props={'script': K.scr('vista/vista_slot'), 'vista': 'res://world/vista/baked/chesburg_from_outskirts.scn'})

# ================================================================== ambience
S.node('CloudShadows', type_='Node3D', groups=['no_vista'], props={'transform': xf((0, 0, -30)), 'script': K.scr('cloud_shadows'), 'height': 62.0, 'drift_area': vec2(500, 540), 'blob_count': 64})
S.node('Scatter', type_='Node3D', groups=['no_vista'])   # critters and motes stay out of Chesburg's vista
GWOOD.ambience()
for (x, z) in [(-20, 100), (18, 96), (-30, 64), (10, 56), (-44, 12), (40, 2), (-100, 120), (-80, 180), (90, 100), (120, 190), (-60, 50), (112, 54),
               (-190, 130), (-120, 230), (160, 120), (-200, 20)]:
    s = F.flat(x, z, 1.0, ignore_reserved=True)
    S.node('Butterflies', 'Scatter', type_='Node3D', props={'transform': xf((x, s[0] if s else F.height(x, z), z)), 'script': K.scr('butterflies')})
MOTES = K.scr('ambient_motes')
S.node('DustMotes', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 3, -20)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(480, 8, 520), 'mote_count': 220})
S.node('DayOnly', 'Scatter/DustMotes', type_='Node', props={'script': K.scr('night_only'), 'day_only': True})
for (nm, pos, size) in [('Fireflies', ((XW + LX0) / 2, RIVER_Y + 2.0, GZ), (LX0 - XW, 4, 14)), ('LakeFireflies', (120.0, RIVER_Y + 2.0, 23.0), (64, 4, 104))]:
    S.node(nm, 'Scatter', type_='GPUParticles3D', props={'transform': xf(pos), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(*size),
           'mote_count': 50, 'color': color(0.75, 1, 0.45, 0.8), 'glow_energy': 3.5, 'mote_size': 0.035, 'drift_speed': 0.3})
    S.node('NightOnly', 'Scatter/' + nm, type_='Node', props={'script': K.scr('night_only')})
S.node('WindLines', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 3, -20)), 'fixed_fps': 12, 'script': K.scr('wind_lines'),
       'area_size': vec3(480, 90, 520), 'line_thickness': 0.08, 'trail_fraction': 1.0})

import outskirts_edits   # what was changed by hand in the editor (see there)
outskirts_edits.apply(S, Raw)
S.write(OUT)
print('wrote', OUT, len(S.nodes), 'nodes')
if os.environ.get('GATEWOOD_TESTS'):   # the Hollow's jumps, for the harness to play
    json.dump(GWOOD.tests, open(os.environ['GATEWOOD_TESTS'], 'w'))
if os.environ.get('ROUTE_TESTS'):   # every climbing link, for the harness to play (see route.py)
    json.dump([t for r in ROUTES for t in r.tests()], open(os.environ['ROUTE_TESTS'], 'w'))
    print('route tests:', sum(len(r.tests()) for r in ROUTES))
