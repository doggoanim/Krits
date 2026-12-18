"""The well under Chesburg (world/well.tscn): the first dungeon, where the player learns to move.

Run:  python3 tools/level_gen/well.py          (WELL_TESTS=<file.json> also writes every jump out,
                                                for a harness to play with the real player)

The way through, in order (y is height; the drop from Chesburg lands at the origin):

  Act 1 - moving, before there's a sword (no enemies, nothing to break; a fall only costs a climb)
    Landing      drop in under the sunbeam. A ladder straight back out, and a barred gate in the
                 west wall that won't open from this side (the way back, much later)
    Crawlway     a low stretch: crouch under it (card: Crouch). A crystal glows beyond
    Steps Hall   hop down a ring of ledges to the floor, 12 m down. The roll drawing on the wall
    Roll Gallery a long low corridor to roll down (card: Roll / Long Jump), pots at the end that
                 burst when you roll into them
    Trench       a 5.5 m trench: long jump over it, or drop in and climb out the ladder (safe try)
    Chasm        the same at 7 m over an 8 m drop (the test); a ladder back up from the bottom,
                 where the Yule Ball lies (once its quest is taken)
    Step Room    a sheer 3.4 m step with the pound-jump drawing on it (card: Ground Pound /
                 Pound Jump). Nothing at risk
    Crumble      loose ledges over a deep pit, then a 4.2 m pound jump from a narrow ledge (test)
    Climb Shaft  a short vine up to a nook (safe try), then a 13 m vine in two columns - climb,
                 move across, climb on - up to the sword
    Sword Room   the wooden sword. A doorway looks down on the arena

  Act 2 - the sword: fighting, and breaking cracked stone (the paler, browner blocks)
    Arena        drop in, fight the slime. A wall already broken open into a nook (what breaking
                 looks like), a cracked one to roll into (card: Roll / Air Dive into cracked walls)
    Cracked Room a little cracked patch over a coin pit (safe try), then a big one: pound through
                 (card: Ground Pound cracked floors)
    Undercroft   a second slime
    Dive Gallery a cracked plug in a wall across a 6 m gap: long jump or jump-and-dive into it
                 to burst through (test; a ladder up from below)

  Act 3 - all of it at once
    Gauntlet     over a flooded channel: long jump, loose ledges, a pound jump, a vine, then a
                 dive through a cracked plug. Fall in and swim to a ladder (one at the start, one
                 halfway)
    Grotto       the Water Spirits on an island in the pool: swim to them
    Exit Shaft   a ladder up to the landing; lift the bar off the gate and you're back under the
                 sunbeam, by the ladder out

Every room is a sealed shell of stone blocks (walls, floor, ceiling, `T` thick) with door holes cut
through it; neighbouring rooms sit exactly 2*T apart, so a doorway runs through both walls. Rooms
never overlap (checked). Every jump is checked against what the move can do (route.py's numbers
from player/player_config.gd) as it's placed. Blocks use world-triplanar materials the toon pass
converts too (world/world_toon.gd), so stretched blocks keep the texture's scale.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tscn import Scene, Raw, SN, xf, vec3, color   # noqa: E402
from route import max_gap                         # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'world', 'well.tscn')
T = 1.0   # wall / floor / ceiling thickness
EPS = 1e-6

# PropSlot.Kind (world/prop_slot.gd)
CRATES, BUCKET, BONES, ROPE_PLANKS, BROKEN_POTS, DROPPED_LANTERN = 6, 12, 13, 14, 15, 16
WALL_TORCH, WALL_ROPES, WALL_MOSS, WALL_LADDER = 17, 18, 19, 20
STALACTITES, ROOTS, COBWEBS, HANG_LANTERN = 21, 22, 23, 24
# Gatherable.Kind
MOSS, SHARD, COINS, WEB = 0, 1, 2, 3
# BreakableBlock.Method
POUND, DIVE = 0, 1

FACING = {'N': (0, 0, -1), 'S': (0, 0, 1), 'E': (-1, 0, 0), 'W': (1, 0, 0)}   # a wall's face, into the room


def yaw_of(n):
    """The yaw that turns local +Z to point along n (x, _, z)."""
    return math.degrees(math.atan2(n[0], n[2]))


# ---------------------------------------------------------------- rect maths
def carve(a0, a1, b0, b1, holes):
    """[a0, a1] x [b0, b1] minus the `holes` ((a0, a1, b0, b1) each), as a few rects."""
    holes = [(max(h[0], a0), min(h[1], a1), max(h[2], b0), min(h[3], b1)) for h in holes]
    holes = [h for h in holes if h[1] - h[0] > EPS and h[3] - h[2] > EPS]
    xs = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
    ys = sorted({b0, b1, *[h[2] for h in holes], *[h[3] for h in holes]})

    def solid(i, j):
        xa, xb, ya, yb = xs[i], xs[i + 1], ys[j], ys[j + 1]
        return not any(h[0] <= xa + EPS and xb <= h[1] + EPS and h[2] <= ya + EPS and yb <= h[3] + EPS for h in holes)

    def runs(i):
        out, j = [], 0
        while j < len(ys) - 1:
            if solid(i, j):
                k = j
                while k + 1 < len(ys) - 1 and solid(i, k + 1):
                    k += 1
                out.append((j, k))
                j = k + 1
            else:
                j += 1
        return out
    rects, open_ = [], {}
    for i in range(len(xs) - 1):
        cur = set(runs(i))
        for r in list(open_):
            if r not in cur:
                rects.append((xs[open_.pop(r)], xs[i], ys[r[0]], ys[r[1] + 1]))
        for r in cur:
            open_.setdefault(r, i)
    for r, i0 in open_.items():
        rects.append((xs[i0], xs[-1], ys[r[0]], ys[r[1] + 1]))
    return rects


def overlap(a, b):
    """Two boxes (x0, x1, y0, y1, z0, z1) share some volume (touching doesn't count)."""
    return all(min(a[k + 1], b[k + 1]) - max(a[k], b[k]) > 1e-4 for k in (0, 2, 4))


def plat(name, x0, x1, z0, z1, top):
    return {'name': name, 'x0': x0, 'x1': x1, 'z0': z0, 'z1': z1, 'top': top, 'x': (x0 + x1) / 2, 'z': (z0 + z1) / 2}


# ---------------------------------------------------------------- rooms
class Room:
    """A sealed stone shell around the interior x0..x1, z0..z1, floor top f, ceiling bottom c."""
    def __init__(self, name, x0, x1, z0, z1, f, c, floor=True, ceil=True, wall_bottom=None, wall_top=None):
        self.name, self.x0, self.x1, self.z0, self.z1, self.f, self.c = name, x0, x1, z0, z1, f, c
        self.floor, self.ceil = floor, ceil
        self.wall_bottom = f - T if wall_bottom is None else wall_bottom
        self.wall_top = c + T if wall_top is None else wall_top
        self.holes = {'N': [], 'S': [], 'E': [], 'W': [], 'floor': [], 'ceil': []}

    def shell(self):
        return (self.x0 - T, self.x1 + T, self.wall_bottom, self.wall_top, self.z0 - T, self.z1 + T)

    def inside(self, x, y, z):
        return self.x0 <= x <= self.x1 and self.f - 0.01 <= y <= self.c and self.z0 <= z <= self.z1


class Well:
    def __init__(self):
        S = self.S = Scene('Well', groups=['dungeon'])
        self.rooms = {}
        self.tests = []
        self._shapes = {}
        self._n = {}
        tex = {k: S.ext('Texture2D', 'res://assets/textures/%s' % p) for k, p in
               (('stone', 'stone_3.jpg'), ('tiles', 'mossy_tiles.jpg'), ('path', 'path.jpg'), ('ladder', 'ladder.png'))}
        self.tex = tex

        def tri(name, t, col, scale):
            m = S.sub('StandardMaterial3D', {'albedo_color': color(*col), 'albedo_texture': t,
                                              'uv1_scale': vec3(scale, scale, scale), 'uv1_triplanar': True,
                                              'uv1_world_triplanar': True, 'metadata/toon_triplanar': True}, sid='Mat_' + name)
            return S.sub('BoxMesh', {'material': m, 'size': vec3(1, 1, 1)}, sid='Cube_' + name)
        # one unit cube per look, scaled per block: TerrainBatch draws all copies of one in a batch
        self.cube = {
            'wall': tri('Wall', tex['stone'], (0.62, 0.66, 0.72), 0.3),
            'floor': tri('Floor', tex['tiles'], (0.78, 0.84, 0.8), 0.32),
            'ceil': tri('Ceiling', tex['stone'], (0.42, 0.46, 0.52), 0.3),
            'ledge': tri('Ledge', tex['stone'], (0.7, 0.72, 0.74), 0.4),
        }
        self.vine_mat = S.sub('StandardMaterial3D', {'albedo_color': color(0.31, 0.72, 0.06), 'albedo_texture': tex['path']}, sid='Mat_Vine')
        # cracked stone: warmer than the walls round it and faintly lit from within, so it reads as
        # "not the same" even in the dark (BreakableBlock uses it as an override: no toon pass)
        self.crack_mat = S.sub('StandardMaterial3D', {'albedo_color': color(1.0, 0.8, 0.58), 'albedo_texture': tex['stone'],
                                                      'emission_enabled': True, 'emission': color(0.62, 0.42, 0.24),
                                                      'emission_energy_multiplier': 0.45, 'emission_operator': 1,
                                                      'emission_texture': tex['stone'], 'uv1_scale': vec3(0.3, 0.3, 0.3),
                                                      'uv1_triplanar': True, 'uv1_world_triplanar': True}, sid='Mat_Cracked')
        self.fog_mat = S.sub('FogMaterial', {'density': 0.04, 'albedo': color(0.55, 0.82, 0.9), 'height_falloff': 1.4}, sid='Fog_Mist')
        self.break_sfx = S.ext('AudioStream', 'res://sounds/SFX/block_break.wav')
        self.rock_deco = S.ext('PackedScene', 'res://assets/world/terrain/nocol_rock_terrain.glb')

    def scr(self, name):
        return self.S.ext('Script', 'res://world/%s.gd' % name)

    def uniq(self, base):
        self._n[base] = self._n.get(base, 0) + 1
        return '%s%d' % (base, self._n[base])

    def group(self, path):
        parts = path.split('/')
        for i in range(len(parts)):
            parent = '/'.join(parts[:i]) or '.'
            if parts[i] not in self.S.children.get(parent, set()):
                groups = ['batch_terrain'] if path == 'Stone' or parts[i] == 'Stone' and i == 0 else None
                self.S.node(parts[i], parent, type_='Node3D', groups=groups)
        return path

    # ------------------------------------------------------------ solids
    def shape(self, sx, sy, sz):
        key = (round(sx, 3), round(sy, 3), round(sz, 3))
        if key not in self._shapes:
            self._shapes[key] = self.S.sub('BoxShape3D', {'size': vec3(*key)})
        return self._shapes[key]

    def solid(self, parent, name, x0, x1, y0, y1, z0, z1, look='wall'):
        """One stone block: a body (its collision sized to it) holding the shared cube, scaled."""
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        assert sx > EPS and sy > EPS and sz > EPS, (name, x0, x1, y0, y1, z0, z1)
        n = self.S.node(name, self.group(parent), type_='StaticBody3D', props={'transform': xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))})
        self.S.node('Mesh', n, type_='MeshInstance3D', props={'transform': xf((0, 0, 0), scale=(sx, sy, sz)), 'mesh': self.cube[look]})
        self.S.node('Shape', n, type_='CollisionShape3D', props={'shape': self.shape(sx, sy, sz)})
        return n

    def ledge(self, room, name, x0, x1, z0, z1, top, bottom=None):
        """Something to stand on inside `room`: stone up from `bottom` (the room's floor) with a
        tiled top."""
        bottom = self.rooms[room].f if bottom is None else bottom
        parent = 'Stone/%s' % room
        if top - bottom > 0.35:
            self.solid(parent, name, x0, x1, bottom, top - 0.25, z0, z1, 'ledge')
            self.solid(parent, name + 'Top', x0, x1, top - 0.25, top, z0, z1, 'floor')
        else:
            self.solid(parent, name, x0, x1, bottom, top, z0, z1, 'floor')
        return plat(name, x0, x1, z0, z1, top)

    # ------------------------------------------------------------ rooms and doors
    def room(self, name, *a, **k):
        r = Room(name, *a, **k)
        for o in self.rooms.values():
            assert not overlap(r.shell(), o.shell()), 'rooms %s and %s overlap' % (name, o.name)
        self.rooms[name] = r
        return r

    def door(self, a, b, lo, hi, y0, y1):
        """A doorway between rooms a and b (2*T apart on one side): `lo`..`hi` along that side,
        y0..y1 tall. Returns the box of the passage through the two walls."""
        A, B = self.rooms[a], self.rooms[b]
        for (P, Q, sp, sq) in ((A, B, 'E', 'W'), (B, A, 'E', 'W'), (A, B, 'N', 'S'), (B, A, 'N', 'S')):
            if sp == 'E' and abs(Q.x0 - P.x1 - 2 * T) < EPS:
                P.holes['E'].append((lo, hi, y0, y1))
                Q.holes['W'].append((lo, hi, y0, y1))
                return (P.x1, Q.x0, y0, y1, lo, hi)
            if sp == 'N' and abs(Q.z0 - P.z1 - 2 * T) < EPS:
                P.holes['N'].append((lo, hi, y0, y1))
                Q.holes['S'].append((lo, hi, y0, y1))
                return (lo, hi, y0, y1, P.z1, Q.z0)
        raise AssertionError('rooms %s and %s are not neighbours' % (a, b))

    def build_shells(self):
        for r in self.rooms.values():
            p = 'Stone/%s' % r.name
            yb, yt = r.wall_bottom, r.wall_top
            for (along0, along1, z0, z1, side) in ((r.x0 - T, r.x1 + T, r.z0 - T, r.z0, 'S'), (r.x0 - T, r.x1 + T, r.z1, r.z1 + T, 'N')):
                for (a0, a1, b0, b1) in carve(along0, along1, yb, yt, r.holes[side]):
                    self.solid(p, 'Wall' + side, a0, a1, b0, b1, z0, z1)
            for (along0, along1, x0, x1, side) in ((r.z0, r.z1, r.x0 - T, r.x0, 'W'), (r.z0, r.z1, r.x1, r.x1 + T, 'E')):
                for (a0, a1, b0, b1) in carve(along0, along1, yb, yt, r.holes[side]):
                    self.solid(p, 'Wall' + side, x0, x1, b0, b1, a0, a1)
            if r.floor:
                for (a0, a1, b0, b1) in carve(r.x0, r.x1, r.z0, r.z1, r.holes['floor']):
                    self.solid(p, 'Floor', a0, a1, r.f - T, r.f, b0, b1, 'floor')
            if r.ceil:
                for (a0, a1, b0, b1) in carve(r.x0, r.x1, r.z0, r.z1, r.holes['ceil']):
                    self.solid(p, 'Ceiling', a0, a1, r.c, r.c + T, b0, b1, 'ceil')

    # ------------------------------------------------------------ the moves, checked
    def link(self, a, b, move):
        """The gap (edge to edge) and rise between two places to stand, against what the move
        can do. Kept as a test for the harness."""
        gx = max(b['x0'] - a['x1'], a['x0'] - b['x1'], 0.0)
        gz = max(b['z0'] - a['z1'], a['z0'] - b['z1'], 0.0)
        gap, rise = math.hypot(gx, gz), b['top'] - a['top']
        what = '%s -> %s: %s, %.1f m across, %.1f up' % (a['name'], b['name'], move, gap, rise)
        if move in ('hop', 'crumble'):
            lim = max_gap('hop', rise)
            assert lim is not None and 0.6 <= gap <= min(lim, 3.0) and rise <= 1.4, what
        elif move == 'long':
            assert 5.0 <= gap <= max_gap('long', rise) - 0.5 and abs(rise) <= 0.4, what
        elif move == 'high':
            assert 2.6 <= rise <= 4.4 and gap <= 1.2, what
        elif move == 'dive':   # a long jump or jump-and-dive into a cracked plug (in a wall) and on through it
            assert 4.0 <= gap <= 7.5 and abs(rise) <= 0.4, what
        else:
            raise AssertionError(move)
        self.tests.append({'kind': move, 'a': a, 'b': b})

    # ------------------------------------------------------------ pieces
    def vine(self, name, x0, x1, y0, y1, z0, z1):
        """A climbable plate (the vine walls of the Outskirts, so it reads the same): 0.1 thick
        along whichever of x / z it's flat in."""
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        mesh = self.S.sub('BoxMesh', {'size': vec3(sx, sy, sz)})
        n = self.S.node(name, self.group('Climbs'), type_='StaticBody3D', props={
            'transform': xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), 'collision_layer': 257, 'collision_mask': 257})
        self.S.node('Mesh', n, type_='MeshInstance3D', props={'material_override': self.vine_mat, 'mesh': mesh})
        self.S.node('Shape', n, type_='CollisionShape3D', props={'shape': self.shape(sx, sy, sz)})

    def vine_on(self, name, face, lo, hi, y0, y1, at):
        """A vine on a block face: `face` is the side it faces (N/S/E/W as for walls, i.e. 'S'
        faces +Z), `at` the face's x or z, lo..hi along it."""
        d = 0.1
        if face == 'S':
            self.vine(name, lo, hi, y0, y1, at, at + d)
        elif face == 'N':
            self.vine(name, lo, hi, y0, y1, at - d, at)
        elif face == 'W':
            self.vine(name, at, at + d, y0, y1, lo, hi)
        else:
            self.vine(name, at - d, at, y0, y1, lo, hi)

    def ladder(self, x, y, z, facing, h):
        """A Ladder standing at (x, y, z), its back to the face behind it, climbed from `facing`
        (a unit (x, z))."""
        self.S.node(self.uniq('Ladder'), self.group('Climbs'), type_='StaticBody3D', props={
            'transform': xf((x, y, z), yaw=yaw_of((facing[0], 0, facing[1]))), 'script': self.scr('ladder'), 'height': h})

    def crumble(self, name, x, top, z, stub_bottom, size=2.6):
        """A CrumblingLedge (drops away a moment after you land, back a few seconds later) on a
        stub of rock well below it."""
        self.S.node(name, self.group('Climbs'), type_='StaticBody3D', props={
            'transform': xf((x, top, z)), 'script': self.scr('crumbling_ledge'), 'size': vec3(size, 1.0, size)})
        w = size * 0.55
        self.solid('Stone/Stubs', name + 'Stub', x - w / 2, x + w / 2, stub_bottom, top - 3.2, z - w / 2, z + w / 2, 'ledge')
        return plat(name, x - size / 2, x + size / 2, z - size / 2, z + size / 2, top)

    def cracked(self, name, box, method, block_id=''):
        """Cracked stone filling `box` (x0, x1, y0, y1, z0, z1): breaks to a dive / roll / long
        jump into its side (DIVE) or a ground pound onto its top (POUND), sword in hand."""
        x0, x1, y0, y1, z0, z1 = box
        props = {'transform': xf(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), 'collision_layer': 129, 'collision_mask': 129,
                 'script': self.scr('breakable_block'), 'break_with': method, 'size': vec3(x1 - x0, y1 - y0, z1 - z0),
                 'material': self.crack_mat, 'rubble_color': color(0.72, 0.62, 0.5), 'break_sound': self.break_sfx}
        if block_id:
            props['block_id'] = SN(block_id)
        self.S.node(name, self.group('Breakables'), type_='StaticBody3D', props=props)

    def prop(self, kind, pos, face=None, yaw=0.0, length=None):
        """A PropSlot: on a wall (face = the wall's side; origin on its surface), else on the
        floor / hanging from the ceiling at `pos`."""
        if face is not None:
            yaw = yaw_of(FACING[face])
        props = {'transform': xf(pos, yaw=yaw), 'script': self.scr('prop_slot'), 'kind': kind}
        if length is not None:
            props['length'] = float(length)
        self.S.node(self.uniq('Prop'), self.group('Props'), type_='Node3D', props=props)

    def torch(self, pos, face):
        """A wall torch and its warm light (WellLights flickers every WarmTorch*)."""
        self.prop(WALL_TORCH, pos, face)
        n = FACING[face]
        self.S.node(self.uniq('WarmTorch'), self.group('AccentLights'), type_='OmniLight3D', props={
            'transform': xf((pos[0] + n[0] * 0.4, pos[1] + 0.3, pos[2] + n[2] * 0.4)), 'light_color': color(1, 0.7, 0.35),
            'light_energy': 0.9, 'omni_range': 4.5})

    def crystal(self, x, floor_y, z, energy=1.15, rng=5.5):
        """A cyan crystal cluster on the floor and its light (WellLights makes them breathe,
        CaveGlimmers puts motes round them). They mark the way on."""
        n = self.S.node(self.uniq('CyanCrystal'), self.group('AccentLights'), type_='OmniLight3D', props={
            'transform': xf((x, floor_y + 1.0, z)), 'light_color': color(0.5, 1, 0.65), 'light_energy': energy, 'omni_range': rng})
        self.S.node('Wisps', n, type_='GPUParticles3D', props={'fixed_fps': 12, 'script': self.scr('ambient_motes'), 'area_size': vec3(5, 3, 5),
                                                               'mote_count': 14, 'color': color(0.5, 0.95, 1, 0.9), 'glow_energy': 2.0,
                                                               'mote_size': 0.04, 'drift_speed': 0.35})
        self.S.node('Crystal', n, type_='Node3D', props={'script': self.scr('glow_crystal')})

    def drawing(self, name, image, center, face, w=3.0, h=1.7):
        """One of the chalk drawings (assets/ui/tutorial_*.png) on a wall facing `face`, glowing
        faintly so it reads in the dark."""
        n = FACING[face]
        ys, zs = n, (0.0, -1.0, 0.0)
        xs = (ys[1] * zs[2] - ys[2] * zs[1], ys[2] * zs[0] - ys[0] * zs[2], ys[0] * zs[1] - ys[1] * zs[0])
        vals = [xs[0], ys[0], zs[0], xs[1], ys[1], zs[1], xs[2], ys[2], zs[2], center[0], center[1], center[2]]
        tex = self.S.ext('Texture2D', 'res://assets/ui/tutorial_%s.png' % image)
        self.S.node(name, self.group('Drawings'), type_='Decal', props={
            'transform': Raw('Transform3D(%s)' % ', '.join('%g' % v for v in vals)), 'layers': 2, 'size': vec3(w, 0.6, h),
            'texture_albedo': tex, 'texture_emission': tex, 'emission_energy': 0.35})

    def card(self, popup_id, rows, center, size):
        """A tutorial card (TutorialPopupTrigger), shown once, the first time you walk into its box."""
        self.S.node(self.uniq('Card'), self.group('Cards'), type_='Node3D', props={
            'transform': xf(center), 'script': self.scr('tutorial_popup_trigger'), 'popup_id': SN(popup_id),
            'rows_text': '\n'.join(rows), 'size': vec3(*size)})

    def gather(self, kind, pos):
        self.S.node(self.uniq('Gather'), self.group('Gatherables'), type_='StaticBody3D', props={
            'transform': xf(pos), 'script': self.scr('gatherable'), 'kind': kind})

    def pot(self, pos):
        self.S.node(self.uniq('Pot'), self.group('Pots'), type_='StaticBody3D', props={
            'transform': xf(pos, yaw=(len(self._n) * 47) % 360), 'script': self.scr('play_prop'), 'kind': 0})

    def drips(self, x, ceil_y, z, area, count=3):
        self.S.node(self.uniq('Drips'), self.group('Drips'), type_='Node3D', props={
            'transform': xf((x, ceil_y - 0.3, z)), 'script': self.scr('cave_drips'), 'area_size': Raw('Vector2(%g, %g)' % area),
            'search_height': 0.0, 'spot_count': count})

    def mist(self, name, center, size):
        self.S.node(name, '.', type_='FogVolume', props={'transform': xf(center), 'size': vec3(*size), 'material': self.fog_mat})

    def rubble(self, x, y, z, s):
        self.S.node(self.uniq('Rubble'), self.group('Rubble'), instance=self.rock_deco, props={
            'transform': xf((x, y + s * 0.3, z), yaw=(x * 37 + z * 11) % 360, scale=(s, s * 0.6, s * 0.8))})

    def slime(self, enemy_id, pos, spawn=18.0, wander=3.0):
        self.S.node(self.uniq('Slime'), self.group('Enemies'), type_='CharacterBody3D', props={
            'transform': xf(pos), 'script': self.scr('world_enemy'), 'enemy_id': SN(enemy_id), 'spawn_radius': spawn,
            'wander_radius': wander})

    def water(self, name, x0, x1, z0, z1, surface, depth):
        """A pool / channel: the water mesh (a 20 x 20 plane, scaled to fit) and its volume."""
        n = self.S.node(name, '.', instance=self.S.ext('PackedScene', 'res://world/water/water.tscn'), props={
            'transform': xf(((x0 + x1) / 2, surface, (z0 + z1) / 2), scale=((x1 - x0) / 20.0, 1.0, (z1 - z0) / 20.0))})
        self.S.node('WaterVolume', n, type_='Area3D', props={'script': self.S.ext('Script', 'res://world/water/water_volume.gd'),
                                                             'fish_area': SN('well'), 'size': vec3(20, depth + 0.5, 20)})


# ---------------------------------------------------------------- the level
def build():
    W = Well()
    S = W.S
    S.node('LevelEnvironment', type_='Node', props={'script': W.scr('level_environment'),
                                                    'config': S.ext('Resource', 'res://world/well_lighting.tres'), 'reverb_enabled': True})
    S.node('Ambience', type_='Node', props={'script': W.scr('level_ambience'), 'stream': S.ext('AudioStream', 'res://sounds/Ambience/water_dungeon.ogg')})
    W.group('Stone')

    # ------------------------------------------------------------ rooms (interiors)
    W.room('Landing', -6, 6, -6, 6, 0, 7)
    W.room('Tube', -2, 2, -2, 2, 8, 24, floor=False, wall_bottom=8)          # the shaft up to the well's mouth
    W.rooms['Landing'].holes['ceil'].append((-2, 2, -2, 2))
    W.room('Crawlway', -1.5, 1.5, -20, -8, 0, 3.5)
    W.room('StepsHall', -12, 12, -44, -22, -12, 6)
    W.room('RollGallery', -40, -14, -37, -34, -12, -8.5)
    W.room('Trench', -60, -42, -46, -26, -15, -2)
    W.room('Chasm', -84, -62, -46, -26, -20, -2)
    W.room('StepRoom', -100, -86, -46, -30, -12, 2)
    W.room('Crumble', -104, -84, -72, -48, -22, 0)
    W.room('ClimbShaft', -96, -80, -90, -74, -14, 2)
    W.room('SwordRoom', -94, -80, -104, -92, -1, 5)
    W.room('Arena', -78, -54, -112, -90, -16, 3)
    W.room('Nook', -71, -65, -88, -84, -16, -12)
    W.room('CrackedRoom', -52, -34, -112, -92, -16, -6)
    W.room('CoinPit', -50, -47, -108, -105, -17.5, -16, ceil=False, wall_top=-17)   # under the little cracked patch
    W.room('Undercroft', -44, -26, -118, -104, -34, -18)
    W.room('DiveGallery', -44, -26, -102, -80, -44, -18)
    W.room('Gauntlet', -44, -20, -78, -20, -48, -17)
    W.room('Grotto', -40, -16, -18, 6, -34, -10)
    W.room('ExitShaft', -14, -8, -4, 4, -30.6, 3.5)

    # ------------------------------------------------------------ doorways
    W.door('Landing', 'Crawlway', -1.5, 1.5, 0, 3)
    gate = W.door('ExitShaft', 'Landing', -0.5, 2.5, 0, 3.6)
    W.door('Crawlway', 'StepsHall', -1.5, 1.5, 0, 3)
    W.door('RollGallery', 'StepsHall', -37, -34, -12, -9)
    W.door('Trench', 'RollGallery', -37, -34, -12, -9)
    W.door('Chasm', 'Trench', -37, -34, -12, -9)
    W.door('StepRoom', 'Chasm', -37, -34, -12, -9)
    W.door('Crumble', 'StepRoom', -99, -96, -8.6, -5.6)
    W.door('ClimbShaft', 'Crumble', -89, -86, -5, -2)
    W.door('SwordRoom', 'ClimbShaft', -88, -84, -1, 2)
    W.door('SwordRoom', 'Arena', -100, -96, -1, 2)
    W.door('Arena', 'Nook', -70, -67, -16, -13)                      # broken open already
    arena_plug = W.door('Arena', 'CrackedRoom', -103, -99, -16, -12.5)
    W.door('Undercroft', 'DiveGallery', -37, -33, -34, -31)
    W.door('DiveGallery', 'Gauntlet', -37, -33, -34, -31)
    W.door('Gauntlet', 'Grotto', -30, -26, -22, -19)
    W.door('Grotto', 'ExitShaft', -2, 1, -30.6, -27.6)
    # the cracked floors: holes through the floor (and the ceiling of what's under it)
    W.rooms['CrackedRoom'].holes['floor'] += [(-40, -34, -112, -106), (-50, -47, -108, -105)]
    W.rooms['Undercroft'].holes['ceil'].append((-40, -34, -112, -106))

    # ------------------------------------------------------------ Landing
    S.node('DropSpawn', type_='Node3D', props={'transform': xf((0, 3, 0)), 'script': W.scr('door_spawn'),
                                               'spawn_id': SN('well_drop'), 'is_dungeon_start': True})
    ladder_mat = S.sub('StandardMaterial3D', {'transparency': 1, 'albedo_color': color(0.73, 0.73, 0.73), 'albedo_texture': W.tex['ladder'],
                                              'uv1_scale': vec3(1, 3.5, 1)}, sid='Mat_LadderOut')
    out = S.node('ClimbOutLadder', type_='StaticBody3D', props={'transform': xf((0, 0, 5.7)), 'script': W.scr('door'),
                                                                 'target_level': 'res://world/chesburg.tscn', 'target_spawn_id': SN('well_exit'),
                                                                 'prompt_text': 'Press E to climb out'})
    S.node('Collision', out, type_='CollisionShape3D', props={'transform': xf((0, 1, 0)), 'shape': W.shape(1.2, 2, 0.3)})
    S.node('Mesh', out, type_='MeshInstance3D', props={'transform': xf((0, 3.5, 0.15)), 'material_override': ladder_mat,
                                                       'mesh': S.sub('BoxMesh', {'size': vec3(1.2, 7, 0.1)})})
    gx = (gate[0] + gate[1]) / 2
    S.node('ShortcutGate', type_='StaticBody3D', props={'transform': xf((gx, 0, (gate[4] + gate[5]) / 2), yaw=-90),
                                                        'script': W.scr('barred_gate'), 'gate_flag': SN('well_shortcut_open'),
                                                        'width': gate[5] - gate[4] - 0.1, 'height': 3.5})
    S.node('WellShaft', type_='SpotLight3D', props={'transform': xf((-0.5, 9.5, -0.3), pitch=-90), 'light_color': color(1, 0.95, 0.8),
                                                    'light_energy': 3.0, 'light_volumetric_fog_energy': 2.5, 'shadow_enabled': True,
                                                    'shadow_normal_bias': 2.0, 'shadow_blur': 3.0, 'spot_range': 14.0, 'spot_angle': 18.0,
                                                    'spot_angle_attenuation': 0.6})
    S.node('Bats', type_='Node3D', props={'transform': xf((-0.5, 0.5, -0.3)), 'script': W.scr('well_bats')})
    S.node('ShaftDust', type_='GPUParticles3D', props={'transform': xf((-0.5, 5, -0.3)), 'fixed_fps': 12, 'script': W.scr('ambient_motes'),
                                                       'area_size': vec3(1.6, 8, 1.6), 'mote_count': 30, 'color': color(1, 0.95, 0.8, 0.7),
                                                       'glow_energy': 1.0, 'mote_size': 0.035, 'drift_speed': 0.08})
    W.mist('FloorMistStart', (0, 0.8, 0), (14, 2.5, 14))
    W.torch((-6, 1.8, -3.5), 'W')
    W.torch((6, 1.8, 3.5), 'E')
    W.prop(BUCKET, (-1.4, 0, -1.5), yaw=30)
    W.prop(ROPE_PLANKS, (3.6, 0, -4.2), yaw=200)
    W.prop(WALL_ROPES, (4.0, 3.0, 6), 'N', length=3.0)
    W.prop(WALL_MOSS, (6, 1.3, -1.0), 'E')
    W.prop(COBWEBS, (-5.6, 7, 5.6))
    W.prop(ROOTS, (3.5, 7, -3.5), length=2.5)
    W.prop(HANG_LANTERN, (-3.5, 7, 3.0), length=2.0)
    W.drips(0, 7, 0, (8, 8))

    # ------------------------------------------------------------ Crawlway: crouch under the low part
    W.solid('Stone/Crawlway', 'Lintel', -1.5, 1.5, 1.3, 3.5, -17, -12)
    W.card('well_crouch', ['crouch_pound | Ground | Crouch'], (0, 1.5, -10.5), (3, 3, 2))
    W.crystal(0, 0, -19)
    W.prop(COBWEBS, (1.3, 3.5, -9))
    W.prop(WALL_MOSS, (-1.5, 0.6, -15), 'W')

    # ------------------------------------------------------------ Steps Hall: hops down
    sh = 'StepsHall'
    steps = [W.ledge(sh, 'Balcony', -3, 3, -26, -22, 0),
             W.ledge(sh, 'Step1', 4.5, 8, -27, -23.5, -1.6),
             W.ledge(sh, 'Step2', 5, 8.5, -32.5, -29, -3.2),
             W.ledge(sh, 'Step3', 0, 3.5, -36.5, -33, -4.8),
             W.ledge(sh, 'Step4', -5, -1.5, -38, -34.5, -6.4),
             W.ledge(sh, 'Step5', -10, -6.5, -35, -31.5, -8.0),
             W.ledge(sh, 'Step6', -10, -6.5, -29.5, -26, -9.6)]
    for a, b in zip(steps, steps[1:]):
        W.link(a, b, 'hop')
    W.drawing('DrawRoll', 'roll', (-7, -9.6, -44), 'S')
    W.torch((3.5, 1.8, -22), 'N')
    W.torch((12, -9.5, -38), 'E')
    W.crystal(-8.25, -9.6, -27.75)
    W.crystal(-10.5, -12, -40)
    W.gather(MOSS, (-11, -11.8, -41))
    W.gather(WEB, (11, -11.8, -43))
    W.prop(BONES, (6, -12, -40), yaw=40)
    W.prop(BROKEN_POTS, (9.5, -12, -24), yaw=110)
    W.prop(STALACTITES, (0, 6, -32), length=3.0)
    W.prop(ROOTS, (-6, 6, -24), length=4.0)
    W.prop(HANG_LANTERN, (6, 6, -38), length=5.0)
    W.prop(WALL_ROPES, (12, -6, -30), 'E', length=6.0)
    W.drips(-2, 6, -33, (10, 10), 4)
    W.mist('FloorMistSteps', (0, -11, -33), (22, 3, 20))

    # ------------------------------------------------------------ Roll Gallery: roll, smash pots
    W.card('well_roll', ['roll_dive | Ground | Roll', 'jump | Rolling | Long Jump'], (-16, -10.5, -35.5), (3, 3, 3))
    for x, z in ((-34, -35.6), (-35.2, -34.8), (-36.4, -36.1), (-37.6, -35.2)):
        W.pot((x, -12, z))
    W.torch((-26, -10, -37), 'S')
    W.prop(WALL_MOSS, (-20, -11.4, -34), 'N')
    W.prop(COBWEBS, (-39.6, -8.5, -34.4))
    W.drips(-27, -8.5, -35.5, (10, 2))

    # ------------------------------------------------------------ Trench: long jump, safe
    tr = 'Trench'
    east = W.ledge(tr, 'EastDeck', -48, -42, -46, -26, -12)
    west = W.ledge(tr, 'WestDeck', -60, -53.5, -46, -26, -12)
    W.link(east, west, 'long')
    W.ladder(-48, -15, -43.5, (-1, 0), 3.4)
    W.drawing('DrawLongJump', 'long_jump', (-60, -10.2, -30.5), 'W')
    W.crystal(-57, -12, -40)
    W.torch((-42, -9.5, -29), 'E')
    W.prop(BUCKET, (-50, -15, -30), yaw=10)
    W.prop(ROOTS, (-51, -2, -36), length=3.0)
    W.drips(-50, -2, -36, (8, 14))

    # ------------------------------------------------------------ Chasm: long jump, the test
    ch = 'Chasm'
    east = W.ledge(ch, 'EastDeck', -68, -62, -46, -26, -12)
    west = W.ledge(ch, 'WestDeck', -84, -75, -46, -26, -12)
    W.link(east, west, 'long')
    W.ladder(-68, -20, -43.5, (-1, 0), 8.4)
    yb = S.node('YuleBall', type_='StaticBody3D', props={'transform': xf((-71.5, -19.7, -30)), 'script': W.scr('key_item_pickup'),
                                                         'item_id': SN('yule_ball'), 'pickup_id': SN('yule_ball'),
                                                         'show_when': Raw('Array[StringName]([&"yule_quest_accepted"])'),
                                                         'prompt_text': 'Press E to pick up'})
    S.node('Collision', yb, type_='CollisionShape3D', props={'shape': S.sub('SphereShape3D', {'radius': 0.6})})
    S.node('Mesh', yb, type_='MeshInstance3D', props={
        'material_override': S.sub('StandardMaterial3D', {'albedo_color': color(0.92, 0.22, 0.2), 'emission_enabled': True,
                                                          'emission': color(0.9, 0.3, 0.2), 'emission_energy_multiplier': 0.35}),
        'mesh': S.sub('SphereMesh', {'radius': 0.28, 'height': 0.56})})
    W.crystal(-79, -12, -35.5)
    W.crystal(-71.5, -20, -42, energy=0.8)
    W.gather(SHARD, (-70, -19.8, -44))
    W.torch((-62, -9.5, -29), 'E')
    W.prop(BONES, (-73, -20, -33), yaw=70)
    W.prop(STALACTITES, (-71, -2, -36), length=4.0)
    W.mist('FloorMistChasm', (-71.5, -19, -36), (8, 3, 20))

    # ------------------------------------------------------------ Step Room: pound jump, safe
    sr = 'StepRoom'
    floor = plat('StepFloor', -93, -86, -46, -30, -12)
    step = W.ledge(sr, 'Step', -100, -93, -46, -30, -8.6)
    W.link(floor, step, 'high')
    W.drawing('DrawPoundJump', 'ground_pound_jump', (-93, -10.3, -38), 'W')
    W.card('well_pound_jump', ['crouch_pound | Air | Ground Pound', 'jump | Landing | Pound Jump'], (-89.5, -10.5, -38), (6, 3, 14))
    W.crystal(-97.5, -8.6, -43.5)
    W.torch((-86, -9.5, -33), 'E')
    W.prop(CRATES, (-88, -12, -44.5), yaw=15)
    W.prop(WALL_LADDER, (-90, -12, -30), 'N')

    # ------------------------------------------------------------ Crumble: loose ledges, then a pound jump (test)
    cr = 'Crumble'
    e0 = W.ledge(cr, 'EntryLedge', -104, -93, -52, -48, -8.6)
    k1 = W.crumble('Loose1', -97.5, -8.8, -54.6, -22)
    k2 = W.crumble('Loose2', -95.2, -9.0, -58.4, -22)
    k3 = W.crumble('Loose3', -92.0, -9.2, -61.8, -22)
    n1 = W.ledge(cr, 'Perch', -90, -87, -67, -64, -9.2)
    top = W.ledge(cr, 'HighStep', -90, -84, -72, -67.6, -5.0)
    W.link(e0, k1, 'crumble')
    W.link(k1, k2, 'crumble')
    W.link(k2, k3, 'crumble')
    W.link(k3, n1, 'hop')
    W.link(n1, top, 'high')
    W.ladder(-102, -22, -52, (0, -1), 13.4)
    W.drawing('DrawPoundJump2', 'ground_pound_jump', (-87, -7.2, -67.6), 'S', 2.4, 1.35)
    W.crystal(-86, -5, -70)
    W.crystal(-94, -22, -62, energy=0.8)
    W.torch((-104, -6.5, -50), 'W')
    W.prop(ROOTS, (-95, 0, -58), length=5.0)
    W.prop(COBWEBS, (-103.6, 0, -71.6))
    W.mist('FloorMistCrumble', (-94, -21, -60), (20, 3, 24))

    # ------------------------------------------------------------ Climb Shaft: a short vine (safe), a long one (test)
    cs = 'ClimbShaft'
    W.ledge(cs, 'Balcony', -92, -85, -78, -74, -5)
    W.ledge(cs, 'Nook', -96, -92, -78, -74, -2.4)
    W.vine_on('VineShort', 'W', -77.5, -75.5, -5, -2.4, -92)
    W.ledge(cs, 'SwordLedge', -96, -80, -90, -87, -1)
    W.vine_on('VineLow', 'S', -90, -87, -14, -6, -87)
    W.vine_on('VineHigh', 'S', -87, -84, -7, -1, -87)
    W.pot((-94.5, -2.4, -76.5))
    W.gather(COINS, (-93.5, -2.2, -75))
    W.crystal(-86, -1, -88.5)
    W.crystal(-82, -14, -80, energy=0.8)
    W.torch((-80, -11, -82), 'E')
    W.prop(WALL_MOSS, (-96, -10, -82), 'W')
    W.prop(BONES, (-90, -14, -80), yaw=150)
    W.drips(-88, 2, -82, (10, 10))

    # ------------------------------------------------------------ Sword Room
    S.node('WoodenSwordChest', type_=None, instance=S.ext('PackedScene', 'res://world/chest.tscn'), props={
        'transform': xf((-87, -1, -102.6)), 'chest_id': SN('well_wooden_sword'), 'loot_id': SN('wooden_sword')})
    W.torch((-90.5, 1.0, -104), 'S')
    W.torch((-83.5, 1.0, -104), 'S')
    W.prop(CRATES, (-92.4, -1, -102.5), yaw=80)
    W.prop(BONES, (-82, -1, -94), yaw=10)
    W.prop(DROPPED_LANTERN, (-91.5, -1, -95), yaw=200)
    W.prop(COBWEBS, (-93.6, 5, -103.6))

    # ------------------------------------------------------------ Arena: the first fight, cracked walls
    ar = 'Arena'
    W.ledge(ar, 'DropLedge', -78, -75, -101, -95, -1)
    W.slime('well_slime_1', (-64, -16, -101))
    W.cracked('ArenaWall', arena_plug, DIVE, 'well_arena_wall')   # fills the doorway, flush with both faces
    W.drawing('DrawAirDive', 'air_dive', (-54, -13.8, -95.5), 'E')
    W.card('well_smash_walls', ['roll_dive | Ground | Roll into cracked walls', 'roll_dive | Air | Or Air Dive into them'],
           (-57.5, -14.5, -101), (6, 3, 8))
    for x, z, s in ((-71, -90.6, 0.35), (-66.2, -90.8, 0.3), (-69.5, -91.4, 0.22), (-67.6, -91.6, 0.18)):
        W.rubble(x, -16, z, s)
    W.crystal(-56.5, -16, -96)
    W.crystal(-68.5, -16, -86, energy=0.8)
    W.torch((-78, -12.5, -106), 'W')
    W.torch((-66, -12.5, -112), 'S')
    W.prop(BONES, (-72, -16, -108), yaw=30)
    W.prop(BROKEN_POTS, (-58, -16, -110), yaw=260)
    W.prop(STALACTITES, (-66, 3, -101), length=5.0)
    W.prop(HANG_LANTERN, (-60, 3, -106), length=7.0)
    W.gather(COINS, (-68, -15.8, -86.5))
    W.pot((-70, -16, -85))
    W.mist('FloorMistArena', (-66, -15, -101), (24, 2.5, 22))

    # ------------------------------------------------------------ Cracked Room: pound through floors
    W.cracked('LittleCrack', (-50, -47, -16.5, -16, -108, -105), POUND)
    W.gather(COINS, (-48.5, -17.3, -106.5))
    W.cracked('BigCrack', (-40, -34, -16.6, -16, -112, -106), POUND, 'well_cracked_floor')
    W.card('well_pound_floors', ['crouch_pound | Air | Ground Pound cracked floors'], (-49.5, -14.5, -101), (4, 3, 8))
    W.crystal(-42, -16, -108)
    W.torch((-34, -12.5, -98), 'E')
    W.prop(CRATES, (-36, -16, -94), yaw=200)
    W.prop(WALL_ROPES, (-52, -12, -110), 'W', length=4.0)

    # ------------------------------------------------------------ Undercroft: a second slime
    W.slime('well_slime_2', (-30, -34, -112))
    W.crystal(-35, -34, -103.5 - 1.5)
    W.torch((-44, -30, -110), 'W')
    W.torch((-26, -30, -114), 'E')
    W.gather(MOSS, (-42.5, -33.8, -116.5))
    W.gather(WEB, (-27.5, -33.8, -117))
    W.pot((-43, -34, -105))
    W.pot((-42, -34, -106.2))
    W.prop(BONES, (-38, -34, -116), yaw=90)
    W.prop(ROOTS, (-30, -18, -108), length=6.0)
    W.drips(-35, -18, -110, (14, 10), 4)

    # ------------------------------------------------------------ Dive Gallery: dive through a cracked plug (test)
    dg = 'DiveGallery'
    d0 = W.ledge(dg, 'Takeoff', -44, -26, -102, -96, -34)
    for (a0, a1, b0, b1) in carve(-44, -26, -44, -18, [(-37, -33, -34, -29.5)]):
        W.solid('Stone/DiveGallery', 'PlugWall', a0, a1, b0, b1, -90, -89)
    W.cracked('DivePlug', (-37, -33, -34, -29.5, -90, -89), DIVE, 'well_dive_wall')   # tall enough for a jump-and-dive's arc
    d1 = W.ledge(dg, 'FarSide', -44, -26, -89, -80, -34)
    W.link(d0, d1, 'dive')
    W.ladder(-28, -44, -96, (0, 1), 10.4)
    W.drawing('DrawAirDive2', 'air_dive', (-40.5, -31.2, -90), 'N')
    W.torch((-44, -31, -99), 'W')
    W.torch((-26, -31, -99), 'E')
    W.crystal(-35, -44, -93, energy=0.9)
    W.crystal(-35, -34, -84)
    W.mist('FloorMistDive', (-35, -43, -93), (18, 3, 6))

    # ------------------------------------------------------------ Gauntlet: everything, over water
    ga = 'Gauntlet'
    g0 = W.ledge(ga, 'Start', -44, -30, -78, -73, -34)
    g1 = W.ledge(ga, 'Across', -44, -34, -66.5, -61, -34.4)
    q1 = W.crumble('GLoose1', -30.7, -34.6, -63.75, -48)
    q2 = W.crumble('GLoose2', -27.5, -34.8, -60.6, -48)
    q3 = W.crumble('GLoose3', -24.2, -35.0, -57.4, -48)
    p1 = W.ledge(ga, 'Perch', -24, -20, -54, -49.5, -35)
    t1 = W.ledge(ga, 'Walk', -26, -20, -49, -36, -30.8)
    W.ledge(ga, 'Tower', -30, -20, -36, -31, -22)
    tower = plat('Tower', -30, -20, -36, -31, -22)
    W.vine_on('GVine', 'N', -26, -23, -30.8, -22, -36)
    for (a0, a1, b0, b1) in carve(-44, -20, -48, -17, [(-27, -23, -22, -17.5)]):
        W.solid('Stone/Gauntlet', 'PlugWall', a0, a1, b0, b1, -26, -25)
    W.cracked('GauntletPlug', (-27, -23, -22, -17.5, -26, -25), DIVE, 'well_gauntlet_wall')
    fin = W.ledge(ga, 'Last', -44, -20, -25, -20, -22)
    W.link(g0, g1, 'long')
    W.link(g1, q1, 'crumble')
    W.link(q1, q2, 'crumble')
    W.link(q2, q3, 'crumble')
    W.link(q3, p1, 'hop')
    W.link(p1, t1, 'high')
    W.link(tower, plat('Last', -28, -22, -25, -20, -22), 'dive')   # aimed at the plug
    W.ladder(-30, -48, -75.5, (1, 0), 14.4)    # out of the water at the start
    W.ladder(-26, -48, -40, (-1, 0), 17.6)     # and halfway
    W.water('ChannelWater', -44, -20, -78, -20, -45, 3)
    W.drawing('DrawLongJump2', 'long_jump', (-39, -36.4, -66.5), 'N', 2.4, 1.35)
    W.drawing('DrawPoundJump3', 'ground_pound_jump', (-23, -33.2, -49), 'N', 2.4, 1.35)
    W.drawing('DrawAirDive3', 'air_dive', (-33, -20.4, -26), 'N', 2.4, 1.35)
    W.crystal(-39, -34.4, -64)
    W.crystal(-22, -35, -52)
    W.crystal(-22, -30.8, -38)
    W.crystal(-22, -22, -33)
    W.crystal(-30, -22, -22.5)
    W.torch((-44, -31, -76), 'W')
    W.torch((-20, -27, -44), 'E')
    S.node('GauntletChest', instance=S.ext('PackedScene', 'res://world/chest.tscn'), props={
        'transform': xf((-42.4, -22, -22.5), yaw=90), 'chest_id': SN('well_gauntlet_chest'), 'loot_id': SN('glow_shard'), 'loot_count': 2})
    W.prop(STALACTITES, (-32, -17, -60), length=4.0)
    W.prop(ROOTS, (-36, -17, -44), length=5.0)
    W.prop(HANG_LANTERN, (-38, -17, -32), length=6.0)
    W.drips(-32, -17, -50, (20, 40), 6)
    W.mist('FloorMistGauntlet', (-32, -44.5, -49), (24, 3, 58))

    # ------------------------------------------------------------ Grotto: the Water Spirits
    gr = 'Grotto'
    W.ledge(gr, 'Balcony', -32, -24, -18, -14, -22)
    W.ledge(gr, 'Island', -30, -26, -6, -2, -30.6)
    W.ledge(gr, 'Shore', -20, -16, -6, 2, -30.6)
    W.water('Water', -40, -16, -18, 6, -31, 3)
    sp = S.node('WaterSpirits', type_='StaticBody3D', props={'transform': xf((-28, -30.6, -4), yaw=90), 'script': W.scr('key_item_pickup'),
                                                              'item_id': SN('water_spirits'), 'pickup_id': SN('well_water_spirits'),
                                                              'prompt_text': 'Press E to take', 'prompt_height': 2.2})
    S.node('Collision', sp, type_='CollisionShape3D', props={'transform': xf((0, 1.2, 0)), 'shape': S.sub('SphereShape3D', {})})
    S.node('Spirits', sp, instance=S.ext('PackedScene', 'res://world/water_spirit.tscn'), props={'transform': xf((0, 1.2, 0), scale=1.4)})
    S.node('Glow', sp, type_='OmniLight3D', props={'transform': xf((0, 1.4, 0)), 'light_color': color(0.5, 0.9, 1), 'light_energy': 3.0,
                                                  'shadow_enabled': True, 'omni_range': 9.0})
    S.node('SpiritMotes', type_='GPUParticles3D', props={'transform': xf((-28, -28.1, -4)), 'fixed_fps': 12, 'script': W.scr('ambient_motes'),
                                                         'area_size': vec3(12, 6, 12), 'mote_count': 45, 'color': color(0.6, 1, 0.95, 0.85),
                                                         'glow_energy': 1.8, 'drift_speed': 0.14})
    W.mist('FloorMistSpirits', (-28, -30.5, -6), (22, 3, 24))
    W.crystal(-28, -22, -15.5)
    W.crystal(-18, -30.6, -4.5)
    W.crystal(-38.5, -34, 4.5, energy=1.4, rng=7.0)
    W.crystal(-17.5, -34, -16.5, energy=1.4, rng=7.0)
    W.torch((-16, -28.6, -5.5), 'E')
    W.gather(MOSS, (-17, -30.4, 1))
    for x, z, l in ((-34, -8, 6.0), (-22, 0, 8.0), (-30, 2, 5.0), (-24, -12, 7.0), (-36, -2, 9.0)):
        W.prop(STALACTITES, (x, -10, z), length=l)
    W.prop(ROOTS, (-28, -10, -14), length=6.0)
    W.drips(-28, -10, -6, (20, 20), 6)

    # ------------------------------------------------------------ Exit Shaft: up, and through the gate
    W.ledge('ExitShaft', 'Top', -14, -8, -1, 4, 0)
    W.ladder(-11, -30.6, -1, (0, -1), 31.0)
    W.torch((-14, 1.8, 1.5), 'W')
    W.crystal(-12, -30.6, -3)
    W.prop(WALL_MOSS, (-8, -20, -3), 'E')
    W.prop(WALL_ROPES, (-14, -12, -2.5), 'W', length=8.0)

    # ------------------------------------------------------------ the well's own scripts
    W.build_shells()
    S.node('WellLights', type_='Node', props={'script': W.scr('well_lights')})
    S.node('CaveGlimmers', type_='Node3D', props={'script': W.scr('cave_glimmers')})
    S.node('WaterLife', type_='Node3D', props={'script': W.scr('water_life')})
    S.node('Atmosphere', type_='Node', props={'script': W.scr('well_atmosphere'), 'top_y': 3.0, 'bottom_y': -34.0})
    S.node('DeathPit', type_='Area3D', props={'transform': xf((-50, -60, -55)), 'script': W.scr('eject_pit'), 'size': vec3(160, 4, 160)})
    S.node('EditorPreviewLight', type_='Node', props={'script': W.scr('editor_preview_light')})
    return W


def main():
    W = build()
    W.S.write(OUT)
    print('rooms %d, jumps %d, wrote %s %d nodes' % (len(W.rooms), len(W.tests), OUT, len(W.S.nodes)))
    if os.environ.get('WELL_TESTS'):
        json.dump(W.tests, open(os.environ['WELL_TESTS'], 'w'), indent=1)


if __name__ == '__main__':
    main()
