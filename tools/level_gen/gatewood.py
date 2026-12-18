"""The Gatewood: the walled-in woods between Chesburg's gate and the Outskirts' valley, built
into Chesburg's hill (x -48..48, z 118..256 in outskirts.py's space). Leaving Chesburg you
come out into a yard under its gate, hemmed in by cliffs with the range towering behind them,
and the valley isn't in sight yet:

         CHESBURG'S GATE (z 249.5; the town itself is its vista beyond)
    +----------------- the ARRIVAL YARD (z 232..246) ------------------+
    | rim | THE MAZE (x -40..27, z 176..228): a forest maze   | ridge | THE   |
    |     | of tall overgrown rock walls, trees on top, slimes |       | OLD   |
    |     | in its clearings, a chest at its far dead end      |       | ROAD  |
    |     |------------- exit (col 6) -----------------------  |       | (the  |
    |     | THE HOLLOW (z 142..174): a pit 7 m deep, crossed on|       | short |
    |     | pillars - hops, a long jump, loose rock, a pound   |       | cut)  |
    |     | jump, a plank bridge, hops down; a mushroom up to a|       |       |
    |     | perch with a chest. Falling in: a ladder back up.  |       |       |
    |     +------------------- ledge -------------------------+-------+[bar]  |
    +---------- the GATE YARD (z 122..138) -> the old gate (z 120) -> the valley ---+

The old road (x 32..40) runs straight from the gate yard to the arrival yard, but a plank gate
at its south end is barred on the gate yard's side: it opens (for good) once you've come the
long way round, and from then on it's the quick way in and out.

The walls are kept taller than the player can get up (a pound jump tops out at 6.25 m), so the
maze can't be walked over; every jump in the Hollow is within the reach route.py holds the
mountain climbs to."""
import math
import random
import landforms as L
from route import max_gap
from tscn import Raw, SN, xf, vec3, color

# ---------------------------------------------------------------- layout (outskirts.py's space)
RIM_IN, RIM_OUT = 40.0, 52.0          # the side cliffs: their inner faces at x = +-40
Z_SOUTH, Z_NORTH = 118.0, 256.0
GATE_Z = 120.0                        # the old gate onto the valley (TownGate, yaw 180)
CHESBURG_GATE_Z = 249.5               # Chesburg's own gate (its arch, where its FieldGate meets ours)
YARD_N = (-40.0, 40.0, 232.0, 246.0)  # the arrival yard
YARD_S = (-10.0, 40.0, 122.0, 138.0)  # the gate yard
LANE = (32.0, 40.0, 138.0, 232.0)     # the old road (the shortcut)
MAZE = (-40.0, 27.0, 176.0, 228.0)
HOLLOW = (-40.0, 27.0, 142.0, 173.8)  # the pit
PIT_Y = -7.0
LEDGE_Y = 4.5                         # the wall between the Hollow and the gate yard
COLS, ROWS = 8, 6
ENTRANCE_COL, EXIT_COL = 1, 6
WALL_T = 3.0
WALL_H = (17.2, 19.6)                 # maze walls: well over a pound jump (6.25 m) from a stump (1.6 m), with room to spare
POST_H = (19.6, 23.0)
_DRESS_WALL_T = 2.2                   # frozen at the original WALL_T: see dress()'s foot-count comment
SHORTCUT_FLAG = 'gatewood_shortcut_open'
REGION = 'Chesburg Outskirts'

PX = (MAZE[1] - MAZE[0]) / COLS
PZ = (MAZE[3] - MAZE[2]) / ROWS


class Gatewood:
    def __init__(self, kit, assets, seed=2024):
        self.K, self.S, self.F = kit, kit.S, kit.F
        self.A = assets                # dict: trees, bush, berry, grass, flowers, flower_names, rocks, log, stumps
        self.rng = random.Random(seed)
        self.T = 'Terrain/Gatewood'
        self.P = 'Props/Gatewood'
        self.wind = kit.scr('foliage_wind')
        for g in ('Rim', 'Floor', 'Maze', 'Hollow', 'Ridges'):
            kit.group('%s/%s' % (self.T, g))
        kit.group(self.P)
        # grass, flowers, bushes, logs: too small and too many to bake into Chesburg's view out of its gate
        self.S.node('Plants', self.P, type_='Node3D', groups=['no_vista'])
        kit.group('%s/Interactives' % self.P)

    # ---------------------------------------------------------------- the whole thing
    def build(self):
        self.floors()
        self.rim()
        self.ridges()
        self.maze()
        self.hollow()
        self.shortcut()
        self.dress()
        self.F.reserve(-RIM_OUT, RIM_OUT, Z_SOUTH, Z_NORTH)   # nothing else scatters in here

    def block(self, mat, x0, x1, y0, y1, z0, z1, sub, name, yaw=0.0):
        return self.K.block(mat, x0, x1, y0, y1, z0, z1, parent='%s/%s' % (self.T, sub), yaw=yaw, name=name)

    def hedge(self, x0, x1, z0, z1, y0, top, name, stone=None):
        """A wall of the maze, tall as a house: mossy grey stone (moss on top) or a hedge, mixed so
        the maze isn't one green."""
        if stone is None:
            stone = self.rng.random() < 0.55
        if stone:
            self.K.layer(self.K.ROCK, self.K.NC_GRASS, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, top, parent='%s/Maze' % self.T, name=name)
        else:
            self.K.block(self.K.GRASS, x0, x1, y0, top, z0, z1, parent='%s/Maze' % self.T, name=name)

    def rock(self, x0, x1, z0, z1, y0, top, sub, name, yaw=0.0, cap=None):
        """An overgrown rock body: grass on top (a decal: walls aren't for standing on)."""
        self.K.layer(self.K.ROCK, self.K.NC_GRASS if cap is None else cap, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, top,
                     yaw=yaw, parent='%s/%s' % (self.T, sub), name=name)

    # ---------------------------------------------------------------- ground
    def floors(self):
        K, G = self.K, self.K.GRASS
        tiles = [(YARD_N[0], YARD_N[1], YARD_N[2], YARD_N[3]), (-21.0, 21.0, YARD_N[3], Z_NORTH),                 # under Chesburg's gate
                 (YARD_S[0], YARD_S[1], YARD_S[2], YARD_S[3]), (-21.5, 21.5, Z_SOUTH, YARD_S[2]),                  # under the old gate, its walls' feet
                 (LANE[0], LANE[1], LANE[2], LANE[3]), (MAZE[0], MAZE[1], MAZE[2], YARD_N[2])]   # the maze's floor runs on under its way in
        for (x0, x1, z0, z1) in tiles:
            K.tiles(G, x0, x1, z0, z1, -3.0, 0.0, 'Floor', parent='%s/Floor' % self.T)
        # in small pieces: the dirt texture is drawn for blocks a few metres across, and smears on bigger ones
        K.tiles(K.DIRT, HOLLOW[0], HOLLOW[1], HOLLOW[2], HOLLOW[3], PIT_Y - 3.0, PIT_Y, 'PitFloor', parent='%s/Floor' % self.T, piece=6.0)
        # the old road, and a worn trail across each yard
        for (x, z0, z1) in ((36.0, LANE[2] - 0.5, LANE[3] + 4.0), (0.0, GATE_Z - 3.0, YARD_S[3] - 4.0)):
            K.slab(K.NC_ROCK, x, (z0 + z1) / 2, 3.8, z1 - z0, 0.13, parent='%s/Floor' % self.T, name='OldRoad')
        K.slab(K.NC_ROCK, 18.0, 133.0, 36.0, 3.4, 0.13, parent='%s/Floor' % self.T, name='OldRoad')    # the road's bend into the lane
        for (x0, z0, x1, z1) in ((0.0, 246.0, -27.0, 234.0), (-27.0, 234.0, -27.0, 228.5)):            # from Chesburg's gate to the maze
            ln = math.hypot(x1 - x0, z1 - z0)
            K.slab(K.NC_MUD, (x0 + x1) / 2, (z0 + z1) / 2, 2.6, ln + 1.6, 0.12, yaw=math.degrees(math.atan2(x1 - x0, z1 - z0)),
                   parent='%s/Floor' % self.T, name='Trail')

    # ---------------------------------------------------------------- the cliffs round it all
    def rim(self):
        rng = self.rng
        for side in (-1, 1):
            x0, x1 = sorted((side * RIM_IN, side * RIM_OUT))
            z = Z_SOUTH
            while z < Z_NORTH:
                z2 = min(z + rng.uniform(9, 16), Z_NORTH)
                t = (z - Z_SOUTH) / (Z_NORTH - Z_SOUTH)
                top = 76.0 if z < 126 else 80.0 + 60.0 * t + rng.uniform(-8, 18)
                self.rock(x0, x1, z, z2, -14.0, top, 'Rim', 'Cliff')
                if z > 130 and rng.random() < 0.6:   # a buttress jutting out of the face, below the top
                    d = rng.uniform(1.0, 2.4)
                    if self._bulge_ok(z, z2):
                        bx0, bx1 = sorted((side * RIM_IN, side * (RIM_IN - d)))
                        self.rock(bx0, bx1, z + 1.0, z2 - 1.0, -2.0, top * rng.uniform(0.35, 0.75), 'Rim', 'Buttress')
                if rng.random() < 0.35:
                    self.tree((x0 + x1) / 2, (z + z2) / 2, top, rng.uniform(1.0, 1.5))
                z = z2
        for side in (-1, 1):   # beside the old gate (its walls stand in front), and beside Chesburg's
            x0, x1 = sorted((side * 21.0, side * RIM_IN))
            self.rock(x0, x1, Z_SOUTH, 124.0, -14.0, 76.0, 'Rim', 'GateCliff')
            x0, x1 = sorted((side * 20.0, side * RIM_IN))
            self.rock(x0, x1, 246.0, Z_NORTH, -14.0, rng.uniform(88, 104), 'Rim', 'GateCliff')
        # the block west of the gate yard (between it and the Hollow's corner)
        self.rock(-RIM_IN, YARD_S[0], GATE_Z + 1.0, HOLLOW[2], -14.0, 24.0, 'Rim', 'Shoulder')

    def _bulge_ok(self, z0, z1):
        """No buttress where it would crowd the Hollow's pillars, the barred gate or a yard's way in."""
        for (a, b) in ((150.0, 173.0), (132.0, 146.0), (226.0, 248.0)):
            if z1 > a and z0 < b:
                return False
        return True

    # ---------------------------------------------------------------- the ridges between the parts
    def ridges(self):
        rng = self.rng
        z = LANE[2]
        while z < LANE[3]:   # between the maze/Hollow and the old road
            z2 = min(z + rng.uniform(10, 15), LANE[3])
            top = rng.uniform(10.0, 13.0)
            self.rock(MAZE[1], LANE[0], z, z2, -14.0, top, 'Ridges', 'Ridge')
            for k in range(2):
                if rng.random() < 0.7:
                    self.tree((MAZE[1] + LANE[0]) / 2, z + (k + 0.5) * (z2 - z) / 2, top, rng.uniform(0.9, 1.3))
            z = z2
        # between the arrival yard and the maze, with the way in. The loop below steps in random
        # strides, so how many times it runs depends on exactly where it stops (gx0/gx1) — frozen
        # at the original WALL_T so retuning the wall's thickness can't nudge that count (see the
        # same note in dress()). It's a yard ridge a hair short of the real gap either way; nothing
        # a 0.4 m margin there would show.
        gx0, gx1 = self._gap_x(ENTRANCE_COL, _DRESS_WALL_T)
        for (x0, x1) in ((MAZE[0], gx0), (gx1, MAZE[1])):
            x = x0
            while x < x1 - 0.1:
                x2 = min(x + rng.uniform(8, 13), x1)
                top = rng.uniform(9.5, 12.0)
                self.rock(x, x2, MAZE[3], YARD_N[2], -3.0, top, 'Ridges', 'YardWall')
                if rng.random() < 0.7:
                    self.tree((x + x2) / 2, (MAZE[3] + YARD_N[2]) / 2, top, rng.uniform(0.9, 1.3))
                x = x2
        # between the maze and the Hollow, with the way out (a cliff down into the pit)
        ex0, ex1 = self._gap_x(EXIT_COL)
        for (x0, x1) in ((MAZE[0], ex0), (ex1, MAZE[1])):
            if x1 - x0 > 0.1:
                self.rock(x0, x1, HOLLOW[3], MAZE[2] + WALL_T / 2, PIT_Y - 0.5, rng.uniform(*WALL_H), 'Ridges', 'HollowWall')
        # between the Hollow and the gate yard: a ledge you come down off at the end
        self.rock(YARD_S[0], MAZE[1], YARD_S[3], HOLLOW[2], PIT_Y - 0.5, LEDGE_Y, 'Ridges', 'Ledge', cap=self.K.GRASS)
        L.stairs(self.K, (10.0, LEDGE_Y, YARD_S[3]), (10.0, 0.0, YARD_S[3] - 6.0), 3.0, self.K.ROCK, '%s/Ridges' % self.T)

    def _gap_x(self, col, wall_t=WALL_T):
        """The way through a maze boundary at column `col` (x0, x1)."""
        return MAZE[0] + col * PX + wall_t / 2, MAZE[0] + (col + 1) * PX - wall_t / 2

    # ---------------------------------------------------------------- the maze
    def cell_xz(self, c, r):
        return MAZE[0] + (c + 0.5) * PX, MAZE[3] - (r + 0.5) * PZ

    def maze(self):
        """A maze on a COLS x ROWS grid (row 0 by the arrival yard), carved depth first from the
        way in until the way through is long, then opened up a little: a few extra gaps (so it
        isn't all dead ends) and two clearings (2 x 2 cells, for the slimes)."""
        for k in range(200):
            r = random.Random(9100 + k)
            open_ = self._carve(r)
            path = self._solve(open_)
            if len(path) >= 22:
                break
        self.maze_rng, self.open, self.path = r, open_, path
        print('gatewood maze: seed %d, way through %d cells' % (9100 + k, len(path)))
        on_path = set(path)
        # a few extra gaps off the way through, and the clearings
        walls = [w for w in self._all_walls() if w not in open_]
        r.shuffle(walls)
        for w in walls[:5]:
            open_.add(w)
        self.clearings = []
        for _ in range(60):
            c, rr = r.randrange(0, COLS - 1), r.randrange(1, ROWS - 2)
            cells = {(c, rr), (c + 1, rr), (c, rr + 1), (c + 1, rr + 1)}
            if any(abs(c - a) < 3 and abs(rr - b) < 2 for (a, b) in self.clearings) or (ENTRANCE_COL, 0) in cells:
                continue
            self.clearings.append((c, rr))
            for w in self._inner_walls(c, rr):
                open_.add(w)
            if len(self.clearings) == 2:
                break
        self._write_maze(open_, on_path)

    def _all_walls(self):
        out = []
        for c in range(COLS):
            for r in range(ROWS):
                if c + 1 < COLS:
                    out.append(((c, r), (c + 1, r)))
                if r + 1 < ROWS:
                    out.append(((c, r), (c, r + 1)))
        return out

    def _inner_walls(self, c, r):
        return [((c, r), (c + 1, r)), ((c, r + 1), (c + 1, r + 1)), ((c, r), (c, r + 1)), ((c + 1, r), (c + 1, r + 1))]

    def _carve(self, r):
        start = (ENTRANCE_COL, 0)
        seen, stack, open_ = {start}, [start], set()
        while stack:
            c, rr = stack[-1]
            nbrs = [(c + dc, rr + dr) for (dc, dr) in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= c + dc < COLS and 0 <= rr + dr < ROWS and (c + dc, rr + dr) not in seen]
            if not nbrs:
                stack.pop()
                continue
            n = r.choice(nbrs)
            open_.add(tuple(sorted(((c, rr), n))))
            seen.add(n)
            stack.append(n)
        return open_

    def _nbrs(self, open_, cell):
        c, r = cell
        for (dc, dr) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c + dc, r + dr)
            if tuple(sorted((cell, n))) in open_:
                yield n

    def _solve(self, open_, start=(ENTRANCE_COL, 0), goal=(EXIT_COL, ROWS - 1)):
        prev, todo = {start: None}, [start]
        while todo:
            cur = todo.pop(0)
            for n in self._nbrs(open_, cur):
                if n not in prev:
                    prev[n] = cur
                    todo.append(n)
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        return path[::-1]

    def _write_maze(self, open_, on_path):
        rng, x0, z1 = self.rng, MAZE[0], MAZE[3]
        self.raised = self.path[len(self.path) // 2]   # the cell gone up a step (see _raised_cell)
        rc, rr = self.raised
        STEP_WALL = (20.8, 23.0)   # round the step: well over a pound jump from its top (3.2 + 6.25 m)
        clear_centres = {(c + 1, r + 1) for (c, r) in self.clearings}   # the post in a clearing's middle goes
        self.posts = []
        for i in range(1, COLS):
            for j in range(1, ROWS):
                if (i, j) in clear_centres:
                    continue
                x, z = x0 + i * PX, z1 - j * PZ
                top = rng.uniform(*(STEP_WALL if i in (rc, rc + 1) and j in (rr, rr + 1) else POST_H))
                self.hedge(x - WALL_T / 2, x + WALL_T / 2, z - WALL_T / 2, z + WALL_T / 2, -3.0, top, 'Post', stone=True)
                self.posts.append((x, z, top))
        self.wall_tops = []
        for w in self._all_walls():
            if w in open_:
                continue
            (c, r), (c2, r2) = w
            top = rng.uniform(*(STEP_WALL if self.raised in w[:2] else WALL_H))
            if c2 != c:   # a wall along z, on the line x = x0 + c2 * PX
                x = x0 + c2 * PX
                za, zb = z1 - (r + 1) * PZ, z1 - r * PZ
                za += WALL_T / 2 if r + 1 < ROWS else 0.0
                zb -= WALL_T / 2 if r > 0 else 0.0
                self.hedge(x - WALL_T / 2, x + WALL_T / 2, za, zb, -3.0, top, 'Wall')
                # The frozen-thickness length (below) decides the foot-dressing count in dress();
                # the real one (za/zb) only ever positions things — see dress()'s comment.
                dza = z1 - (r + 1) * PZ + (_DRESS_WALL_T / 2 if r + 1 < ROWS else 0.0)
                dzb = z1 - r * PZ - (_DRESS_WALL_T / 2 if r > 0 else 0.0)
                self.wall_tops.append((x, (za + zb) / 2, top, 90, zb - za, dzb - dza))
            else:         # a wall along x, on the line z = z1 - r2 * PZ
                z = z1 - r2 * PZ
                xa, xb = x0 + c * PX, x0 + (c + 1) * PX
                xa += WALL_T / 2 if c > 0 else 0.0
                xb -= WALL_T / 2 if c + 1 < COLS else 0.0
                self.hedge(xa, xb, z - WALL_T / 2, z + WALL_T / 2, -3.0, top, 'Wall')
                dxa = x0 + c * PX + (_DRESS_WALL_T / 2 if c > 0 else 0.0)
                dxb = x0 + (c + 1) * PX - (_DRESS_WALL_T / 2 if c + 1 < COLS else 0.0)
                self.wall_tops.append(((xa + xb) / 2, z, top, 0, xb - xa, dxb - dxa))
        # on the way through: two fallen logs to hop, and one cell gone up a step (a stump each side)
        path = self.path
        for i in (len(path) // 4, (3 * len(path)) // 4):
            self._log_across(path[i], path[i + 1])
        self._raised_cell(self.raised, open_)

    def _gap_centre(self, a, b):
        (ax, az), (bx, bz) = self.cell_xz(*a), self.cell_xz(*b)
        return (ax + bx) / 2, (az + bz) / 2, (90 if a[0] != b[0] else 0)   # lying across the way

    def _log_across(self, a, b):
        x, z, yaw = self._gap_centre(a, b)
        s = 2.1   # log.glb's box collision: 6.2 m long, 0.9 m tall at this scale
        self.S.node('FallenLog', '%s/Plants' % self.P, instance=self.A['log'], props={'transform': xf((x, 0.6, z), yaw=yaw + self.rng.uniform(-6, 6), scale=s)})

    def _raised_cell(self, cell, open_):
        """A cell filled up to 3.2 m (two hops), with a stump at each way in."""
        c, r = cell
        cx, cz = self.cell_xz(c, r)
        self.rock(cx - PX / 2, cx + PX / 2, cz - PZ / 2, cz + PZ / 2, -3.0, 3.2, 'Maze', 'Step', cap=self.K.GRASS)   # its sides go into the walls
        for n in self._nbrs(open_, cell):
            dx, dz = n[0] - c, n[1] - r
            dz = -dz   # rows count southwards
            sx, sz = cx + dx * (PX / 2 + 1.4), cz + dz * (PZ / 2 + 1.4)
            L.pillar(self.K, sx, sz, 2.2, -1.0, 1.6, self.K.ROCK, self.K.GRASS, '%s/Maze' % self.T, name='Stump')
            fx, fz = cx + dx * PX, cz + dz * PZ   # for the harness: the floor of the cell next door, its stump, the step
            floor = {'name': 'Floor', 'x': fx, 'z': fz, 'x0': fx - 1.5, 'x1': fx + 1.5, 'z0': fz - 1.5, 'z1': fz + 1.5, 'top': 0.0}
            stump = {'name': 'Stump', 'x': sx, 'z': sz, 'x0': sx - 1.1, 'x1': sx + 1.1, 'z0': sz - 1.1, 'z1': sz + 1.1, 'top': 1.6}
            step = {'name': 'Step', 'x': cx, 'z': cz, 'x0': cx - PX / 2 + 1.2, 'x1': cx + PX / 2 - 1.2, 'z0': cz - PZ / 2 + 1.2, 'z1': cz + PZ / 2 - 1.2, 'top': 3.2}
            self.tests = getattr(self, 'tests', []) + [{'kind': 'hop', 'a': floor, 'b': stump}, {'kind': 'hop', 'a': stump, 'b': step}]
        self.raised = cell

    # ---------------------------------------------------------------- the Hollow
    def hollow(self):
        """Pillars across the pit, each one move from the last (checked against the player's
        reach), then down onto the ledge over the gate yard."""
        K, G, H = self.K, self.K.GRASS, '%s/Hollow' % self.T
        ex0, ex1 = self._gap_x(EXIT_COL)
        sx = (ex0 + ex1) / 2
        # where you come out of the maze: a ledge with a checkpoint, and a ladder up from the pit
        start = self._plat('Start', sx, 171.65, 6.1, 8.7, 0.0)   # up to the maze's floor (z 176)
        K.ladder(sx + 1.6, PIT_Y, start['z0'] - 0.2, 180, -PIT_Y + 0.6, parent=H)
        course = [   # (name, x, z, size x, size z, top, move from the last)
            ('Stump', 8.9, 169.6, 3.0, 3.0, 0.6, 'hop'),
            ('Stump', 4.4, 168.3, 3.0, 3.0, 1.3, 'hop'),
            ('Stump', -0.4, 169.8, 3.0, 3.0, 0.8, 'hop'),
            ('Stump', -5.0, 168.4, 3.4, 3.4, 1.6, 'hop'),
            ('FlatRock', -15.5, 168.4, 5.0, 5.0, 1.6, 'long'),
            ('Loose', -21.4, 168.8, 2.6, 2.6, 1.9, 'crumble'),
            ('Loose', -25.6, 167.6, 2.6, 2.6, 2.1, 'crumble'),
            ('Loose', -29.6, 168.8, 2.6, 2.6, 2.2, 'crumble'),
            ('Pillar', -34.5, 165.0, 5.0, 5.0, 2.4, 'hop'),
            ('Tall', -34.5, 159.3, 5.0, 5.0, 6.0, 'high'),
            ('BridgeEnd', -14.0, 157.0, 4.0, 4.0, 6.0, 'bridge'),
            ('Stump', -9.0, 156.0, 3.2, 3.2, 5.0, 'hop'),
            ('Stump', -4.0, 154.6, 3.0, 3.0, 4.2, 'hop'),
            ('Stump', 1.0, 155.8, 3.0, 3.0, 3.4, 'hop'),
            ('Stump', 6.0, 154.4, 3.4, 3.4, 3.4, 'hop'),
            ('Stump', 6.0, 149.6, 3.0, 3.0, 3.8, 'hop'),
            ('Stump', 6.0, 145.0, 3.0, 3.0, 4.2, 'hop'),
        ]
        last = start
        self.hints = []
        for (nm, x, z, w, d, top, move) in course:
            p = self._plat(nm, x, z, w, d, top, loose=(move == 'crumble'))
            self._check(last, p, move)
            if move == 'long':
                self._hint('gatewood_long_jump', last, ['roll_dive', 'jump'], ['LongJump'])
            if move == 'high':
                self._hint('gatewood_pound_jump', last, ['jump', 'crouch_pound', 'jump'], ['PoundLand'])
            if move == 'bridge':
                K.plank_bridge((last['x1'] - 0.3, last['top'] + 0.03, last['z'] - 0.3), (p['x0'] + 0.3, p['top'] + 0.03, p['z'] + 0.2),
                               width=2.2, parent=H, name='HollowBridge')
            last = p
        ledge = {'name': 'Ledge', 'x0': YARD_S[0], 'x1': MAZE[1], 'z0': YARD_S[3], 'z1': HOLLOW[2], 'top': LEDGE_Y, 'x': 8.0, 'z': (YARD_S[3] + HOLLOW[2]) / 2}
        self._check(last, ledge, 'hop')
        # the side trip: a giant mushroom bounces you up to a perch with a chest
        mush = self._plat('MushroomRock', 12.0, 154.6, 4.6, 4.6, 3.4)
        self._check(self.plats_by_xz(6.0, 154.4), mush, 'hop')
        K.mushroom(12.6, 3.4, 154.0, scale=2.2, bounce=1.9, parent='%s/Interactives' % self.P, name='GiantMushroom')
        perch = self._plat('Perch', 12.0, 160.4, 3.6, 3.6, 11.4)
        assert perch['top'] - mush['top'] <= 9.0 and perch['z0'] - mush['z1'] <= 2.2, 'the perch is out of the mushroom\'s reach'
        self.tests.append({'kind': 'mushroom', 'a': self.plats_by_xz(6.0, 154.4), 'b': perch, 'via': [12.6, 154.0]})   # hop onto it, bounce up
        K.chest('ChestGatewoodPerch', 12.0, 11.6, 160.4, 180, 'outskirts_gatewood_perch_chest', 'glow_shard', 2, parent=self.P)
        self.start = start

    def _plat(self, name, x, z, w, d, top, loose=False):
        p = {'name': name, 'x': x, 'z': z, 'x0': x - w / 2, 'x1': x + w / 2, 'z0': z - d / 2, 'z1': z + d / 2, 'top': top}
        H = '%s/Hollow' % self.T
        if loose:   # a block that drops away a moment after you land (CrumblingLedge), on a stub of rock
            self.S.node(name, H, type_='StaticBody3D', props={'transform': xf((x, top, z)), 'script': self.K.scr('crumbling_ledge'),
                                                            'size': vec3(w, 1.0, d)})
            self.F.raise_box(x, z, w, d, 0.0, top, 'rock')
            self.K.layer(self.K.ROCK, None, x, z, w * 0.55, d * 0.55, PIT_Y - 0.5, top - 3.2, parent=H, name=name + 'Stub')
        else:
            self.K.layer(self.K.ROCK, self.K.GRASS, x, z, w, d, PIT_Y - 0.5, top, parent=H, name=name)
        self.plats = getattr(self, 'plats', []) + [p]
        return p

    def plats_by_xz(self, x, z):
        return next(p for p in self.plats if abs(p['x'] - x) < 0.01 and abs(p['z'] - z) < 0.01)

    def _check(self, a, b, move):
        """The gap (edge to edge, the shortest way) and rise between two places to stand, against
        what the move can do."""
        self.tests = getattr(self, 'tests', []) + [{'kind': move, 'a': a, 'b': b}]   # for the harness to play
        gx = max(b['x0'] - a['x1'], a['x0'] - b['x1'], 0.0)
        gz = max(b['z0'] - a['z1'], a['z0'] - b['z1'], 0.0)
        gap, rise = math.hypot(gx, gz), b['top'] - a['top']
        if move == 'bridge':
            return
        if move in ('hop', 'crumble'):
            lim = max_gap('hop', rise)
            assert lim is not None and 0.6 <= gap <= min(lim, 2.4) and rise <= 1.4, '%s -> %s: a %.1f m hop, %.1f up' % (a['name'], b['name'], gap, rise)
        elif move == 'long':
            assert 5.0 <= gap <= max_gap('long', rise) - 0.5 and abs(rise) <= 0.4, '%s -> %s: a %.1f m long jump' % (a['name'], b['name'], gap)
        elif move == 'high':
            assert 2.6 <= rise <= 4.4 and gap <= 1.2, '%s -> %s: a %.1f m pound jump, %.1f across' % (a['name'], b['name'], rise, gap)

    def _hint(self, hint_id, at, actions, done):
        acts = ', '.join('&"%s"' % a for a in actions)
        dn = ', '.join('&"%s"' % a for a in done)
        self.S.node('Hint', '%s/Hollow' % self.T, type_='Node3D', props={
            'transform': xf((at['x'], at['top'], at['z'])), 'script': self.K.scr('tutorial_hint'), 'hint_id': SN(hint_id),
            'actions': Raw('Array[StringName]([%s])' % acts), 'done_states': Raw('Array[StringName]([%s])' % dn),
            'size': vec3(at['x1'] - at['x0'] + 0.6, 3.0, at['z1'] - at['z0'] + 0.6), 'prompt_height': 2.6})

    # ---------------------------------------------------------------- the shortcut
    def shortcut(self):
        self.S.node('ShortcutGate', '%s/Interactives' % self.P, type_='StaticBody3D', props={
            'transform': xf(((LANE[0] + LANE[1]) / 2, 0.0, LANE[2] + 1.2), yaw=180), 'script': self.K.scr('barred_gate'),
            'gate_flag': SN(SHORTCUT_FLAG), 'width': LANE[1] - LANE[0] - 0.9, 'height': 3.8, 'interact_radius': 3.2})
        # a span of rock over it, from the ridge to the cliff, so nobody jumps the gate from the road
        self.rock(LANE[0] - 1.0, LANE[1] + 1.0, LANE[2] + 0.3, LANE[2] + 2.1, 4.7, 15.0, 'Ridges', 'GateSpan')

    # ---------------------------------------------------------------- trees, plants, slimes, a chest
    def tree(self, x, z, y, scale=None):
        self.S.node('tree', 'Props/Trees', instance=self.rng.choice(self.A['trees']),
                    props={'transform': xf((x, y + 0.03, z), yaw=self.rng.uniform(0, 360), scale=scale or self.rng.uniform(0.9, 1.3))})

    def clump(self, kind, x, z, y, n, spread, scale, sy=None, name='Grass'):
        c = self.S.node(name, '%s/Plants' % self.P, type_='Node3D', props={'transform': xf((x, y, z))})
        for _ in range(n):
            sc = self.rng.uniform(*scale)
            self.S.node('p', c, instance=self.rng.choice(kind), props={'transform': xf((self.rng.uniform(-spread, spread), 0, self.rng.uniform(-spread, spread)),
                        yaw=self.rng.uniform(0, 360), scale=(sc, sc * (self.rng.uniform(*sy) if sy else 1.0), sc))})
        self.S.node('Wind', c, type_='Node', props={'script': self.wind})

    def bush(self, x, z, y, scale=1.0):
        p = self.S.node('bush', '%s/Plants' % self.P, instance=self.rng.choice([self.A['bush']] + self.A['berry']),
                        props={'transform': xf((x, y, z), yaw=self.rng.uniform(0, 360), scale=scale)})
        self.S.node('Wind', p, type_='Node', props={'script': self.wind})

    def dress(self):
        rng, A = self.rng, self.A
        # the maze: trees on most posts and some walls, bushes along the tops, grass at the feet
        for (x, z, top) in self.posts:
            if rng.random() < 0.6:
                self.tree(x, z, top, rng.uniform(1.0, 1.45))
        for (x, z, top, yaw, ln, dress_ln) in self.wall_tops:
            r = rng.random()
            if r < 0.25:
                self.tree(x, z, top, rng.uniform(0.9, 1.3))
            elif r < 0.6:
                self.bush(x, z, top, rng.uniform(1.0, 1.5))
            # trees and bushes along both its feet, so the corridors are woods under a canopy.
            # How many: off dress_ln (the wall's length at the original wall thickness), not its
            # actual current length ln (which moves with WALL_T) — so retuning the wall's
            # thickness later never nudges this count, which would otherwise ripple through
            # every random draw that follows it (and silently break anything matching tree
            # positions, like outskirts_edits.py).
            along = (1.0, 0.0) if yaw == 0 else (0.0, 1.0)
            n = max(1, int(dress_ln / 3.2))
            for k in range(n):
                t = (k + 0.5) / n - 0.5
                for side in (-1, 1):
                    px = x + along[0] * t * ln + along[1] * side * (WALL_T / 2 + 0.9)
                    pz = z + along[1] * t * ln + along[0] * side * (WALL_T / 2 + 0.9)
                    # Checked at the frozen thickness too: whether this spot is near a path
                    # feature mustn't flip just because WALL_T moved it a little, or the random
                    # draws below would skip (or not) in a different pattern than before.
                    cx = x + along[0] * t * ln + along[1] * side * (_DRESS_WALL_T / 2 + 0.9)
                    cz = z + along[1] * t * ln + along[0] * side * (_DRESS_WALL_T / 2 + 0.9)
                    if self._near_path_feature(cx, cz):
                        continue
                    r = rng.random()
                    if r < 0.4:
                        self.tree(px, pz, 0.0, rng.uniform(1.0, 1.45))
                    elif r < 0.65:
                        self.bush(px, pz, 0.0, rng.uniform(0.8, 1.2))
        for c in range(COLS):
            for r in range(ROWS):
                if (c, r) == getattr(self, 'raised', None):
                    continue
                cx, cz = self.cell_xz(c, r)
                a = rng.uniform(0, math.tau)   # one clump a cell: the tufts are heavy (thousands of vertices each)
                self.clump(A['grass'], cx + math.cos(a) * 2.4, cz + math.sin(a) * 2.4, 0.0, rng.randint(2, 4), 1.1, (0.9, 1.3), sy=(1.6, 2.6))
                if rng.random() < 0.35:
                    fi = rng.randrange(len(A['flowers']))
                    self.clump([A['flowers'][fi]], cx + rng.uniform(-2, 2), cz + rng.uniform(-2, 2), 0.0, rng.randint(3, 5), 0.8, (0.9, 1.2),
                               name=A['flower_names'][fi])
        # bare earth and mud worn into the corridors (the floor's not all grass)
        for c in range(COLS):
            for r in range(ROWS):
                if (c, r) == getattr(self, 'raised', None) or rng.random() < 0.3:
                    continue
                cx, cz = self.cell_xz(c, r)
                mat = rng.choice((self.K.NC_DIRT, self.K.NC_MUD, self.K.NC_MUD, self.K.NC_DRY))
                self.K.slab(mat, cx + rng.uniform(-1.2, 1.2), cz + rng.uniform(-1.2, 1.2), rng.uniform(3.0, 5.5), rng.uniform(3.0, 5.5), 0.12,
                            yaw=rng.uniform(0, 90), parent='%s/Floor' % self.T, name='Worn')
        # dead ends: a tree in most; the far one holds a chest
        dead = [cell for cell in self._cells() if len(list(self._nbrs(self.open, cell))) == 1 and cell not in ((ENTRANCE_COL, 0), (EXIT_COL, ROWS - 1))]
        far = self._farthest(dead)
        for cell in dead:
            cx, cz = self.cell_xz(*cell)
            if cell == far:
                self.K.chest('ChestGatewoodMaze', cx, 0.0, cz, rng.uniform(0, 360), 'outskirts_gatewood_maze_chest', 'health_potion', 2, parent=self.P)
            elif rng.random() < 0.7 and cell != getattr(self, 'raised', None):
                self.tree(cx + rng.uniform(-1, 1), cz + rng.uniform(-1, 1), 0.0, rng.uniform(1.1, 1.5))
        # the Hollow: tall trees down in the pit, between the two rows of pillars
        for i in range(9):
            self.tree(rng.uniform(-28, 2), rng.uniform(160.5, 163.0), PIT_Y, rng.uniform(1.2, 1.6))
        for i in range(14):
            x, z = rng.uniform(HOLLOW[0] + 2, HOLLOW[1] - 2), rng.uniform(HOLLOW[2] + 1.5, HOLLOW[3] - 1.5)
            self.S.node('rock', '%s/Plants' % self.P, instance=rng.choice(A['rocks']), props={'transform': xf((x, PIT_Y, z), yaw=rng.uniform(0, 360), scale=rng.uniform(1.0, 2.6))})
        # the yards and the old road
        for (x, z) in [(-34, 242), (-20, 243.5), (20, 243.5), (34, 241), (-36, 236), (24, 236), (14, 241), (-12, 237)]:
            self.tree(x + rng.uniform(-1, 1), z + rng.uniform(-1, 1), 0.0, rng.uniform(1.0, 1.35))
        for (x, z) in [(-7, 128), (24, 126), (34, 134), (-6, 135), (30, 128)]:
            self.tree(x, z, 0.0, rng.uniform(1.0, 1.3))
        for z in range(146, 228, 9):
            self.bush(rng.choice((33.2, 38.8)), z + rng.uniform(-2, 2), 0.0, rng.uniform(0.9, 1.3))
        for (x0, x1, z0, z1, n) in ((YARD_N[0] + 2, YARD_N[1] - 2, YARD_N[2] + 1, YARD_N[3] - 1, 7), (YARD_S[0] + 1, YARD_S[1] - 1, YARD_S[2] + 1, YARD_S[3] - 1, 5),
                                    (LANE[0] + 0.6, LANE[1] - 0.6, LANE[2] + 3, LANE[3], 6)):
            for _ in range(n):
                self.clump(A['grass'], rng.uniform(x0, x1), rng.uniform(z0, z1), 0.0, rng.randint(2, 4), 1.2, (0.9, 1.3), sy=(1.6, 2.6))

    def ambience(self):
        """Leaves drifting down in the maze (under the level's Scatter node, made after build())."""
        rng = self.rng
        for k in range(6):
            x, z = rng.uniform(MAZE[0] + 6, MAZE[1] - 6), rng.uniform(MAZE[2] + 6, MAZE[3] - 6)
            self.S.node('FallingLeaves', 'Scatter', type_='GPUParticles3D', props={'transform': xf((x, 4.0, z)), 'script': self.K.scr('falling_leaves'),
                        'area_size': vec3(18, 9, 18), 'leaf_count': 16, 'leaf_color': color(0.62, 0.68, 0.24, 0.9), 'cull_distance': 45.0})

    def enemies(self, parent, script):
        """Three slimes in the maze (two in its clearings) and one down in the Hollow."""
        spots = [((c + 1) * PX + MAZE[0], MAZE[3] - (r + 1) * PZ) for (c, r) in self.clearings]
        mid = self.path[len(self.path) // 3]
        spots.append(self.cell_xz(*mid))
        spots = [(x, 0.0, z) for (x, z) in spots] + [(-20.0, PIT_Y, 150.0)]
        for (x, y, z) in spots:
            self.S.node('Enemy', parent, type_='CharacterBody3D', props={'transform': xf((x, y + 0.62, z)), 'script': script, 'type': 0,
                                                                        'spawn_radius': 16.0, 'wander_radius': 3.0})

    def _near_path_feature(self, x, z):
        """Keeps the woods off the raised cell's stumps and the logs (cells around them)."""
        c = getattr(self, 'raised', None)
        if c is not None:
            cx, cz = self.cell_xz(*c)
            if abs(x - cx) < PX * 1.2 and abs(z - cz) < PZ * 1.2:
                return True
        return False

    def _cells(self):
        return [(c, r) for c in range(COLS) for r in range(ROWS)]

    def _farthest(self, cells):
        """The cell (of `cells`) the most steps off the way through."""
        dist, todo = {c: 0 for c in self.path}, list(self.path)
        while todo:
            cur = todo.pop(0)
            for n in self._nbrs(self.open, cur):
                if n not in dist:
                    dist[n] = dist[cur] + 1
                    todo.append(n)
        return max(cells, key=lambda c: dist.get(c, 0)) if cells else None
