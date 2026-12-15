"""Bigger shapes built from Kit pieces: terraced mountains you can climb, boundary ranges you
can't, towers with a spiral of ledges, stairs and hop paths.

Player reach these are tuned for (see README, "movement reference numbers"): a jump clears
~2.2 m, the auto step is 0.6 m, slopes over 30 degrees slide, ladders and vine walls climb."""
import math
import random

SIDES = [(0, 1), (1, 0), (0, -1), (-1, 0)]   # outward direction of a box's +Z, +X, -Z, -X face
SIDE_YAW = [0, 90, 180, -90]                 # yaw that turns a ladder's climbing side outward
LEDGE_RISE = 1.7                             # height between ledges in a ledge stair
LEDGE_PITCH = 2.6                            # distance between ledges along the wall


class Box:
    """An axis-aligned terrace: centre, half size, top."""
    def __init__(self, cx, cz, hx, hz, top):
        self.cx, self.cz, self.hx, self.hz, self.top = cx, cz, hx, hz, top

    def face(self, side):
        """(x, z) of the face's centre, its half length, the along-face axis, the outward axis."""
        ox, oz = SIDES[side]
        if oz != 0:
            return self.cx, self.cz + oz * self.hz, self.hx, (1, 0), (ox, oz)
        return self.cx + ox * self.hx, self.cz, self.hz, (0, 1), (ox, oz)

    def inset(self, other, side):
        """How far this box's face on `side` sits inside `other`'s (the terrace width there)."""
        return {0: other.cz + other.hz - (self.cz + self.hz), 1: other.cx + other.hx - (self.cx + self.hx),
                2: (self.cz - self.hz) - (other.cz - other.hz), 3: (self.cx - self.hx) - (other.cx - other.hx)}[side]


# ---------------------------------------------------------------- climbing aids on a face
def ledge_stair(kit, wall, side, floor_y, mat, parent, flip=False):
    """Small ledges stepping up `wall`'s face on `side`, from floor_y to the wall's top. False if
    the face is too short to fit them (use a ladder instead)."""
    fx, fz, half, (ax, az), (ox, oz) = wall.face(side)
    rise = wall.top - floor_y
    n = max(1, math.ceil(rise / LEDGE_RISE))
    count = n - 1
    if count == 0:
        return True
    span = LEDGE_PITCH * (count - 1) + 2.4
    if span > 2 * half - 1.2:
        return False
    d = -1 if flip else 1
    start = -d * (span / 2 - 1.2)
    for i in range(count):
        a = start + d * LEDGE_PITCH * i
        h = floor_y + rise * (i + 1) / n
        sx, sz = (2.4, 1.5) if oz != 0 else (1.5, 2.4)
        kit.box(mat, fx + ax * a + ox * 0.6, fz + az * a + oz * 0.6, sx, sz, h - 0.6, h, parent=parent, name='Ledge')
    # keep the foot of the stair and the space in front of it clear
    kit.F.reserve_box(fx + ox * 2.0, fz + oz * 2.0, (span + 3.0) if oz != 0 else 4.0, 4.0 if oz != 0 else (span + 3.0))
    return True


def ladder_on(kit, wall, side, floor_y, parent, along=0.0):
    fx, fz, half, (ax, az), (ox, oz) = wall.face(side)
    a = max(-half + 1.0, min(half - 1.0, along))
    kit.ladder(fx + ax * a + ox * 0.13, floor_y, fz + az * a + oz * 0.13, SIDE_YAW[side], wall.top - floor_y + 0.6, parent=parent)


def vine_on(kit, wall, side, floor_y, parent, along=0.0):
    fx, fz, half, (ax, az), (ox, oz) = wall.face(side)
    a = max(-half + 1.6, min(half - 1.6, along))
    kit.vine_wall(fx + ax * a + ox * 0.19, floor_y, fz + az * a + oz * 0.19, wall.top - floor_y + 0.3, SIDE_YAW[side], parent=parent)


def climb_aid(kit, wall, side, floor_y, kind, mat, parent, rng):
    if wall.top - floor_y <= 2.0:
        return 'step'
    if kind == 'ledges' and ledge_stair(kit, wall, side, floor_y, mat, parent, flip=rng.random() < 0.5):
        return 'ledges'
    if kind == 'vine' and 2 * wall.face(side)[2] > 4.0:
        vine_on(kit, wall, side, floor_y, parent, along=rng.uniform(-2, 2))
        return 'vine'
    ladder_on(kit, wall, side, floor_y, parent, along=rng.uniform(-2, 2))
    return 'ladder'


# ---------------------------------------------------------------- mountains
def peak(kit, name, cx, cz, base, top, half, seed, body, cap, parent='Terrain/Mountains', rise=(4.5, 6.5),
         climb=True, start_side=0, lobes=3, summit=3.0, aids=('ledges', 'ledges', 'ladder', 'vine'), bottom=None):
    """A terraced mountain: stacked rock columns, each higher and smaller than the one below.
    The way up spirals round from `start_side` (the face you walk up to from the ground): on
    each terrace the next column stands back ~4 m on the face where its climb (a ledge stair,
    a ladder or a vine wall) is, ~2.5 m on the face you arrive at (a path round the corner to
    it), and only ~1 m elsewhere, so the other sides read as cliffs. Knobbly buttresses stand
    round the foot. Returns the terraces (Box), summit last."""
    rng = random.Random(seed)
    grp = kit.group('%s/%s' % (parent, name))
    bottom = base - 8.0 if bottom is None else bottom
    # footprints first, until there's no room left for another terrace
    sides = [(start_side + k) % 4 for k in range(64)]
    boxes = [Box(cx, cz, half[0], half[1], 0.0)]
    while True:
        prev, k = boxes[-1], len(boxes)
        ins = [rng.uniform(0.9, 1.4) for _ in range(4)]
        ins[sides[k]] = rng.uniform(3.6, 4.6)
        ins[sides[k - 1]] = rng.uniform(2.4, 3.0)
        x0, x1 = prev.cx - prev.hx + ins[3], prev.cx + prev.hx - ins[1]
        z0, z1 = prev.cz - prev.hz + ins[2], prev.cz + prev.hz - ins[0]
        if x1 - x0 < 2 * summit or z1 - z0 < 2 * summit:
            break
        boxes.append(Box((x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2, 0.0))
    # then heights: as many terraces as the height wants (about `rise` apart), as the room allows
    want = max(2, round((top - base) / ((rise[0] + rise[1]) / 2)))
    boxes = boxes[:want]
    steps = [rng.uniform(0.85, 1.15) for _ in boxes]
    total = sum(steps)
    y = base
    for b, st in zip(boxes, steps):
        y += (top - base) * st / total
        b.top = y
    boxes[-1].top = top
    for b in boxes:
        kit.layer(body, cap, b.cx, b.cz, 2 * b.hx, 2 * b.hz, bottom, b.top, parent=grp, name='Terrace')
    # buttresses round the foot: tall ones on the cliff sides, low ones anywhere but the way in
    b0 = boxes[0]
    y1 = boxes[1].top if len(boxes) > 1 else b0.top
    for i in range(lobes):
        tall = i % 2 == 0 and len(boxes) > 1
        choices = [s for s in range(4) if s not in (sides[0], sides[1])] if tall else [s for s in range(4) if s != sides[0]]
        side = rng.choice(choices)
        fx, fz, fhalf, (ax, az), (ox, oz) = b0.face(side)
        out = rng.uniform(1.5, 4.5)
        length = rng.uniform(0.3, 0.6) * 2 * fhalf
        a = rng.uniform(-fhalf + length / 2, fhalf - length / 2)
        ltop = rng.uniform(b0.top + 0.8, y1 - 1.0) if tall and y1 - 1.0 > b0.top + 0.8 else b0.top - rng.uniform(0.8, 2.2)
        if ltop < base + 0.7:
            continue
        sx, sz = (length, 2 * out) if oz != 0 else (2 * out, length)
        kit.layer(body, cap, fx + ax * a, fz + az * a, sx, sz, bottom, ltop, yaw=rng.uniform(-14, 14), parent=grp, name='Buttress')
    # the way up
    if climb:
        for k, b in enumerate(boxes):
            floor = boxes[k - 1].top if k > 0 else base
            climb_aid(kit, b, sides[k], floor, aids[k % len(aids)], body, grp, rng)
    return boxes


def boundary(kit, axis, a0, a1, inner, outer, base, heights, seed, body, cap, parent='Terrain/Cliffs', jitter=(-3.5, 3.5)):
    """An unclimbable range along the level's edge: segments of stacked rock, a different height
    each, their inner faces wandering by `jitter`. axis 'x' runs along X (north / south edges,
    inner and outer are z values), 'z' along Z (west / east edges, inner / outer are x)."""
    rng = random.Random(seed)
    a = a0
    sign = 1 if outer > inner else -1   # which way is "out"
    while a < a1:
        a2 = min(a + rng.uniform(16, 30), a1)
        if a1 - a2 < 8:
            a2 = a1
        i0 = inner + sign * rng.uniform(*jitter)
        h0 = base + rng.uniform(*heights)
        levels = [(i0, h0)]
        if rng.random() < 0.85:
            levels.append((i0 + sign * rng.uniform(4, 10), h0 + rng.uniform(6, 16)))
        if rng.random() < 0.45:
            levels.append((levels[-1][0] + sign * rng.uniform(3, 8), levels[-1][1] + rng.uniform(5, 12)))
        for li, (inn, h) in enumerate(levels):
            shrink = 0 if li == 0 else rng.uniform(1.5, 4.0)
            lo, hi = a - 0.5 + shrink, a2 + 0.5 - shrink
            near, far = sorted((inn, outer))
            yaw = 0.0 if li == 0 else rng.uniform(-8, 8)
            if axis == 'z':
                kit.layer(body, cap, (near + far) / 2, (lo + hi) / 2, far - near, hi - lo, -14.0, h, yaw=yaw, parent=parent, name='Range')
            else:
                kit.layer(body, cap, (lo + hi) / 2, (near + far) / 2, hi - lo, far - near, -14.0, h, yaw=yaw, parent=parent, name='Range')
        a = a2


# ---------------------------------------------------------------- towers, stairs, hop paths
def spiral_tower(kit, x, z, base, ledges, mat, parent, size=5.0, step=1.75, start_face=0, merlons=True, name='Tower'):
    """A square core with one ledge per face going round and up, `step` apart, ending a hop
    below the top. Returns the top's height."""
    top = base + step * (ledges + 1)
    kit.box(mat, x, z, size, size, base - 1.0, top, parent=parent, name=name + 'Core')
    for i in range(ledges):
        fx, fz = SIDES[(start_face + i) % 4]
        h = base + step * (i + 1)
        w, d = (size * 0.88, 1.3) if fz != 0 else (1.3, size * 0.88)
        kit.box(mat, x + fx * (size / 2 + 0.65), z + fz * (size / 2 + 0.65), w, d, h - 0.5, h, parent=parent, name=name + 'Ledge')
    if merlons:
        for dx, dz in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            o = size / 2 - 0.4
            kit.box(mat, x + dx * o, z + dz * o, 0.8, 0.8, top, top + 0.9, parent=parent, name=name + 'Merlon')
    kit.F.reserve(x - size / 2 - 2.5, x + size / 2 + 2.5, z - size / 2 - 2.5, z + size / 2 + 2.5)
    return top


def stairs(kit, p0, p1, width, mat, parent, max_rise=0.5, name='Step'):
    """Straight steps from p0 (x, y, z) down or up to p1, each its own block (no overlaps)."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    risers = max(1, math.ceil(abs(y1 - y0) / max_rise))
    n = risers - 1
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    for i in range(n):
        t = (i + 0.5) / n
        top = y0 + (y1 - y0) * (i + 1) / risers
        kit.box(mat, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, width, L / n, min(y0, y1) - 1.0, top, yaw=yaw, parent=parent, name=name)
    kit.F.reserve_line([(x0, z0), (x1, z1)], width / 2 + 1.0)


def pillar(kit, x, z, size, bottom, top, mat, cap, parent, yaw=0.0, name='Pillar'):
    kit.layer(mat, cap, x, z, size, size, bottom, top, yaw=yaw, parent=parent, name=name)
    kit.F.reserve_disc(x, z, size * 0.75 + 0.8)
