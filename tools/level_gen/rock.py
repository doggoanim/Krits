"""Rock for generated levels in Chesburg's block style: stretched terrain cubes (rock or
sandstone bodies with grass, dry grass, sand or snow caps), put together into mountains that
are more than a stack of ever smaller boxes, and into the range round a level's edge.

A Mountain is a cluster of columns of rock round a point, the spine. Every column stands from
below the ground up to its own height, turned its own way, sized its own way and set off to one
side (the spine always somewhere inside it), so the outline wanders: here a cliff runs from the
foot to the top, there the rock steps back in terraces of different heights. A column's height
isn't chosen up front: a climbing route (route.py) climbs whichever column is outermost where it
is and settles that column's height when it steps onto its top, so every terrace is somewhere
the route goes; columns it never reaches get theirs at the end (finalize). Because each column
holds the spine, the columns still standing at any moment, seen from there, make a star-shaped
outline, so a route can follow the flank round without the rock jumping out at it. Extra pieces
(side towers, needles, buttresses, arches, jutting roofs, fallen blocks) are grown on after the
route, only where they keep clear of it.

Angles are in the x/z plane: direction (cos a, sin a) is (x, z). Yaws are degrees, as on a
Godot node: a block's local x is (cos yaw, -sin yaw) and its local z is (sin yaw, cos yaw)."""
import math
from tscn import Raw, xf, f as num

BOTTOM = -14.0     # blocks reach down to here, well under any ground
INF = math.inf


# ---------------------------------------------------------------- outlines (lists of (x, z))
def ray_hit(pts, cx, cz, dx, dz):
    """How far from (cx, cz) along (dx, dz) the outline is (the first crossing; 0 if none)."""
    best = None
    n = len(pts)
    for i in range(n):
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
        ex, ez = bx - ax, bz - az
        den = dx * ez - dz * ex
        if abs(den) < 1e-12:
            continue
        t = ((ax - cx) * ez - (az - cz) * ex) / den
        s = ((ax - cx) * dz - (az - cz) * dx) / den
        if t >= 0 and -1e-9 <= s <= 1 + 1e-9:
            best = t if best is None else min(best, t)
    return best if best is not None else 0.0


def contains(pts, x, z):
    c, n = False, len(pts)
    for i in range(n):
        (xa, za), (xb, zb) = pts[i], pts[(i + 1) % n]
        if (za > z) != (zb > z) and x < xa + (z - za) * (xb - xa) / (zb - za):
            c = not c
    return c


def centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def grow(pts, cx, cz, by):
    """The outline moved `by` metres outwards from (cx, cz)."""
    out = []
    for (x, z) in pts:
        d = math.hypot(x - cx, z - cz) or 1.0
        out.append((x + (x - cx) / d * by, z + (z - cz) / d * by))
    return out


def polys_overlap(a, b):
    """Rough test: any corner of one inside the other, or the centres inside each other."""
    if any(contains(b, x, z) for (x, z) in a) or any(contains(a, x, z) for (x, z) in b):
        return True
    ca, cb = centroid(a), centroid(b)
    return contains(b, *ca) or contains(a, *cb)


def rect(cx, cz, u, v, a0, a1, b0, b1):
    """The corners of a rectangle round (cx, cz): from a0 to a1 along unit vector u and from b0
    to b1 along unit vector v (u and v at right angles)."""
    return [(cx + u[0] * a + v[0] * b, cz + u[1] * a + v[1] * b) for (a, b) in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]


# ---------------------------------------------------------------- blocks
def axes(yaw):
    """A Godot node's local x and z in the x/z plane at this yaw (degrees)."""
    r = math.radians(yaw)
    return (math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))


class Block:
    """One stretched terrain cube: sx by sz centred on (cx, cz), turned by `yaw`, from y0 up to
    y1. A column of a mountain whose height isn't settled yet has y1 None: until then it's a
    wall as tall as you like."""

    def __init__(self, cx, cz, sx, sz, y0, y1, yaw=0.0):
        self.cx, self.cz, self.sx, self.sz, self.y0, self.y1, self.yaw = cx, cz, sx, sz, y0, y1, yaw
        self.ux, self.uz = axes(yaw)
        self.min_top = -INF   # a column must reach at least this high (something is built into its side)
        self.cap = None       # a cap other than the mountain's (None: the mountain's)

    @classmethod
    def from_rect(cls, pts, y0, y1):
        """From four corners in order round (as rect() makes them)."""
        (ax, az), (bx, bz), (cx, cz), (dx, dz) = pts
        sx, sz = math.hypot(bx - ax, bz - az), math.hypot(dx - ax, dz - az)
        yaw = math.degrees(math.atan2(-(bz - az), bx - ax))
        return cls((ax + cx) / 2, (az + cz) / 2, sx, sz, y0, y1, yaw)

    def local(self, x, z):
        dx, dz = x - self.cx, z - self.cz
        return dx * self.ux[0] + dz * self.ux[1], dx * self.uz[0] + dz * self.uz[1]

    def covers(self, x, z, margin=0.0):
        lx, lz = self.local(x, z)
        return abs(lx) <= self.sx / 2 + margin and abs(lz) <= self.sz / 2 + margin

    def solid_at(self, y, vmargin=0.0):
        return self.y0 - vmargin <= y and (self.y1 is None or y <= self.y1 + vmargin)

    def corners(self, grow=0.0):
        a, b = self.sx / 2 + grow, self.sz / 2 + grow
        return rect(self.cx, self.cz, self.ux, self.uz, -a, a, -b, b)

    def ray(self, x, z, dx, dz):
        """(enter, leave): how far along the ray from (x, z) it's inside the block's footprint
        (enter is 0 if it starts inside), or None if it misses."""
        ox, oz = self.local(x, z)
        vx, vz = dx * self.ux[0] + dz * self.ux[1], dx * self.uz[0] + dz * self.uz[1]
        t0, t1 = 0.0, INF
        for o, v, h in ((ox, vx, self.sx / 2), (oz, vz, self.sz / 2)):
            if abs(v) < 1e-12:
                if abs(o) > h:
                    return None
                continue
            a, b = (-h - o) / v, (h - o) / v
            if a > b:
                a, b = b, a
            t0, t1 = max(t0, a), min(t1, b)
        return (t0, t1) if t0 <= t1 else None

    def cut_back(self, n, by, keep, margin=3.0, least=6.0):
        """Moves the side facing n (roughly) in by `by` metres, as long as point `keep` stays at
        least `margin` inside and the block at least `least` across. True if it could."""
        dx, dz = n[0] * self.ux[0] + n[1] * self.ux[1], n[0] * self.uz[0] + n[1] * self.uz[1]
        if abs(dx) >= abs(dz):
            axis, s, attr = self.ux, math.copysign(1.0, dx), 'sx'
        else:
            axis, s, attr = self.uz, math.copysign(1.0, dz), 'sz'
        size = getattr(self, attr)
        if size - by < least:
            return False
        old = (self.cx, self.cz, size)
        self.cx, self.cz = self.cx - axis[0] * s * by / 2, self.cz - axis[1] * s * by / 2
        setattr(self, attr, size - by)
        if not self.covers(keep[0], keep[1], -margin):
            self.cx, self.cz = old[0], old[1]
            setattr(self, attr, old[2])
            return False
        return True

    def normal_at(self, x, z):
        """The outward normal of the side nearest (x, z) (a point on or near the footprint's edge)."""
        lx, lz = self.local(x, z)
        if abs(lx) - self.sx / 2 > abs(lz) - self.sz / 2:
            s = 1 if lx > 0 else -1
            return self.ux[0] * s, self.ux[1] * s
        s = 1 if lz > 0 else -1
        return self.uz[0] * s, self.uz[1] * s


class Group:
    """Blocks treated as one solid (one extra piece of a mountain, one peak of a range)."""

    def __init__(self, blocks, kind='piece'):
        self.blocks, self.kind = list(blocks), kind

    def inside(self, x, z, y, margin=0.0, vmargin=0.0):
        return any(b.solid_at(y, vmargin) and b.covers(x, z, margin) for b in self.blocks)


# ---------------------------------------------------------------- writing blocks
BODY = {'rock': ('ROCK', 'NC_ROCK'), 'sandstone': ('STONE', 'NC_STONE')}
CAP = {'grass': ('GRASS', 'NC_GRASS'), 'dry': ('DRY', 'NC_DRY'), 'sand': ('SAND', 'NC_SAND'), 'snow': ('SNOW', 'NC_SNOW')}


def put(kit, b, parent, name, body='rock', cap='grass', snow=None, collide=True):
    """Writes a block as terrain cubes: a rock body with its cap (snow above the snow line)."""
    k = 0 if collide else 1
    if snow is not None and b.y1 > snow:
        cap = 'snow'
    rc = getattr(kit, CAP[cap][k]) if cap in CAP else None   # 'none': bare rock
    kit.layer(getattr(kit, BODY[body][k]), rc, b.cx, b.cz, b.sx, b.sz, b.y0, b.y1, yaw=b.yaw, parent=parent, name=name)


# ---------------------------------------------------------------- mountains
class Mountain:
    """Columns of rock round the spine (cx, cz), standing on `ground`; see the module's notes."""

    def __init__(self, cx, cz, cols, ground, body='rock', cap='grass', snow=None):
        self.cx, self.cz, self.ground = cx, cz, ground
        self.cols = cols
        self.extra = []
        self.summit = None
        self.body, self.cap, self.snow = body, cap, snow

    @property
    def walls(self):
        return [c for c in self.cols if c.y1 is None]

    @property
    def top(self):
        return self.summit.y1 if self.summit else max([c.y1 for c in self.cols if c.y1 is not None] + [self.ground])

    def blocks(self):
        return self.cols + [b for g in self.extra for b in g.blocks]

    def flank(self, theta):
        """(cx, cz, d): the columns still standing are d metres from the spine in direction theta."""
        return self.flank_col(theta)[:3]

    def flank_col(self, theta):
        """(cx, cz, d, column): as flank(), and which column's side that is."""
        dx, dz = math.cos(theta), math.sin(theta)
        d, who = 0.0, None
        for c in self.walls:
            hit = c.ray(self.cx, self.cz, dx, dz)
            if hit and hit[1] > d:
                d, who = hit[1], c
        return self.cx, self.cz, d, who

    def outline_d(self, theta):
        """How far out from the spine any column reaches in direction theta (standing or not)."""
        dx, dz = math.cos(theta), math.sin(theta)
        return max((h[1] for h in (c.ray(self.cx, self.cz, dx, dz) for c in self.cols) if h), default=0.0)

    def face_d(self, theta, y):
        """How far out from the spine the rock reaches in direction theta at height y (columns
        settled at or above y, and any still standing)."""
        dx, dz = math.cos(theta), math.sin(theta)
        return max((h[1] for h in (c.ray(self.cx, self.cz, dx, dz) for c in self.cols if c.y1 is None or c.y1 >= y) if h), default=0.0)

    def hit(self, x, z, dx, dz, y, skip=(), upto=60.0):
        """(distance, block): where the ray from (x, z) first runs into rock at height y."""
        best, who = None, None
        for b in self.blocks():
            if b in skip or not b.solid_at(y):
                continue
            h = b.ray(x, z, dx, dz)
            if h and h[0] <= upto and (best is None or h[0] < best):
                best, who = h[0], b
        return best, who

    def inside(self, x, z, y, margin=0.0, vmargin=0.0):
        return any(b.solid_at(y, vmargin) and b.covers(x, z, margin) for b in self.blocks())

    def floor_at(self, x, z, y):
        """The highest settled rock top under (x, z) that's below y (the ground if none)."""
        best = self.ground
        for b in self.blocks():
            if b.y1 is not None and b.y1 <= y and b.covers(x, z):
                best = max(best, b.y1)
        return best

    def settle(self, col, h):
        """The route has stepped onto col's top at height h."""
        assert col.y1 is None and h >= col.min_top - 1e-6, 'column needs to be at least %.1f high, not %.1f' % (col.min_top, h)
        col.y1 = h

    def finalize(self, rng):
        """Heights for the columns the route never got on to: as high as whatever's built into
        them needs, otherwise somewhere in their tier's share of the height (c.share, from
        massif()), always a little under the summit."""
        top = self.top
        for c in self.walls:
            f0, f1 = getattr(c, 'share', (0.3, 0.9))
            lo = max(c.min_top, self.ground + (top - self.ground) * f0)
            hi = min(top - 2.0, max(lo + 1.0, self.ground + (top - self.ground) * f1))
            h = rng.uniform(lo, hi) if lo < hi else min(max(c.min_top, lo), top - 0.6)
            for o in self.cols:   # no two tops at the same height (their caps would flicker)
                if o is not c and o.y1 is not None and abs(o.y1 - h) < 0.3:
                    h -= 0.5
            c.y1 = h

    def add_extras(self, groups, clear):
        """Grows on the pieces that keep clear (clear(group) -> bool). Returns how many."""
        n = 0
        for g in groups:
            if clear(g):
                self.extra.append(g)
                n += 1
        return n

    def write(self, kit, name, parent):
        for c in self.cols:
            put(kit, c, parent, name + 'Rock', self.body, c.cap or self.cap, self.snow)
        for g in self.extra:
            for b in g.blocks:
                put(kit, b, parent, name + g.kind, self.body, b.cap or self.cap, self.snow)
        if self.summit:   # the top stays clear (a chest, the last step)
            kit.F.reserve_poly(self.summit.corners())


def massif(rng, cx, cz, tiers, keep=None, along=None, turn=40.0, aspect=(0.55, 1.0)):
    """The columns of a mountain, tier by tier from its broad foot to its spires: each tier
    (count, big, small, reach, (lo, hi)) is `count` columns (see columns()) that, unless the
    climb gets onto one sooner, stand between lo and hi of the way up. Each column is turned and
    set off its own way, so the tiers overlap unevenly: here a high one stands right out to a
    cliff from the foot, there the low ones spread wide in terraces."""
    out = []
    for (count, big, small, reach, share) in tiers:
        for c in columns(rng, cx, cz, count, big, small, reach, turn=turn, aspect=aspect, along=along, keep=keep):
            c.share = share
            out.append(c)
    return out


def columns(rng, cx, cz, count, big, small, reach, yaw=None, turn=40.0, aspect=(0.55, 1.0), margin=4.0, along=None, keep=None):
    """`count` column footprints round the spine (cx, cz): half sizes from about `big` for the
    first to `small` for the last, each turned up to `turn` degrees off `yaw` and set off to one
    side, the spine at least `margin` inside, no corner further than `reach` from it (nor where
    keep(x, z) says no). `along` (degrees) stretches them all one way (a ridge: then `aspect` is
    how much longer than wide)."""
    yaw0 = rng.uniform(0, 90) if yaw is None else yaw
    out = []
    shrink = 1.0
    while len(out) < count:
        t = len(out) / max(1, count - 1)
        r = (big + (small - big) * t) * shrink
        a, b = r * rng.uniform(0.85, 1.15), r * rng.uniform(*aspect)
        if along is None and rng.random() < 0.5:
            a, b = b, a
        y = (along if along is not None else yaw0) + rng.uniform(-turn, turn)
        ux, uz = axes(y)
        for _ in range(60):
            lx = rng.uniform(-1, 1) * max(a - margin, 0.0)
            lz = rng.uniform(-1, 1) * max(b - margin, 0.0)
            ccx, ccz = cx - lx * ux[0] - lz * uz[0], cz - lx * ux[1] - lz * uz[1]
            c = Block(ccx, ccz, 2 * a, 2 * b, BOTTOM, None, y)
            cs = c.corners()
            if max(math.hypot(x - cx, z - cz) for (x, z) in cs) <= reach and (keep is None or all(keep(x, z) for (x, z) in cs)):
                out.append(c)
                shrink = 1.0
                break
        else:
            shrink *= 0.9   # doesn't fit anywhere: try it smaller
    return out


# ---------------------------------------------------------------- extra pieces round a mountain
def extras(rng, M, towers=3, needles=2, buttresses=5, roofs=3, rubble=10, arches=1, strata=26, top_frac=(0.2, 0.45)):
    """Candidate pieces for M, after its route and finalize: side towers (one joined back to
    the mountain by an arch), needles, buttresses, roofs jutting out under a column's top, strata
    (thin grass-topped bands along the cliffs) and fallen blocks round the foot. Each a Group;
    Mountain.add_extras keeps those clear of the route."""
    out = []
    top, g0 = M.top, M.ground

    def edge(theta):
        return M.outline_d(theta)

    def at(theta, d):
        return M.cx + math.cos(theta) * d, M.cz + math.sin(theta) * d

    def yaw_out(theta, jitter=12.0):
        return math.degrees(math.atan2(math.cos(theta), math.sin(theta))) + rng.uniform(-jitter, jitter)

    def outer_col(theta):
        """The column reaching furthest out along theta."""
        dx, dz = math.cos(theta), math.sin(theta)
        best, who = -1.0, None
        for c in M.cols:
            h = c.ray(M.cx, M.cz, dx, dz)
            if h and h[1] > best:
                best, who = h[1], c
        return who

    for i in range(towers):
        th = rng.uniform(0, math.tau)
        d = edge(th)
        r = rng.uniform(9.0, 16.0)
        detached = i < arches
        dist = d + r * (rng.uniform(1.0, 1.3) if detached else rng.uniform(-0.3, 0.4))
        x, z = at(th, dist)
        h = g0 + (top - g0) * rng.uniform(*top_frac)
        y = rng.uniform(0, 90)
        lower = Block(x, z, 2 * r * rng.uniform(0.9, 1.15), 2 * r * rng.uniform(0.7, 1.0), BOTTOM, g0 + (h - g0) * rng.uniform(0.5, 0.75), y)
        s = rng.uniform(0.6, 0.8)
        ox, oz = rng.uniform(-0.25, 0.25) * r, rng.uniform(-0.25, 0.25) * r
        upper = Block(x + ox, z + oz, 2 * r * s * rng.uniform(0.9, 1.2), 2 * r * s * rng.uniform(0.75, 1.0), BOTTOM, h, y + rng.uniform(-35, 35))
        parts = [lower, upper]
        if detached:   # an arch from the mountain's side to the tower, well above the ground
            span0, span1 = d - 3.0, dist
            ax, az = at(th, (span0 + span1) / 2)
            ya = g0 + (lower.y1 - g0) * rng.uniform(0.45, 0.7)
            parts.append(Block(ax, az, rng.uniform(5.0, 8.0), span1 - span0, ya, ya + rng.uniform(3.5, 6.0), math.degrees(math.atan2(math.cos(th), math.sin(th)))))
        out.append(Group(parts, 'Tower'))
    for _ in range(needles):
        th = rng.uniform(0, math.tau)
        r = rng.uniform(3.0, 5.5)
        x, z = at(th, edge(th) + r + rng.uniform(2.0, 10.0))
        h = g0 + (top - g0) * rng.uniform(0.1, 0.25)
        y = rng.uniform(0, 90)
        parts = [Block(x, z, 2 * r, 2 * r * rng.uniform(0.7, 1.0), BOTTOM, h, y)]
        if rng.random() < 0.6:   # a thinner, turned tip
            parts.append(Block(x + rng.uniform(-0.6, 0.6), z + rng.uniform(-0.6, 0.6), r * 1.2, r * 1.0, BOTTOM, h + rng.uniform(2.0, 5.0), y + rng.uniform(20, 45)))
        out.append(Group(parts, 'Needle'))
    for _ in range(buttresses):
        th = rng.uniform(0, math.tau)
        d = edge(th)
        col = outer_col(th)
        ch = col.y1 if col is not None and col.y1 is not None else top
        h = g0 + (ch - g0) * rng.uniform(0.3, 0.8)
        length = rng.uniform(7.0, 16.0)
        x, z = at(th, d + length / 2 - 3.0)
        out.append(Group([Block(x, z, rng.uniform(5.0, 10.0), length + 3.0, BOTTOM, h, yaw_out(th))], 'Buttress'))
    for _ in range(roofs):
        th = rng.uniform(0, math.tau)
        d = edge(th)
        col = outer_col(th)
        if col is None or col.y1 is None or col.y1 - g0 < 14.0:
            continue
        y1 = col.y1 - rng.uniform(3.0, 9.0)
        length = rng.uniform(4.0, 7.0)
        x, z = at(th, M.face_d(th, y1) + length / 2 - 2.0)
        out.append(Group([Block(x, z, rng.uniform(6.0, 12.0), length + 2.0, y1 - rng.uniform(2.5, 4.5), y1, yaw_out(th, 18.0))], 'Roof'))
    for _ in range(strata):
        th = rng.uniform(0, math.tau)
        y1 = g0 + (top - g0) * rng.uniform(0.08, 0.85)
        d = M.face_d(th, y1 + 1.5)
        if d <= 0.0:
            continue
        out_by = rng.uniform(1.2, 2.6)
        x, z = at(th, d + out_by / 2 - 0.8)
        out.append(Group([Block(x, z, rng.uniform(6.0, 16.0), out_by + 0.8, y1 - rng.uniform(0.7, 1.4), y1, yaw_out(th, 8.0))], 'Ledge'))
    for _ in range(rubble):
        th = rng.uniform(0, math.tau)
        s = rng.uniform(1.8, 4.5)
        x, z = at(th, edge(th) + rng.uniform(1.0, 14.0))
        b = Block(x, z, s * rng.uniform(0.8, 1.3), s * rng.uniform(0.7, 1.1), g0 - 1.0, g0 + s * rng.uniform(0.35, 0.7), rng.uniform(0, 90))
        b.cap = 'none'
        out.append(Group([b], 'Boulder'))
    return out


# ---------------------------------------------------------------- the range round the edge
def loop_sign(loop):
    """+1 if a closed outline runs counter-clockwise (x right, z up), else -1."""
    area = sum(loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1] for i in range(len(loop)))
    return 1.0 if area > 0 else -1.0


def smooth_open(pts, rounds=2):
    """Chaikin corner cutting on an open line (its ends stay put)."""
    for _ in range(rounds):
        out = [pts[0]]
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            out += [(ax * 0.75 + bx * 0.25, az * 0.75 + bz * 0.25), (ax * 0.25 + bx * 0.75, az * 0.25 + bz * 0.75)]
        out.append(pts[-1])
        pts = out
    return pts


def stations(line, sign, spacing, rng, start=0.0):
    """Points along an open line every `spacing` (lo, hi) metres: (x, z, nx, nz, tx, tz),
    n pointing out of the level (`sign` from loop_sign of the level's outline), t along the line."""
    segs = []
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        L = math.hypot(bx - ax, bz - az)
        if L > 1e-6:
            segs.append((ax, az, bx, bz, L))
    total = sum(sg[4] for sg in segs)
    out, s = [], start
    while s <= total:
        acc = 0.0
        for (ax, az, bx, bz, L) in segs:
            if acc + L >= s:
                t = (s - acc) / L
                tx, tz = (bx - ax) / L, (bz - az) / L
                out.append((ax + (bx - ax) * t, az + (bz - az) * t, sign * tz, -sign * tx, tx, tz))
                break
            acc += L
        s += rng.uniform(*spacing)
    return out


def offset_loop(loop, by):
    """A closed outline pushed `by` metres outwards (roughly: each point along its normal)."""
    sign = loop_sign(loop)
    n = len(loop)
    out = []
    for i in range(n):
        (ax, az), (bx, bz) = loop[i - 1], loop[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        d = math.hypot(dx, dz) or 1.0
        out.append((loop[i][0] + sign * dz / d * by, loop[i][1] - sign * dx / d * by))
    return out


def range_peak(rng, x, z, nx, nz, tx, tz, height, width, ground, depth=(45.0, 75.0), set_back=0.0, strata=2):
    """One peak of an edge range, its valley-side wall standing on (x, z): a broad front wall
    along the edge and, set back behind it each its own way, the higher parts: a shoulder and a
    top off to one side, twin tops, a sheer front with the top behind it, a crag by a shoulder,
    or a ridge of two. Everything stays broad, so it reads as rock rather than towers, and a few
    strata (thin grass-topped bands) run along its front. A Group."""
    along = math.degrees(math.atan2(-tz, tx))   # yaw whose local x runs along the edge
    span = height - ground

    def block(off_t, back, w, d, frac, turn):
        cx = x + tx * off_t + nx * (back + d / 2 + set_back)
        cz = z + tz * off_t + nz * (back + d / 2 + set_back)
        return Block(cx, cz, w, d, BOTTOM, ground + span * frac, along + turn)

    def u(a, b):
        return rng.uniform(a, b)

    style = rng.choice(['shoulder', 'shoulder', 'twin', 'cliff', 'crag', 'ridge'])
    front = u(0.28, 0.42) if style != 'cliff' else u(0.55, 0.7)
    parts = [block(0.0, -u(0.0, 2.0), width * u(1.2, 1.45), u(*depth), front, u(-8, 8))]
    side = rng.choice((-1, 1))
    if style == 'shoulder':
        parts.append(block(side * width * u(0.0, 0.2), u(6, 14), width * u(0.95, 1.2), u(40, 60), u(0.55, 0.72), u(-18, 18)))
        parts.append(block(-side * width * u(0.1, 0.25), u(16, 28), width * u(0.8, 1.05), u(35, 50), 1.0, u(-28, 28)))
    elif style == 'twin':
        parts.append(block(0.0, u(6, 12), width * u(1.0, 1.2), u(40, 55), u(0.5, 0.65), u(-12, 12)))
        for k, frac in ((1, 1.0), (-1, u(0.75, 0.9))):
            parts.append(block(side * k * width * u(0.25, 0.35), u(14, 24), width * u(0.6, 0.75), u(30, 42), frac, u(-30, 30)))
    elif style == 'cliff':
        parts.append(block(u(-0.2, 0.2) * width, u(8, 16), width * u(0.85, 1.1), u(35, 50), 1.0, u(-25, 25)))
    elif style == 'crag':
        parts.append(block(side * width * 0.2, u(6, 14), width * u(0.9, 1.1), u(35, 50), u(0.55, 0.7), u(-20, 20)))
        parts.append(block(-side * width * u(0.15, 0.3), u(12, 22), width * u(0.5, 0.65), width * u(0.5, 0.65), 1.0, u(0, 90)))
    else:   # ridge: two crests along the edge, one higher
        for k, frac in ((1, 1.0), (-1, u(0.65, 0.85))):
            parts.append(block(side * k * width * u(0.25, 0.35), u(8, 18), width * u(0.75, 0.9), u(32, 46), frac, u(-20, 20)))
    f = parts[0]
    for _ in range(strata):   # bands along the front wall's valley face
        y1 = f.y0 + (f.y1 - f.y0) * u(0.3, 0.88) if f.y1 - ground > 12.0 else None
        if y1 is None:
            break
        off = u(-0.35, 0.35) * f.sx
        d = u(1.4, 2.8)
        k = (f.sz / 2 + (d - 0.8) / 2) * _toward(f, nx, nz)   # out from its valley face, 0.8 m sunk in
        cx = f.cx - f.uz[0] * k + f.ux[0] * off
        cz = f.cz - f.uz[1] * k + f.ux[1] * off
        parts.append(Block(cx, cz, f.sx * u(0.25, 0.55), d + 0.8, y1 - u(0.8, 1.5), y1, f.yaw))
    return Group(parts, 'Peak')


def _toward(b, nx, nz):
    """+1 if the block's local z points out of the level (along n), else -1."""
    return 1.0 if b.uz[0] * nx + b.uz[1] * nz > 0 else -1.0


def hill(rng, x, z, tx, tz, height, r, ground):
    """A low knob of rock out in the valley: a broad base and a higher part off to one side."""
    along = math.degrees(math.atan2(-tz, tx))
    parts = [Block(x, z, 2 * r * rng.uniform(1.0, 1.4), 2 * r * rng.uniform(0.7, 1.0), BOTTOM, ground + height * rng.uniform(0.35, 0.6), along + rng.uniform(-15, 15))]
    ux, uz = axes(along + rng.uniform(-40, 40))
    s = rng.uniform(-0.35, 0.35) * r
    parts.append(Block(x + ux[0] * s, z + ux[1] * s, 2 * r * rng.uniform(0.45, 0.7), 2 * r * rng.uniform(0.4, 0.6), BOTTOM, ground + height, along + rng.uniform(-45, 45)))
    return Group(parts, 'Hill')


def invisible_wall(kit, line, height, parent, name='Bound', thick=2.0):
    """Collision only, along a closed line: the last word on where the level ends."""
    n = len(line)
    for i in range(n):
        (ax, az), (bx, bz) = line[i], line[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.5:
            continue
        yaw = math.degrees(math.atan2(bx - ax, bz - az))
        b = kit.S.node(name, parent, type_='StaticBody3D', props={'transform': xf(((ax + bx) / 2, height / 2 - 20.0, (az + bz) / 2), yaw=yaw)})
        shape = kit.S.sub('BoxShape3D', {'size': Raw('Vector3(%s, %s, %s)' % (num(thick), num(height), num(L + 2.0)))})
        kit.S.node('Shape', b, type_='CollisionShape3D', props={'shape': shape})
