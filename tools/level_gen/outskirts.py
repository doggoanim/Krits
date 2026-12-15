"""Generates world/outskirts.tscn: the countryside between Chesburg's gate and the desert.

North (+Z) is the Chesburg gate; the road runs south through a meadow, over a river, across
dry plains and into the sand, ending at a canyon pass into the Desert Town."""
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
import math, random, sys
from tscn import Scene, Raw, SN, xf, vec3, vec2, color, poly_dist

OUT = os.path.join(ROOT, 'world', 'outskirts.tscn')
rng = random.Random(1207)
S = Scene('Outskirts')

def res(p, t='PackedScene'):
    return S.ext(t, p)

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
def scr(name):
    return S.ext('Script', 'res://world/%s.gd' % name)
WIND, TREE_VAR = scr('foliage_wind'), scr('tree_variation')

# ------------------------------------------------------------------ layout data
ROAD = [(0, 124), (0, 100), (5, 80), (-4, 58), (-1, 42), (0, 37), (0, 22), (7, 4), (14, -18), (12, -44),
        (2, -70), (-8, -96), (-6, -120), (0, -140), (0, -168)]
RIVER = (23.0, 37.0)            # z range of the river channel (banks included)
WATER_Y = -0.55
ZONE_DRY, ZONE_SAND = -10.0, -95.0   # south of these z: dry grass, then sand
X_IN = 76.0                     # inner edge of the boundary cliffs
reserved = []                   # (x0, x1, z0, z1) areas scatter keeps off

def reserve(x0, x1, z0, z1, pad=1.5):
    reserved.append((x0 - pad, x1 + pad, z0 - pad, z1 + pad))

def free(x, z, road_pad=4.5):
    if abs(x) > X_IN - 3 or z > 112 or z < -150:
        return False
    if RIVER[0] - 2 < z < RIVER[1] + 2:
        return False
    if poly_dist(x, z, ROAD) < road_pad:
        return False
    return not any(a <= x <= b and c <= z <= d for a, b, c, d in reserved)

def zone(z):
    return 'grass' if z > ZONE_DRY else ('dry' if z > ZONE_SAND else 'sand')

# ------------------------------------------------------------------ root helpers
S.node('Ambience', type_='Node', props={'script': scr('level_ambience'), 'stream': res('res://sounds/Ambience/grassland.ogg', 'AudioStream'), 'day_only': True})
S.node('AmbienceLayers', type_='Node', props={'script': scr('ambience_layers')})
S.node('TimeOfDay', type_='Node', props={'script': scr('time_of_day')})
S.node('Terrain', type_='Node3D')

def block(r, x0, x1, y0, y1, z0, z1, parent='Terrain', yaw=0.0, name='block'):
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    return S.node(name, parent, instance=r, props={'transform': xf((cx, cy, cz), yaw=yaw, scale=((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))})

def slab(r, cx, cz, sx, sz, yaw=0.0, top=0.105, thick=0.15, parent='Terrain', name='patch'):
    """A thin no-collision decal lying on the ground (top at `top`)."""
    return S.node(name, parent, instance=r, props={'transform': xf((cx, top - thick / 2, cz), yaw=yaw, scale=(sx / 2, thick / 2, sz / 2))})

# ---- ground (slabs with holes cut for the river and the oasis pool)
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

OX, OZ = 34.0, -122.0           # the oasis pool's centre
POOL = (OX - 8.6, OX + 8.6, OZ - 7.6, OZ + 7.6)
def ground(r, z0, z1, name, holes=()):
    rects = [(-95, 95, z0, z1)]
    for h in holes:
        rects = subtract(rects, h)
    for (x0, x1, a, b) in rects:   # in ~50 m tiles so the hand-drawn texture keeps Chesburg's scale
        nx, nz = max(1, round((x1 - x0) / 50.0)), max(1, round((b - a) / 50.0))
        for i in range(nx):
            for k in range(nz):
                block(r, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, -10, 0, a + (b - a) * k / nz, a + (b - a) * (k + 1) / nz, name=name)

ground(GRASS, RIVER[1], 150, 'GroundMeadow')
ground(GRASS, ZONE_DRY, RIVER[0], 'GroundHills')
ground(DRY, ZONE_SAND, ZONE_DRY, 'GroundDryPlains')
ground(SAND, -195, ZONE_SAND, 'GroundSandEdge', holes=[POOL])
# river: a channel between stone banks, a dirt bed under the water
block(DIRT, -95, 95, -12, -2.6, RIVER[0], RIVER[1], name='RiverBed')
block(ROCK, -95, 95, -2.7, 0.12, RIVER[1] - 1.1, RIVER[1], name='RiverBankNorth')
block(ROCK, -95, 95, -2.7, 0.12, RIVER[0], RIVER[0] + 1.1, name='RiverBankSouth')

# ---- transition patches: dry grass creeping into the green, sand into the dry
for i in range(26):
    z = rng.uniform(ZONE_DRY - 6, ZONE_DRY + 14)
    slab(NC_DRY, rng.uniform(-74, 74), z, rng.uniform(5, 14), rng.uniform(4, 10), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))
for i in range(18):
    z = rng.uniform(ZONE_DRY - 18, ZONE_DRY - 4)
    slab(NC_GRASS, rng.uniform(-74, 74), z, rng.uniform(4, 9), rng.uniform(3, 7), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))
for i in range(26):
    z = rng.uniform(ZONE_SAND - 6, ZONE_SAND + 16)
    slab(NC_SAND, rng.uniform(-74, 74), z, rng.uniform(5, 14), rng.uniform(4, 10), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))
for i in range(22):   # darker grass patches in the meadow (Chesburg style)
    z = rng.uniform(ZONE_DRY + 10, 105)
    x = rng.uniform(-72, 72)
    if RIVER[0] - 4 < z < RIVER[1] + 4:
        continue
    slab(NC_GRASS, x, z, rng.uniform(4, 12), rng.uniform(3, 9), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))

# ---- the road: pale stone through the grass, packed sand in the desert
S.node('Road', 'Terrain', type_='Node3D')
for i in range(len(ROAD) - 1):
    (ax, az), (bx, bz) = ROAD[i], ROAD[i + 1]
    if min(az, bz) >= RIVER[0] - 1.5 and max(az, bz) <= RIVER[1] + 1.5:
        continue   # the bridge carries the road over the river
    L = math.hypot(bx - ax, bz - az)
    yaw = math.degrees(math.atan2(bx - ax, bz - az))
    mz = (az + bz) / 2
    sandy = mz < ZONE_SAND + 6
    surf = NC_SAND_DARK if sandy else NC_ROCK
    width = 4.6 if sandy else 4.2
    slab(surf, (ax + bx) / 2, mz, width, L + width * 0.6, yaw=yaw, top=0.13 + 0.004 * (i % 3), parent='Terrain/Road', name='RoadPiece')
    if sandy:   # a soft sandy verge either side
        slab(NC_SAND, (ax + bx) / 2, mz, width + 1.4, L + width * 0.4, yaw=yaw, top=0.115, parent='Terrain/Road', name='Verge')

# ---- the bridge over the river
block(ROCK, -3.0, 3.0, -0.35, 0.3, RIVER[0] - 1.5, RIVER[1] + 1.5, name='BridgeDeck')
for sx in (-1, 1):
    block(ROCK, sx * 2.6 - 0.7, sx * 2.6 + 0.7, -3.0, 0.0, 29.3, 30.7, name='BridgePier')
S.node('BridgeRails', 'Terrain', type_='Node3D')
for sx in (-1, 1):
    z = RIVER[0] - 1.2
    while z < RIVER[1] + 1.4:
        S.node('Rail', 'Terrain/BridgeRails', instance=FENCE, props={'transform': xf((sx * 2.85, 0.3, z + 1.3), yaw=90)})
        z += 2.6
reserve(-4, 4, RIVER[0] - 2, RIVER[1] + 2)

# ---- boundary cliffs
S.node('Cliffs', 'Terrain', type_='Node3D')
def cliff_run(x_inner, side, z0, z1):
    z = z0
    while z < z1:
        length = rng.uniform(14, 28)
        z2 = min(z + length, z1)
        inner = x_inner + rng.uniform(-3.5, 3.5) * (1 if z > -150 else 0)
        h = rng.uniform(16, 42)
        r = STONE if z2 < ZONE_SAND + 8 else ROCK
        if side < 0:
            block(r, -110, -inner, -2, h, z - 0.5, z2 + 0.5, parent='Terrain/Cliffs', name='Cliff')
            cap_x = (-110, -inner + 0.4)
        else:
            block(r, inner, 110, -2, h, z - 0.5, z2 + 0.5, parent='Terrain/Cliffs', name='Cliff')
            cap_x = (inner - 0.4, 110)
        if r is ROCK and rng.random() < 0.75:
            cap = NC_GRASS if z > ZONE_DRY else NC_DRY
            block(cap, cap_x[0], cap_x[1], h - 0.05, h + 0.25, z, z2, parent='Terrain/Cliffs', name='CliffCap')
        # a lower shelf in front of some cliffs, so the wall steps
        if rng.random() < 0.45:
            sh = rng.uniform(2.5, h * 0.45)
            d = rng.uniform(3, 7)
            if side < 0:
                block(r, -inner - 1, -inner + d, -2, sh, z + 2, z2 - 2, parent='Terrain/Cliffs', name='Shelf')
            else:
                block(r, inner - d, inner + 1, -2, sh, z + 2, z2 - 2, parent='Terrain/Cliffs', name='Shelf')
        z = z2
cliff_run(X_IN, -1, -160, 135)
cliff_run(X_IN, 1, -160, 135)
# behind the Chesburg gate: fill from the gate's walls out to the side cliffs
for sx in (-1, 1):
    block(ROCK, *sorted((sx * 24, sx * 100)), -2, 38, 118, 150, parent='Terrain/Cliffs', name='GateFlank')
    block(NC_GRASS, *sorted((sx * 24.4, sx * 100)), 37.95, 38.25, 118, 150, parent='Terrain/Cliffs', name='CliffCap')
block(ROCK, -24, 24, -2, 40, 126, 150, parent='Terrain/Cliffs', name='BehindGate')

# ---- the canyon pass south into the desert
S.node('Canyon', 'Terrain', type_='Node3D')
block(STONE, -110, -5.5, -2, 34, -200, -150, parent='Terrain/Canyon', name='CanyonWest')
block(STONE, 5.5, 110, -2, 30, -200, -173, parent='Terrain/Canyon', name='CanyonEast')
block(STONE, 14, 110, -2, 30, -173, -150, parent='Terrain/Canyon', name='CanyonEast')
block(STONE, -6, 16, -2, 34, -200, -181, parent='Terrain/Canyon', name='CanyonEnd')
# the pass bends east past the trigger, so its end is never in view
block(STONE, 5.5, 14, -2, 26, -166, -150, parent='Terrain/Canyon', name='CanyonBendWall')
for i in range(7):   # broken boulders on the canyon floor's edges
    x = rng.choice((-1, 1)) * rng.uniform(3.6, 5.0)
    z = rng.uniform(-164, -150)
    h = rng.uniform(0.8, 2.2)
    block(STONE, x - h * 0.6, x + h * 0.6, -0.2, h, z - h * 0.7, z + h * 0.7, parent='Terrain/Canyon', yaw=rng.uniform(0, 60), name='Boulder')

# ---- interior landforms
S.node('Landforms', 'Terrain', type_='Node3D')
def mesa(x0, x1, z0, z1, h, cap, r=ROCK, name='Mesa'):
    block(r, x0, x1, -2, h, z0, z1, parent='Terrain/Landforms', name=name)
    if cap is not None:
        block(cap, x0 + 0.2, x1 - 0.2, h - 0.05, h + 0.22, z0 + 0.2, z1 - 0.2, parent='Terrain/Landforms', name=name + 'Cap')
    reserve(x0, x1, z0, z1)

# west terraces in the meadow: three steps up to a lookout with a chest
mesa(-75, -56, 66, 98, 3.2, NC_GRASS, name='TerraceLow')
mesa(-76, -63, 72, 93, 6.4, NC_GRASS, name='TerraceMid')
mesa(-77, -68, 77, 88, 9.6, NC_GRASS, name='TerraceTop')
# east mesa in the hills, with a vine wall up its west face
mesa(46, 74, -6, 18, 7.0, NC_GRASS, name='EastMesa')
# a stepping boulder by each tall face
block(ROCK, -58.5, -55.5, -1, 1.6, 74, 77, parent='Terrain/Landforms', name='StepBoulder')
block(ROCK, -64.5, -61.5, -1, 4.8, 74.5, 77.5, parent='Terrain/Landforms', name='StepBoulder')
# rocky outcrops: grass / dry zone pale stone, desert sandstone
for i in range(16):
    for tries in range(30):
        x, z = rng.uniform(-70, 70), rng.uniform(-145, 105)
        if free(x, z, 7):
            break
    else:
        continue
    w, d, h = rng.uniform(2.5, 6), rng.uniform(2.5, 6), rng.uniform(1.0, 3.6)
    r = STONE if zone(z) == 'sand' else ROCK
    block(r, x - w / 2, x + w / 2, -1, h, z - d / 2, z + d / 2, parent='Terrain/Landforms', yaw=rng.uniform(0, 90), name='Outcrop')
    if r is ROCK and zone(z) != 'sand':
        block(NC_GRASS if zone(z) == 'grass' else NC_DRY, x - w / 2 + 0.15, x + w / 2 - 0.15, h - 0.05, h + 0.2, z - d / 2 + 0.15, z + d / 2 - 0.15,
              parent='Terrain/Landforms', name='OutcropCap')
    reserve(x - w / 2, x + w / 2, z - d / 2, z + d / 2, pad=1.0)

# ruins of an old watch post in the dry plains
S.node('Ruins', 'Terrain', type_='Node3D')
RX, RZ = -34.0, -42.0
for (x0, x1, z0, z1, h) in [(-9, -4, -8, -7, 3.2), (-1, 9, -8, -7, 2.0), (-9, -8, -8, 3, 3.8), (-9, -8, 5, 8, 1.2),
                            (8, 9, -8, -2, 2.6), (8, 9, 2, 8, 1.6), (-9, 2, 7, 8, 2.4), (5, 9, 7, 8, 0.9)]:
    block(ROCK, RX + x0, RX + x1, -0.5, h, RZ + z0, RZ + z1, parent='Terrain/Ruins', name='RuinWall')
block(ROCK, RX - 9.5, RX - 6.5, -0.5, 7.5, RZ - 8.5, RZ - 5.5, parent='Terrain/Ruins', name='RuinTower')
block(NC_ROCK, RX - 8, RX + 8, 0.0, 0.11, RZ - 7, RZ + 7, parent='Terrain/Ruins', name='RuinFloor')
reserve(RX - 10, RX + 10, RZ - 9, RZ + 9)

# farm plots by the road in the meadow
S.node('Farm', 'Terrain', type_='Node3D')
FX, FZ = 32.0, 76.0
for r in range(6):
    slab(NC_DIRT, FX, FZ - 10 + r * 4, 18, 2.4, top=0.12, parent='Terrain/Farm', name='Furrow')
reserve(FX - 11, FX + 11, FZ - 13, FZ + 13)

# the oasis in the sand
S.node('Oasis', 'Terrain', type_='Node3D')
block(DIRT, OX - 9, OX + 9, -12, -2.2, OZ - 8, OZ + 8, parent='Terrain/Oasis', name='PoolBed')
for (x0, x1, z0, z1) in [(-10, 10, -9, -7.6), (-10, 10, 7.6, 9), (-10, -8.6, -7.6, 7.6), (8.6, 10, -7.6, 7.6)]:
    block(STONE, OX + x0, OX + x1, -2.4, 0.35, OZ + z0, OZ + z1, parent='Terrain/Oasis', name='PoolRim')
reserve(OX - 12, OX + 12, OZ - 11, OZ + 11)

# ------------------------------------------------------------------ vine walls (climbable)
VINE_TEX = res('res://assets/textures/path.jpg', 'Texture2D')
VINE_MAT = S.sub('StandardMaterial3D', {'albedo_color': color(0.31, 0.72, 0.06), 'albedo_texture': VINE_TEX})
def vine_wall(x, y0, z, h, yaw, width=4.0):
    """A climbable vine sheet standing on y0, facing along `yaw` (its +Z)."""
    mesh = S.sub('BoxMesh', {'size': vec3(width, h, 0.1)})
    shape = S.sub('BoxShape3D', {'size': vec3(width, h, 0.1)})
    n = S.node('VineWall', 'Terrain/Landforms', type_='StaticBody3D', props={'transform': xf((x, y0 + h / 2, z), yaw=yaw), 'collision_layer': 257, 'collision_mask': 257})
    S.node('Mesh', n, type_='MeshInstance3D', props={'material_override': VINE_MAT, 'mesh': mesh})
    S.node('Shape', n, type_='CollisionShape3D', props={'shape': shape})
vine_wall(-56.0 + 0.06, 0, 86, 3.2, 90)          # up the low terrace's east face
vine_wall(-63.0 + 0.06, 3.2, 84, 3.2, 90)        # mid terrace
vine_wall(-68.0 + 0.06, 6.4, 82, 3.2, 90)        # top terrace
vine_wall(46.0 - 0.06, 0, 6, 7.0, -90)           # the east mesa's west face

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

def water_body(name, cx, cz, sx, sz, area):
    mesh = S.sub('PlaneMesh', {'material': water_material(sx, sz), 'size': vec2(sx, sz), 'subdivide_width': int(sx / 2), 'subdivide_depth': max(2, int(sz / 2))})
    w = S.node(name, 'Water', instance=WATER, props={'transform': xf((cx, WATER_Y, cz)), 'mesh': mesh})
    S.node('WaterVolume', w, type_='Area3D', props={'script': scr('water/water_volume'), 'size': vec3(sx, 3.0, sz), 'fish_area': SN(area)})
    return w
river = water_body('River', 0, (RIVER[0] + RIVER[1]) / 2, 190, RIVER[1] - RIVER[0] - 2.0, 'river')
pool = water_body('OasisPool', OX, OZ, 17.2, 15.2, 'lake')
S.node('RiverFish', 'Water', type_='Node', props={'script': scr('fish_jumps'), 'volume_path': Raw('NodePath("../River/WaterVolume")')})
S.node('OasisFish', 'Water', type_='Node', props={'script': scr('fish_jumps'), 'volume_path': Raw('NodePath("../OasisPool/WaterVolume")')})

# ------------------------------------------------------------------ plants and rocks
S.node('Props', type_='Node3D')
S.node('Trees', 'Props', type_='Node3D')
S.node('TreeVariation', 'Props/Trees', type_='Node', props={'script': TREE_VAR})
S.node('Plants', 'Props', type_='Node3D')
S.node('Desert', 'Props', type_='Node3D')
DESERT_PLANT = scr('desert_plant')

def spot(x0, x1, z0, z1, pad=4.5, tries=40):
    for _ in range(tries):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        if free(x, z, pad):
            return x, z
    return None

def tree(x, z, dry=False):
    r = rng.choice(DRY_TREES if dry else TREES)
    s = rng.uniform(0.85, 1.25)
    S.node('tree', 'Props/Trees', instance=r, props={'transform': xf((x, 0.03, z), yaw=rng.uniform(0, 360), scale=s)})
    reserve(x - 2.5, x + 2.5, z - 2.5, z + 2.5, pad=0.5)

def with_wind(path, strength=None):
    props = {'script': WIND}
    if strength is not None:
        props['wind_strength'] = strength
    S.node('Wind', path, type_='Node', props=props)

def plant(r, x, z, scale=1.0, wind=True, yaw=None, y=0.0, sy=None):
    sc = (scale, scale if sy is None else sy, scale)
    p = S.node('plant', 'Props/Plants', instance=r, props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360) if yaw is None else yaw, scale=sc)})
    if wind:
        with_wind(p)
    return p

def desert(kind, x, z, size, seed, lean=None):
    props = {'transform': xf((x, 0, z), yaw=rng.uniform(0, 360)), 'script': DESERT_PLANT, 'kind': kind, 'plant_seed': seed, 'size': size}
    if lean is not None:
        props['lean'] = lean
    S.node('desert_plant', 'Props/Desert', type_='Node3D', props=props)

# groves: (x0, x1, z0, z1, count)
for (x0, x1, z0, z1, n) in [(-74, -40, 40, 66, 9), (-74, -46, 100, 112, 5), (44, 74, 40, 62, 7), (46, 74, 92, 112, 6),
                            (-30, -12, 92, 112, 4), (14, 26, 100, 112, 3), (-74, -40, -5, 20, 6), (22, 44, 10, 20, 3)]:
    for i in range(n):
        p = spot(x0, x1, z0, z1, pad=5.0)
        if p:
            tree(*p)
# single trees along the road in the meadow, sparser on the plains
for i in range(10):
    p = spot(-40, 40, 42, 108, pad=5.5)
    if p:
        tree(*p)
for i in range(9):
    p = spot(-72, 72, -88, -12, pad=5.5)
    if p:
        if rng.random() < 0.5:
            tree(*p, dry=True)
        else:
            S.node('stump', 'Props/Trees', instance=rng.choice(STUMPS), props={'transform': xf((p[0], 0.0, p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(0.6, 0.9))})
            reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
# fallen logs
for i in range(6):
    p = spot(-72, 72, -80, 108, pad=5.0)
    if p:
        S.node('log', 'Props/Plants', instance=LOG, props={'transform': xf((p[0], 0.33, p[1]), yaw=rng.uniform(0, 180))})
        reserve(p[0] - 2, p[0] + 2, p[1] - 2, p[1] + 2, pad=0.3)

# meadow flora
for i in range(70):
    p = spot(-74, 74, ZONE_DRY + 4, 110, pad=3.0)
    if p:
        plant(rng.choice(GRASS_TUFTS), p[0], p[1], scale=rng.uniform(0.9, 1.4), sy=rng.uniform(1.6, 2.8))
for i in range(36):   # flowers come in little clumps
    p = spot(-74, 74, ZONE_DRY + 8, 110, pad=3.0)
    if p:
        f = rng.choice(FLOWERS)
        clump = S.node('Flowers', 'Props/Plants', type_='Node3D', props={'transform': xf((p[0], 0, p[1]))})
        for k in range(rng.randint(2, 4)):   # one wind node sways the whole clump
            S.node('flower', clump, instance=f, props={'transform': xf((rng.uniform(-0.9, 0.9), 0, rng.uniform(-0.9, 0.9)), yaw=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.3))})
        with_wind(clump)
for i in range(16):
    p = spot(-74, 74, ZONE_DRY + 2, 110, pad=3.5)
    if p:
        plant(rng.choice([BUSH] + BERRY), p[0], p[1], scale=rng.uniform(0.8, 1.3), wind=True)
# dry plains: sparse yellowed tufts, scrub and the first cacti
for i in range(30):
    p = spot(-74, 74, ZONE_SAND, ZONE_DRY, pad=3.0)
    if p:
        plant(rng.choice(GRASS_TUFTS), p[0], p[1], scale=rng.uniform(0.7, 1.1), sy=rng.uniform(1.0, 1.8))
for i in range(22):
    p = spot(-74, 74, ZONE_SAND - 40, ZONE_DRY - 5, pad=3.0)
    if p:
        desert(4, p[0], p[1], rng.uniform(0.35, 0.6), i)
for i in range(10):
    p = spot(-74, 74, ZONE_SAND - 5, ZONE_SAND + 30, pad=4.0)
    if p:
        desert(1, p[0], p[1], rng.uniform(2.6, 4.2), 100 + i)
        reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
# the sand: cacti, scrub, a few palms
for i in range(16):
    p = spot(-74, 74, -148, ZONE_SAND, pad=4.0)
    if p:
        desert(1, p[0], p[1], rng.uniform(2.8, 5.0), 200 + i)
        reserve(p[0] - 1.5, p[0] + 1.5, p[1] - 1.5, p[1] + 1.5, pad=0.3)
for i in range(12):
    p = spot(-74, 74, -148, ZONE_SAND + 10, pad=3.0)
    if p:
        desert(2, p[0], p[1], rng.uniform(0.35, 0.6), 300 + i)
for i in range(9):
    p = spot(-74, 74, -148, ZONE_SAND + 10, pad=3.0)
    if p:
        desert(3, p[0], p[1], 1.0, 400 + i)
# palms round the oasis
for i in range(7):
    a = i / 7 * math.tau + rng.uniform(-0.2, 0.2)
    x, z = OX + math.cos(a) * rng.uniform(11.5, 14), OZ + math.sin(a) * rng.uniform(10.5, 13)
    desert(0, x, z, rng.uniform(6.0, 8.5), 500 + i, lean=rng.uniform(0.2, 0.6))
# rocks everywhere
for i in range(60):
    p = spot(-74, 74, -148, 110, pad=2.5)
    if p:
        S.node('rock', 'Props/Plants', instance=rng.choice(ROCKS), props={'transform': xf((p[0], 0.0, p[1]), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 3.2))})

# fences: along the road out of the gate, and round the farm
S.node('Fences', 'Props', type_='Node3D')
def fence_line(x0, z0, x1, z1):
    L = math.hypot(x1 - x0, z1 - z0)
    n = max(1, round(L / 2.6))
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0)) + 90
    for k in range(n):
        t = (k + 0.5) / n
        S.node('fence', 'Props/Fences', instance=FENCE, props={'transform': xf((x0 + (x1 - x0) * t, 0.0, z0 + (z1 - z0) * t), yaw=yaw)})
for sx in (-1, 1):
    fence_line(sx * 3.6, 112, sx * 3.6, 101)
for (a, b) in [((FX - 11, FZ - 13), (FX + 11, FZ - 13)), ((FX + 11, FZ - 13), (FX + 11, FZ + 13)), ((FX + 11, FZ + 13), (FX - 11, FZ + 13)),
               ((FX - 11, FZ + 13), (FX - 11, FZ + 4)), ((FX - 11, FZ - 4), (FX - 11, FZ - 13))]:
    fence_line(a[0], a[1], b[0], b[1])
# crop rows: little bushes down the furrows
for r in range(6):
    for k in range(8):
        plant(BUSH, FX - 7.5 + k * 2.1, FZ - 10 + r * 4, scale=0.45, sy=0.6, yaw=rng.uniform(0, 360), wind=False)

# ------------------------------------------------------------------ interactives
S.node('Interactives', 'Props', type_='Node3D')
PLAY = scr('play_prop')
def smash(x, z, kind, yaw=None):
    S.node('Smash', 'Props/Interactives', type_='StaticBody3D', props={'transform': xf((x, 0, z), yaw=rng.uniform(0, 360) if yaw is None else yaw), 'script': PLAY, 'kind': kind})
# the camp by the checkpoint south of the bridge
CX, CZ = 16.0, 10.0
S.node('CampFire', 'Props', type_='Node3D', props={'transform': xf((CX, 0, CZ)), 'script': scr('campfire')})
for (dx, dz, yaw) in [(1.9, 0, 90), (-1.9, 0, -90), (0, 1.9, 0)]:
    S.node('CampLog', 'Props/Interactives', type_='StaticBody3D', props={
        'transform': xf((CX + dx, 0, CZ + dz), yaw=yaw), 'script': scr('seat'), 'kind': 1, 'requires_fire': True,
        'fire_path': Raw('NodePath("../../CampFire")'), 'interact_radius': 1.6, 'prompt_text': 'Press E to sit', 'prompt_height': 1.2})
for (dx, dz, k) in [(3.6, -2.0, 1), (4.3, -1.2, 1), (3.9, -0.3, 2), (-3.4, -2.4, 0), (-3.9, -1.8, 0)]:
    smash(CX + dx, CZ + dz, k)
reserve(CX - 5, CX + 5, CZ - 4, CZ + 4)
# the ruins hide a few pots and crates
for (dx, dz, k) in [(-6, -5, 0), (-5.2, -5.6, 0), (5.5, 5, 1), (6.2, 4.4, 2), (-6.5, 5.5, 1), (0.5, -5.5, 0)]:
    smash(RX + dx, RZ + dz, k)
# pots round the oasis
for i in range(5):
    a = i / 5 * math.tau + 0.4
    smash(OX + math.cos(a) * 11.0, OZ + math.sin(a) * 9.8, 0)
# chests: on the top terrace, and on the east mesa
S.node('ChestTerrace', 'Props', instance=CHEST, props={'transform': xf((-72.5, 9.6, 82.5), yaw=90), 'chest_id': SN('outskirts_terrace_chest'), 'loot_id': SN('greater_health_potion'), 'loot_count': 1})
S.node('ChestMesa', 'Props', instance=CHEST, props={'transform': xf((66, 7.0, 6), yaw=-90), 'chest_id': SN('outskirts_mesa_chest'), 'loot_id': SN('shield_salve'), 'loot_count': 2})
S.node('MesaTree', 'Props/Trees', instance=TREES[2], props={'transform': xf((58, 7.0, 12), yaw=40)})

# ------------------------------------------------------------------ enemies
S.node('Enemies', type_='Node3D')
ENEMY = scr('world_enemy')
for (x, z, t) in [(-22, 72, 0), (24, 52, 0), (-30, 98, 0), (-12, 0, 1), (38, -4, 0), (-18, -30, 2), (30, -58, 1),
                  (-36, -72, 2), (20, -108, 2), (-30, -128, 1)]:
    S.node('Enemy', 'Enemies', type_='CharacterBody3D', props={'transform': xf((x, 0.62, z)), 'script': ENEMY, 'type': t})

# ------------------------------------------------------------------ checkpoints, arrivals, gates
S.node('Spawnpoints', type_='Node3D')
SPAWN = scr('spawnpoint')
S.node('CampSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((CX - 1.5, 0, CZ - 6.0)), 'script': SPAWN,
       'spawn_id': SN('outskirts_camp'), 'display_name': 'Riverside Camp', 'region_name': 'Chesburg Outskirts'})
S.node('OasisSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((OX - 16, 0, OZ + 6)), 'script': SPAWN,
       'spawn_id': SN('outskirts_oasis'), 'display_name': 'Dune Oasis', 'region_name': 'Chesburg Outskirts'})
DSPAWN = scr('door_spawn')
S.node('FromChesburg', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, 0.3, 113)), 'script': DSPAWN, 'spawn_id': SN('from_chesburg')})
S.node('FromDesert', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, 0.3, -152)), 'script': DSPAWN, 'spawn_id': SN('from_desert')})

S.node('Gates', type_='Node3D')
GATE = scr('region_gate')
# the gate faces the field: its "outside" (-Z) looks north at the mist that hides the void
S.node('ChesburgGateArch', 'Gates', type_='Node3D', props={
    'transform': xf((0, 0, 120), yaw=180), 'script': scr('town_gate'),
    'passage_width': 5.6, 'gatehouse_height': 32.055, 'tower_height': 34.87, 'wall_length_left': 12.3, 'wall_length_right': 11.38,
    'wall_height': 32.155, 'gate_color': color(0.784, 0.784, 0.784), 'gate_trim_color': color(0.698, 0.698, 0.698),
    'wall_color': color(0.784, 0.784, 0.784), 'wall_trim_color': color(0.698, 0.698, 0.698), 'roof_color': color(1, 0, 0),
    'banner_color': color(1, 0, 0), 'banner_top': 29.89, 'banner_size': vec2(4.015, 20.22), 'banner_offset': -1.48, 'can_open': True})
S.node('ChesburgGate', 'Gates', type_='Area3D', props={'transform': xf((0, 0, 121.2)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/chesburg.tscn', 'target_spawn_id': SN('from_field'), 'width': 5.4})
S.node('DesertGate', 'Gates', type_='Area3D', props={'transform': xf((0, 0, -165.5)), 'collision_layer': 0, 'collision_mask': 2, 'script': GATE,
       'target_level': 'res://world/desert_town.tscn', 'target_spawn_id': SN('from_outskirts'), 'width': 11.0, 'height': 8.0})

# ------------------------------------------------------------------ ambience
S.node('CloudShadows', type_='Node3D', props={'transform': xf((0, 0, -20)), 'script': scr('cloud_shadows'), 'height': 43.0, 'drift_area': vec2(170, 300), 'blob_count': 22})
S.node('Scatter', type_='Node3D')
for (x, z) in [(-20, 64), (18, 88), (-8, 104), (30, 46), (-44, 12), (40, -2)]:
    S.node('Butterflies', 'Scatter', type_='Node3D', props={'transform': xf((x, 0, z)), 'script': scr('butterflies')})
MOTES = scr('ambient_motes')
S.node('DustMotes', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 2, 10)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(140, 4, 220), 'mote_count': 90})
S.node('DayOnly', 'Scatter/DustMotes', type_='Node', props={'script': scr('night_only'), 'day_only': True})
S.node('Fireflies', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 1.5, 32)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(150, 2.5, 26),
       'mote_count': 40, 'color': color(0.75, 1, 0.45, 0.8), 'glow_energy': 3.5, 'mote_size': 0.035, 'drift_speed': 0.3})
S.node('NightOnly', 'Scatter/Fireflies', type_='Node', props={'script': scr('night_only')})
S.node('WindLines', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 1.5, -10)), 'fixed_fps': 12, 'script': scr('wind_lines'),
       'area_size': vec3(150, 60, 260), 'line_thickness': 0.08, 'trail_fraction': 1.0})

S.write(OUT)
print('wrote', OUT, len(S.nodes), 'nodes')
