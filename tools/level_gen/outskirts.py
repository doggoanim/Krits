"""Generates world/outskirts.tscn: the countryside between Chesburg's gate and the desert.

North (+Z) is the Chesburg gate. The road climbs and drops through tiers instead of staying
flat: a lower meadow by the gate (y 0), a ramp up onto a plateau (y 4), a high stone bridge
over a river gorge (water at y -3.2), the hills (y 4), a ramp down to the dry plains (y 0), a
ramp down into a sunken sand basin (y -3), and a canyon pass into the Desert Town.

Climbing routes (player: ~2.2 m jump, 0.6 m auto step, vine walls and ladders climb, slopes
over 30 degrees slide): a ledge path up the west cliff to an alcove, ladders down into the
gorge, a crag lookout on the hills, a ruined tower with a spiral of ledges, a rock arch over
the road, a tall mesa with ledges, and hoodoo pillars to hop across in the basin. Each ends
at a chest."""
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
import math, random
from tscn import Scene, Raw, SN, xf, vec3, vec2, color, poly_dist, box_xf, ramp_xf, ramp_angle

OUT = os.path.join(ROOT, 'world', 'outskirts.tscn')
rng = random.Random(1207)
S = Scene('Outskirts')

def res(p, t='PackedScene'):
    return S.ext(t, p)
def scr(name):
    return S.ext('Script', 'res://world/%s.gd' % name)

TER = 'res://assets/world/terrain/'
NAT = 'res://assets/world/nature/'
GRASS = res(TER + 'grass_terrain.glb')
DRY = res(TER + 'dry_grass_terrain.glb')
SAND = res(TER + 'sand_terrain.glb')
DIRT = res(TER + 'dirt_terrain.glb')
ROCK = res(TER + 'rock_terrain.glb')
STONE = res(TER + 'sandstone_terrain.glb')
NC_GRASS = res(TER + 'nocol_darkened_grass_terrain.glb')
NC_DRY = res(TER + 'nocol_dry_grass_terrain.glb')
NC_SAND = res(TER + 'nocol_sand_terrain.glb')
NC_SAND_DARK = res(TER + 'nocol_dark_sand_terrain.glb')
NC_ROCK = res(TER + 'nocol_rock_terrain.glb')
NC_DIRT = res(TER + 'nocol_dirt_terrain.glb')
TREES = [res(NAT + 'tree_chesburg_%d.glb' % i) for i in (1, 2, 3, 4, 5, 6, 7)]
DRY_TREES = [res(NAT + 'tree_chesburg_%d.glb' % i) for i in (4, 5)]
STUMPS = [res(NAT + 'tree_stump_1.glb'), res(NAT + 'tree_stump_2.glb')]
LOG = res(NAT + 'log.glb')
ROCKS = [res(NAT + 'rock_%d.glb' % i) for i in (1, 2, 3, 4, 5)]
GRASS_TUFTS = [res(NAT + 'grass1.glb'), res(NAT + 'grass2.glb')]
FLOWERS = [res(NAT + n) for n in ('blue_flower.glb', 'red_flower.glb', 'yellow_flower.glb', 'green_flower.glb')]
BUSH = res(NAT + 'bush.glb')
BERRY = [res(NAT + 'berry_bush.glb'), res(NAT + 'blueberry_bush.glb')]
FENCE = res('res://assets/world/fence.glb')
CHEST = res('res://world/chest.tscn')
WATER = res('res://world/water/water.tscn')
WIND, TREE_VAR = scr('foliage_wind'), scr('tree_variation')
LADDER = scr('ladder')

# ------------------------------------------------------------------ the tiers
X_IN = 76.0                  # inner edge of the boundary cliffs
GORGE = (23.0, 37.0)         # z range of the river gorge
RIVER_Y = -3.2               # river surface
BED_Y = -6.0                 # gorge floor
BASIN_Y = -3.0               # the sand basin
POOL = (25.4, 42.6, -129.6, -114.4)   # the oasis pool (x0, x1, z0, z1), cut into the basin
OX, OZ = 34.0, -122.0
CAP = 0.25                   # thickness of a tier's coloured top over its rock body

# Ramps: (x, z_top, z_bottom, y_top, y_bottom, width). Each sits in a notch cut into the
# higher tier, so you walk up a stone ramp between rock walls.
R_MEADOW = (3.0, 70.0, 86.0, 4.0, 0.0, 6.0)
R_HILLS = (9.0, 10.0, -6.0, 4.0, 0.0, 6.0)
R_BASIN = (-8.0, -85.0, -99.0, 0.0, BASIN_Y, 6.0)
RAMPS = [R_MEADOW, R_HILLS, R_BASIN]

def notch(r):
    x, zt, zb, yt, yb, w = r
    return (x - w / 2 - 0.6, x + w / 2 + 0.6, min(zt, zb), max(zt, zb))

def edge_line(z_mid, seed_off, x0=-95.0, x1=95.0, wobble=3.0):
    """An irregular tier edge: (x0, x1, z) pieces about 12-18 m wide."""
    r = random.Random(seed_off)
    out, x = [], x0
    while x < x1:
        x2 = min(x + r.uniform(12, 18), x1)
        out.append((x, x2, z_mid + r.uniform(-wobble, wobble)))
        x = x2
    return out

def pin(edges, x, z):
    """Moves the edge piece under `x` to `z`, so a ramp's foot lines up with the tier edge."""
    return [(a, b, z if a <= x <= b else ez) for (a, b, ez) in edges]

PLATEAU_N = pin(edge_line(87.0, 11), R_MEADOW[0], R_MEADOW[2])       # north edge of the plateau (lower meadow below)
HILLS_S = pin(edge_line(-3.0, 12), R_HILLS[0], R_HILLS[2])           # south edge of the hills (dry plains below)
PLAINS_S = pin(edge_line(-94.0, 13, wobble=2.0), R_BASIN[0], R_BASIN[2])   # south edge of the plains (basin below)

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

# (rects, top y, zone) — checked highest first by surface()
def tier_rects(edges, z_other, north_edge, holes=()):
    rects = []
    for (x0, x1, ez) in edges:
        rects.append((x0, x1, z_other, ez) if north_edge else (x0, x1, ez, z_other))
    for h in holes:
        rects = subtract(rects, h)
    return rects

T_PLATEAU = tier_rects(PLATEAU_N, GORGE[1], True, [notch(R_MEADOW)])
T_HILLS = tier_rects(HILLS_S, GORGE[0], False, [notch(R_HILLS)])
T_MEADOW = [(-95, 95, 60, 150)]
T_PLAINS = tier_rects(PLAINS_S, 12.0, False, [notch(R_BASIN)])
T_BASIN = subtract([(-95, 95, -200, -83)], POOL)
TIERS = [(T_PLATEAU, 4.0, 'grass'), (T_HILLS, 4.0, 'grass'), (T_MEADOW, 0.0, 'grass'), (T_PLAINS, 0.0, 'dry'), (T_BASIN, BASIN_Y, 'sand')]

def raw_surface(x, z):
    for rects, y, zone in TIERS:
        for (x0, x1, z0, z1) in rects:
            if x0 <= x <= x1 and z0 <= z <= z1:
                return y, zone
    return None

def surface(x, z, margin=2.0):
    """Ground height and zone at (x, z), or None near an edge, in the gorge or on a ramp."""
    if GORGE[0] - margin < z < GORGE[1] + margin:
        return None
    s = raw_surface(x, z)
    if s is None:
        return None
    for dx, dz in ((margin, 0), (-margin, 0), (0, margin), (0, -margin)):
        o = raw_surface(x + dx, z + dz)
        if o is None or abs(o[0] - s[0]) > 0.01:
            return None
    for r in RAMPS:
        a, b, c, d = notch(r)
        if a - margin <= x <= b + margin and c - margin <= z <= d + margin:
            return None
    return s

# ------------------------------------------------------------------ the road
ROAD_FLAT = [  # (points, y): stone (or sand) road decals on the flat parts
    ([(0, 124), (0, 104), (3, 92), (3, 86.4)], 0.0),
    ([(3, 69.6), (3, 66), (-3, 52), (0, 41.5)], 4.0),
    ([(0, 18.5), (5, 13), (9, 10.4)], 4.0),
    ([(9, -6.4), (12, -10), (14, -24), (12, -46), (2, -70), (-8, -78), (-8, -84.6)], 0.0),
    ([(-8, -99.4), (-6, -120), (0, -140), (0, -168)], BASIN_Y),
]
ROAD_ALL = [p for pts, _ in ROAD_FLAT for p in pts]
reserved = []

def reserve(x0, x1, z0, z1, pad=1.5):
    reserved.append((x0 - pad, x1 + pad, z0 - pad, z1 + pad))

def free(x, z, road_pad=4.5, margin=2.0):
    """The ground height at a free spot, or None."""
    if abs(x) > X_IN - 3 or z > 112 or z < -150:
        return None
    if poly_dist(x, z, ROAD_ALL) < road_pad:
        return None
    if any(a <= x <= b and c <= z <= d for a, b, c, d in reserved):
        return None
    s = surface(x, z, margin)
    return s

# ------------------------------------------------------------------ level-wide nodes
S.node('Ambience', type_='Node', props={'script': scr('level_ambience'), 'stream': res('res://sounds/Ambience/grassland.ogg', 'AudioStream'), 'day_only': True})
S.node('AmbienceLayers', type_='Node', props={'script': scr('ambience_layers')})
S.node('TimeOfDay', type_='Node', props={'script': scr('time_of_day')})
S.node('Terrain', type_='Node3D')
for g in ('Ground', 'Road', 'Ramps', 'Gorge', 'Cliffs', 'Canyon', 'Landforms', 'Climbs'):
    S.node(g, 'Terrain', type_='Node3D')

def block(r, x0, x1, y0, y1, z0, z1, parent='Terrain/Landforms', yaw=0.0, name='block'):
    return S.node(name, parent, instance=r, props={'transform': box_xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw)})

def slab(r, cx, cz, sx, sz, yaw=0.0, top=0.105, thick=0.15, parent='Terrain', name='patch'):
    """A thin no-collision decal lying on the ground (top at `top`)."""
    return S.node(name, parent, instance=r, props={'transform': box_xf((cx, top - thick / 2, cz), (sx, thick, sz), yaw)})

def tiles(r, x0, x1, z0, z1, y0, y1, name, parent='Terrain/Ground'):
    """Fills a rect in ~50 m pieces, so the hand-drawn textures keep Chesburg's scale."""
    nx, nz = max(1, round((x1 - x0) / 50.0)), max(1, round((z1 - z0) / 50.0))
    for i in range(nx):
        for k in range(nz):
            block(r, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0, y1,
                  z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz, parent=parent, name=name)

def tier(rects, top, body, cap, name):
    """A raised tier: a rock body with a coloured cap, so its cliffs read as stone."""
    for (x0, x1, z0, z1) in rects:
        if body is None:
            tiles(cap, x0, x1, z0, z1, -14, top, name)
        else:
            tiles(body, x0, x1, z0, z1, -14, top - CAP, name + 'Rock')
            tiles(cap, x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15, top - CAP, top, name)

tier(T_MEADOW, 0.0, None, GRASS, 'Meadow')
tier(T_PLATEAU, 4.0, ROCK, GRASS, 'Plateau')
tier(T_HILLS, 4.0, ROCK, GRASS, 'Hills')
tier(T_PLAINS, 0.0, ROCK, DRY, 'Plains')
tier(T_BASIN, BASIN_Y, STONE, SAND, 'Basin')

# ---- ramps up / down between the tiers, each in a cut between rock walls
for r in RAMPS:
    x, zt, zb, yt, yb, w = r
    assert ramp_angle((x, yb, zb), (x, yt, zt)) < 22, r
    mat = STONE if yb < -1 else ROCK
    S.node('Ramp', 'Terrain/Ramps', instance=mat, props={'transform': ramp_xf((x, yb, zb), (x, yt, zt), w, thick=0.8)})
    # fill under the ramp so no gap shows at its sides
    a, b, c, d = notch(r)
    block(mat, a, b, -14, yb - 0.2, c, d, parent='Terrain/Ramps', name='RampBed')

# ---- the decorative road on the flats
for pts, y in ROAD_FLAT:
    for i in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        yaw = math.degrees(math.atan2(bx - ax, bz - az))
        sandy = y < -1
        width = 4.6 if sandy else 4.2
        slab(NC_SAND_DARK if sandy else NC_ROCK, (ax + bx) / 2, (az + bz) / 2, width, L + width * 0.6, yaw=yaw,
             top=y + 0.13 + 0.004 * (i % 3), parent='Terrain/Road', name='RoadPiece')
        if sandy:
            slab(NC_SAND, (ax + bx) / 2, (az + bz) / 2, width + 1.4, L + width * 0.4, yaw=yaw, top=y + 0.115, parent='Terrain/Road', name='Verge')

# ---- patches of colour on the tiers (dry creeping into green, sand into dry)
for i in range(60):
    x, z = rng.uniform(-74, 74), rng.uniform(-150, 112)
    s = surface(x, z, margin=4.0)
    if s is None:
        continue
    y, zone = s
    near_dry = zone == 'dry' and z > -20
    near_sand = zone == 'dry' and z < -80
    if zone == 'grass':
        r = NC_DRY if z < 14 and rng.random() < 0.6 else NC_GRASS
    elif zone == 'dry':
        r = NC_GRASS if near_dry and rng.random() < 0.5 else (NC_SAND if near_sand and rng.random() < 0.6 else NC_DRY)
    else:
        r = NC_SAND_DARK
    slab(r, x, z, rng.uniform(4, 11), rng.uniform(3, 8), yaw=rng.uniform(0, 90), top=y + 0.1 + 0.003 * (i % 5), name='Patch', parent='Terrain/Ground')

# ------------------------------------------------------------------ the gorge and its bridge
block(DIRT, -95, 95, -14, BED_Y, GORGE[0], GORGE[1], parent='Terrain/Gorge', name='GorgeBed')
for (z0, z1) in ((GORGE[1] - 1.6, GORGE[1]), (GORGE[0], GORGE[0] + 1.6)):   # narrow stone banks along the water
    block(ROCK, -95, 95, BED_Y, RIVER_Y + 0.55, z0, z1, parent='Terrain/Gorge', name='Bank')
# stepping stones in the river, so you can wade across downstream
for i, x in enumerate((-40, -37.5, -35, -32.6)):
    zz = GORGE[0] + 2.5 + i * 3.0
    block(ROCK, x - 0.9, x + 0.9, BED_Y, RIVER_Y + 0.35, zz - 0.9, zz + 0.9, parent='Terrain/Gorge', yaw=rng.uniform(0, 40), name='SteppingStone')
# the bridge: a stone span at the plateau's height, on two tall piers
block(ROCK, -3.0, 3.0, 3.45, 4.15, GORGE[0] - 1.5, GORGE[1] + 1.5, parent='Terrain/Gorge', name='BridgeDeck')
for pz in (27.0, 33.0):
    block(ROCK, -2.4, 2.4, BED_Y, 3.5, pz - 0.9, pz + 0.9, parent='Terrain/Gorge', name='BridgePier')
S.node('BridgeRails', 'Terrain/Gorge', type_='Node3D')
for sx in (-1, 1):
    z = GORGE[0] - 1.2
    while z < GORGE[1] + 1.4:
        S.node('Rail', 'Terrain/Gorge/BridgeRails', instance=FENCE, props={'transform': xf((sx * 2.85, 4.15, z + 1.3), yaw=90)})
        z += 2.6
# ladders down both gorge walls to the banks (and back up)
def ladder(x, y, z, yaw, h, parent='Terrain/Climbs'):
    S.node('Ladder', parent, type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=yaw), 'script': LADDER, 'height': h})
bank_top = RIVER_Y + 0.55
for x in (-22.0, 26.0):
    ladder(x, bank_top, GORGE[1], 180, 4.0 - bank_top + 0.5)   # north wall, climbed from the gorge side
    ladder(x + 9.0, bank_top, GORGE[0], 0, 4.0 - bank_top + 0.5)   # south wall

# ------------------------------------------------------------------ boundary cliffs
def cliff_run(side, z0, z1):
    z = z0
    while z < z1:
        z2 = min(z + rng.uniform(14, 28), z1)
        inner = X_IN + rng.uniform(-3.5, 3.5)
        floor = raw_surface(side * (X_IN - 6), (z + z2) / 2)
        base = floor[0] if floor else 0.0
        h = base + rng.uniform(16, 40)
        sand = z2 < -86
        r = STONE if sand else ROCK
        x0, x1 = (-120, -inner) if side < 0 else (inner, 120)
        block(r, x0, x1, -14, h, z - 0.5, z2 + 0.5, parent='Terrain/Cliffs', name='Cliff')
        if r is ROCK and rng.random() < 0.75:
            cap = NC_GRASS if z > -2 else NC_DRY
            cx0, cx1 = (x0, x1 + 0.4) if side < 0 else (x0 - 0.4, x1)
            block(cap, cx0, cx1, h - 0.05, h + 0.25, z, z2, parent='Terrain/Cliffs', name='CliffCap')
        z = z2
cliff_run(-1, -200, 135)
cliff_run(1, -200, 135)
for sx in (-1, 1):   # behind the Chesburg gate
    block(ROCK, *sorted((sx * 24, sx * 100)), -2, 38, 118, 150, parent='Terrain/Cliffs', name='GateFlank')
    block(NC_GRASS, *sorted((sx * 24.4, sx * 100)), 37.95, 38.25, 118, 150, parent='Terrain/Cliffs', name='CliffCap')
block(ROCK, -24, 24, -2, 40, 126, 150, parent='Terrain/Cliffs', name='BehindGate')

# ---- the canyon pass at the basin's south end (it bends east past the trigger)
B = BASIN_Y
block(STONE, -120, -5.5, -14, B + 34, -200, -150, parent='Terrain/Canyon', name='CanyonWest')
block(STONE, 5.5, 120, -14, B + 30, -200, -173, parent='Terrain/Canyon', name='CanyonEast')
block(STONE, 14, 120, -14, B + 30, -173, -150, parent='Terrain/Canyon', name='CanyonEast')
block(STONE, -6, 16, -14, B + 34, -200, -181, parent='Terrain/Canyon', name='CanyonEnd')
block(STONE, 5.5, 14, -14, B + 26, -166, -150, parent='Terrain/Canyon', name='CanyonBendWall')
for i in range(7):
    x = rng.choice((-1, 1)) * rng.uniform(3.6, 5.0)
    z = rng.uniform(-164, -150)
    h = rng.uniform(0.8, 2.2)
    block(STONE, x - h * 0.6, x + h * 0.6, B - 0.2, B + h, z - h * 0.7, z + h * 0.7, parent='Terrain/Canyon', yaw=rng.uniform(0, 60), name='Boulder')

# ------------------------------------------------------------------ climbing routes
def chest(name, x, y, z, yaw, cid, loot, count=1):
    S.node(name, 'Props', instance=CHEST, props={'transform': xf((x, y, z), yaw=yaw), 'chest_id': SN(cid), 'loot_id': SN(loot), 'loot_count': count})

def shelf(x0, x1, z0, z1, top, r=ROCK, cap=NC_GRASS, base=0.0, name='Shelf'):
    block(r, x0, x1, base - 1, top, z0, z1, parent='Terrain/Climbs', name=name)
    if cap is not None:
        block(cap, x0 + 0.1, x1 - 0.1, top - 0.03, top + 0.2, z0 + 0.1, z1 - 0.1, parent='Terrain/Climbs', name=name + 'Cap')
    reserve(x0, x1, z0, z1, pad=1.2)

S.node('Props', type_='Node3D')

# 1. along the great wall west of the gate: shelves stepping up to an alcove
steps = [(-30.0, -26.0, 113.0, 117.0, 1.6), (-35.6, -31.6, 112.2, 116.2, 3.2), (-41.2, -37.2, 113.0, 117.0, 4.8),
         (-46.8, -42.8, 112.2, 116.2, 6.4), (-52.4, -48.4, 113.0, 117.0, 8.0)]
for (x0, x1, z0, z1, top) in steps:
    shelf(x0, x1, z0, z1, top)
shelf(-62.0, -54.0, 107.5, 118.5, 9.6, name='Alcove')
chest('ChestAlcove', -59.0, 9.8, 114.0, 90, 'outskirts_alcove_chest', 'greater_health_potion')
S.node('AlcoveTree', 'Props', instance=TREES[0], props={'transform': xf((-59.5, 9.8, 109.8), yaw=30, scale=0.8)})
ladder(-62.0, 0.0, 110.0, -90, 10.2)   # the quick way back down (or up), on the alcove's west side

# 2. the plateau's north face: a ladder and a pair of boulder steps as shortcuts
def edge_z(edges, x):
    for (x0, x1, z) in edges:
        if x0 <= x <= x1:
            return z
    return edges[-1][2]
ez = edge_z(PLATEAU_N, -30.0)
ladder(-30.0, 0.0, ez, 0, 4.5)
ez2 = edge_z(PLATEAU_N, 32.0)
shelf(30.5, 33.5, ez2 + 3.0, ez2 + 6.0, 1.7, name='Boulder')
shelf(30.5, 34.0, ez2 + 0.2, ez2 + 2.6, 3.2, name='Boulder')

# 3. a crag on the hills with a lookout on top
CGX, CGZ = -46.0, 8.0
shelf(CGX - 5, CGX + 5, CGZ - 5, CGZ + 5, 4.0 + 7.0, base=4.0, name='Crag')
ladder(CGX + 5.0, 4.0, CGZ + 1.0, 90, 7.5)
chest('ChestCrag', CGX - 1.5, 11.2, CGZ - 1.0, 90, 'outskirts_crag_chest', 'shield_salve', 2)
S.node('CragTree', 'Props', instance=TREES[2], props={'transform': xf((CGX - 2.5, 11.2, CGZ + 2.5), yaw=40, scale=0.85)})

# 4. the ruined watchtower in the plains: a spiral of ledges round a tall core
RX, RZ = -34.0, -42.0
TOWER = 5.0
block(ROCK, RX - TOWER / 2, RX + TOWER / 2, -1, 14.0, RZ - TOWER / 2, RZ + TOWER / 2, parent='Terrain/Climbs', name='TowerCore')
faces = [(0, 1), (1, 0), (0, -1), (-1, 0)]   # +Z, +X, -Z, -X
for i in range(7):
    fx, fz = faces[i % 4]
    top = 1.75 * (i + 1)
    # a ledge along the middle of each face in turn, nearly corner to corner, so the next one
    # is a short hop round the corner and 1.75 m up
    cx = RX + fx * (TOWER / 2 + 0.65)
    cz = RZ + fz * (TOWER / 2 + 0.65)
    w = 4.4 if fz != 0 else 1.3
    d = 1.3 if fz != 0 else 4.4
    block(ROCK, cx - w / 2, cx + w / 2, top - 0.5, top, cz - d / 2, cz + d / 2, parent='Terrain/Climbs', name='TowerLedge')
for (dx, dz) in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:   # battlements
    block(ROCK, RX + dx * 2.1 - 0.4, RX + dx * 2.1 + 0.4, 14.0, 14.9, RZ + dz * 2.1 - 0.4, RZ + dz * 2.1 + 0.4, parent='Terrain/Climbs', name='Merlon')
chest('ChestTower', RX, 14.2, RZ, 0, 'outskirts_tower_chest', 'glow_shard', 2)
for (x0, x1, z0, z1, h) in [(-9, -4, -8, -7, 3.2), (-1, 9, -8, -7, 2.0), (-9, -8, -8, 3, 3.8), (-9, -8, 5, 8, 1.2),
                            (8, 9, -8, -2, 2.6), (8, 9, 2, 8, 1.6), (-9, 2, 7, 8, 2.4), (5, 9, 7, 8, 0.9)]:
    block(ROCK, RX + x0, RX + x1, -0.5, h, RZ + z0, RZ + z1, parent='Terrain/Climbs', name='RuinWall')
block(NC_ROCK, RX - 8, RX + 8, 0.0, 0.11, RZ - 7, RZ + 7, parent='Terrain/Climbs', name='RuinFloor')
reserve(RX - 10, RX + 10, RZ - 9, RZ + 9)

# 5. a rock arch over the road, climbable by a vine wall up its west pillar
AX, AZ = 13.0, -32.0
for sx in (-1, 1):
    block(ROCK, AX + sx * 6.5 - 1.4, AX + sx * 6.5 + 1.4, -1, 7.0, AZ - 1.4, AZ + 1.4, parent='Terrain/Climbs', name='ArchPillar')
block(ROCK, AX - 8.2, AX + 8.2, 7.0, 8.6, AZ - 1.4, AZ + 1.4, parent='Terrain/Climbs', name='ArchSpan')
block(NC_DRY, AX - 8.1, AX + 8.1, 8.57, 8.78, AZ - 1.3, AZ + 1.3, parent='Terrain/Climbs', name='ArchCap')
reserve(AX - 9, AX - 4, AZ - 2, AZ + 2)
reserve(AX + 4, AX + 9, AZ - 2, AZ + 2)
VINE_TEX = res('res://assets/textures/path.jpg', 'Texture2D')
VINE_MAT = S.sub('StandardMaterial3D', {'albedo_color': color(0.31, 0.72, 0.06), 'albedo_texture': VINE_TEX})
def vine_wall(x, y0, z, h, yaw, width=2.6):
    mesh = S.sub('BoxMesh', {'size': vec3(width, h, 0.1)})
    shape = S.sub('BoxShape3D', {'size': vec3(width, h, 0.1)})
    n = S.node('VineWall', 'Terrain/Climbs', type_='StaticBody3D', props={'transform': xf((x, y0 + h / 2, z), yaw=yaw), 'collision_layer': 257, 'collision_mask': 257})
    S.node('Mesh', n, type_='MeshInstance3D', props={'material_override': VINE_MAT, 'mesh': mesh})
    S.node('Shape', n, type_='CollisionShape3D', props={'shape': shape})
vine_wall(AX - 6.5, 0.0, AZ + 1.46, 8.8, 0)
chest('ChestArch', AX, 8.85, AZ, 90, 'outskirts_arch_chest', 'old_coin', 2)

# 6. the tall mesa: ledges up its west face, a tree and a chest on top
MX0, MX1, MZ0, MZ1, MTOP = 48.0, 70.0, -64.0, -40.0, 10.0
shelf(MX0, MX1, MZ0, MZ1, MTOP, cap=NC_DRY, name='Mesa')
for i, (zz, top) in enumerate([(-44.0, 1.8), (-48.5, 3.6), (-53.0, 5.4), (-57.5, 7.2), (-61.0, 8.6)]):
    block(ROCK, MX0 - 2.6, MX0 + 0.2, top - 0.6, top, zz - 1.4, zz + 1.4, parent='Terrain/Climbs', name='MesaLedge')
chest('ChestMesa', 60.0, MTOP + 0.2, -52.0, -90, 'outskirts_mesa_chest', 'shield_salve', 2)
S.node('MesaTree', 'Props', instance=DRY_TREES[0], props={'transform': xf((64.0, MTOP + 0.2, -46.0), yaw=40)})

# 7. hoodoos in the basin: sandstone pillars stepping up to a chest
hoodoos = [(-52.0, -110.0, 1.6), (-55.0, -114.5, 3.2), (-51.5, -118.8, 4.8), (-47.0, -121.5, 6.4), (-43.0, -125.0, 8.0), (-46.0, -129.5, 9.6)]
for i, (hx, hz, top) in enumerate(hoodoos):
    s = 3.0 if i < len(hoodoos) - 1 else 4.4
    block(STONE, hx - s / 2, hx + s / 2, BASIN_Y - 1, BASIN_Y + top, hz - s / 2, hz + s / 2, parent='Terrain/Climbs', name='Hoodoo')
    block(STONE, hx - s / 2 - 0.25, hx + s / 2 + 0.25, BASIN_Y + top - 0.35, BASIN_Y + top, hz - s / 2 - 0.25, hz + s / 2 + 0.25, parent='Terrain/Climbs', name='HoodooCap')
    reserve(hx - s / 2, hx + s / 2, hz - s / 2, hz + s / 2, pad=1.0)
lx, lz, ltop = hoodoos[-1]
chest('ChestHoodoo', lx, BASIN_Y + ltop + 0.2, lz, 0, 'outskirts_hoodoo_chest', 'spirit_elixir')
for i in range(8):   # taller, unclimbable hoodoos for the skyline
    for _ in range(30):
        hx, hz = rng.uniform(-70, 70), rng.uniform(-148, -100)
        if free(hx, hz, road_pad=8.0, margin=4.0):
            s = rng.uniform(2.5, 4.5)
            h = rng.uniform(8, 16)
            block(STONE, hx - s / 2, hx + s / 2, BASIN_Y - 1, BASIN_Y + h, hz - s / 2, hz + s / 2, parent='Terrain/Climbs', yaw=rng.uniform(0, 90), name='TallHoodoo')
            block(STONE, hx - s / 2 - 0.4, hx + s / 2 + 0.4, BASIN_Y + h - 0.6, BASIN_Y + h, hz - s / 2 - 0.4, hz + s / 2 + 0.4, parent='Terrain/Climbs', yaw=rng.uniform(0, 90), name='TallHoodooCap')
            reserve(hx - s, hx + s, hz - s, hz + s, pad=0.5)
            break

# the oasis pool, sunk into the basin
block(DIRT, POOL[0] - 0.5, POOL[1] + 0.5, -14, BASIN_Y - 3.2, POOL[2] - 0.5, POOL[3] + 0.5, parent='Terrain/Ground', name='PoolBed')
for (x0, x1, z0, z1) in [(-10, 10, -9, -7.6), (-10, 10, 7.6, 9), (-10, -8.6, -7.6, 7.6), (8.6, 10, -7.6, 7.6)]:
    block(STONE, OX + x0, OX + x1, BASIN_Y - 3.4, BASIN_Y + 0.35, OZ + z0, OZ + z1, parent='Terrain/Ground', name='PoolRim')
reserve(OX - 12, OX + 12, OZ - 11, OZ + 11)
# the farm on the plateau
FX, FZ = 32.0, 60.0
for r in range(5):
    slab(NC_DIRT, FX, FZ - 8 + r * 4, 18, 2.4, top=4.12, parent='Terrain/Ground', name='Furrow')
reserve(FX - 11, FX + 11, FZ - 11, FZ + 11)
# rock outcrops on the flats (small ones you can hop on)
for i in range(18):
    for _ in range(30):
        x, z = rng.uniform(-70, 70), rng.uniform(-145, 105)
        s = free(x, z, 7.0, margin=4.0)
        if s:
            break
    else:
        continue
    y, zone = s
    w, d, h = rng.uniform(2.5, 6), rng.uniform(2.5, 6), rng.uniform(1.0, 2.0)
    r = STONE if zone == 'sand' else ROCK
    yaw = rng.uniform(0, 90)
    block(r, x - w / 2, x + w / 2, y - 1, y + h, z - d / 2, z + d / 2, yaw=yaw, name='Outcrop')
    if r is ROCK:
        block(NC_GRASS if zone == 'grass' else NC_DRY, x - w / 2 + 0.15, x + w / 2 - 0.15, y + h - 0.05, y + h + 0.2, z - d / 2 + 0.15, z + d / 2 - 0.15, yaw=yaw, name='OutcropCap')
    reserve(x - w / 2 - 1, x + w / 2 + 1, z - d / 2 - 1, z + d / 2 + 1, pad=0.5)

# ------------------------------------------------------------------ water
S.node('Water', type_='Node3D')
WATER_SHADER = res('res://world/water/water.gdshader', 'Shader')
WATER_TEX = res('res://assets/textures/water.jpg', 'Texture2D')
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
    S.node('WaterVolume', w, type_='Area3D', props={'script': scr('water/water_volume'), 'size': vec3(sx, 3.0, sz), 'fish_area': SN(area)})
water_body('River', 0, RIVER_Y, (GORGE[0] + GORGE[1]) / 2, 190, GORGE[1] - GORGE[0] - 3.2, 'river')
water_body('OasisPool', OX, BASIN_Y - 0.6, OZ, POOL[1] - POOL[0], POOL[3] - POOL[2], 'lake')
S.node('RiverFish', 'Water', type_='Node', props={'script': scr('fish_jumps'), 'volume_path': Raw('NodePath("../River/WaterVolume")')})
S.node('OasisFish', 'Water', type_='Node', props={'script': scr('fish_jumps'), 'volume_path': Raw('NodePath("../OasisPool/WaterVolume")')})

# ------------------------------------------------------------------ plants and rocks
S.node('Trees', 'Props', type_='Node3D')
S.node('TreeVariation', 'Props/Trees', type_='Node', props={'script': TREE_VAR})
S.node('Plants', 'Props', type_='Node3D')
S.node('Desert', 'Props', type_='Node3D')
DESERT_PLANT = scr('desert_plant')

def spot(x0, x1, z0, z1, pad=4.5, tries=40, margin=2.0):
    for _ in range(tries):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        s = free(x, z, pad, margin)
        if s:
            return x, z, s[0], s[1]
    return None

def tree(x, z, y, dry=False):
    r = rng.choice(DRY_TREES if dry else TREES)
    S.node('tree', 'Props/Trees', instance=r, props={'transform': xf((x, y + 0.03, z), yaw=rng.uniform(0, 360), scale=rng.uniform(0.85, 1.25))})
    reserve(x - 2.5, x + 2.5, z - 2.5, z + 2.5, pad=0.5)

def with_wind(path):
    S.node('Wind', path, type_='Node', props={'script': WIND})

def plant(r, x, z, y, scale=1.0, wind=True, yaw=None, sy=None):
    sc = (scale, scale if sy is None else sy, scale)
    p = S.node('plant', 'Props/Plants', instance=r, props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360) if yaw is None else yaw, scale=sc)})
    if wind:
        with_wind(p)
    return p

def desert(kind, x, z, y, size, seed, lean=None):
    props = {'transform': xf((x, y, z), yaw=rng.uniform(0, 360)), 'script': DESERT_PLANT, 'kind': kind, 'plant_seed': seed, 'size': size}
    if lean is not None:
        props['lean'] = lean
    S.node('desert_plant', 'Props/Desert', type_='Node3D', props=props)

for (x0, x1, z0, z1, n) in [(-74, -40, 88, 112, 8), (40, 74, 90, 112, 7), (-74, -40, 40, 80, 9), (44, 74, 40, 82, 6),
                            (-30, -10, 92, 112, 4), (-74, -50, -2, 20, 5), (20, 44, 0, 20, 4), (-20, 20, 44, 80, 5)]:
    for i in range(n):
        p = spot(x0, x1, z0, z1, pad=5.0)
        if p:
            tree(p[0], p[1], p[2])
for i in range(9):
    p = spot(-72, 72, -88, -8, pad=5.5)
    if p:
        if rng.random() < 0.5:
            tree(p[0], p[1], p[2], dry=True)
        else:
            S.node('stump', 'Props/Trees', instance=rng.choice(STUMPS), props={'transform': xf((p[0], p[2], p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(0.6, 0.9))})
            reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
for i in range(6):
    p = spot(-72, 72, -80, 108, pad=5.0)
    if p:
        S.node('log', 'Props/Plants', instance=LOG, props={'transform': xf((p[0], p[2] + 0.33, p[1]), yaw=rng.uniform(0, 180))})
        reserve(p[0] - 2, p[0] + 2, p[1] - 2, p[1] + 2, pad=0.3)
for i in range(70):
    p = spot(-74, 74, -6, 110, pad=3.0)
    if p and p[3] == 'grass':
        plant(rng.choice(GRASS_TUFTS), p[0], p[1], p[2], scale=rng.uniform(0.9, 1.4), sy=rng.uniform(1.6, 2.8))
for i in range(36):
    p = spot(-74, 74, -6, 110, pad=3.0)
    if p and p[3] == 'grass':
        f = rng.choice(FLOWERS)
        clump = S.node('Flowers', 'Props/Plants', type_='Node3D', props={'transform': xf((p[0], p[2], p[1]))})
        for k in range(rng.randint(2, 4)):
            S.node('flower', clump, instance=f, props={'transform': xf((rng.uniform(-0.9, 0.9), 0, rng.uniform(-0.9, 0.9)), yaw=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.3))})
        with_wind(clump)
for i in range(16):
    p = spot(-74, 74, -6, 110, pad=3.5)
    if p and p[3] == 'grass':
        plant(rng.choice([BUSH] + BERRY), p[0], p[1], p[2], scale=rng.uniform(0.8, 1.3))
for i in range(30):
    p = spot(-74, 74, -95, -6, pad=3.0)
    if p and p[3] == 'dry':
        plant(rng.choice(GRASS_TUFTS), p[0], p[1], p[2], scale=rng.uniform(0.7, 1.1), sy=rng.uniform(1.0, 1.8))
for i in range(22):
    p = spot(-74, 74, -135, -20, pad=3.0)
    if p:
        desert(4, p[0], p[1], p[2], rng.uniform(0.35, 0.6), i)
for i in range(10):
    p = spot(-74, 74, -95, -60, pad=4.0)
    if p:
        desert(1, p[0], p[1], p[2], rng.uniform(2.6, 4.2), 100 + i)
        reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
for (kind, n, size, seed) in [(1, 14, (2.8, 5.0), 200), (2, 12, (0.35, 0.6), 300), (3, 9, (1.0, 1.0), 400)]:
    for i in range(n):
        p = spot(-74, 74, -148, -98, pad=4.0 if kind == 1 else 3.0)
        if p and p[3] == 'sand':
            desert(kind, p[0], p[1], p[2], rng.uniform(*size), seed + i)
            if kind == 1:
                reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
for i in range(7):
    a = i / 7 * math.tau + rng.uniform(-0.2, 0.2)
    x, z = OX + math.cos(a) * rng.uniform(11.5, 14), OZ + math.sin(a) * rng.uniform(10.5, 13)
    desert(0, x, z, BASIN_Y, rng.uniform(6.0, 8.5), 500 + i, lean=rng.uniform(0.2, 0.6))
for i in range(60):
    p = spot(-74, 74, -148, 110, pad=2.5)
    if p:
        S.node('rock', 'Props/Plants', instance=rng.choice(ROCKS), props={'transform': xf((p[0], p[2], p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 3.2))})

# fences along the road out of the gate, and round the farm
S.node('Fences', 'Props', type_='Node3D')
def fence_line(x0, z0, x1, z1, y=0.0):
    L = math.hypot(x1 - x0, z1 - z0)
    n = max(1, round(L / 2.6))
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
        plant(BUSH, FX - 7.5 + k * 2.1, FZ - 8 + r * 4, 4.0, scale=0.45, sy=0.6, yaw=rng.uniform(0, 360), wind=False)

# ------------------------------------------------------------------ interactives
S.node('Interactives', 'Props', type_='Node3D')
PLAY = scr('play_prop')
def smash(x, y, z, kind):
    S.node('Smash', 'Props/Interactives', type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360)), 'script': PLAY, 'kind': kind})
CX, CZ = 18.0, 14.0   # the camp on the hills, just over the bridge
S.node('CampFire', 'Props', type_='Node3D', props={'transform': xf((CX, 4.0, CZ)), 'script': scr('campfire')})
for (dx, dz, yaw) in [(1.9, 0, 90), (-1.9, 0, -90), (0, 1.9, 0)]:
    S.node('CampLog', 'Props/Interactives', type_='StaticBody3D', props={
        'transform': xf((CX + dx, 4.0, CZ + dz), yaw=yaw), 'script': scr('seat'), 'kind': 1, 'requires_fire': True,
        'fire_path': Raw('NodePath("../../CampFire")'), 'interact_radius': 1.6, 'prompt_text': 'Press E to sit', 'prompt_height': 1.2})
for (dx, dz, k) in [(3.6, -2.0, 1), (4.3, -1.2, 1), (3.9, -0.3, 2), (-3.4, -2.4, 0), (-3.9, -1.8, 0)]:
    smash(CX + dx, 4.0, CZ + dz, k)
reserve(CX - 5, CX + 5, CZ - 6, CZ + 4)
for (dx, dz, k) in [(-6, -5, 0), (-5.2, -5.6, 0), (5.5, 5, 1), (6.2, 4.4, 2), (-6.5, 5.5, 1), (0.5, -5.5, 0)]:
    smash(RX + dx, 0.0, RZ + dz, k)
for i in range(5):
    a = i / 5 * math.tau + 0.4
    smash(OX + math.cos(a) * 11.0, BASIN_Y, OZ + math.sin(a) * 9.8, 0)
for (x, z) in [(-36.0, 23.9), (-35.2, 23.6), (32.0, 36.2)]:   # pots left on the gorge banks
    smash(x, bank_top, z, 0)

# ------------------------------------------------------------------ enemies
S.node('Enemies', type_='Node3D')
ENEMY = scr('world_enemy')
for (x, z, t) in [(-22, 98, 0), (24, 102, 0), (-26, 60, 0), (-12, 6, 1), (36, 4, 0), (-18, -30, 2), (30, -58, 1),
                  (-36, -72, 2), (20, -110, 2), (-24, -136, 1)]:
    y = raw_surface(x, z)[0]
    S.node('Enemy', 'Enemies', type_='CharacterBody3D', props={'transform': xf((x, y + 0.62, z)), 'script': ENEMY, 'type': t})

# ------------------------------------------------------------------ checkpoints, arrivals, gates
S.node('Spawnpoints', type_='Node3D')
SPAWN = scr('spawnpoint')
S.node('CampSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((CX - 1.5, 4.0, CZ - 6.0)), 'script': SPAWN,
       'spawn_id': SN('outskirts_camp'), 'display_name': 'Gorge Camp', 'region_name': 'Chesburg Outskirts'})
S.node('OasisSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((OX - 16, BASIN_Y, OZ + 6)), 'script': SPAWN,
       'spawn_id': SN('outskirts_oasis'), 'display_name': 'Dune Oasis', 'region_name': 'Chesburg Outskirts'})
DSPAWN = scr('door_spawn')
S.node('FromChesburg', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, 0.3, 113)), 'script': DSPAWN, 'spawn_id': SN('from_chesburg')})
S.node('FromDesert', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, BASIN_Y + 0.3, -152)), 'script': DSPAWN, 'spawn_id': SN('from_desert')})

S.node('Gates', type_='Node3D')
GATE = scr('region_gate')
S.node('ChesburgGateArch', 'Gates', type_='Node3D', props={
    'transform': xf((0, 0, 120), yaw=180), 'script': scr('town_gate'),
    'passage_width': 5.6, 'gatehouse_height': 32.055, 'tower_height': 34.87, 'wall_length_left': 12.3, 'wall_length_right': 11.38,
    'wall_height': 32.155, 'gate_color': color(0.784, 0.784, 0.784), 'gate_trim_color': color(0.698, 0.698, 0.698),
    'wall_color': color(0.784, 0.784, 0.784), 'wall_trim_color': color(0.698, 0.698, 0.698), 'roof_color': color(1, 0, 0),
    'banner_color': color(1, 0, 0), 'banner_top': 29.89, 'banner_size': vec2(4.015, 20.22), 'banner_offset': -1.48, 'can_open': True})
S.node('ChesburgGate', 'Gates', type_='Area3D', props={'transform': xf((0, 0, 121.2)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/chesburg.tscn', 'target_spawn_id': SN('from_field'), 'width': 5.4})
S.node('DesertGate', 'Gates', type_='Area3D', props={'transform': xf((0, BASIN_Y, -165.5)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/desert_town.tscn', 'target_spawn_id': SN('from_outskirts'), 'width': 11.0, 'height': 8.0})

# ------------------------------------------------------------------ ambience
S.node('CloudShadows', type_='Node3D', props={'transform': xf((0, 0, -20)), 'script': scr('cloud_shadows'), 'height': 46.0, 'drift_area': vec2(170, 300), 'blob_count': 22})
S.node('Scatter', type_='Node3D')
for (x, z) in [(-20, 100), (18, 96), (-30, 64), (10, 56), (-44, 12), (40, 2)]:
    y = (raw_surface(x, z) or (0.0,))[0]
    S.node('Butterflies', 'Scatter', type_='Node3D', props={'transform': xf((x, y, z)), 'script': scr('butterflies')})
MOTES = scr('ambient_motes')
S.node('DustMotes', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 3, 10)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(140, 6, 220), 'mote_count': 90})
S.node('DayOnly', 'Scatter/DustMotes', type_='Node', props={'script': scr('night_only'), 'day_only': True})
S.node('Fireflies', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, RIVER_Y + 2.0, 30)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(150, 4, 14),
       'mote_count': 40, 'color': color(0.75, 1, 0.45, 0.8), 'glow_energy': 3.5, 'mote_size': 0.035, 'drift_speed': 0.3})
S.node('NightOnly', 'Scatter/Fireflies', type_='Node', props={'script': scr('night_only')})
S.node('WindLines', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 3, -10)), 'fixed_fps': 12, 'script': scr('wind_lines'),
       'area_size': vec3(150, 60, 260), 'line_thickness': 0.08, 'trail_fraction': 1.0})

S.write(OUT)
print('wrote', OUT, len(S.nodes), 'nodes')
