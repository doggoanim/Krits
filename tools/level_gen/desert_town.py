"""Generates world/desert_town.tscn: the Desert Town at the end of the main quest's road.

You arrive from the canyon in the north (+Z) into a sandstone valley; adobe houses ring a
plaza with the town's dry spring in the middle (it fills once the water spirits are
delivered), a market street to the east and Mayor Cox's domed house to the south."""
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
import math, random
from tscn import Scene, Raw, SN, xf, vec3, vec2, color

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

X_IN = 62.0
reserved = []
def reserve(x0, x1, z0, z1, pad=1.5):
    reserved.append((x0 - pad, x1 + pad, z0 - pad, z1 + pad))
def free(x, z, pad=0.0):
    if abs(x) > X_IN - 3 or z > 52 or z < -66:
        return False
    if math.hypot(x, z) < 16 + pad:      # the plaza
        return False
    if abs(x) < 4.5 + pad and z > 10:    # the road in from the canyon
        return False
    return not any(a <= x <= b and c <= z <= d for a, b, c, d in reserved)

# ------------------------------------------------------------------ level-wide nodes
S.node('LevelEnvironment', type_='Node', props={'script': scr('level_environment'), 'config': res('res://world/desert_lighting.tres', 'Resource')})
S.node('AmbienceLayers', type_='Node', props={'script': scr('ambience_layers')})
S.node('TimeOfDay', type_='Node', props={'script': scr('time_of_day')})
S.node('Terrain', type_='Node3D')

def block(r, x0, x1, y0, y1, z0, z1, parent='Terrain', yaw=0.0, name='block'):
    return S.node(name, parent, instance=r, props={'transform': xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), yaw=yaw,
                                                                   scale=((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))})
def slab(r, cx, cz, sx, sz, yaw=0.0, top=0.105, thick=0.15, parent='Terrain', name='patch'):
    return S.node(name, parent, instance=r, props={'transform': xf((cx, top - thick / 2, cz), yaw=yaw, scale=(sx / 2, thick / 2, sz / 2))})

# ---- ground and a few low dunes
TILE = 50.0
def tiles(r, x0, x1, z0, z1, name):
    """Ground in ~50 m tiles, so the hand-drawn texture keeps Chesburg's scale."""
    nx, nz = max(1, round((x1 - x0) / TILE)), max(1, round((z1 - z0) / TILE))
    for i in range(nx):
        for k in range(nz):
            block(r, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, -10, 0, z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz, name=name)
tiles(SAND, -100, 100, -100, 130, 'Ground')
S.node('Dunes', 'Terrain', type_='Node3D')
for i in range(9):
    for _ in range(30):
        x, z = rng.uniform(-56, 56), rng.uniform(-62, 46)
        if free(x, z, 6):
            break
    else:
        continue
    w, d = rng.uniform(8, 16), rng.uniform(6, 12)
    yaw = rng.uniform(0, 90)
    block(SAND, x - w / 2, x + w / 2, -1, 0.7, z - d / 2, z + d / 2, parent='Terrain/Dunes', yaw=yaw, name='Dune')
    block(SAND, x - w / 3, x + w / 3, -1, 1.4, z - d / 3, z + d / 3, parent='Terrain/Dunes', yaw=yaw + rng.uniform(-10, 10), name='DuneTop')
    reserve(x - w / 2, x + w / 2, z - d / 2, z + d / 2, pad=0.5)
for i in range(16):   # darker sand where people walk
    a = rng.uniform(0, math.tau)
    r = rng.uniform(17, 34)
    slab(NC_SAND_DARK, math.cos(a) * r, math.sin(a) * r, rng.uniform(4, 9), rng.uniform(3, 7), yaw=rng.uniform(0, 90), top=0.1 + 0.003 * (i % 5))

# ---- sandstone walls round the valley
S.node('Cliffs', 'Terrain', type_='Node3D')
def wall(side, z0, z1):
    z = z0
    while z < z1:
        z2 = min(z + rng.uniform(14, 26), z1)
        inner = X_IN + rng.uniform(-3, 3)
        h = rng.uniform(16, 34)
        x0, x1 = (-120, -inner) if side < 0 else (inner, 120)
        block(STONE, x0, x1, -2, h, z - 0.5, z2 + 0.5, parent='Terrain/Cliffs', name='Cliff')
        if rng.random() < 0.5:   # a lower ledge stepping out of the wall
            d = rng.uniform(3, 6)
            sh = rng.uniform(3, h * 0.4)
            lx0, lx1 = (-inner - 1, -inner + d) if side < 0 else (inner - d, inner + 1)
            block(STONE, lx0, lx1, -2, sh, z + 2, z2 - 2, parent='Terrain/Cliffs', name='Ledge')
        z = z2
wall(-1, -90, 56)
wall(1, -90, 56)
x = -100
while x < 100:
    x2 = min(x + rng.uniform(14, 24), 100)
    h = rng.uniform(18, 36)
    zin = -72 + rng.uniform(-3, 3)
    block(STONE, x - 0.5, x2 + 0.5, -2, h, -120, zin, parent='Terrain/Cliffs', name='Cliff')
    x = x2
# the north: walls either side of the canyon mouth, and the canyon itself, which bends west
# just past the trigger so its end is never in view
block(STONE, -120, -6, -2, 30, 54, 72, parent='Terrain/Cliffs', name='CanyonWest')
block(STONE, -120, -18, -2, 30, 72, 140, parent='Terrain/Cliffs', name='CanyonWestFar')
block(STONE, 6, 120, -2, 32, 54, 140, parent='Terrain/Cliffs', name='CanyonEast')
block(STONE, -18, 6, -2, 30, 80, 140, parent='Terrain/Cliffs', name='CanyonEnd')
for i in range(6):
    xx = rng.choice((-1, 1)) * rng.uniform(4.2, 5.2)
    zz = rng.uniform(56, 76)
    h = rng.uniform(0.8, 2.0)
    block(STONE, xx - h * 0.6, xx + h * 0.6, -0.2, h, zz - h * 0.7, zz + h * 0.7, parent='Terrain/Cliffs', yaw=rng.uniform(0, 60), name='Boulder')

# ---- the plaza: paved in sandstone, the dry spring in the middle
S.node('Plaza', 'Terrain', type_='Node3D')
for ring in range(2):
    n = 10 if ring == 0 else 16
    r = 8.0 if ring == 0 else 13.5
    for i in range(n):
        a = i / n * math.tau
        slab(NC_STONE, math.cos(a) * r, math.sin(a) * r, 6.5 if ring == 0 else 6.2, 5.2, yaw=math.degrees(-a), top=0.12 + 0.003 * (i % 3), parent='Terrain/Plaza', name='Paving')
slab(NC_STONE, 0, 30, 6.5, 40, top=0.12, parent='Terrain/Plaza', name='RoadPaving')
# the spring basin: an octagon of sandstone kerbs round a dry, cracked bed
S.node('Spring', 'Terrain/Plaza', type_='Node3D')
BASIN_R = 5.2
for i in range(8):
    a = (i + 0.5) / 8 * math.tau
    side = 2 * BASIN_R * math.tan(math.pi / 8) + 0.5
    S.node('Kerb', 'Terrain/Plaza/Spring', instance=STONE, props={'transform': xf((math.cos(a) * BASIN_R, 0.3, math.sin(a) * BASIN_R), yaw=math.degrees(-a) + 90,
                                                                                    scale=(side / 2, 0.45, 0.45))})
block(STONE, -0.9, 0.9, -0.2, 1.6, -0.9, 0.9, parent='Terrain/Plaza/Spring', yaw=22.5, name='SpringStone')
block(STONE, -0.6, 0.6, 1.6, 2.3, -0.6, 0.6, parent='Terrain/Plaza/Spring', yaw=0, name='SpringStoneTop')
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
def house(x, z, face_to=(0.0, 0.0), w=7.0, d=6.0, h=3.6, upper=None, roof=None, stairs=None, awning=None, name=None, **extra):
    """Places a DesertHouse whose door (+Z) faces `face_to`."""
    house_n[0] += 1
    yaw = math.degrees(math.atan2(face_to[0] - x, face_to[1] - z))
    wall = WALLS[rng.randrange(len(WALLS))]
    props = {'transform': xf((x, 0, z), yaw=yaw), 'script': HOUSE, 'width': w, 'depth': d, 'height': h,
             'upper_floor': rng.random() < 0.45 if upper is None else upper, 'upper_side': rng.choice((-1, 1)),
             'wall_color': color(*wall), 'trim_color': color(*(c * 0.88 for c in wall)),
             'door_color': color(*rng.choice(DOORS)), 'roof': (0 if rng.random() < 0.75 else 2) if roof is None else roof,
             'dome_color': color(*rng.choice(DOMES)), 'awning': rng.random() < 0.6 if awning is None else awning,
             'stairs': rng.random() < 0.4 if stairs is None else stairs, 'house_seed': house_n[0]}
    props.update(extra)
    S.node(name or 'House', 'Buildings', type_='Node3D', props=props)
    r = max(w, d) / 2 + 1.5
    reserve(x - r, x + r, z - r, z + r, pad=1.0)

# Mayor Cox's house, big and domed, south of the plaza
house(0, -27, w=10, d=8, h=4.4, upper=True, roof=1, stairs=False, awning=True, name='MayorHouse', upper_size=0.5, upper_height=3.2, dome_color=color(0.25, 0.55, 0.68))
# a house with an outside stair, with a chest left on its roof
LX, LZ, LH = -31.0, -30.0, 4.0
house(LX, LZ, face_to=(0, 0), w=7.5, d=6.5, h=LH, upper=False, roof=0, stairs=True, awning=False, name='LookoutHouse', roof_clutter=False)
# the ring round the plaza (none in the north, where the road comes in)
for a_deg in [200, 235, 265, 300, 335, 160, 125, 95, 60, 25]:
    if a_deg in (95,):   # leave a gap for the lane to the east market
        continue
    a = math.radians(a_deg)
    r = rng.uniform(23, 26)
    x, z = math.cos(a) * r, -math.sin(a) * r
    if abs(x) < 9 and z > 0:
        continue
    house(x, z, w=rng.uniform(6, 8.5), d=rng.uniform(5, 7), h=rng.uniform(3.2, 4.0))
# an outer ring, further back
for a_deg in [210, 250, 290, 330, 150, 115, 40, 15]:
    a = math.radians(a_deg)
    r = rng.uniform(38, 46)
    x, z = math.cos(a) * r, -math.sin(a) * r
    if not free(x, z, 2):
        continue
    house(x, z, w=rng.uniform(5.5, 8), d=rng.uniform(5, 6.5), h=rng.uniform(3.0, 3.8))

# ------------------------------------------------------------------ market street (east)
S.node('Market', type_='Node3D')
SLOT = scr('prop_slot')
for i, zz in enumerate([-7.0, 0.5, 8.0]):
    S.node('Stall', 'Market', type_='Node3D', props={'transform': xf((22.5, 0, zz), yaw=-90), 'script': SLOT, 'kind': 5})
S.node('CratesAndBarrels', 'Market', type_='Node3D', props={'transform': xf((23.5, 0, 12.5), yaw=-110), 'script': SLOT, 'kind': 6})
S.node('CratesAndBarrels', 'Market', type_='Node3D', props={'transform': xf((23.0, 0, -11.5), yaw=-70), 'script': SLOT, 'kind': 6})
for (x, z) in [(17.5, 14.5), (-17.5, -12.0), (-12, 17)]:
    S.node('Lantern', 'Market', type_='Node3D', props={'transform': xf((x, 0, z)), 'script': SLOT, 'kind': 1})
S.node('Bunting', 'Market', type_='Node3D', props={'transform': xf((19.0, 3.4, 4.0), yaw=90), 'script': SLOT, 'kind': 2, 'length': 9.0})
S.node('Bunting', 'Market', type_='Node3D', props={'transform': xf((-14.0, 3.4, -18.0), yaw=35), 'script': SLOT, 'kind': 2, 'length': 7.0})
reserve(19, 26, -14, 15)

# ------------------------------------------------------------------ plants and rocks
S.node('Props', type_='Node3D')
S.node('Plants', 'Props', type_='Node3D')
def plant(kind, x, z, size, seed, lean=None):
    props = {'transform': xf((x, 0, z), yaw=rng.uniform(0, 360)), 'script': PLANT, 'kind': kind, 'plant_seed': seed, 'size': size}
    if lean is not None:
        props['lean'] = lean
    S.node('desert_plant', 'Props/Plants', type_='Node3D', props=props)
# palms round the plaza
for i in range(8):
    a = (i + 0.5) / 8 * math.tau
    plant(0, math.cos(a) * 17.5, math.sin(a) * 17.5, rng.uniform(6.5, 8.5), 10 + i, lean=rng.uniform(0.15, 0.45))
def scatter(kind, n, size_rng, seed0, pad=1.0):
    for i in range(n):
        for _ in range(40):
            x, z = rng.uniform(-58, 58), rng.uniform(-66, 50)
            if free(x, z, pad):
                plant(kind, x, z, rng.uniform(*size_rng), seed0 + i, lean=rng.uniform(0.2, 0.6) if kind == 0 else None)
                reserve(x - 1, x + 1, z - 1, z + 1, pad=0.2)
                break
scatter(0, 8, (6.0, 8.5), 100, 2)
scatter(1, 14, (2.8, 5.0), 200)
scatter(2, 12, (0.35, 0.6), 300)
scatter(3, 10, (1.0, 1.0), 400)
scatter(4, 16, (0.35, 0.6), 500)
for i in range(40):
    for _ in range(30):
        x, z = rng.uniform(-58, 58), rng.uniform(-66, 76 if i % 3 == 0 else 50)
        if free(x, z) or (abs(x) < 5.5 and z > 52 and abs(x) > 3.5):
            S.node('rock', 'Props/Plants', instance=rng.choice(ROCKS), props={'transform': xf((x, 0, z), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 3.0))})
            break

# ------------------------------------------------------------------ interactives
S.node('Interactives', 'Props', type_='Node3D')
PLAY = scr('play_prop')
for (x, z, k) in [(19.5, -9.5, 0), (20.2, -8.6, 0), (19.0, 10.5, 2), (20.0, 11.0, 1), (-9, -19, 0), (-8.3, -19.8, 0),
                  (6.5, 6.3, 0), (-6.8, 6.0, 0), (-6.2, -6.6, 0), (12, -20, 1), (-21, 6, 0), (-20.3, 6.8, 0)]:
    S.node('Pot', 'Props/Interactives', type_='StaticBody3D', props={'transform': xf((x, 0, z), yaw=rng.uniform(0, 360)), 'script': PLAY, 'kind': k})
lyaw = math.atan2(0 - LX, 0 - LZ)
cx, cz = LX + math.sin(lyaw) * -1.2, LZ + math.cos(lyaw) * -1.2   # a little behind the roof's middle
S.node('RooftopChest', 'Props', instance=CHEST, props={'transform': xf((cx, LH + 0.4, cz), yaw=math.degrees(lyaw)), 'chest_id': SN('desert_rooftop_chest'), 'loot_id': SN('spirit_elixir'), 'loot_count': 1, 'snap_to_ground': True})

# ------------------------------------------------------------------ people
S.node('NPCs', type_='Node3D')
NPC = scr('npc')
BARKS = scr('npc_barks')
shape = S.sub('CapsuleShape3D', {'radius': 0.35, 'height': 1.5})
def person(name, x, z, yaw, dlg, tint, head=1.5):
    mat = S.sub('StandardMaterial3D', {'albedo_color': color(*tint)})
    mesh = S.sub('CapsuleMesh', {'radius': 0.4, 'height': 1.8, 'material': mat})
    n = S.node(name, 'NPCs', type_='StaticBody3D', props={'transform': xf((x, 0, z), yaw=yaw), 'script': NPC, 'dialogue_file': dlg, 'head_height': head})
    S.node('Collision', n, type_='CollisionShape3D', props={'transform': xf((0, 0.9, 0)), 'shape': shape})
    S.node('Mesh', n, type_='MeshInstance3D', props={'transform': xf((0, 0.9, 0)), 'mesh': mesh})
    S.node('Barks', n, type_='Node', props={'script': BARKS})
person('MayorCox', 0, -19.5, 0, 'res://dialogue/npcs/desert_mayor.dlg', (0.55, 0.3, 0.55))
person('Ama', -4.2, 7.4, 150, 'res://dialogue/npcs/ama.dlg', (0.85, 0.45, 0.3))
person('Tarek', 21.3, 3.2, -90, 'res://dialogue/npcs/tarek.dlg', (0.4, 0.45, 0.65))

# ------------------------------------------------------------------ checkpoint, arrival, gates, quest
S.node('Spawnpoints', type_='Node3D')
S.node('TownSpawn', 'Spawnpoints', type_='Area3D', props={'transform': xf((-9.5, 0, 12.5)), 'script': scr('spawnpoint'),
       'spawn_id': SN('desert_town'), 'display_name': 'Desert Town', 'region_name': 'The Desert'})
S.node('FromOutskirts', 'Spawnpoints', type_='Node3D', props={'transform': xf((0, 0.3, 62)), 'script': scr('door_spawn'), 'spawn_id': SN('from_outskirts')})
S.node('Gates', type_='Node3D')
S.node('OutskirtsGate', 'Gates', type_='Area3D', props={'transform': xf((0, 0, 70)), 'collision_layer': 0, 'collision_mask': 2, 'script': scr('region_gate'),
       'target_level': 'res://world/outskirts.tscn', 'target_spawn_id': SN('from_desert'), 'width': 12.5, 'height': 8.0})
qt = S.node('TownArrival', 'Gates', type_='Area3D', props={'transform': xf((0, 2, 44)), 'script': scr('quest_trigger'), 'place_id': SN('desert_town'), 'notice': 'The Desert Town'})
S.node('Shape', qt, type_='CollisionShape3D', props={'shape': S.sub('BoxShape3D', {'size': vec3(14, 4, 3)})})

# ------------------------------------------------------------------ ambience
S.node('CloudShadows', type_='Node3D', props={'transform': xf((0, 0, -5)), 'script': scr('cloud_shadows'), 'height': 45.0, 'drift_area': vec2(140, 160), 'blob_count': 10})
MOTES = scr('ambient_motes')
S.node('Scatter', type_='Node3D')
S.node('SandMotes', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 2, -5)), 'fixed_fps': 12, 'script': MOTES, 'area_size': vec3(110, 4, 130),
       'mote_count': 70, 'color': color(1, 0.9, 0.7, 0.5)})
S.node('WindLines', 'Scatter', type_='GPUParticles3D', props={'transform': xf((0, 1.5, -5)), 'fixed_fps': 12, 'script': scr('wind_lines'),
       'area_size': vec3(120, 50, 140), 'line_thickness': 0.08, 'trail_fraction': 1.0, 'line_color': color(1, 0.95, 0.85, 0.35)})

S.write(OUT)
print('wrote', OUT, len(S.nodes), 'nodes')
