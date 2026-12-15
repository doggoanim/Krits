"""Platforming routes up a block mountain (rock.Mountain): a chain of places to stand, each
joined to the last by one move the player has.

The route climbs the face of whichever column is outermost where it is, and now and then gets
up onto a column's top (`onto`): that settles the column's height, its top is a terrace, and the
climb goes on up the columns still standing behind it. So every terrace on the way up is one the
route really uses, and the mountain's shape comes out of the climb.

Moves (see MOVES for the numbers they're held to):
    hop       a running jump up or across to the next ledge
    crumble   the same onto a loose block that drops away a moment after you land
    long      a gap too wide to jump (5-9 m): a long jump (roll, then jump)
    high      a sheer step too tall to jump (3-5 m): a pound jump (jump, pound, jump as you land)
    vine      a sheer face with a vine, right in front of you: walk into it, climb, hop off the top
    leap      the same across a gap: jump at the vine, it catches you
    mushroom  a giant mushroom on the ledge bounces you up to somewhere far above
    updraft   a column of rising wind beside the face: jump in, ride it up, step off at the top
    walk      across a terrace to the next face

Ledges are blocks jutting out of the face, built back into the rock however far that is, and
standing on whatever's below when that's close (so low ones are pillars). The tall steps are
either ribs (taller blocks standing out of the face, a sheer side towards you, which a vine
can hang on) or the column itself, when the step is up onto its top.

Every link is checked as it's placed: the gap and rise against what the move can do, the way
across against the mountain and everything built so far, and no two pieces in each other. Each
is also kept as a test (tests()), which the harness plays with the real player. Nothing is
written until commit(), so a mountain whose route doesn't work out can be tried again."""
import math
import rock as R
from tscn import SN, xf, vec3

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
ONTO = {'hop': (0.4, 1.75), 'high': (2.6, 4.8), 'vine': (2.0, 14.0), 'mushroom': (3.0, 9.0), 'updraft': (8.0, 40.0)}
BUMP = {'hop': 0.7, 'crumble': 0.6, 'long': 0.8}   # how high the arc rises over the straight line (clearance checks)
CRUMBLE_THICK = 1.0


class Plat:
    """Somewhere to stand: a top outline (world x, z) at height `top`."""
    def __init__(self, name, cx, cz, top, pts, theta=0.0, ground=False):
        self.name, self.cx, self.cz, self.top, self.pts = name, cx, cz, top, pts
        self.theta, self.ground = theta, ground
        self.wall = None    # a rib's sheer side: ((x, z), (x, z), facing (x, z))
        self.back = None    # a block joining it on to the rock behind (see Route._backed)
        self.label = None
        self.frame = self.sect = None
        self.blk = None     # the block built for it (reaching back into the rock)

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


class Route:
    def __init__(self, kit, name, mountain, rng, parent='Terrain/Mountains', dir=1):
        self.K, self.F, self.S = kit, kit.F, kit.S
        self.name, self.M, self.rng, self.dir = name, mountain, rng, dir
        self.parent = '%s/%s' % (parent, name)
        self.body, self.cap, self.snow = mountain.body, mountain.cap, mountain.snow
        self.plats, self.links, self.solids = [], [], []   # solids: (outline, y_lo, y_hi, owner Plat)
        self.paths = []    # every way across checked, feet positions (to keep later rock out of them)
        self.later = []    # (fn, args, kwargs): the writes, done by commit()
        self.settled = []  # columns this route got on top of, in order
        self.cur, self.theta = None, 0.0

    def _do(self, fn, *args, **kw):
        self.later.append((fn, args, kw))

    def commit(self):
        """Writes everything (call once the whole route has worked out)."""
        self.K.group(self.parent)
        for fn, args, kw in self.later:
            fn(*args, **kw)
        self.later = []

    # ---------------------------------------------------------------- geometry
    def _frame(self, theta):
        """(along the way up, out from the mountain) at angle theta."""
        ox, oz = math.cos(theta), math.sin(theta)
        return (-oz * self.dir, ox * self.dir), (ox, oz)

    def _flank(self, th, half=0.0):
        """The flank at angle th, as far out as it reaches anywhere across `half` metres either
        side (measured straight out along th), so a piece that wide clears it."""
        cx, cz, d = self.M.flank(th)
        if half > 0 and d > 0.5:
            a = math.atan2(half, d)
            for s in (-1.0, -0.5, 0.5, 1.0):
                d = max(d, self.M.flank(th + a * s)[2] * math.cos(a * s))
        return cx, cz, d

    def _place(self, make, top, gap, gapfn):
        """Finds the angle beyond the current platform where `make(theta, t, o)` (an outline on
        the flank at height `top`) leaves `gap` metres, as measured by gapfn."""
        def at(dth):
            th = self.theta + self.dir * dth
            t, o = self._frame(th)
            pts, cx, cz, sect = make(th, t, o)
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
        p = at(hi)
        if abs(gapfn(p) - gap) < 0.3:
            return p
        # the flank jumps about here (a column's corner): look along it for where it comes right
        best = None
        for i in range(1, 160):
            q = at(i * 0.01)
            e = abs(gapfn(q) - gap)
            if best is None or e < best[0]:
                best = (e, q)
            if e < 0.15:
                break
        return best[1]

    def _ledge_outline(self, size, aspect, embed, turn=0.0):
        """A ledge's outline maker: `size` out from the flank, `size * aspect` along the way up
        (turned by `turn` radians off it), its inner side `embed` metres into the flank."""
        a = size * aspect / 2 * self.rng.uniform(0.92, 1.08)
        b = size / 2 * self.rng.uniform(0.92, 1.08)
        c, s = math.cos(turn), math.sin(turn)

        def make(th, t, o):
            u = (t[0] * c + o[0] * s, t[1] * c + o[1] * s)
            v = (-t[0] * s + o[0] * c, -t[1] * s + o[1] * c)
            cx, cz, d = self._flank(th, a * abs(c) + b * abs(s))
            dist = d + a * abs(s) + b * abs(c) - embed
            px, pz = cx + dist * o[0], cz + dist * o[1]
            return R.rect(px, pz, u, v, -a, a, -b, b), px, pz, (cx, cz, d)
        return make

    def _rib_outline(self, width, embed, out_to, extra=0.0):
        """A rib from the flank (sunk `embed` in) out to `out_to` metres from the spine, `width`
        across; corners 0 and 3 are its side facing back the way you came."""
        def make(th, t, o):
            w = width / 2
            cx, cz, d = self._flank(th, w)
            z0 = d - embed
            z1 = max(out_to(cx, cz, o) + extra, z0 + 3.0)
            mid = (z0 + z1) / 2
            return R.rect(cx, cz, t, o, -w, w, z0, z1), cx + mid * o[0], cz + mid * o[1], (cx, cz, d)
        return make

    def _out_to_cur(self, cx, cz, o):
        """How far out from (cx, cz) along o the current platform reaches."""
        return max((x - cx) * o[0] + (z - cz) * o[1] for (x, z) in self.cur.pts) + 1.5

    def _backed(self, p, depth, embed=0.8):
        """The block for platform p: its top outline, down `depth` (or all the way to what's
        below, if that's close). Where its back doesn't reach the rock, a lower block square to
        the face joins it on (p.back), so nothing hangs in the air."""
        cx, cz = R.centroid(p.pts)
        under = self.M.floor_at(cx, cz, p.top - 0.4)
        y0 = under - 0.5 if p.top - depth - under < 6.0 else p.top - depth
        blk = R.Block.from_rect(p.pts, y0, p.top)
        p.back = None
        y = p.top - 0.3
        ox, oz = math.cos(p.theta), math.sin(p.theta)
        d, col = self.M.hit(cx, cz, -ox, -oz, y, upto=30.0)
        if col is not None and d > 0.0:
            n = col.normal_at(cx - ox * d, cz - oz * d)
            dn, col2 = self.M.hit(cx, cz, -n[0], -n[1], y, upto=30.0)
            reach_in = R.ray_hit(p.pts, cx, cz, -n[0], -n[1])
            if col2 is not None and dn > reach_in - 0.5:
                w = min(blk.sx, blk.sz, 3.2) * 0.8
                f = (-n[1], n[0])
                pts = R.rect(cx, cz, f, (-n[0], -n[1]), -w / 2, w / 2, reach_in - 0.6, dn + embed)
                drop = 1.25 if getattr(p, 'loose', False) else 0.35   # below a loose block: it mustn't hold it up
                p.back = R.Block.from_rect(pts, min(y0, p.top - drop - 2.5), p.top - drop)
        for c in self.M.cols:   # no top level with a terrace it overlaps (they'd flicker)
            for bk in (blk, p.back):
                if bk is not None and c.y1 is not None and abs(c.y1 - bk.y1) < 0.15 and R.polys_overlap(c.corners(), bk.corners()):
                    raise AssertionError('%s: a piece level with the terrace under it' % self.name)
        return blk

    def _fits_all(self, p, y0=None):
        """_fits for a platform's block (from y0, if given) and the block joining it on."""
        self._fits(p.blk.corners(), p.blk.y0 if y0 is None else y0, p.top, p)
        if p.back is not None:
            self._fits(p.back.corners(), p.back.y0, p.back.y1, p)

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
        """Checks a new solid (outline pts, from y0 up to y1) keeps out of every way across
        already taken and the headroom over every place to stand, and out of any loose block.
        (Blocks may run into each other: that's how rock looks.)"""
        grown = R.grow(pts, *R.centroid(pts), 0.4)
        for path in self.paths:
            for (x, z, feet) in path[::2]:
                if y0 - 1.8 <= feet <= y1 - 0.2 and R.contains(grown, x, z):
                    raise AssertionError('%s: %s (%.1f-%.1f) would be in the way of a jump already made (feet %.1f)' % (self.name, owner.name or 'a new piece', y0, y1, feet))
        cur = self.cur
        if cur is not None and cur is not owner and not cur.ground and y0 < cur.top + 2.4 and y1 > cur.top + 0.05:
            # it may grow out of the ledge you're on, but not over where you land, stand and take off
            spots = [(cur.cx, cur.cz), self._stand(cur)] + [(t['land'][0], t['land'][1]) if 'land' in t else (t['to'][0], t['to'][2])
                                                             for t in self.links[-1:] if t['name'] == cur.name]
            for (x, z) in spots:
                assert not R.contains(R.grow(pts, *R.centroid(pts), 0.8), x, z), '%s: %s is over where you stand on %s' % (self.name, owner.name or 'a new piece', cur.name)
        for p in self.plats:
            if p is owner or p.ground or p is cur:
                continue
            if y0 < p.top + 2.4 and y1 > p.top + 0.05 and R.polys_overlap(pts, p.pts):
                raise AssertionError('%s: %s (%.1f-%.1f) runs into %s (%.1f)' % (self.name, owner.name or 'a new piece', y0, y1, p.name, p.top))
        mine = getattr(owner, 'pts', pts)
        for (poly, a0, a1, other) in self.solids:   # a loose block mustn't be half inside something that stays
            if other is owner or other is self.cur or not (getattr(other, 'loose', False) or getattr(owner, 'loose', False)):
                continue
            if y0 < a1 + 2.4 and a0 < y1 + 2.4 and R.polys_overlap(R.grow(mine, *R.centroid(mine), 0.3), other.pts):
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

    def _cap_for(self, top):
        return 'snow' if self.snow is not None and top > self.snow else self.cap

    def _build(self, p, kind, crumble=False):
        """Writes platform p (its block worked out by _backed) and notes what it's built into."""
        p.name = self._name(kind)
        b = p.blk
        if p.back is not None:
            self._solid(p.back.corners(), p.back.y0, p.back.y1, p)
            self._do(R.put, self.K, p.back, self.parent, p.name + 'Back', self.body, self._cap_for(p.back.y1))
        if crumble:
            self._solid(b.corners(), p.top - CRUMBLE_THICK, p.top, p)
            self._do(self.S.node, p.name, self.parent, type_='StaticBody3D', props={
                'transform': xf((b.cx, p.top, b.cz), yaw=b.yaw), 'script': self.K.scr('crumbling_ledge'),
                'size': vec3(b.sx, CRUMBLE_THICK, b.sz)})
            self._do(self.F.raise_poly, b.corners(), p.top, 'rock')
        else:
            self._solid(b.corners(), b.y0, p.top, p)
            self._do(R.put, self.K, b, self.parent, p.name, self.body, self._cap_for(p.top))
        self._do(self.F.reserve_poly, p.pts)
        for c in self.M.walls:   # the columns it's built into must stand at least this high
            if any(bk is not None and R.polys_overlap(c.corners(), bk.corners()) for bk in (b, p.back)):
                c.min_top = max(c.min_top, p.top + 0.6)

    def _keep(self, path):
        self.paths.append(path)
        self._do(self.F.reserve_line, [(x, z) for (x, z, _) in path[::3]], 1.0)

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
        cx, cz, d = self._flank(theta, r)
        dist = d + r + 1.5
        x, z = cx + dist * math.cos(theta), cz + dist * math.sin(theta)
        pts = [(x + r * math.cos(a * math.tau / 16), z + r * math.sin(a * math.tau / 16)) for a in range(16)]
        self.cur, self.theta = Plat(self.name + 'Foot', x, z, ground_y, pts, theta, ground=True), theta
        self.plats.append(self.cur)
        out = (x + math.cos(theta) * 22.0, z + math.sin(theta) * 22.0)
        self._keep(self._path((x, z, ground_y + 0.15), (out[0], out[1], ground_y + 0.15)))   # the way in stays open
        return self.cur

    def perch(self, theta, top, size=6.0, label=None):
        """Starts the route on a ledge at `theta`, `top` high, reached some other way (a bridge)."""
        def plan(k):
            make = self._ledge_outline(size, 1.2, size * 0.15 - 0.3 * k)
            t, o = self._frame(theta)
            pts, cx, cz, sect = make(theta, t, o)
            p = Plat('', cx, cz, top, pts, theta)
            p.sect, p.frame, p.label = sect, (t, o), label
            p.blk = self._backed(p, 5.0)
            return p
        p = self._attempt(plan)
        self._build(p, 'Perch')
        return self._advance(p)

    def walk_to(self, p, path, checked=False):
        """Records a walk (a bridge, say) from the current platform onto `p` as a link."""
        if not checked:
            self._clear(self.cur, p, path)
        self._keep(path)
        ux, uz, d = self.cur.toward(p)
        e = self.cur.edge(ux, uz) - 1.0
        self._test('walk', self.cur, p, (self.cur.cx + ux * e, self.cur.cz + uz * e), (ux, uz))

    # ---------------------------------------------------------------- moves: ledges
    def hop(self, rise, gap, size=3.6, aspect=1.0, embed=None, depth=None, kind='hop'):
        """A ledge `rise` above the current one, `gap` metres beyond it."""
        a = self.cur
        embed = size * 0.15 if embed is None else embed
        depth = self.rng.uniform(2.5, 5.0) if depth is None else depth

        def plan(k):
            hi = max_gap(kind, rise)
            g = min(gap + 0.3 * (k // 2), hi - 0.3) if hi else gap   # later tries: a little further on
            # a long, narrow piece is lined up with the jump onto it (you land along it, not across)
            p = self._lined_up(size, aspect, embed - 0.35 * (k % 4), a.top + rise, g) if aspect >= 1.6 else \
                self._place(self._ledge_outline(size, aspect, embed - 0.35 * (k % 4)), a.top + rise, g, a.gap)
            p.name = self._name(kind.capitalize())
            p.loose = kind == 'crumble'
            self._check(kind, a, p, a.gap(p))
            p.blk = self._backed(p, depth)
            start, land, u = self._jump_line(a, p)
            assert not any(bk is not None and bk.covers(start[0], start[1], 0.5) for bk in (p.blk, p.back)), '%s: %s would be over the take-off' % (self.name, p.name)
            path = self._path((start[0], start[1], a.top + 0.15), (land[0], land[1], p.top + 0.15), bump=BUMP.get(kind, 0.7))
            self._clear(a, p, path)
            self._fits_all(p, (p.top - CRUMBLE_THICK) if kind == 'crumble' else None)
            return p, path, start, u
        p, path, start, u = self._attempt(plan)
        self._build(p, kind.capitalize(), crumble=kind == 'crumble')
        self._keep(path)
        self._test(kind, a, p, start, u)
        return self._advance(p)

    def _lined_up(self, size, aspect, embed, top, gap):
        """Places a long ledge (see _ledge_outline) `gap` beyond the current one, turned so its
        long side lines up with the jump onto it: place, measure, turn, place again."""
        a = self.cur
        turn = 0.0
        for _ in range(3):
            p = self._place(self._ledge_outline(size, aspect, embed, turn), top, gap, a.gap)
            (sx, sz), (bx, bz) = self._stand(a), (p.cx, p.cz)
            tx, tz = p.frame[0]
            jump = math.atan2(bz - sz, bx - sx)
            turn = -math.atan2(math.sin(jump - math.atan2(tz, tx)), math.cos(jump - math.atan2(tz, tx))) * self.dir
        return p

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
            p = self._lined_up(width, length / width, width * 0.15 - 0.35 * k, a.top + rise, gap)
            p.name = self._name('Long')
            self._check('long', a, p, a.gap(p))
            p.blk = self._backed(p, 4.0)
            start, land, u = self._jump_line(a, p)
            assert not any(bk is not None and bk.covers(start[0], start[1], 0.5) for bk in (p.blk, p.back)), '%s: %s would be over the take-off' % (self.name, p.name)
            path = self._path((start[0], start[1], a.top + 0.15), (land[0], land[1], p.top + 0.15), bump=0.8)
            self._clear(a, p, path)
            self._fits_all(p)
            return p, path, start, u
        p, path, start, u = self._attempt(plan)
        self._build(p, 'Long')
        self._keep(path)
        self._test('long', a, p, start, u)
        return self._advance(p)

    # ---------------------------------------------------------------- moves: ribs
    def _back_side(self, blk, t):
        """The side of a rib's block facing back along -t: (end, end, outward normal)."""
        cs = blk.corners()
        cx, cz = blk.cx, blk.cz
        best = None
        for i in range(4):
            (ax, az), (bx, bz) = cs[i], cs[(i + 1) % 4]
            mx, mz = (ax + bx) / 2 - cx, (az + bz) / 2 - cz
            m = math.hypot(mx, mz) or 1.0
            n = (mx / m, mz / m)
            score = -(n[0] * t[0] + n[1] * t[1])
            if best is None or score > best[0]:
                best = (score, (ax, az), (bx, bz), n)
        return best[1], best[2], best[3]

    def _rib(self, kind, rise, gap, width, below, check=None):
        """A rib `rise` above the current ledge whose sheer back side is `gap` ahead of it
        (straight on along the way up), reaching down to `below` under the ledge's top.
        `check(p, t, gap)` adds the move's own checks (and returns its path, or None)."""
        a = self.cur
        t, _ = self._frame(a.theta)

        def plan(k):
            w = width * (1.0 + 0.08 * (k % 3))
            make = self._rib_outline(w, 1.2 - 0.25 * (k // 3), self._out_to_cur, 0.7 * (k // 2))
            p = self._place(make, a.top + rise, gap, lambda q: self._gap_along(a, q, t))
            p.name = self._name(kind.capitalize())
            g = self._gap_along(a, p, t)
            self._check(kind, a, p, g)
            p.blk = self._backed(p, rise + below + 3.0)
            p.wall = self._back_side(p.blk, t)
            self._fits_all(p, min(p.blk.y0, a.top - below - 3.0))
            path = check(p, t, g) if check else None
            return p, g, path
        p, g, path = self._attempt(plan)
        self._build(p, kind.capitalize())
        if path:
            self._keep(path)
        return p, t, g

    def _vine_spot(self, p, start, t, y_lo, y_hi):
        """Where on rib p's back side the line on along t from `start` meets it, and the open
        stretch round there (clear of the mountain from y_lo to y_hi): (middle, width) of a vine
        centred as near that point as it fits."""
        (ax, az), (bx, bz), _ = p.wall
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        den = t[0] * uz - t[1] * ux
        assert abs(den) > 1e-6, '%s: the side of %s runs along the way' % (self.name, p.name)
        hs = ((start[0] - ax) * t[1] - (start[1] - az) * t[0]) / -den   # along the side from its first end
        assert 0.0 <= hs <= L, '%s: the way on misses the side of %s' % (self.name, p.name)

        def free(s_):
            x, z = ax + ux * s_, az + uz * s_
            if p.back is not None and p.back.covers(x, z, 0.3):
                return False
            return all(not self.M.inside(x, z, y, margin=0.2) for y in (y_lo, (y_lo + y_hi) / 2, y_hi))
        assert free(hs), '%s: rock in front of the side of %s' % (self.name, p.name)
        s0 = s1 = hs
        while s0 - 0.2 >= 0.0 and free(s0 - 0.2):
            s0 -= 0.2
        while s1 + 0.2 <= L and free(s1 + 0.2):
            s1 += 0.2
        assert hs - s0 >= 0.8 and s1 - hs >= 0.8, '%s: the side of %s is too narrow for a vine' % (self.name, p.name)
        w = min(2.6, s1 - s0 - 0.3)
        sc = max(s0 + w / 2 + 0.15, min(s1 - w / 2 - 0.15, hs))
        return (ax + ux * sc, az + uz * sc), w, (ax + ux * hs, az + uz * hs)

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
        """A rib with a vine up its side to the next ledge: right ahead (walk into it), or
        across a gap (`leap`: jump at it)."""
        a = self.cur
        kind = 'leap' if leap else 'vine'
        g = gap if gap is not None else (self.rng.uniform(1.5, 2.2) if leap else 0.25)
        below = 1.6 if leap else 0.3
        t, _ = self._frame(a.theta)
        start = self._ahead(a, t, 1.2 if not leap else EDGE_IN)
        face = {}

        def check(p, t, g):
            face['mid'], face['width'], hit = self._vine_spot(p, start, t, a.top + 0.5, p.top - 0.5)
            at = (hit[0] - t[0] * 0.45, hit[1] - t[1] * 0.45)   # body against the vine
            if leap:
                path = self._path((start[0], start[1], a.top + 0.15), (at[0], at[1], a.top + 0.6), (at[0], at[1], p.top + 0.2), bump=0.6)
            else:
                path = self._path((start[0], start[1], a.top + 0.15), (at[0], at[1], a.top + 0.15), (at[0], at[1], p.top + 0.2))
            self._clear(a, p, path)
            return path
        p, t, g = self._rib(kind, rise, g, width, below, check)
        mid = face['mid']
        nx, nz = p.wall[2]
        y0 = a.top - below
        self._do(self.K.vine_wall, mid[0] + nx * 0.15, y0, mid[1] + nz * 0.15, p.top - y0 + 0.3, math.degrees(math.atan2(nx, nz)), width=face['width'], parent=self.parent)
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
        self._do(self.K.mushroom, mx, a.top, mz, scale=scale, bounce=1.9, parent='Props/Interactives', name='GiantMushroom')
        self._test('mushroom', a, p, (mx, mz), t, mush=[mx, top_m, mz])
        return self._advance(p)

    def _column_spot(self, a, gap, col_r):
        """Where an updraft goes: beside the current ledge along the way up, against the face."""
        circle = [(col_r * math.cos(k * math.tau / 16), col_r * math.sin(k * math.tau / 16)) for k in range(16)]

        def make_col(th, t, o):
            cx, cz, d = self._flank(th, col_r)
            dist = d + col_r + 0.8
            px, pz = cx + dist * o[0], cz + dist * o[1]
            return [(px + x, pz + z) for (x, z) in circle], px, pz, (cx, cz, d)
        return self._place(make_col, a.top, gap, a.gap)

    def updraft(self, rise, col_r=2.3, gap=1.4, rib_w=3.4):
        """A column of rising wind up the face, beside a rib of rock: jump in from the current
        ledge, ride up, step off onto the top of the rib, `rise` higher."""
        a = self.cur
        col = self._column_spot(a, gap, col_r)
        col.name = self._name('Updraft')
        (tx, tz), (ox, oz) = col.frame
        top = a.top + rise
        cx, cz, d_top = self._flank(col.theta, rib_w)
        col_dist = (col.cx - cx) * ox + (col.cz - cz) * oz
        col_t = (col.cx - cx) * tx + (col.cz - cz) * tz
        off = col_t + col_r + 0.35 + rib_w / 2   # the rib beyond the column (away from the ledge you jump from)
        inner, outer = d_top - 1.2, col_dist + col_r + 1.4
        pts = R.rect(cx, cz, (tx, tz), (ox, oz), off - rib_w / 2, off + rib_w / 2, inner, outer)
        mid = (inner + outer) / 2
        b = Plat('', cx + mid * ox + off * tx, cz + mid * oz + off * tz, top, pts, col.theta)
        b.name = self._name('Rib')
        b.blk = self._backed(b, rise + 9.0)
        self._fits_all(b)
        land = (col.cx + tx * (col_r + 0.35 + rib_w / 2), col.cz + tz * (col_r + 0.35 + rib_w / 2))
        checked = self._updraft_checks(a, b, col, top, land)
        self._build(b, 'Rib')
        self._updraft_commit(a, b, col, col_r, top, land, checked)
        return self._advance(b)

    def _updraft_checks(self, a, b, col, top, land):
        """Checks the ride up an updraft from a to b: (path, take-off point, direction)."""
        g = a.gap(col)
        self._check('updraft', a, b, g)
        ux, uz, _ = a.toward(col)
        e = a.edge(ux, uz) - EDGE_IN
        start = (a.cx + ux * e, a.cz + uz * e)
        path = self._path((start[0], start[1], a.top + 0.15), (col.cx, col.cz, a.top + 1.0), (col.cx, col.cz, top + 1.5), (land[0], land[1], top + 0.4))
        self._clear(a, b, path)
        assert R.contains(b.pts, *land), '%s: %s is not beside its updraft' % (self.name, b.name)
        self._fits(col.pts, a.top - 1.5, top + 2.0, col)
        return path, start, (ux, uz)

    def _updraft_commit(self, a, b, col, col_r, top, land, checked, poly=None):
        path, start, u = checked
        col_lo, col_hi = a.top - 1.5, top + 2.0
        self.solids.append((col.pts, col_lo, col_hi, col))
        self._keep(path)
        self._do(self.S.node, col.name, self.parent, type_='Area3D', props={
            'transform': xf((col.cx, col_lo, col.cz)), 'script': self.K.scr('updraft'), 'radius': col_r, 'height': col_hi - col_lo})
        self._do(self.F.reserve_poly, col.pts)
        extra = {'poly': poly} if poly else {}
        self._test('updraft', a, b, start, u, col=[col.cx, col.cz, col_r, col_hi], land=list(land), **extra)

    # ---------------------------------------------------------------- moves: up onto a column
    def _terrace(self, P, n, col, h, name, need=4.6):
        """Where you land on col's top (settled at h) coming up its side at P (outward normal n),
        and, if the next face is further back than that, a spot at its foot to walk to. Columns
        standing too close behind (that nothing is built into yet) are cut back to make room."""
        f = (-n[1], n[0])
        inward = (-n[0], -n[1])
        probe = (P[0] - n[0] * 0.05, P[1] - n[1] * 0.05)
        spine = (self.M.cx, self.M.cz)

        def free(c):
            return c is not col and c.y1 is None and c.min_top == -R.INF

        L = 0.0
        for _ in range(8):
            across = col.ray(probe[0], probe[1], *inward)
            assert across, '%s: lost the column' % self.name
            L = across[1]
            nxt, who = self.M.hit(probe[0], probe[1], *inward, h + 0.5, skip=(col,), upto=L)
            if nxt is None:
                break
            L = nxt
            if L >= need or who not in self.M.cols or not free(who) or not who.cut_back(n, need - L + 0.3, spine):
                break
        assert L >= 2.4, '%s: the top of the column is too narrow to land on here (%.1f m)' % (self.name, L)
        land_d = min(L - 0.35, 4.0)
        for W in (3.4, 2.4):
            pts = R.rect(P[0], P[1], f, inward, -W / 2, W / 2, 0.15, land_d)
            if not all(col.covers(x, z, -0.05) for (x, z) in pts):
                continue
            for _ in range(6):   # walls beside the spot: cut them back too, where we may
                bad = [c for c in self.M.walls if c is not col and any(c.covers(x, z, 0.1) for (x, z) in pts)]
                if not bad or not all(free(c) and c.cut_back(n, 1.0, spine) for c in bad):
                    break
            if not any(c is not col and any(c.covers(x, z, 0.1) for (x, z) in pts) for c in self.M.walls):
                break
        else:
            raise AssertionError('%s: no room on the column top' % self.name)
        for (poly, y0, y1, owner) in self.solids:   # nothing of ours sticking up through it
            if owner is not self.cur and y1 > h - 0.3 and y0 < h + 2.5 and R.polys_overlap(pts, poly):
                raise AssertionError('%s: %s is in the way on the terrace' % (self.name, owner.name))
        cx, cz = R.centroid(pts)
        qx, qz = P[0] - n[0] * L, P[1] - n[1] * L   # where the next face is (the way on round goes from there)
        on = math.atan2(qz - self.M.cz, qx - self.M.cx)
        land = Plat(name, cx, cz, h, pts, on)
        foot = None
        if L - 0.35 > land_d + 2.0:
            fpts = R.rect(P[0], P[1], f, inward, -W / 2, W / 2, L - 0.35 - 3.0, L - 0.35)
            fx, fz = R.centroid(fpts)
            foot = Plat(name + 'Foot', fx, fz, h, fpts, on)
        return land, foot

    def _face(self, a, y):
        """The column side straight in from a's stand point: (P, n, column, distance)."""
        sx, sz = self._stand(a)
        ox, oz = math.cos(a.theta), math.sin(a.theta)
        d, col = self.M.hit(sx, sz, -ox, -oz, y, upto=14.0)
        assert col is not None and col in self.M.walls, '%s: no column behind %s' % (self.name, a.name)
        for _ in range(3):   # square on to it (that may find another column's corner first)
            n = col.normal_at(sx - ox * d, sz - oz * d)
            d2, col2 = self.M.hit(sx, sz, -n[0], -n[1], y, upto=14.0)
            assert col2 is not None and col2 in self.M.walls, '%s: no column square behind %s' % (self.name, a.name)
            if col2 is col:
                return (sx - n[0] * d2, sz - n[1] * d2), n, col, d2
            col, d, (ox, oz) = col2, d2, n
        raise AssertionError('%s: the face behind %s is broken up' % (self.name, a.name))

    def onto(self, kind, rise, tries=6):
        """Up onto the top of the column you're climbing, `rise` above the current ledge, by
        `kind` ('hop', 'high', 'vine', 'mushroom' or 'updraft'), settling its height. Where its
        top is too narrow to land on, hops on along the face first and tries again."""
        err = None
        for k in range(tries):
            try:
                return self._onto(kind, rise)
            except AssertionError as e:
                err = e
                if k < tries - 1:
                    self.hop(self.rng.uniform(0.3, 0.8), self.rng.uniform(1.3, 1.9))
        raise err

    def _onto(self, kind, rise):
        """One try at `onto`: everything is checked before anything is kept or written."""
        a = self.cur
        lo, hi = ONTO[kind]
        assert lo <= rise <= hi, '%s: %s of %.1f m onto a column' % (self.name, kind, rise)
        h = a.top + rise
        name = self._name('Terrace')
        if kind == 'updraft':
            return self._onto_updraft(a, h, name)
        P, n, col, dist = self._face(a, a.top + 0.5)
        assert h >= col.min_top, '%s: that column has to stand higher here' % self.name
        land, foot = self._terrace(P, n, col, h, name)
        inward = (-n[0], -n[1])
        sx, sz = self._stand(a)
        lp = (P[0] - n[0] * 1.2, P[1] - n[1] * 1.2)
        writes, extra = [], {}
        if kind == 'hop':
            assert dist <= (reach(rise) or 0) - EDGE_IN - 0.5, '%s: too far from the face to jump up' % self.name
            path = self._path((sx, sz, a.top + 0.15), (lp[0], lp[1], h + 0.15), bump=0.7)
            start = (sx, sz)
        elif kind == 'high':
            start = (P[0] + n[0] * 0.75, P[1] + n[1] * 0.75)
            assert R.contains(a.pts, *start), '%s: nowhere to pound-jump from by the face' % self.name
            path = self._path((start[0], start[1], a.top + 0.15), (start[0], start[1], h + 0.4), (lp[0], lp[1], h + 0.4))
        elif kind == 'vine':
            mid, width = self._face_span(P, n, col, a.top + 0.5, h - 0.5)
            start = (sx, sz)
            path = self._path((sx, sz, a.top + 0.15), (mid[0] + n[0] * 0.45, mid[1] + n[1] * 0.45, a.top + 0.15),
                              (mid[0] + n[0] * 0.45, mid[1] + n[1] * 0.45, h + 0.2), (lp[0], lp[1], h + 0.15))
            y0 = a.top - 0.3
            writes.append((self.K.vine_wall, (mid[0] + n[0] * 0.15, y0, mid[1] + n[1] * 0.15, h - y0 + 0.3, math.degrees(math.atan2(n[0], n[1]))),
                           {'width': width, 'parent': self.parent}))
            extra = {'vine': [mid[0], mid[1]]}
        else:   # mushroom: on the ledge by the face
            mr = MUSHROOM_R * 2.2
            mx, mz = P[0] + n[0] * (mr + 0.45), P[1] + n[1] * (mr + 0.45)
            assert all(R.contains(a.pts, mx + math.cos(q) * mr * 0.9, mz + math.sin(q) * mr * 0.9) for q in (0, 1.57, 3.14, 4.71)), '%s: no room for a mushroom on %s' % (self.name, a.name)
            top_m = a.top + MUSHROOM_H * 2.2
            assert h < top_m + MUSHROOM_V ** 2 / (2 * G_UP) - 1.2, '%s: too high to bounce up to' % self.name
            start = (mx, mz)
            path = self._path((mx, mz, top_m), (mx, mz, h + 1.0), (lp[0], lp[1], h + 0.4))
            clear_of = (mx + n[0] * (mr + 1.3), mz + n[1] * (mr + 1.3))   # where to land on the ledge, past the mushroom
            assert R.contains(R.grow(a.pts, *R.centroid(a.pts), -0.5), *clear_of), '%s: no room past the mushroom on %s' % (self.name, a.name)
            writes.append((self._land_at, (a.name, clear_of), {}))
            writes.append((self.K.mushroom, (mx, a.top, mz), {'scale': 2.2, 'bounce': 1.9, 'parent': 'Props/Interactives', 'name': 'GiantMushroom'}))
            extra = {'mush': [mx, top_m, mz]}
        self.M.settle(col, h)
        try:
            self._clear(a, land, path)
            fpath = self._walk_check(land, foot, h)
        except AssertionError:
            col.y1 = None
            raise
        for fn, args, kw in writes:
            self._do(fn, *args, **kw)
        self.settled.append(col)
        self._keep(path)
        self._test(kind, a, land, start, inward, poly=[list(c) for c in col.corners()], **extra)
        return self._arrive(land, foot, fpath)

    def _land_at(self, name, point):
        """The link onto platform `name` aims for `point` (not its middle)."""
        for t in self.links:
            if t['name'] == name:
                t['land'] = list(point)

    def _walk_check(self, land, foot, h):
        """The walk across a terrace to the next face, checked (None if there's no walk)."""
        if foot is None:
            return None
        path = self._path((land.cx, land.cz, h + 0.1), (foot.cx, foot.cz, h + 0.1))
        self._clear(land, foot, path)
        return path

    def _arrive(self, land, foot, fpath):
        """On to a terrace (and across it to the next face's foot)."""
        self._do(self.F.reserve_poly, land.pts)
        self._advance(land)
        if foot is not None:
            self.walk_to(foot, fpath, checked=True)
            self._do(self.F.reserve_poly, foot.pts)
            self._advance(foot)
        return land

    def _face_span(self, P, n, col, y_lo, y_hi):
        """The open stretch of col's side round P (for a vine): (middle, width)."""
        f = (-n[1], n[0])
        ok = []
        for i in range(-8, 9):
            s = i * 0.2
            x, z = P[0] + f[0] * s, P[1] + f[1] * s
            on = col.covers(x - n[0] * 0.1, z - n[1] * 0.1) and not col.covers(x + n[0] * 0.1, z + n[1] * 0.1)
            free = all(not self.M.inside(x + n[0] * 0.3, z + n[1] * 0.3, y, margin=0.05) for y in (y_lo, (y_lo + y_hi) / 2, y_hi))
            ok.append(on and free)
        i0 = i1 = 8
        while i0 > 0 and ok[i0 - 1]:
            i0 -= 1
        while i1 < 16 and ok[i1 + 1]:
            i1 += 1
        assert ok[8] and (i1 - i0) * 0.2 >= 1.6, '%s: the face is too broken up for a vine' % self.name
        sm = (i0 + i1) / 2 - 8
        return (P[0] + f[0] * sm * 0.2, P[1] + f[1] * sm * 0.2), min((i1 - i0) * 0.2, 2.6)

    def _onto_updraft(self, a, h, name):
        col_r = 2.3
        circle = self._column_spot(a, self.rng.uniform(1.2, 1.7), col_r)
        circle.name = name.replace('Terrace', 'Updraft')
        ox, oz = math.cos(circle.theta), math.sin(circle.theta)
        d, col = self.M.hit(circle.cx, circle.cz, -ox, -oz, a.top + 0.5, upto=col_r + 4.0)
        assert col is not None and col in self.M.walls, '%s: no face behind the updraft' % self.name
        P0 = (circle.cx - ox * d, circle.cz - oz * d)
        n = col.normal_at(*P0)
        d, col2 = self.M.hit(circle.cx, circle.cz, -n[0], -n[1], a.top + 0.5, upto=col_r + 4.0)
        assert col2 is col, '%s: the face behind the updraft is broken up' % self.name
        P = (circle.cx - n[0] * d, circle.cz - n[1] * d)
        assert h >= col.min_top, '%s: that column has to stand higher here' % self.name
        land, foot = self._terrace(P, n, col, h, name)
        lp = (P[0] - n[0] * 1.3, P[1] - n[1] * 1.3)
        self.M.settle(col, h)
        try:
            checked = self._updraft_checks(a, land, circle, h, lp)
            fpath = self._walk_check(land, foot, h)
        except AssertionError:
            col.y1 = None
            raise
        self.settled.append(col)
        self._updraft_commit(a, land, circle, col_r, h, lp, checked, poly=[list(c) for c in col.corners()])
        return self._arrive(land, foot, fpath)

    def top_out(self, target):
        """Climbs on to within a sheer step of `target`, then up onto the column there: the summit."""
        while target - self.cur.top > 4.6:
            left = target - self.cur.top
            if left > 9.0:
                self.vine(min(left - 4.0, 8.0), leap=True)
            else:
                self.hop(min(self.rng.uniform(1.2, 1.6), left - 3.0), self.rng.uniform(1.4, 2.0))
        left = target - self.cur.top
        p = self.onto('high' if left >= 2.6 else 'hop', max(left, 0.8))
        self.M.summit = self.settled[-1]
        return p

    # ---------------------------------------------------------------- the top
    def summit(self):
        """The mountain's top as a Plat (for a chest, a checkpoint)."""
        c = self.M.summit
        pts = c.corners()
        return Plat(self.name + 'Summit', c.cx, c.cz, c.y1, pts, self.theta)

    # ---------------------------------------------------------------- extras
    def checkpoint(self, p, spawn_id, label, region):
        self._do(self.S.node, p.name + 'Spawn', 'Spawnpoints', type_='Area3D', props={
            'transform': xf((p.cx, p.top, p.cz)), 'script': self.K.scr('spawnpoint'), 'spawn_id': SN(spawn_id),
            'display_name': label, 'region_name': region})

    def tests(self):
        return self.links

    def keeps_clear(self, solid, margin=1.0):
        """Would `solid` (anything with inside(), built later) stay out of every ledge and every
        way across?"""
        for p in self.plats:   # nor over one, low enough to hit with a pound jump
            for (x, z) in p.pts + [(p.cx, p.cz)]:
                if any(solid.inside(x, z, p.top + hh, margin, margin) for hh in (0.5, 3.0, 5.5, 8.0)):
                    return False
        for path in self.paths:
            for (x, z, feet) in path[::2]:
                if any(solid.inside(x, z, feet + hh, margin, margin * 0.5) for hh in (0.3, 1.0, 1.7)):
                    return False
        return True
