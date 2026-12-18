"""Generates world/desert_town.tscn: the Desert Town at the end of the main quest's road.

A town built on terraces in a sandstone valley. You arrive high up, out of the canyon in the
north (y 8), onto a lookout over the town, and walk down a long ramp to the plaza (y 0), where
adobe houses ring the dry spring (it fills once the water spirits are delivered) and the
market runs along the east. A grand stair climbs to Mayor Cox's domed house on the south
terrace (y 8); the west terrace (y 4) has more houses, reached by a stair, a ladder, or
across plank bridges from the rooftops of the houses below. Cliff dwellings with ladders
climb the east wall, and a watchtower by the plaza has a ladder to its roof. Chests wait on
the tower, in the highest dwelling and on the mayor's terrace."""
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
import math, random
from tscn import Scene, Raw, SN, xf, vec3, vec2, color, box_xf, ramp_xf, ramp_angle

OUT = os.path.join(ROOT, 'world', 'desert_town.tscn')
rng = random.Random(4242)
S = Scene('DesertTown')

def res(p, t='PackedScene'):
    return S.ext(t, p)
def scr(name):
    return S.ext('Script', 'res://world/%s.gd' % name)

TER = 'res://assets/world/terrain/'
NAT = 'res://assets/world/nature/'
SAND = res(TER + 'sand_terrain.glb')
STONE = res(TER + 'sandstone_terrain.glb')
NC_STONE = res(TER + 'nocol_sandstone_terrain.glb')
NC_SAND = res(TER + 'nocol_sand_terrain.glb')
NC_SAND_DARK = res(TER + 'nocol_dark_sand_terrain.glb')
NC_MUD = res(TER + 'nocol_mud_terrain.glb')
ROCKS = [res(NAT + 'rock_%d.glb' % i) for i in (1, 2, 3, 4, 5)]
CHEST = res('res://world/chest.tscn')
WATER = res('res://world/water/water.tscn')
HOUSE = scr('desert_house')
PLANT = scr('desert_plant')
LADDER = scr('ladder')
BRIDGE = scr('plank_bridge')

# ------------------------------------------------------------------ the tiers
CAP = 0.25
UP = 8.0                                    # the canyon / lookout / mayor's terrace height
MID = 4.0                                   # the west terrace
LOOKOUT = (-16.0, 16.0, 44.0, 56.0)         # the landing below the canyon mouth (x0, x1, z0, z1)
RAMP = (0.0, 44.0, 18.0, 7.0)               # down from the lookout: x, z_top, z_bottom, width
GRAND = (0.0, -24.0, -40.0, 9.0)            # the grand stair: x, z_bottom, z_top, width
WEST_EDGE = -30.0                           # the west terrace's east edge (it runs west from here)
SOUTH_EDGE = -40.0                          # the mayor's terrace's north edge (it runs south from here)
X_IN = 62.0

def edge_pieces(a0, a1, at, seed, wobble=2.5, pins=()):
    """Pieces (a0, a1, edge) along one axis, with the edge wobbling; `pins` holds (a, value)
    places where it must sit exactly (stairs land there)."""
    r = random.Random(seed)
    out, a = [], a0
    while a < a1:
        a2 = min(a + r.uniform(8, 14), a1)
        e = at + r.uniform(-wobble, wobble)
        for (p, v) in pins:
            if a <= p <= a2:
                e = v
        out.append((a, a2, e))
        a = a2
    return out

WEST = edge_pieces(-46.0, 44.0, WEST_EDGE, 21, pins=[(4.0, WEST_EDGE), (-20.0, WEST_EDGE)])   # z pieces, edge x
SOUTH = edge_pieces(-44.0, 30.0, SOUTH_EDGE, 22, wobble=2.0, pins=[(0.0, SOUTH_EDGE), (-33.0, SOUTH_EDGE)])   # x pieces, edge z
T_WEST = [(-100.0, ex, z0, z1) for (z0, z1, ex) in WEST]
T_SOUTH = [(x0, x1, -100.0, ez) for (x0, x1, ez) in SOUTH]
T_LOOKOUT = [LOOKOUT, (-6.0, 6.0, 56.0, 90.0), (-18.0, -6.0, 72.0, 80.0)]   # + the canyon floor and its bend
T_FLOOR = [(-100.0, 100.0, -100.0, 60.0)]
TIERS = [(T_LOOKOUT, UP), (T_SOUTH, UP), (T_WEST, MID), (T_FLOOR, 0.0)]

def raw_surface(x, z):
    for rects, y in TIERS:
        for (x0, x1, z0, z1) in rects:
            if x0 <= x <= x1 and z0 <= z <= z1:
                return y
    return None

reserved = []
def reserve(x0, x1, z0, z1, pad=1.5):
    reserved.append((x0 - pad, x1 + pad, z0 - pad, z1 + pad))

def free(x, z, pad=0.0, margin=2.0):
    """The ground height at a free spot, or None (plaza, road, edges, reserved places)."""
    if abs(x) > X_IN - 3 or z > 50 or z < -68:
        return None
    if math.hypot(x, z) < 16 + pad:
        return None
    if abs(x) < 5 + pad and z > 10:
        return None
    if any(a <= x <= b and c <= z <= d for a, b, c, d in reserved):
        return None
    y = raw_surface(x, z)
    for dx, dz in ((margin, 0), (-margin, 0), (0, margin), (0, -margin)):
        if raw_surface(x + dx, z + dz) != y:
            return None
    return y

def fits(x, z, radius):
    """A house of this size fits here: its middle and a ring of points round it are free and level."""
    y = free(x, z, margin=2.0)
    if y is None:
        return False
    for k in range(8):
        a = k / 8 * math.tau
        if free(x + math.cos(a) * radius, z + math.sin(a) * radius, margin=0.5) != y:
            return False
    return True

reserve(19, 26, -14, 15)   # the market street

# ------------------------------------------------------------------ level-wide nodes
S.node('LevelEnvironment', type_='Node', props={'script': scr('level_environment'), 'config': res('res://world/desert_lighting.tres', 'Resource')})
S.node('AmbienceLayers', type_='Node', props={'script': scr('ambience_layers')})
S.node('TimeOfDay', type_='Node', props={'script': scr('time_of_day')})
S.node('Terrain', type_='Node3D')
for g in ('Ground', 'Terraces', 'Stairs', 'Cliffs', 'Plaza', 'Dwellings'):
    S.node(g, 'Terrain', type_='Node3D')

def block(r, x0, x1, y0, y1, z0, z1, parent='Terrain/Ground', yaw=0.0, name='block'):
    return S.node(name, parent, instance=r, props={'transform': box_xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw)})
def slab(r, cx, cz, sx, sz, yaw=0.0, top=0.105, thick=0.15, parent='Terrain/Ground', name='patch'):
    return S.node(name, parent, instance=r, props={'transform': box_xf((cx, top - thick / 2, cz), (sx, thick, sz), yaw)})
def tiles(r, x0, x1, z0, z1, y0, y1, name, parent='Terrain/Ground', size=50.0):
    nx, nz = max(1, round((x1 - x0) / size)), max(1, round((z1 - z0) / size))
    for i in range(nx):
        for k in range(nz):
            block(r, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0, y1,
                  z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz, parent=parent, name=name)
def terrace(rects, top, name):
    """Sandstone body with a sand cap, so the terrace walls read as cut stone."""
    for (x0, x1, z0, z1) in rects:
        tiles(STONE, x0, x1, z0, z1, -14, top - CAP, name + 'Wall', parent='Terrain/Terraces')
        tiles(SAND, x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15, top - CAP, top, name, parent='Terrain/Terraces')

tiles(SAND, -100, 100, -100, 60, -10, 0, 'Ground')
terrace(T_WEST, MID, 'WestTerrace')
terrace(T_SOUTH, UP, 'MayorTerrace')
terrace(T_LOOKOUT, UP, 'Lookout')
# parapet walls along the lookout's edge, leaving the ramp's top open
for (x0, x1) in ((LOOKOUT[0], RAMP[0] - RAMP[3] / 2), (RAMP[0] + RAMP[3] / 2, LOOKOUT[1])):
    block(STONE, x0, x1, UP, UP + 0.9, LOOKOUT[2], LOOKOUT[2] + 0.6, parent='Terrain/Terraces', name='LookoutParapet')
for i in range(8):   # darker sand where people walk
    a = rng.uniform(0, math.tau)
    r = rng.uniform(17, 30)
    slab(NC_SAND_DARK, math.cos(a) * r, math.sin(a) * r, rng.uniform(4, 9), rng.uniform(3, 7), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))

# ---- the ramp down from the lookout: a long sandstone causeway on stepped piers
x, zt, zb, w = RAMP
assert ramp_angle((x, 0, zb), (x, UP, zt)) < 22
S.node('Ramp', 'Terrain/Stairs', instance=STONE, props={'transform': ramp_xf((x, 0.0, zb), (x, UP, zt), w, thick=2.5)})
n = 8
for i in range(n):
    za, zb2 = zb + (zt - zb) * i / n, zb + (zt - zb) * (i + 1) / n
    top = UP * i / n - 0.1
    if top > 0.2:
        block(STONE, x - w / 2 + 0.1, x + w / 2 - 0.1, -1, top, za, zb2, parent='Terrain/Stairs', name='RampPier')
for sx in (-1, 1):   # low walls along the causeway's sides
    S.node('RampWall', 'Terrain/Stairs', instance=STONE, props={'transform': ramp_xf((x + sx * (w / 2 - 0.25), 0.7, zb + 1), (x + sx * (w / 2 - 0.25), UP + 0.7, zt), 0.5, thick=0.8)})
reserve(x - w / 2, x + w / 2, zb, zt + 1)

def stairs(x0, z0, y0, x1, z1, y1, width, parent='Terrain/Stairs', rise=0.4):
    """Solid sandstone steps from (x0, y0, z0) up to (x1, y1, z1), `width` wide."""
    steps = max(1, math.ceil(abs(y1 - y0) / rise))
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    L = math.hypot(x1 - x0, z1 - z0)
    run = L / steps
    for i in range(steps):
        t = (i + 0.5) / steps
        cx, cz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        top = y0 + (y1 - y0) * (i + 1) / steps
        S.node('Step', parent, instance=STONE, props={'transform': box_xf((cx, (min(y0, y1) - 1 + top) / 2, cz), (width, top - min(y0, y1) + 1, run + 0.02), yaw)})
    lo_x, hi_x = sorted((x0, x1))
    lo_z, hi_z = sorted((z0, z1))
    reserve(lo_x - width / 2, hi_x + width / 2, lo_z - width / 2, hi_z + width / 2, pad=1.0)

# the grand stair up to the mayor's terrace, with banisters
gx, gz0, gz1, gw = GRAND
stairs(gx, gz0, 0.0, gx, gz1, UP, gw)
for sx in (-1, 1):
    S.node('Banister', 'Terrain/Stairs', instance=STONE, props={'transform': ramp_xf((gx + sx * (gw / 2 + 0.3), 0.9, gz0), (gx + sx * (gw / 2 + 0.3), UP + 0.9, gz1), 0.6, thick=1.8)})
# up to the west terrace from the plaza side, and from the west terrace on up to the mayor's
stairs(-21.0, -20.0, 0.0, WEST_EDGE, -20.0, MID, 5.0)
stairs(-34.0, -30.0, MID, -34.0, SOUTH_EDGE, UP, 4.0)

# ---- sandstone walls round the valley (the east one is plain, it holds the dwellings)
def wall(side, z0, z1):
    z = z0
    while z < z1:
        z2 = min(z + rng.uniform(14, 26), z1)
        inner = X_IN + rng.uniform(-3, 3)
        floor = raw_surface(side * (X_IN - 4), (z + z2) / 2) or 0.0
        h = floor + rng.uniform(16, 32)
        x0, x1 = (-120, -inner) if side < 0 else (inner, 120)
        block(STONE, x0, x1, -14, h, z - 0.5, z2 + 0.5, parent='Terrain/Cliffs', name='Cliff')
        z = z2
wall(-1, -100, 44)
wall(1, -100, -42)
wall(1, 2, 44)
x = -100
while x < 100:
    x2 = min(x + rng.uniform(14, 24), 100)
    block(STONE, x - 0.5, x2 + 0.5, -14, UP + rng.uniform(16, 30), -130, -72 + rng.uniform(-3, 3), parent='Terrain/Cliffs', name='Cliff')
    x = x2
# the north: walls either side of the lookout and the canyon (which bends west past the trigger)
block(STONE, -120, LOOKOUT[0], -14, 36, 44, 72, parent='Terrain/Cliffs', name='NorthWestWall')
block(STONE, -120, -18, -14, 38, 72, 140, parent='Terrain/Cliffs', name='CanyonWestFar')
block(STONE, LOOKOUT[1], 120, -14, 38, 44, 56, parent='Terrain/Cliffs', name='NorthEastWall')
block(STONE, 6, 120, -14, 40, 56, 140, parent='Terrain/Cliffs', name='CanyonEast')
block(STONE, -6, 6, -14, 38, 90, 140, parent='Terrain/Cliffs', name='CanyonEnd')
block(STONE, -18, -6, -14, 38, 80, 140, parent='Terrain/Cliffs', name='CanyonEnd')
block(STONE, -16, -6, -14, 38, 56, 72, parent='Terrain/Cliffs', name='CanyonWestNear')
for i in range(6):
    xx = rng.choice((-1, 1)) * rng.uniform(4.2, 5.2)
    zz = rng.uniform(58, 76)
    h = rng.uniform(0.8, 2.0)
    block(STONE, xx - h * 0.6, xx + h * 0.6, UP - 0.2, UP + h, zz - h * 0.7, zz + h * 0.7, parent='Terrain/Cliffs', yaw=rng.uniform(0, 60), name='Boulder')

# ---- cliff dwellings in the east wall: three ledges, doorways, ladders between them
DW = 60.0   # the wall's face
block(STONE, DW, 120, -14, 30, -42, 2, parent='Terrain/Dwellings', name='DwellingCliff')
DARK = S.sub('StandardMaterial3D', {'albedo_color': color(0.16, 0.12, 0.12)})
def doorway(z, y, w=1.3, h=2.1):
    mesh = S.sub('BoxMesh', {'size': vec3(0.08, h, w), 'material': DARK})
    S.node('Doorway', 'Terrain/Dwellings', type_='MeshInstance3D', props={'transform': xf((DW - 0.03, y + h / 2, z)), 'mesh': mesh})
    block(STONE, DW - 0.35, DW, y + h, y + h + 0.3, z - w / 2 - 0.25, z + w / 2 + 0.25, parent='Terrain/Dwellings', name='Lintel')
ledges = [(5.0, 50.0, -36.0, -6.0), (10.0, 54.0, -32.0, -12.0), (15.0, 56.5, -28.0, -18.0)]   # (top, x0, z0, z1)
for (top, x0, z0, z1) in ledges:
    block(STONE, x0, DW + 0.5, top - 1.2, top, z0, z1, parent='Terrain/Dwellings', name='DwellingLedge')
    for k in range(int((z1 - z0) / 6)):
        doorway(z0 + 3 + k * 6, top)
    reserve(x0, DW, z0, z1)
def ladder(x, y, z, yaw, h, parent='Terrain/Dwellings'):
    S.node('Ladder', parent, type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=yaw), 'script': LADDER, 'height': h})
ladder(50.0, 0.0, -21.0, -90, 5.5)    # floor -> first ledge (climbed from the west)
ladder(54.0, 5.0, -15.0, -90, 5.5)    # first -> second
ladder(56.5, 10.0, -24.0, -90, 5.5)   # second -> top
# a support pillar under each ledge's far end, so they read as carved, not floating
for (top, x0, z0, z1) in ledges:
    block(STONE, x0 + 0.2, x0 + 1.4, -1, top - 1.2, z0 + 0.3, z0 + 1.5, parent='Terrain/Dwellings', name='LedgePillar')

# ------------------------------------------------------------------ the plaza and its spring
for ring in range(2):
    n = 10 if ring == 0 else 16
    r = 8.0 if ring == 0 else 13.5
    for i in range(n):
        a = i / n * math.tau
        slab(NC_STONE, math.cos(a) * r, math.sin(a) * r, 6.5 if ring == 0 else 6.2, 5.2, yaw=math.degrees(-a), top=0.12 + 0.003 * (i % 3), parent='Terrain/Plaza', name='Paving')
slab(NC_STONE, 0, 17.5, 6.5, 5.0, top=0.12, parent='Terrain/Plaza', name='RoadPaving')
S.node('Spring', 'Terrain/Plaza', type_='Node3D')
BASIN_R = 5.2
for i in range(8):
    a = (i + 0.5) / 8 * math.tau
    side = 2 * BASIN_R * math.tan(math.pi / 8) + 0.5
    S.node('Kerb', 'Terrain/Plaza/Spring', instance=STONE, props={'transform': xf((math.cos(a) * BASIN_R, 0.3, math.sin(a) * BASIN_R), yaw=math.degrees(-a) + 90,
                                                                                    scale=(side / 2, 0.45, 0.45))})
block(STONE, -0.9, 0.9, -0.2, 1.6, -0.9, 0.9, parent='Terrain/Plaza/Spring', yaw=22.5, name='SpringStone')
block(STONE, -0.6, 0.6, 1.6, 2.3, -0.6, 0.6, parent='Terrain/Plaza/Spring', name='SpringStoneTop')
dry = S.node('DryBed', 'Terrain/Plaza/Spring', type_='Node3D')
slab(NC_MUD, 0, 0, BASIN_R * 1.8, BASIN_R * 1.8, top=0.14, parent=dry, name='Mud')
S.node('FlagVisibility', dry, type_='Node', props={'script': scr('flag_visibility'), 'hide_when': SN('delivered_water_spirits')})
WATER_SHADER = res('res://world/water/water.gdshader', 'Shader')
WATER_TEX = res('res://assets/textures/water.jpg', 'Texture2D')
wmat = S.sub('ShaderMaterial', {'render_priority': 0, 'shader': WATER_SHADER, 'shader_parameter/albedo_texture': WATER_TEX,
    'shader_parameter/uv_tiling': vec2(0.6, 0.6), 'shader_parameter/uv_scroll_speed': vec2(0.01, 0.0),
    'shader_parameter/shallow_color': color(0.35, 0.85, 0.9, 0.8), 'shader_parameter/deep_color': color(0.1, 0.55, 0.8, 0.9),
    'shader_parameter/wave_height': 0.03, 'shader_parameter/wave_scale': 1.3, 'shader_parameter/wave_speed': 0.15,
    'shader_parameter/color_bands': 3.0, 'shader_parameter/sparkle_strength': 1.0, 'shader_parameter/sparkle_density': 40.0,
    'shader_parameter/sparkle_speed': 2.5, 'shader_parameter/sparkle_color': color(1, 1, 0.95), 'shader_parameter/texture_strength': 0.2,
    'shader_parameter/foam_color': color(1, 1, 1), 'shader_parameter/depth_color_range': 1.0, 'shader_parameter/foam_width': 0.12,
    'shader_parameter/line_strength': 0.55, 'shader_parameter/line_scale': 1.6, 'shader_parameter/line_speed': 0.35})
wmesh = S.sub('PlaneMesh', {'material': wmat, 'size': vec2(BASIN_R * 2.0, BASIN_R * 2.0), 'subdivide_width': 10, 'subdivide_depth': 10})
spring_water = S.node('SpringWater', 'Terrain/Plaza/Spring', instance=WATER, props={'transform': xf((0, 0.55, 0)), 'mesh': wmesh})
S.node('FlagVisibility', spring_water, type_='Node', props={'script': scr('flag_visibility'), 'show_when': Raw('Array[StringName]([&"delivered_water_spirits"])')})

# ------------------------------------------------------------------ houses
S.node('Buildings', type_='Node3D')
WALLS = [(0.92, 0.78, 0.58), (0.9, 0.68, 0.5), (0.94, 0.84, 0.68), (0.84, 0.56, 0.4), (0.92, 0.72, 0.62), (0.88, 0.74, 0.52)]
DOORS = [(0.22, 0.48, 0.56), (0.2, 0.35, 0.6), (0.55, 0.3, 0.22), (0.3, 0.5, 0.35), (0.6, 0.45, 0.2)]
DOMES = [(0.96, 0.95, 0.9), (0.25, 0.55, 0.68), (0.85, 0.6, 0.3)]
house_n = [0]
def house(x, z, y=0.0, face_to=None, yaw=None, w=7.0, d=6.0, h=3.6, upper=None, roof=None, stairs=None, awning=None, name=None, **extra):
    """Places a DesertHouse (door on its +Z) at height `y`, facing `face_to` or turned by `yaw`."""
    house_n[0] += 1
    if yaw is None:
        fx, fz = face_to if face_to is not None else (0.0, 0.0)
        yaw = math.degrees(math.atan2(fx - x, fz - z))
    wall = WALLS[rng.randrange(len(WALLS))]
    props = {'transform': xf((x, y, z), yaw=yaw), 'script': HOUSE, 'width': w, 'depth': d, 'height': h,
             'upper_floor': rng.random() < 0.45 if upper is None else upper, 'upper_side': rng.choice((-1, 1)),
             'wall_color': color(*wall), 'trim_color': color(*(c * 0.88 for c in wall)),
             'door_color': color(*rng.choice(DOORS)), 'roof': (0 if rng.random() < 0.75 else 2) if roof is None else roof,
             'dome_color': color(*rng.choice(DOMES)), 'awning': rng.random() < 0.6 if awning is None else awning,
             'stairs': rng.random() < 0.4 if stairs is None else stairs, 'house_seed': house_n[0]}
    props.update(extra)
    S.node(name or 'House', 'Buildings', type_='Node3D', props=props)
    r = max(w, d) / 2 + 1.5
    reserve(x - r, x + r, z - r, z + r, pad=1.0)

# the mayor's house on the south terrace, with two neighbours
house(0, -56, y=UP, yaw=0, w=11, d=8, h=4.6, upper=True, roof=1, stairs=False, awning=True, name='MayorHouse', upper_size=0.5, upper_height=3.4, dome_color=color(0.25, 0.55, 0.68))
house(-18, -52, y=UP, yaw=20, w=6.5, d=5.5, h=3.4, roof=0)
house(17, -53, y=UP, yaw=-20, w=6.5, d=6, h=3.6, roof=2)
# the row between the plaza and the west terrace: flat roofs at the terrace's height, an
# outside stair on each, and a plank bridge from each roof across to the terrace
ROW_H = MID - 0.12
for (rz, rw, rd) in [(8.0, 6.5, 6.0), (-6.0, 6.0, 5.5)]:
    hx = WEST_EDGE + 4.6 + rd / 2   # the back wall leaves a gap of ~4.6 m to the terrace
    house(hx, rz, yaw=90, w=rw, d=rd, h=ROW_H, upper=False, roof=2, stairs=True, awning=True, name='RowHouse')
    back = hx - rd / 2
    S.node('RoofBridge', 'Buildings', type_='StaticBody3D', props={'transform': xf((back + 0.2, ROW_H, rz), yaw=-90), 'script': BRIDGE,
           'length': back + 0.2 - WEST_EDGE + 0.4, 'rise': MID - ROW_H, 'width': 1.6})
# houses up on the west terrace, facing the town
for (tx, tz) in [(-44.0, 22.0), (-46.0, 4.0), (-42.0, -14.0), (-50.0, -30.0)]:
    house(tx, tz, y=MID, face_to=(0.0, tz * 0.6), w=rng.uniform(6, 8), d=rng.uniform(5, 6.5), h=rng.uniform(3.2, 3.8))
# the watchtower by the plaza, with a ladder up to its roof
TWX, TWZ, TWH = -15.0, 24.0, 12.0
house(TWX, TWZ, yaw=135, w=4.2, d=4.2, h=TWH, upper=False, roof=0, stairs=False, awning=False, name='Watchtower', roof_clutter=False)
twy = math.radians(135)
lx, lz = TWX + math.sin(twy) * 2.1, TWZ + math.cos(twy) * 2.1   # the middle of its door face
side = (math.cos(twy), -math.sin(twy))   # its local +X, so the ladder sits beside the door
ladder(lx + side[0] * 1.3, 0.0, lz + side[1] * 1.3, 135, TWH + 0.85, parent='Buildings')
# houses round the plaza and out toward the walls, wherever the ramp, stairs and market leave room
for (hx, hz, w, d) in [(14.0, 27.0, 7.0, 6.0), (28.0, 23.0, 6.5, 5.5), (11.0, -22.0, 7.0, 6.0), (26.0, -25.0, 7.5, 6.0),
                       (-12.0, -26.0, 6.5, 5.5), (-21.0, -32.0, 6.0, 5.5), (-24.0, 35.0, 6.5, 6.0), (12.0, 39.0, 6.5, 5.0),
                       (38.0, -4.0, 7.0, 6.0), (39.0, -19.0, 6.5, 6.0), (38.0, 12.0, 6.0, 5.5), (30.0, 36.0, 6.5, 5.5),
                       (24.0, -38.0, 6.0, 5.0), (44.0, 30.0, 6.0, 5.5)]:
    if not fits(hx, hz, max(w, d) / 2 + 0.3):
        print('  (no room for a house at', hx, hz, ')')
        continue
    house(hx, hz, face_to=(0.0, 0.0), w=w, d=d, h=rng.uniform(3.2, 4.0))

# ------------------------------------------------------------------ market street (east)
S.node('Market', type_='Node3D')
SLOT = scr('prop_slot')
for zz in (-7.0, 0.5, 8.0):
    S.node('Stall', 'Market', type_='Node3D', props={'transform': xf((22.5, 0, zz), yaw=-90), 'script': SLOT, 'kind': 5})
S.node('CratesAndBarrels', 'Market', type_='Node3D', props={'transform': xf((23.5, 0, 12.5), yaw=-110), 'script': SLOT, 'kind': 6})
S.node('CratesAndBarrels', 'Market', type_='Node3D', props={'transform': xf((23.0, 0, -11.5), yaw=-70), 'script': SLOT, 'kind': 6})
for (lx2, ly, lz2) in [(17.5, 0, 14.5), (-17.5, 0, -12.0), (5.5, UP, -42.5), (-5.5, UP, -42.5), (6, UP, 46)]:
    S.node('Lantern', 'Market', type_='Node3D', props={'transform': xf((lx2, ly, lz2)), 'script': SLOT, 'kind': 1})
S.node('Bunting', 'Market', type_='Node3D', props={'transform': xf((19.0, 3.4, 4.0), yaw=90), 'script': SLOT, 'kind': 2, 'length': 9.0})
S.node('Bunting', 'Market', type_='Node3D', props={'transform': xf((0.0, UP + 3.0, -42.0), yaw=0), 'script': SLOT, 'kind': 2, 'length': 8.0})

# ------------------------------------------------------------------ plants and rocks
S.node('Props', type_='Node3D')
S.node('Plants', 'Props', type_='Node3D')
def plant(kind, x, y, z, size, seed, lean=None):
    props = {'transform': xf((x, y, z), yaw=rng.uniform(0, 360)), 'script': PLANT, 'kind': kind, 'plant_seed': seed, 'size': size}
    if lean is not None:
        props['lean'] = lean
    S.node('desert_plant', 'Props/Plants', type_='Node3D', props=props)
for i in range(8):   # palms round the plaza
    a = (i + 0.5) / 8 * math.tau
    plant(0, math.cos(a) * 17.5, 0.0, math.sin(a) * 17.5, rng.uniform(6.5, 8.5), 10 + i, lean=rng.uniform(0.15, 0.45))
for (px, pz) in [(-9, -46), (9, -46), (-24, -62), (24, -62)]:   # palms on the mayor's terrace
    plant(0, px, UP, pz, rng.uniform(5.5, 7.5), 30 + int(px), lean=rng.uniform(0.1, 0.4))
def scatter(kind, n, size_rng, seed0, pad=1.0):
    for i in range(n):
        for _ in range(40):
            x, z = rng.uniform(-58, 58), rng.uniform(-66, 48)
            y = free(x, z, pad)
            if y is not None:
                plant(kind, x, y, z, rng.uniform(*size_rng), seed0 + i, lean=rng.uniform(0.2, 0.6) if kind == 0 else None)
                reserve(x - 1, x + 1, z - 1, z + 1, pad=0.2)
                break
scatter(0, 7, (6.0, 8.5), 100, 2)
scatter(1, 12, (2.8, 5.0), 200)
scatter(2, 12, (0.35, 0.6), 300)
scatter(3, 10, (1.0, 1.0), 400)
scatter(4, 14, (0.35, 0.6), 500)
for i in range(36):
    for _ in range(30):
        x, z = rng.uniform(-58, 58), rng.uniform(-66, 48)
        y = free(x, z)
        if y is not None:
            S.node('rock', 'Props/Plants', instance=rng.choice(ROCKS), props={'transform': xf((x, y, z), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 3.0))})
            break

# ------------------------------------------------------------------ interactives and chests
S.node('Interactives', 'Props', type_='Node3D')
PLAY = scr('play_prop')
for (px, py, pz, k) in [(19.5, 0, -9.5, 0), (20.2, 0, -8.6, 0), (19.0, 0, 10.5, 2), (20.0, 0, 11.0, 1), (-9, 0, -19, 0), (-8.3, 0, -19.8, 0),
                        (6.5, 0, 6.3, 0), (-6.8, 0, 6.0, 0), (-6.2, 0, -6.6, 0), (12, 0, -20, 1),
                        (-36.5, MID, 10.0, 0), (-37.2, MID, 10.8, 0), (-38, MID, -24, 2), (8.5, UP, -45.5, 0), (-8.5, UP, -45.5, 0),
                        (52.5, 5.0, -33.0, 0), (55.5, 10.0, -29.5, 1), (9, UP, 52, 0), (-10, UP, 52, 0)]:
    S.node('Pot', 'Props/Interactives', type_='StaticBody3D', props={'transform': xf((px, py, pz), yaw=rng.uniform(0, 360)), 'script': PLAY, 'kind': k})
def chest(name, cx, cy, cz, yaw, cid, loot, count=1):
    S.node(name, 'Props', instance=CHEST, props={'transform': xf((cx, cy, cz), yaw=yaw), 'chest_id': SN(cid), 'loot_id': SN(loot), 'loot_count': count})
chest('TowerChest', TWX, TWH + 0.4, TWZ, 135, 'desert_tower_chest', 'greater_health_potion')
chest('DwellingChest', 58.6, 15.2, -23.0, -90, 'desert_dwelling_chest', 'spirit_elixir')
chest('TerraceChest', -26.0, UP + 0.2, -66.0, 45, 'desert_terrace_chest', 'old_coin', 3)

# ------------------------------------------------------------------ people
S.node('NPCs', type_='Node3D')
NPC = scr('npc')
BARKS = scr('npc_barks')
shape = S.sub('CapsuleShape3D', {'radius': 0.35, 'height': 1.5})
def person(name, px, py, pz, yaw, dlg, tint, head=1.5):
    mat = S.sub('StandardMaterial3D', {'albedo_color': color(*tint)})
    mesh = S.sub('CapsuleMesh', {'radius': 0.4, 'height': 1.8, 'material': mat})
    n = S.node(name, 'NPCs', type_='StaticBody3D', props={'transform': xf((px, py, pz), yaw=yaw), 'script': NPC, 'dialogue_file': dlg, 'head_height': head})
    S.node('Collision', n, type_='CollisionShape3D', props={'transform': xf((0, 0.9, 0)), 'shape': shape})
    S.node('Mesh', n, type_='MeshInstance3D', props={'transform': xf((0, 0.9, 0)), 'mesh': mesh})
    S.node('Barks', n, type_='Node', props={'script': BARKS})
person('MayorCox', 0, UP, -44.0, 0, 'res://dialogue/npcs/desert_mayor.dlg', (0.55, 0.3, 0.55))
person('Ama', -4.2, 0, 7.4, 150, 'res://dialogue/npcs/ama.dlg', (0.85, 0.45, 0.3))
person('Tarek', 21.3, 0, 3.2, -90, 'res://dialogue/npcs/tarek.dlg', (0.4, 0.45, 0.65))

# ------------------------------------------------------------------ checkpoint, arrival, gates, quest
S.node('Spawnpoints', type_='Node3D')
S.node('TownSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((-9.5, 0, 12.5)), 'script': scr('spawnpoint'),
       'spawn_id': SN('desert_town'), 'display_name': 'Desert Town', 'region_name': 'The Desert'})
S.node('FromOutskirts', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, UP + 0.3, 62)), 'script': scr('door_spawn'), 'spawn_id': SN('from_outskirts')})
S.node('Gates', type_='Node3D')
S.node('OutskirtsGate', 'Gates', type_='Area3D', props={'transform': xf((-5, UP, 70)), 'collision_layer': 0, 'collision_mask': 2, 'script': scr('region_gate'),
       'target_level': 'res://world/outskirts.tscn', 'target_spawn_id': SN('from_desert'), 'width': 26.0, 'height': 8.0})
qt = S.node('TownArrival', 'Gates', type_='Area3D', props={'transform': xf((0, UP + 2, 51)), 'script': scr('quest_trigger'), 'place_id': SN('desert_town'), 'notice': 'The Desert Town'})
S.node('Shape', qt, type_='CollisionShape3D', props={'shape': S.sub('BoxShape3D', {'size': vec3(14, 4, 3)})})

# ------------------------------------------------------------------ the way, and the landmark
# The water spirits' last stretch (SpiritTrail): off the lookout, down the ramp, across the
# plaza past the dry spring and up the grand stair to Mayor Cox.
S.node('SpiritTrail', type_='Node3D', props={'script': scr('spirit_trail'), 'points': Raw('PackedVector3Array(%s)' % ', '.join(
    '%g, %g, %g' % p for p in [(0, UP, 62), (0, UP, RAMP[1]), (0, 0, RAMP[2]), (0, 0, GRAND[1]), (0, UP, GRAND[2]), (0, UP, -43)]))})
# The dust over the dry spring (DustPlume), seen from the Outskirts and Chesburg too: its
# column there stands where this one would, the town's gate meeting the Outskirts' (both at
# the canyon), i.e. this level's (x, y, z) is the Outskirts' (x + 5, y - 11, z - 335.5).
S.node('DustPlume', type_='Node3D', groups=['no_vista'], props={'transform': xf((0, 20, 0)), 'script': scr('dust_plume')})

# ------------------------------------------------------------------ ambience
S.node('CloudShadows', type_='Node3D', props={'transform': xf((0, 0, -5)), 'script': scr('cloud_shadows'), 'height': 48.0, 'drift_area': vec2(140, 160), 'blob_count': 10})
MOTES = scr('ambient_motes')
S.node('Scatter', type_='Node3D')
S.node('SandMotes', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 4, -5)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(110, 8, 130),
       'mote_count': 70, 'color': color(1, 0.9, 0.7, 0.5)})
S.node('WindLines', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 4, -5)), 'fixed_fps': 12, 'script': scr('wind_lines'),
       'area_size': vec3(120, 50, 140), 'line_thickness': 0.08, 'trail_fraction': 1.0, 'line_color': color(1, 0.95, 0.85, 0.35)})

S.write(OUT)
print('wrote', OUT, len(S.nodes), 'nodes')
