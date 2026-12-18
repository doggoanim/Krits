"""Passages: enclosed stretches of a road or path between two of a level's landmarks, so the
way from one place to the next runs through a lane, a cutting or a canyon instead of across
open ground, and each landmark opens up again at its end.

A passage follows a polyline (usually part of a road or a path) and lines both sides of it with
banks of terrain cubes: at each station along it, a main block whose face is the corridor's
wall, a lower shoulder behind it (so it reads as a ridge, not a fence), and now and then a knob
on top. Its ends are lower and wider, so the banks rise out of the ground rather than start as
cliffs. A style sets how tall and deep the banks are, what they're made of, and what grows on
them (trees on top, bushes at their feet).

Every block is checked against the ground as it was before any passage went in: it has to
stand on open valley floor (grass, dry grass, sand or dirt; no water, no road, nothing
reserved, no landform or mountain under it, no step bigger than one tier), stay out of the
corridor and off every other road and path (with room to spare, so a path that joins it gets
a way in), stay out of the passage's `keep` discs, and keep clear of every climbing route.
A block that doesn't fit is simply left out, which is also how the walls get their gaps."""
import math
import random
import numpy as np
from rock import Block, Group
from field import Z

# Per style: bank height over the corridor floor, the main block's depth (across), the
# shoulder's height (a share of the bank's), chances of a knob / a tree on top / a bush at the
# foot / a block on grass being an overgrown hedge instead of rock, and what the banks are
# made of ('rock' or 'stone'; 'zone' takes stone on sand, rock elsewhere).
STYLES = {
    'lane': dict(height=(6.0, 10.0), depth=(5.0, 9.0), back=(0.5, 0.75), knob=0.2, tree=0.8, bush=0.4, hedge=0.45, body='zone'),
    'cut': dict(height=(9.0, 15.0), depth=(6.0, 11.0), back=(0.55, 0.8), knob=0.3, tree=0.35, bush=0.15, hedge=0.1, body='rock'),
    'slot': dict(height=(14.0, 22.0), depth=(7.0, 12.0), back=(0.6, 0.85), knob=0.35, tree=0.0, bush=0.0, hedge=0.0, body='stone'),
    'wash': dict(height=(8.0, 14.0), depth=(6.0, 10.0), back=(0.5, 0.75), knob=0.25, tree=0.0, bush=0.0, hedge=0.0, body='stone'),
}
STEP = 7.0            ## metres between stations along a passage
FLARE = 2             ## stations at each end that rise (and widen) out of the ground
GROUND_ZONES = [Z[n] for n in ('grass', 'dry', 'sand', 'dirt')]
FLOOR_TOP = 4.6       ## nothing higher than the valley's tiers may be under a bank
FLOOR_BOTTOM = -3.5   ## ...nor anything lower than the basin (the gorge)
MAX_STEP = 4.6        ## a bank may sit across one tier's edge, no more
PATH_CLEAR = 4.0      ## other roads and paths keep this much room either side
## A block that doesn't fit is tried again: (pushed out by, share of its turn kept, share of its length kept)
ATTEMPTS = [(0.0, 1.0, 1.0), (1.2, 0.3, 1.0), (2.4, 0.0, 0.8), (1.2, 0.0, 0.55)]


class Passages:
    def __init__(self, kit, assets, routes_clear, seed=4242):
        """`assets`: trees, dry_trees, bush (resources), wind (FoliageWind script).
        `routes_clear(group, margin)`: True if a solid keeps clear of every climbing route."""
        self.K, self.S, self.F = kit, kit.S, kit.F
        self.A = assets
        self.routes_clear = routes_clear
        self.rng = random.Random(seed)
        self.parent = kit.group('Terrain/Passages')
        self.names = []
        self.blocks = []   # every bank block placed, for checks
        # the ground as it is before any bank goes in: every block is checked against this
        self.h0 = self.F.h.copy()
        self.zone0 = self.F.zone.copy()
        self.blocked = _grow(self.F.res, 1)   # a metre of room round anything reserved (a mushroom, a ladder)

    def avoid_lines(self, lines, half_width=PATH_CLEAR):
        """Roads and paths no bank may stand on (with room to spare)."""
        for pts in lines:
            self._stamp(lambda: self.F.reserve_line(pts, half_width))

    def _stamp(self, reserve):
        """Runs a Field reserve call into `blocked` only (the level's own reserves untouched)."""
        saved = self.F.res
        self.F.res = self.blocked
        try:
            reserve()
        finally:
            self.F.res = saved

    # ---------------------------------------------------------------- building
    def build(self, name, pts, half, style, keep=(), flare=FLARE):
        """Banks both sides of the polyline `pts`, leaving a corridor `half` metres either side
        of it. `keep`: (x, z, r) discs to leave open (a set piece's way in). `flare`: stations
        at each end that rise out of the ground (fewer for a short passage)."""
        st = STYLES[style]
        rng = random.Random(self.rng.randrange(1 << 30))
        corridor = self.blocked.copy()
        saved = self.blocked
        self.blocked = corridor
        self._stamp(lambda: self.F.reserve_line(pts, half - 0.8))
        for (x, z, r) in keep:
            self._stamp(lambda: self.F.reserve_disc(x, z, r))
        self.blocked = saved
        stations = _stations(pts, STEP)
        n = len(stations)
        placed = 0
        for i, (x, z, tx, tz) in enumerate(stations):
            rise = min(1.0, (i + 0.5) / flare, (n - i - 0.5) / flare)   # 0..1: lower and wider at the ends
            floor = self.F.height(x, z)
            yaw = math.degrees(math.atan2(tx, tz))   # local z along the passage
            for side in (-1, 1):
                nx, nz = tz * side, -tx * side
                d0 = half * (1.0 + (1.0 - rise) * 0.5) + rng.uniform(0.0, 1.5)
                h = rng.uniform(*st['height']) * (0.5 + 0.5 * rise)
                d = rng.uniform(*st['depth'])
                ln = STEP * rng.uniform(1.3, 1.65)
                turn = rng.uniform(-9, 9)
                main = None
                for (push, tk, lk) in ATTEMPTS:   # as it came, then nudged out, squarer and shorter until it fits
                    main = self._bank(corridor, x + nx * (d0 + push + d / 2), z + nz * (d0 + push + d / 2), d, ln * lk, yaw + turn * tk, floor, h, st, name)
                    if main is not None:
                        d0 += push
                        break
                if main is not None:
                    placed += 1
                    self._dress(main, st, rng, x + nx * (d0 - 0.9), z + nz * (d0 - 0.9), floor)
                d2 = rng.uniform(*st['depth'])
                back = d0 + d * 0.8 + d2 / 2
                ln2, turn2, h2 = ln * rng.uniform(1.0, 1.25), rng.uniform(-14, 14), h * rng.uniform(*st['back'])
                for (push, tk, lk) in ATTEMPTS:
                    if self._bank(corridor, x + nx * (back + push), z + nz * (back + push), d2, ln2 * lk, yaw + turn2 * tk, floor, h2, st, name + 'Shoulder'):
                        break
                if main is not None and rng.random() < st['knob']:
                    k = rng.uniform(0.35, 0.6)
                    off = d * rng.uniform(0.05, 0.25)
                    self._bank(None, main.cx + nx * off, main.cz + nz * off, d * k, ln * rng.uniform(0.3, 0.5), yaw + rng.uniform(-30, 30),
                               floor, rng.uniform(2.0, 5.0), st, name + 'Knob', on=main)
        self.names.append((name, placed, 2 * n))
        return placed

    def _bank(self, corridor, cx, cz, sx, sz, yaw, floor, h, st, name, on=None):
        """One block of bank if it fits (see the module's notes); returns its Block or None.
        `on`: a knob sitting on that block, `h` above its top (checked against it, not the ground)."""
        if on is None:
            fit = self._fits(corridor, cx, cz, sx, sz, yaw)
            if fit is None:
                return None
            lo, hi, zone = fit
            y0, top = lo - 1.0, max(hi, floor) + h
        else:
            if not all(on.covers(x, z, -0.5) for (x, z) in Block(cx, cz, sx, sz, 0, 1, yaw).corners()):
                return None
            zone = on.zone
            y0, top = on.y1 - 0.5, on.y1 + h
        b = Block(cx, cz, sx, sz, y0, top, yaw)
        if not self.routes_clear(Group([b]), 3.0):
            return None
        sand = zone == 'sand'
        body = self.K.STONE if st['body'] == 'stone' or (st['body'] == 'zone' and sand) else self.K.ROCK
        cap = {'grass': self.K.GRASS, 'dirt': self.K.GRASS, 'dry': self.K.DRY, 'sand': self.K.SAND}[zone]
        if zone in ('grass', 'dirt') and self.rng.random() < st['hedge']:
            body, cap = self.K.GRASS, None   # overgrown all the way down
        self.K.layer(body, cap, cx, cz, sx, sz, y0, top, yaw=yaw, parent=self.parent, name=name)
        b.zone = zone
        self.blocks.append(b)
        return b

    def _fits(self, corridor, cx, cz, sx, sz, yaw):
        """(lowest, highest ground, zone at the middle) under a block that may stand here, else None."""
        sl, m = self.F._box(cx, cz, sx, sz, yaw)
        if sl is None or not m.any():
            return None
        if corridor[sl][m].any():
            return None
        zones = self.zone0[sl][m]
        if not np.isin(zones, GROUND_ZONES).all():
            return None
        h = self.h0[sl][m]
        lo, hi = float(h.min()), float(h.max())
        if hi > FLOOR_TOP or lo < FLOOR_BOTTOM or hi - lo > MAX_STEP:
            return None
        c = self.F._cell(cx, cz)
        zone = {Z['grass']: 'grass', Z['dirt']: 'dirt', Z['dry']: 'dry', Z['sand']: 'sand'}[int(self.zone0[c])]
        return lo, hi, zone

    def _dress(self, b, st, rng, fx, fz, floor):
        """A tree on the bank's top (inset from its edges), a bush at its foot."""
        if b.zone in ('grass', 'dirt', 'dry') and b.sx >= 5.0 and b.sz >= 5.0 and rng.random() < st['tree']:
            lx, lz = rng.uniform(-1, 1) * (b.sx / 2 - 2.4), rng.uniform(-1, 1) * (b.sz / 2 - 2.4)
            tx, tz = b.cx + b.ux[0] * lx + b.uz[0] * lz, b.cz + b.ux[1] * lx + b.uz[1] * lz
            pool = self.A['dry_trees'] if b.zone == 'dry' else self.A['trees']
            self.S.node('tree', 'Props/Trees', instance=rng.choice(pool), props={'transform': _xf((tx, b.y1 + 0.03, tz), rng.uniform(0, 360), rng.uniform(0.85, 1.25))})
            self.F.reserve_disc(tx, tz, 2.6)
        if b.zone in ('grass', 'dirt') and rng.random() < st['bush']:
            c = self.F._cell(fx, fz)
            if c is not None and abs(float(self.h0[c]) - floor) < 0.3 and not self.blocked[c]:
                p = self.S.node('plant', 'Props/Plants', instance=self.A['bush'], props={'transform': _xf((fx, floor, fz), rng.uniform(0, 360), rng.uniform(0.8, 1.2))})
                self.S.node('Wind', p, type_='Node', props={'script': self.A['wind']})
                self.F.reserve_disc(fx, fz, 1.6)

    def report(self):
        for (name, placed, tried) in self.names:
            print('passage %s: %d of %d bank stations' % (name, placed, tried))


def _grow(mask, cells):
    """`mask` with every set cell spread `cells` cells each way."""
    out = mask.copy()
    for _ in range(cells):
        g = out.copy()
        g[1:, :] |= out[:-1, :]; g[:-1, :] |= out[1:, :]
        g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
        out = g
    return out


def _xf(pos, yaw, scale):
    from tscn import xf
    return xf(pos, yaw=yaw, scale=scale)


def _stations(pts, step):
    """(x, z, tx, tz) every `step` metres along a polyline, tangents smoothed over corners."""
    seg = []
    total = 0.0
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, bz - az)
        seg.append((ax, az, bx, bz, total, ln))
        total += ln

    def at(s):
        s = min(max(s, 0.0), total)
        for (ax, az, bx, bz, s0, ln) in seg:
            if s <= s0 + ln or (ax, az, bx, bz, s0, ln) == seg[-1]:
                t = 0.0 if ln == 0 else (s - s0) / ln
                return ax + (bx - ax) * t, az + (bz - az) * t
        return pts[-1]

    n = max(1, int(total // step))
    out = []
    for k in range(n):
        s = (k + 0.5) * total / n
        x, z = at(s)
        (x0, z0), (x1, z1) = at(s - 3.0), at(s + 3.0)
        d = math.hypot(x1 - x0, z1 - z0) or 1.0
        out.append((x, z, (x1 - x0) / d, (z1 - z0) / d))
    return out
