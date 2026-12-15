"""Platforming routes up a mountain: a chain of places to stand, each joined to the last by one
move the player has, placed round a Mountain's flank (see rock.py).

Moves (see MOVES for the numbers they're held to):
    hop       a running jump up or across to the next ledge
    crumble   the same onto a loose ledge that drops away a moment after you land
    long      a gap too wide to jump (5-9 m): a long jump (roll, then jump)
    high      a sheer step too tall to jump (3-5 m): a pound jump (jump, pound, jump as you land)
    vine      a rock wall with a vine, right beside you: walk into it, climb, hop off the top
    leap      the same across a gap: jump at the vine, it catches you
    mushroom  a giant mushroom on the ledge bounces you up to a ledge far above
    updraft   a column of rising wind between two ribs of rock: jump in, ride it up

Ledges jut out of the flank like brackets. The tall steps (high, vine, leap, mushroom) are ribs
of rock standing out of the flank instead, with a sheer face towards you (the vine hangs on
it); they reach out as far as the ledge you're on, so the face is right ahead of you.

Every link is checked as it's placed: the gap and rise against what the move can do, the way
across against the mountain and everything else built so far, and no two pieces in each
other. Each link is also kept as a test (tests()), which the harness plays with the real
player."""
import math
import rock as R
from tscn import Raw, SN, xf, f as num

# ---------------------------------------------------------------- the player's reach
# player/player_config.gd: run and air speed 8, jump 12 m/s up, gravity 32 (x1.35 falling),
# pound jump 20 m/s, long jump 18 m/s across and 8.5 up (gravity x0.8), a giant mushroom
# (bounce 1.9) 25.6 m/s up. A jump tops out 2.25 m up, a pound jump 6.25 m, a mushroom 10.3 m.
RUN, G_UP, G_DOWN = 8.0, 32.0, 43.2
JUMP_V, POUND_V = 12.0, 20.0
LONG_SPEED, LONG_V, LONG_G = 17.5, 8.5, 0.8
MUSHROOM_V = 13.5 * 1.9
MUSHROOM_H = 0.7          # the mushroom's own height at scale 1 (PlayProp BODY)
MUSHROOM_R = 0.62
EDGE_IN = 0.55            # take off this far inside the edge; land at least this far in


def reach(rise, v=JUMP_V, speed=RUN, g_up=G_UP, g_down=G_DOWN):
    """How far across a run-up jump carries you before it comes down to `rise` above the
    takeoff, or None if it never gets that high."""
    apex = v * v / (2 * g_up)
    if rise > apex - 0.2:
        return None
    return speed * (v / g_up + math.sqrt(2 * (apex - rise) / g_down))


def max_gap(kind, rise):
    if kind in ('hop', 'crumble'):
        r = reach(rise)
        return None if r is None else r - 2 * EDGE_IN - 0.7
    if kind == 'long':
        r = reach(rise, LONG_V, LONG_SPEED, G_UP * LONG_G, G_DOWN * LONG_G)
        return None if r is None else r - 2 * EDGE_IN - 1.0
    return None


MOVES = {   # kind: (min rise, max rise, min gap, max gap; None = from reach())
    'hop': (-6.0, 1.75, 0.7, None),
    'crumble': (-3.0, 1.2, 0.7, None),
    'long': (-3.0, 0.4, 5.0, None),
    'high': (2.6, 4.8, 0.2, 1.2),
    'vine': (2.0, 14.0, 0.1, 0.5),
    'leap': (2.0, 12.0, 1.2, 2.8),
    'mushroom': (3.0, 9.0, 0.6, 2.2),
    'updraft': (8.0, 40.0, 0.8, 2.2),
}
BUMP = {'hop': 0.7, 'crumble': 0.6, 'long': 0.8}   # how high the arc rises over the straight line (clearance checks)


class Plat:
    """Somewhere to stand: a top outline (world x, z) at height `top`."""
    def __init__(self, name, cx, cz, top, pts, theta=0.0, ground=False):
        self.name, self.cx, self.cz, self.top, self.pts = name, cx, cz, top, pts
        self.theta, self.ground = theta, ground
        self.wall = None    # a rib's sheer face: ((x, z), (x, z), facing (x, z))
        self.label = None

    def edge(self, ux, uz):
        return R.ray_hit(self.pts, self.cx, self.cz, ux, uz)

    def toward(self, other):
        dx, dz = other.cx - self.cx, other.cz - self.cz
        d = math.hypot(dx, dz) or 1.0
        return dx / d, dz / d, d

    def gap(self, other):
        """Edge to edge along the line between the middles."""
        ux, uz, d = self.toward(other)
        return d - self.edge(ux, uz) - other.edge(-ux, -uz)

    def gap_along(self, other, ux, uz):
        """Edge to edge going straight from this middle along (ux, uz) (0 if it misses)."""
        if R.contains(other.pts, self.cx, self.cz):
            return -99.0
        hit = R.ray_hit(other.pts, self.cx, self.cz, ux, uz)
        return hit - self.edge(ux, uz) if hit else -99.0


class Route:
    def __init__(self, kit, name, mountain, rng, parent='Terrain/Mountains', dir=1, cap='grass', snow=None, body='rock'):
        self.K, self.F, self.S = kit, kit.F, kit.S
        self.name, self.M, self.rng, self.dir = name, mountain, rng, dir
        self.parent = kit.group('%s/%s' % (parent, name))
        self.cap, self.snow, self.body = cap, snow, body
        self.plats, self.links, self.solids = [], [], []   # solids: (outline, y_lo, y_hi, owner Plat)
        self.paths = []    # every way across checked, feet positions (to keep later rock out of them)
        self.cur, self.theta = None, 0.0

    # ---------------------------------------------------------------- geometry
    def _frame(self, theta):
        """(along the way up, out from the mountain) at angle theta."""
        ox, oz = math.cos(theta), math.sin(theta)
        return (-oz * self.dir, ox * self.dir), (ox, oz)

    def _place(self, make, top, gap, gapfn):
        """Finds the angle beyond the current platform where `make(theta, t, o, (cx, cz, d))`
        (an outline on the flank at height `top`) leaves `gap` metres, as measured by gapfn."""
        def at(dth):
            th = self.theta + self.dir * dth
            t, o = self._frame(th)
            sect = self.M.flank(th, top)
            pts, cx, cz = make(th, t, o, sect)
            p = Plat('', cx, cz, top, pts, th)
            p.frame, p.sect = (t, o), sect
            return p
        lo, hi = 0.0, 0.2
        while gapfn(at(hi)) < gap and hi < 3.0:
            lo, hi = hi, hi * 1.5
        for _ in range(50):
            mid = (lo + hi) / 2
            if gapfn(at(mid)) < gap:
                lo = mid
            else:
                hi = mid
        return at(hi)

    def _ledge_outline(self, size, aspect, embed, turn=0.0):
        """A ledge's outline maker: `size` across, `aspect` x longer along the way up (turned
        by `turn` radians off it), its inner side `embed` metres into the flank."""
        local = R.outline(self.rng, size / 2, 10, 0.12, aspect, turn)
        def make(th, t, o, sect):
            cx, cz, d = sect
            rot = [(x * t[0] + z * o[0], x * t[1] + z * o[1]) for (x, z) in local]
            e_in = R.ray_hit(rot, 0.0, 0.0, -o[0], -o[1])
            dist = d + e_in - embed
            px, pz = cx + dist * o[0], cz + dist * o[1]
            return [(px + x, pz + z) for (x, z) in rot], px, pz
        return make

    def _rib_outline(self, width, embed, out_to, extra=0.0):
        """A rib of rock from the flank (sunk `embed` in) out to `out_to` metres from the
        mountain's middle, `width` across, with a straight face at its back (towards the way
        you came)."""
        rng = self.rng
        jit = [rng.uniform(-0.25, 0.25) for _ in range(8)]
        def make(th, t, o, sect):
            cx, cz, d = sect
            z0 = d - embed
            z1 = max(out_to(cx, cz, o) + extra, z0 + 3.0)
            w = width / 2
            local = [(-w, z0), (-w, (z0 + z1) / 2), (-w, z1),                       # the back face: straight
                     (-w * 0.4 + jit[0], z1 + 0.4 + jit[1]), (w * 0.3 + jit[2], z1 + 0.2 + jit[3]),
                     (w + jit[4] * 0.6, z1 - 0.3), (w + jit[5] * 0.6, (z0 + z1) / 2 + jit[6]), (w, z0),
                     (0.0 + jit[7], z0 - 0.4)]
            pts = [(cx + x * t[0] + z * o[0], cz + x * t[1] + z * o[1]) for (x, z) in local]
            mid = (z0 + z1) / 2
            return pts, cx + mid * o[0], cz + mid * o[1]
        return make

    def _out_to_cur(self, cx, cz, o):
        """How far out from (cx, cz) along o the current platform reaches."""
        return max((x - cx) * o[0] + (z - cz) * o[1] for (x, z) in self.cur.pts) + 1.5

    def _anchor(self, p, back=2.5):
        cx, cz, d = p.sect
        return cx + (d - back) * math.cos(p.theta), cz + (d - back) * math.sin(p.theta)

    # ---------------------------------------------------------------- checks
    def _check(self, kind, a, b, gap):
        rise = b.top - a.top
        lo_r, hi_r, lo_g, hi_g = MOVES[kind]
        if hi_g is None:
            hi_g = max_gap(kind, rise)
        ok = lo_r - 1e-6 <= rise <= hi_r + 1e-6 and hi_g is not None and lo_g - 0.05 <= gap <= hi_g + 0.05
        assert ok, '%s %s: %s -> %s rise %.2f gap %.2f (allowed rise %s..%s gap %s..%s)' % (
            self.name, kind, a.name, b.name, rise, gap, lo_r, hi_r, lo_g, hi_g)

    def _path(self, *legs, bump=0.0):
        """Feet positions along straight legs [(x, z, y), ...] every 0.4 m, the first leg
        arching `bump` metres higher in the middle (a jump)."""
        out = []
        for li, ((x0, z0, y0), (x1, z1, y1)) in enumerate(zip(legs, legs[1:])):
            n = max(2, int(math.dist((x0, z0, y0), (x1, z1, y1)) / 0.4))
            for i in range(n + 1):
                s = i / n
                arc = 4 * s * (1 - s) * bump if li == 0 else 0.0
                out.append((x0 + (x1 - x0) * s, z0 + (z1 - z0) * s, y0 + (y1 - y0) * s + arc))
        return out

    def _stand(self, p, by=0.6):
        """A point on a ledge a little out from its middle, away from the mountain: where the
        player takes off from and lands (the inner side runs into the flank)."""
        if p.ground:
            return p.cx, p.cz
        ox, oz = math.cos(p.theta), math.sin(p.theta)
        return p.cx + ox * by, p.cz + oz * by

    def _gap_along(self, a, b, t):
        """Edge to edge going straight on along t from a's stand point (-99 if b's in the way
        already, or off to the side)."""
        sx, sz = self._stand(a)
        if R.contains(b.pts, sx, sz):
            return -99.0
        hit = R.ray_hit(b.pts, sx, sz, t[0], t[1])
        return hit - R.ray_hit(a.pts, sx, sz, t[0], t[1]) if hit else -99.0

    def _ahead(self, a, t, back):
        """A point `back` metres short of a's edge, straight on along t from its stand point."""
        sx, sz = self._stand(a)
        e = R.ray_hit(a.pts, sx, sz, t[0], t[1]) - back
        return sx + t[0] * e, sz + t[1] * e

    def _jump_line(self, a, b):
        """(take-off point, landing point, direction) for a jump from a to b: along the line
        between their stand points, EDGE_IN inside each edge."""
        (ax, az), (bx, bz) = self._stand(a), self._stand(b)
        d = math.hypot(bx - ax, bz - az) or 1.0
        ux, uz = (bx - ax) / d, (bz - az) / d
        e0 = R.ray_hit(a.pts, ax, az, ux, uz) - EDGE_IN
        e1 = d - R.ray_hit(b.pts, bx, bz, -ux, -uz) + EDGE_IN
        return (ax + ux * e0, az + uz * e0), (ax + ux * e1, az + uz * e1), (ux, uz)

    def _clear(self, a, b, path):
        """Nothing solid where the player's body goes along `path` (feet positions), bar a and b."""
        for (x, z, feet) in path:
            for y in (feet + 0.3, feet + 0.95, feet + 1.6):
                if (R.contains(a.pts, x, z) and y < a.top + 0.05) or (R.contains(b.pts, x, z) and y < b.top + 0.05):
                    continue
                assert not self.M.inside(x, z, y, margin=0.3), '%s: the mountain is in the way from %s to %s at (%.1f, %.1f, %.1f)' % (self.name, a.name, b.name, x, y, z)
                for (poly, y0, y1, owner) in self.solids:
                    if owner in (a, b) or not (y0 - 0.1 <= y <= y1 + 0.1):
                        continue
                    assert not R.contains(R.grow(poly, *R.centroid(poly), 0.4), x, z), '%s: %s is in the way from %s to %s' % (self.name, owner.name, a.name, b.name)

    def _fits(self, pts, y0, y1, owner):
        """Checks a new solid doesn't run into one already there (the ledge it grows from aside)."""
        for (poly, a0, a1, other) in self.solids:
            if other is self.cur or other is owner:
                continue
            if y0 < a1 + 2.6 and a0 < y1 + 2.6 and R.polys_overlap(R.grow(pts, *R.centroid(pts), 0.6), poly):
                raise AssertionError('%s: %s runs into %s' % (self.name, owner.name or 'a new piece', other.name))

    def _solid(self, pts, y0, y1, owner):
        self._fits(pts, y0, y1, owner)
        self.solids.append((pts, y0, y1, owner))

    def _attempt(self, plan, tries=10):
        """Calls plan(k) for k = 0, 1, ... until one passes its checks (each try a little
        different: a new outline, standing further off the flank...)."""
        err = None
        for k in range(tries):
            try:
                return plan(k)
            except AssertionError as e:
                err = e
        raise err

    # ---------------------------------------------------------------- building
    def _name(self, kind):
        return '%s%s%d' % (self.name, kind, len(self.plats) + 1)

    def _build(self, p, kind, depth, keep_down=None, crumble=False):
        p.name = self._name(kind)
        if crumble:
            self._solid(p.pts, p.top - 1.0, p.top, p)
            self.S.node(p.name, self.parent, type_='StaticBody3D', props={
                'transform': xf((p.cx, p.top, p.cz)), 'script': self.K.scr('crumbling_ledge'),
                'outline': Raw('PackedVector2Array(%s)' % ', '.join('%s, %s' % (num(x - p.cx), num(z - p.cz)) for (x, z) in p.pts))})
            self.F.raise_poly(p.pts, p.top, 'rock')
            self.F.reserve_poly(p.pts)
            return
        keep = None
        if p.wall is not None:
            (ax, az), (bx, bz), _ = p.wall
            keep = ((ax + bx) / 2, (az + bz) / 2, keep_down)
        rings = R.ledge_rings(p.pts, p.top, self._anchor(p), depth, self.rng, keep=keep)
        self._solid(p.pts, min(pt[1] for pt in rings[0]), p.top, p)
        R.rock(self.K, p.name, self.parent, rings, self.body, self.cap, self.snow, reserve_top=True)

    def _test(self, kind, a, b, start, toward, **extra):
        t = {'kind': kind, 'name': b.name, 'from': [start[0], a.top, start[1]], 'dir': list(toward),
             'to': [b.cx, b.top, b.cz], 'top': b.top, 'poly': [list(p) for p in b.pts]}
        t.update(extra)
        self.links.append(t)

    def _advance(self, p):
        self.plats.append(p)
        self.cur, self.theta = p, p.theta
        return p

    # ---------------------------------------------------------------- starting
    def start(self, theta, ground_y, r=3.0):
        """Begins on the ground at the mountain's foot, on its `theta` side."""
        cx, cz, d = self.M.flank(theta, ground_y + 0.5)
        dist = d + r + 1.5
        x, z = cx + dist * math.cos(theta), cz + dist * math.sin(theta)
        pts = [(x + r * math.cos(a * math.tau / 16), z + r * math.sin(a * math.tau / 16)) for a in range(16)]
        self.cur, self.theta = Plat(self.name + 'Foot', x, z, ground_y, pts, theta, ground=True), theta
        return self.cur

    def perch(self, theta, top, size=6.0, label=None):
        """Starts the route on a ledge at `theta`, `top` high, reached some other way (a bridge)."""
        make = self._ledge_outline(size, 1.2, size * 0.15)
        t, o = self._frame(theta)
        sect = self.M.flank(theta, top)
        pts, cx, cz = make(theta, t, o, sect)
        p = Plat('', cx, cz, top, pts, theta)
        p.sect, p.frame, p.label = sect, (t, o), label
        self._build(p, 'Perch', 5.0)
        return self._advance(p)

    def walk_to(self, p, path):
        """Records a walk (a bridge, say) from the current platform onto `p` as a link."""
        self._clear(self.cur, p, path)
        self.paths.append(path)
        ux, uz, d = self.cur.toward(p)
        e = self.cur.edge(ux, uz) - 1.0
        self._test('walk', self.cur, p, (self.cur.cx + ux * e, self.cur.cz + uz * e), (ux, uz))

    # ---------------------------------------------------------------- moves: ledges
    def hop(self, rise, gap, size=3.6, aspect=1.0, embed=None, depth=3.5, kind='hop'):
        """A ledge `rise` above the current one, `gap` metres beyond it."""
        a = self.cur
        embed = size * 0.15 if embed is None else embed

        def plan(k):
            make = self._ledge_outline(size, aspect, embed - 0.35 * k)
            p = self._place(make, a.top + rise, gap, a.gap)
            p.name = self._name(kind.capitalize())
            self._check(kind, a, p, a.gap(p))
            start, land, u = self._jump_line(a, p)
            path = self._path((start[0], start[1], a.top + 0.15), (land[0], land[1], p.top + 0.15), bump=BUMP.get(kind, 0.7))
            self._clear(a, p, path)
            self._fits(p.pts, p.top - depth, p.top, p)
            return p, path, start, u
        p, path, start, u = self._attempt(plan)
        self._build(p, kind.capitalize(), depth, crumble=kind == 'crumble')
        self.paths.append(path)
        self._test(kind, a, p, start, u)
        return self._advance(p)

    def hops(self, n, rise=(1.0, 1.5), gap=(1.4, 2.2), size=(3.2, 4.2), aspect=(0.9, 1.4), kind='hop'):
        for _ in range(n):
            self.hop(self.rng.uniform(*rise), self.rng.uniform(*gap), self.rng.uniform(*size), self.rng.uniform(*aspect), kind=kind)
        return self.cur

    def crumbles(self, n, rise=(0.4, 0.9), gap=(1.3, 2.0), size=(2.4, 3.0)):
        return self.hops(n, rise, gap, size, (1.0, 1.25), kind='crumble')

    def ridge(self, n, rise=(0.6, 1.2), gap=(1.0, 1.8), width=1.6, length=(4.0, 6.0)):
        """A knife-edge: long, narrow pieces of crest with gaps between."""
        for _ in range(n):
            ln = self.rng.uniform(*length)
            self.hop(self.rng.uniform(*rise), self.rng.uniform(*gap), size=width, aspect=ln / width, embed=width * 0.1, depth=4.0)
        return self.cur

    def rest(self, rise, gap, size=8.0, label=None):
        """A big ledge to catch your breath on."""
        p = self.hop(rise, gap, size, aspect=1.3, embed=size * 0.2, depth=5.0)
        p.label = label
        return p

    def long(self, rise=0.0, length=8.0, width=3.6):
        """A gap too wide to jump: a long ledge about level, as far off as a long jump carries
        you (one can't be cut short much, so the gap is set for it to come down a little short
        of the ledge's middle, its long side lined up with the jump, room to skid to a stop).
        Take off from a ledge that's long along the way too, for the run-up roll."""
        a = self.cur
        r = reach(rise, LONG_V, LONG_SPEED, G_UP * LONG_G, G_DOWN * LONG_G)
        gap = r - EDGE_IN - length * 0.4

        def plan(k):
            turn = 0.0
            for _ in range(2):   # line the ledge up with the jump: place, measure, turn, place again
                make = self._ledge_outline(width, length / width, width * 0.15 - 0.35 * k, turn)
                p = self._place(make, a.top + rise, gap, a.gap)
                (sx, sz), (bx, bz) = self._stand(a), (p.cx, p.cz)
                tx, tz = p.frame[0]
                jump = math.atan2(bz - sz, bx - sx)
                turn = -math.atan2(math.sin(jump - math.atan2(tz, tx)), math.cos(jump - math.atan2(tz, tx))) * self.dir
            p.name = self._name('Long')
            self._check('long', a, p, a.gap(p))
            start, land, u = self._jump_line(a, p)
            path = self._path((start[0], start[1], a.top + 0.15), (land[0], land[1], p.top + 0.15), bump=0.8)
            self._clear(a, p, path)
            self._fits(p.pts, p.top - 4.0, p.top, p)
            return p, path, start, u
        p, path, start, u = self._attempt(plan)
        self._build(p, 'Long', 4.0)
        self.paths.append(path)
        self._test('long', a, p, start, u)
        return self._advance(p)

    # ---------------------------------------------------------------- moves: ribs
    def _rib(self, kind, rise, gap, width, below, check=None):
        """A rib `rise` above the current ledge whose sheer back face is `gap` ahead of it
        (straight on along the way up), reaching down to `below` under the ledge's top.
        `check(p, t, gap)` adds the move's own checks (and returns its path, or None)."""
        a = self.cur
        t, _ = self._frame(a.theta)

        def plan(k):
            w = width * (1.0 + 0.08 * (k % 3))
            make = self._rib_outline(w, 1.2 - 0.25 * (k // 3), self._out_to_cur, 0.7 * (k // 2))
            p = self._place(make, a.top + rise, gap, lambda q: self._gap_along(a, q, t))
            p.name = self._name(kind.capitalize())
            p.wall = (p.pts[0], p.pts[2], (-p.frame[0][0], -p.frame[0][1]))
            g = self._gap_along(a, p, t)
            self._check(kind, a, p, g)
            self._fits(p.pts, a.top - below - 3.0, p.top, p)
            path = check(p, t, g) if check else None
            return p, g, path
        p, g, path = self._attempt(plan)
        self._build(p, kind.capitalize(), rise + below + 3.0, keep_down=rise + below + 0.5)
        if path:
            self.paths.append(path)
        return p, t, g

    def _exposed(self, p, y):
        """The stretch of a rib's back face that's out in the open at height y: (middle, length)."""
        (ax, az), (bx, bz), _ = p.wall
        L = math.hypot(bx - ax, bz - az)
        free = [s for s in [i * 0.25 for i in range(int(L / 0.25) + 1)]
                if not self.M.inside(ax + (bx - ax) * s / L, az + (bz - az) * s / L, y, margin=0.2)]
        if not free:
            return None, 0.0
        s0, s1 = min(free), max(free)
        sm = (s0 + s1) / 2
        return (ax + (bx - ax) * sm / L, az + (bz - az) * sm / L), s1 - s0

    def high(self, rise, gap=0.6, width=3.6):
        """A sheer step too tall to jump, just ahead: a pound jump gets you up it."""
        a = self.cur
        t, _ = self._frame(a.theta)
        start = self._ahead(a, t, 0.75)

        def check(p, t, g):
            land = (start[0] + t[0] * (g + 2.2), start[1] + t[1] * (g + 2.2))
            path = self._path((start[0], start[1], a.top + 0.15), (start[0], start[1], p.top + 0.4), (land[0], land[1], p.top + 0.4))
            self._clear(a, p, path)
            return path
        p, t, g = self._rib('high', rise, gap, width, 0.4, check)
        self._test('high', a, p, start, t)
        return self._advance(p)

    def vine(self, rise, leap=False, gap=None, width=3.8):
        """A rib with a vine up its face to the next ledge: right ahead (walk into it), or
        across a gap (`leap`: jump at it)."""
        a = self.cur
        kind = 'leap' if leap else 'vine'
        g = gap if gap is not None else (self.rng.uniform(1.5, 2.2) if leap else 0.25)
        below = 1.6 if leap else 0.3
        t, _ = self._frame(a.theta)
        start = self._ahead(a, t, 1.2 if not leap else EDGE_IN)
        face = {}

        def check(p, t, g):
            mid, length = self._exposed(p, a.top + 0.5)
            assert mid is not None and length - 0.4 >= 1.4, '%s: the face of %s is too narrow for a vine' % (self.name, p.name)
            face['mid'], face['width'] = mid, min(length - 0.4, 3.0)
            if leap:
                land = (start[0] + t[0] * (g + EDGE_IN), start[1] + t[1] * (g + EDGE_IN))
                path = self._path((start[0], start[1], a.top + 0.15), (land[0], land[1], a.top + 0.6), bump=0.6)
                self._clear(a, p, path)
                return path
            return None
        p, t, g = self._rib(kind, rise, g, width, below, check)
        mid = face['mid']
        nx, nz = p.wall[2]
        y0 = a.top - below
        self.K.vine_wall(mid[0] + nx * 0.15, y0, mid[1] + nz * 0.15, p.top - y0 + 0.3, math.degrees(math.atan2(nx, nz)), width=face['width'], parent=self.parent)
        self._test(kind, a, p, start, t, vine=[mid[0], mid[1]])
        return self._advance(p)

    def mushroom(self, rise, scale=2.2, gap=1.2, width=3.8):
        """A giant mushroom at the far side of the current ledge, bouncing you up to a rib
        `rise` above."""
        a = self.cur
        t, _ = self._frame(a.theta)
        mr = MUSHROOM_R * scale
        e = a.edge(*t)
        back = R.ray_hit(a.pts, a.cx, a.cz, -t[0], -t[1])
        assert e + back >= 2 * mr + 2.0, '%s: %s is too small for a mushroom' % (self.name, a.name)
        mx, mz = a.cx + t[0] * (e - mr - 0.3), a.cz + t[1] * (e - mr - 0.3)
        top_m = a.top + MUSHROOM_H * scale

        def check(p, t, g):
            assert p.top < top_m + MUSHROOM_V ** 2 / (2 * G_UP) - 1.2, '%s: %s is too high to bounce up to' % (self.name, p.name)
            path = self._path((mx, mz, top_m), (mx, mz, p.top + 0.6))
            self._clear(a, p, path)
            return path
        p, _, g = self._rib('mushroom', rise, gap, width, 0.0, check)
        self.K.mushroom(mx, a.top, mz, scale=scale, bounce=1.9, parent='Props/Interactives', name='GiantMushroom')
        self._test('mushroom', a, p, (mx, mz), t, mush=[mx, top_m, mz])
        return self._advance(p)

    def updraft(self, rise, col_r=2.3, gap=1.4, rib_w=3.4):
        """A column of rising wind up the flank, beside a rib of rock: jump in from the current
        ledge, ride up, step off onto the top of the rib, `rise` higher."""
        a = self.cur
        circle = [(col_r * math.cos(k * math.tau / 16), col_r * math.sin(k * math.tau / 16)) for k in range(16)]
        def make_col(th, t, o, sect):
            cx, cz, d = sect
            dist = d + col_r + 0.8
            px, pz = cx + dist * o[0], cz + dist * o[1]
            return [(px + x, pz + z) for (x, z) in circle], px, pz
        col = self._place(make_col, a.top, gap, a.gap)
        col.name = self._name('Updraft')
        (tx, tz), (ox, oz) = col.frame
        top = a.top + rise
        cx, cz, d_top = self.M.flank(col.theta, top)
        col_dist = (col.cx - cx) * ox + (col.cz - cz) * oz
        col_t = (col.cx - cx) * tx + (col.cz - cz) * tz   # the top's middle needn't be over the foot's (the peak leans)
        # the rib beyond the column (on the far side from the ledge you jump from)
        off = col_t + col_r + 0.35 + rib_w / 2
        inner, outer = d_top - 1.5, col_dist + col_r + 1.4
        pts = []
        for (u, v) in ((inner, -1), (outer, -1), (outer + 0.6, 0), (outer, 1), (inner, 1)):
            x = cx + u * ox + (off + v * rib_w / 2) * tx
            z = cz + u * oz + (off + v * rib_w / 2) * tz
            pts.append((x + self.rng.uniform(-0.25, 0.25), z + self.rng.uniform(-0.25, 0.25)))
        mid = (inner + outer) / 2
        b = Plat('', cx + mid * ox + off * tx, cz + mid * oz + off * tz, top, pts, col.theta)
        b.sect = self.M.flank(col.theta, a.top - 2.0)
        b.name = self._name('Rib')
        rings = R.ledge_rings(pts, top, self._anchor(b, back=3.0), rise + 9.0, self.rng, under=0.35,
                              keep=(b.cx, b.cz, rise + 2.0))
        self._solid(pts, min(pt[1] for pt in rings[0]), top, b)
        R.rock(self.K, b.name, self.parent, rings, self.body, self.cap, self.snow, reserve_top=True)
        col_lo, col_hi = a.top - 1.5, top + 2.0
        self.S.node(self._name('Updraft'), self.parent, type_='Area3D', props={
            'transform': xf((col.cx, col_lo, col.cz)), 'script': self.K.scr('updraft'), 'radius': col_r, 'height': col_hi - col_lo})
        self.F.reserve_poly(col.pts)
        g = a.gap(col)
        self._check('updraft', a, b, g)
        ux, uz, dd = a.toward(col)
        e = a.edge(ux, uz) - EDGE_IN
        start = (a.cx + ux * e, a.cz + uz * e)
        self._clear(a, b, self._path((start[0], start[1], a.top + 0.15), (col.cx, col.cz, a.top + 1.0), (col.cx, col.cz, top + 1.5)))
        self.solids.append((col.pts, col_lo, col_hi, col))
        land = (col.cx + tx * (col_r + 0.35 + rib_w / 2), col.cz + tz * (col_r + 0.35 + rib_w / 2))
        assert R.contains(b.pts, *land), '%s: the rib %s is not beside its updraft' % (self.name, b.name)
        self._test('updraft', a, b, start, (ux, uz), col=[col.cx, col.cz, col_r, col_hi], land=list(land))
        return self._advance(b)

    # ---------------------------------------------------------------- the top
    def summit_rib(self, gap=0.6, width=3.6):
        """The last step: a sheer rib up to the mountain's own top, which you walk on to."""
        rise = self.M.top - self.cur.top
        assert 2.6 <= rise <= 4.8, '%s: %.1f m from %s to the top, want 2.6-4.8' % (self.name, rise, self.cur.name)
        return self.high(rise, gap, width)

    def summit(self):
        """The mountain's top as a Plat (for a chest, a checkpoint)."""
        pts = [(p[0], p[2]) for p in self.M.rings[-1]]
        cx, cz = R.centroid(pts)
        return Plat(self.name + 'Summit', cx, cz, self.M.top, pts, self.theta)

    # ---------------------------------------------------------------- extras
    def checkpoint(self, p, spawn_id, label, region):
        self.S.node(p.name + 'Spawn', 'Spawnpoints', type_='Area3D', props={
            'transform': xf((p.cx, p.top, p.cz)), 'script': self.K.scr('spawnpoint'), 'spawn_id': SN(spawn_id),
            'display_name': label, 'region_name': region})

    def tests(self):
        return self.links

    def keeps_clear(self, massif, margin=1.0):
        """Would `massif` (a spur grown on later) stay out of every ledge and every way across?"""
        for p in self.plats:
            for (x, z) in p.pts + [(p.cx, p.cz)]:
                if massif.inside(x, z, p.top + 0.5, margin):
                    return False
        for path in self.paths:
            for (x, z, feet) in path[::2]:
                if any(massif.inside(x, z, feet + h, margin) for h in (0.3, 1.0, 1.7)):
                    return False
        return True
