"""Natural rock for generated levels, written as RockMass nodes (world/rock_mass.gd): rings of
points from the bottom up, each ring an outline at its own height, the top ring being the top
surface. Here: wobbly outlines, mountains (Massif), the range round a level's edge
(mountain_range), ledges jutting out of a cliff and pillars standing on the ground.

Angles are in the x/z plane: direction (cos a, sin a) is (x, z)."""
import math
import random
from tscn import Raw, xf, f as num

BODY = {'rock': 0, 'sandstone': 1}
CAP = {None: 0, 'grass': 1, 'dry': 2, 'sand': 3}
CAP_ZONE = {None: 'rock', 'grass': 'grass', 'dry': 'dry', 'sand': 'sand'}
NO_SNOW = 10000.0


# ---------------------------------------------------------------- outlines
def waves(rng, amp, lo=2, hi=6):
    """A smooth wobble round a circle: a few sine waves with random phases, -amp..amp."""
    ws = [(k, rng.uniform(0, math.tau), rng.uniform(0.5, 1.0) / k) for k in range(lo, hi)]
    norm = sum(w for _, _, w in ws) or 1.0
    return lambda a: amp * sum(w * math.sin(k * a + ph) for k, ph, w in ws) / norm


def ellipse_r(theta, r, aspect=1.0, heading=0.0):
    """Radius of an ellipse at angle `theta`: `r` across, `r * aspect` along `heading`."""
    a, b = r * aspect, r
    t = theta - heading
    return a * b / math.hypot(b * math.cos(t), a * math.sin(t))


def angles(rng, n, jitter=0.25):
    s = rng.uniform(0, math.tau)
    return [s + (i + rng.uniform(-jitter, jitter)) * math.tau / n for i in range(n)]


def outline(rng, r, n=9, rough=0.12, aspect=1.0, heading=0.0, cx=0.0, cz=0.0):
    """A wobbly ellipse of n points round (cx, cz), `r` across."""
    w = waves(rng, rough, 2, 5)
    out = []
    for th in angles(rng, n):
        rad = ellipse_r(th, r, aspect, heading) * (1 + w(th) + rng.uniform(-rough, rough) * 0.3)
        out.append((cx + rad * math.cos(th), cz + rad * math.sin(th)))
    return out


def flatten(pts, cx, cz, dx, dz, dist):
    """Pulls every point further than `dist` from (cx, cz) along (dx, dz) back onto that line,
    so the outline gets a straight side there (a wall a vine can hang on). Keeps the count."""
    out = []
    for (x, z) in pts:
        d = (x - cx) * dx + (z - cz) * dz
        if d > dist:
            k = dist / d
            out.append((cx + (x - cx) * k, cz + (z - cz) * k))
        else:
            out.append((x, z))
    return out


def flat_side(pts, cx, cz, dx, dz, dist):
    """The straight side flatten() made: its two ends, or None."""
    on = [(x, z) for (x, z) in pts if abs((x - cx) * dx + (z - cz) * dz - dist) < 1e-6]
    if len(on) < 2:
        return None
    tx, tz = -dz, dx
    on.sort(key=lambda p: (p[0] - cx) * tx + (p[1] - cz) * tz)
    return on[0], on[-1]


def ray_hit(pts, cx, cz, dx, dz):
    """How far from (cx, cz) along (dx, dz) the outline is."""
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


def scaled(pts, ax, az, s):
    return [(ax + (x - ax) * s, az + (z - az) * s) for (x, z) in pts]


def polys_overlap(a, b):
    """Rough test: any corner of one inside the other, or the centres inside each other."""
    if any(contains(b, x, z) for (x, z) in a) or any(contains(a, x, z) for (x, z) in b):
        return True
    ca, cb = centroid(a), centroid(b)
    return contains(b, *ca) or contains(a, *cb)


# ---------------------------------------------------------------- writing a RockMass
def rock(kit, name, parent, rings, body='rock', cap='grass', snow=None, collide=True, stamp=True, reserve_top=False):
    """Writes a RockMass from rings of world (x, y, z) points, bottom first, all the same
    length. Stamps it into the Field: every ring is solid at its height, the flanks are
    reserved (nothing gets scattered on a cliff) and the top is free ground of the cap's kind
    (reserved too if `reserve_top`, for a ledge on a climb)."""
    n = len(rings[0])
    ox, oz = centroid([(p[0], p[2]) for p in rings[0]])
    vals = []
    for ring in rings:
        assert len(ring) == n, name
        for (x, y, z) in ring:
            vals += [x - ox, y, z - oz]
    props = {'transform': xf((ox, 0.0, oz)), 'script': kit.scr('rock_mass'), 'ring_size': n,
             'points': Raw('PackedVector3Array(%s)' % ', '.join(num(v) for v in vals)),
             'body': BODY[body], 'cap': CAP[cap]}
    if snow is not None:
        props['snow_above'] = float(snow)
    if not collide:
        props['collide'] = False
    node = kit.S.node(name, parent, type_='StaticBody3D', props=props)
    if stamp:
        top = [(x, z) for (x, y, z) in rings[-1]]
        top_y = max(p[1] for p in rings[-1])
        for ring in rings[:-1]:
            poly = [(x, z) for (x, y, z) in ring]
            kit.F.raise_poly(poly, max(p[1] for p in ring), 'rock')
            kit.F.reserve_poly(poly, exclude=top)
        kit.F.raise_poly(top, top_y, CAP_ZONE[cap])
        if reserve_top:
            kit.F.reserve_poly(top)
    return node


def ledge_rings(top_pts, top, anchor, depth, rng, under=0.25, keep=None):
    """A ledge jutting out of a cliff: its top outline (world x, z) at `top`, a bevel just
    under the rim, then an underside narrowing over `depth` metres towards `anchor` (a point
    inside the cliff), like a bracket fungus. `keep` = (x, z, down): scale about this point
    instead for the first `down` metres, so a flat side through it stays one vertical wall."""
    cx, cz = centroid(top_pts)
    ax, az = anchor
    rings = [[(x, top, z) for (x, z) in top_pts]]   # top first; flipped at the end
    bevel = scaled(top_pts, *(keep[:2] if keep else (cx, cz)), 0.96)
    rings.append([(x, top - 0.22, z) for (x, z) in bevel])
    base, y0 = bevel, top - 0.22
    if keep:
        kx, kz, down = keep
        base, y0 = scaled(top_pts, kx, kz, 1.02), top - down
        rings.append([(x, y0, z) for (x, z) in base])
    below = max(depth - (top - y0), 0.8)
    for t in (0.45, 1.0):
        s = 1.0 + (under - 1.0) * t
        j = 0.15 * t
        rings.append([(x + rng.uniform(-j, j), y0 - below * t, z + rng.uniform(-j, j)) for (x, z) in scaled(base, ax, az, s)])
    return list(reversed(rings))


def pillar_rings(top_pts, top, bottom, rng, flare=1.18, keep=None, steps=3):
    """A pillar standing from `bottom` up to a top outline at `top`, widening towards its
    foot. `keep` = (x, z): widen about this point, so a flat side through it stays one wall."""
    cx, cz = keep if keep else centroid(top_pts)
    rings = [[(x, top, z) for (x, z) in top_pts]]
    rings.append([(x, top - 0.22, z) for (x, z) in scaled(top_pts, cx, cz, 0.96)])
    for i in range(1, steps + 1):
        t = i / steps
        y = top - 0.22 + (bottom - (top - 0.22)) * t
        s = 1.0 + (flare - 1.0) * t ** 1.5
        j = 0.0 if keep else 0.12 * t
        rings.append([(x + rng.uniform(-j, j), y, z + rng.uniform(-j, j)) for (x, z) in scaled(top_pts, cx, cz, s)])
    return list(reversed(rings))


# ---------------------------------------------------------------- mountains
class Massif:
    """A mountain: rings of `n` points round (cx, cz), one per (height, radius) in `profile`
    (bottom first; the last is the summit, a level top). The outline wobbles smoothly (the
    same big wobble all the way up, slowly twisting, so it reads as one mass), every ring adds
    its own crags, and the middle wanders (`lean` from foot to summit plus a random walk of
    `wander` m per ring). Every side face is kept steep: between two rings a point moves in by
    at most `steep` x the rise and out by at most `overhang` x the rise, so nobody walks up a
    flank."""

    def __init__(self, rng, cx, cz, profile, n=20, rough=0.16, aspect=1.0, heading=0.0, lean=(0.0, 0.0),
                 twist=0.7, steep=0.58, overhang=0.06, crag=0.07, wander=0.6, step=None):
        if step:   # more rings, so the flanks break into smaller, craggier facets
            fine = [profile[0], profile[1]]
            for (y0, r0), (y1, r1) in zip(profile[1:], profile[2:]):
                k = max(1, math.ceil((y1 - y0) / step))
                fine += [(y0 + (y1 - y0) * i / k, r0 + (r1 - r0) * i / k) for i in range(1, k + 1)]
            profile = fine
        self.cx, self.cz, self.profile, self.n = cx, cz, profile, n
        th = angles(rng, n, 0.32)
        w = waves(rng, rough, 2, 6)
        K = len(profile)
        rings = []
        wx = wz = 0.0
        for k, (y, r) in enumerate(profile):
            t = k / (K - 1)
            if 0 < k < K - 1:
                wx += rng.gauss(0, wander)
                wz += rng.gauss(0, wander)
            ox, oz = cx + lean[0] * t + wx, cz + lean[1] * t + wz
            d = waves(rng, crag * 0.6, 3, 9)
            rk = r * (1 + rng.uniform(-0.05, 0.05)) if 0 < k < K - 1 else r
            ring = []
            for a in th:
                rad = ellipse_r(a, rk, aspect, heading) * (1 + w(a + twist * t) + d(a) + rng.uniform(-crag, crag))
                ring.append([ox + rad * math.cos(a), y, oz + rad * math.sin(a)])
            rings.append(ring)
        for k in range(1, K):
            dy = profile[k][0] - profile[k - 1][0]
            ox, oz = centroid([(p[0], p[2]) for p in rings[k]])
            for i in range(n):
                px, _, pz = rings[k - 1][i]
                qx, qy, qz = rings[k][i]
                mx, mz = qx - px, qz - pz
                rx, rz = px - ox, pz - oz
                rl = math.hypot(rx, rz) or 1.0
                ux, uz = rx / rl, rz / rl
                out = mx * ux + mz * uz
                if out > overhang * dy:
                    mx -= (out - overhang * dy) * ux
                    mz -= (out - overhang * dy) * uz
                ml = math.hypot(mx, mz)
                if ml > steep * dy:
                    mx, mz = mx * steep * dy / ml, mz * steep * dy / ml
                rings[k][i] = [px + mx, qy, pz + mz]
        self.rings = [[tuple(p) for p in ring] for ring in rings]

    @property
    def top(self):
        return self.profile[-1][0]

    @property
    def bottom(self):
        return self.profile[0][0]

    def section(self, y):
        """(centre x, centre z, outline) of the mountain at height y (clamped to its range)."""
        ys = [p[0] for p in self.profile]
        y = max(ys[0], min(ys[-1], y))
        k = 0
        while k < len(ys) - 2 and y > ys[k + 1]:
            k += 1
        t = (y - ys[k]) / ((ys[k + 1] - ys[k]) or 1.0)
        pts = [(a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t) for a, b in zip(self.rings[k], self.rings[k + 1])]
        cx, cz = centroid(pts)
        return cx, cz, pts

    def inside(self, x, z, y, margin=0.0):
        """Is (x, z) within `margin` metres of being inside the mountain at height y?"""
        if y > self.top or y < self.bottom:
            return False
        cx, cz, pts = self.section(y)
        if margin:
            pts = grow(pts, cx, cz, margin)
        return contains(pts, x, z)

    def write(self, kit, name, parent, body='rock', cap='grass', snow=None, collide=True, stamp=True, reserve_top=False):
        return rock(kit, name, parent, self.rings, body, cap, snow, collide, stamp, reserve_top)


def ray_exit(pts, cx, cz, dx, dz):
    """How far from (cx, cz) along (dx, dz) the ray last leaves the outline, or None if it misses."""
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
            best = t if best is None else max(best, t)
    return best


class Mountain:
    """A main Massif with lesser ones (spurs, shoulders, side peaks) grown into it, treated as
    one: its flank in a direction is wherever the last of them ends."""

    def __init__(self, main, spurs=()):
        self.main, self.parts = main, [main] + list(spurs)

    @property
    def top(self):
        return self.main.top

    @property
    def rings(self):
        return self.main.rings

    def section(self, y):
        return self.main.section(y)

    def flank(self, theta, y):
        """(cx, cz, d): the flank at height y is d metres from the main peak's middle (cx, cz)
        in direction theta."""
        cx, cz, pts = self.main.section(y)
        dx, dz = math.cos(theta), math.sin(theta)
        d = ray_hit(pts, cx, cz, dx, dz)
        for part in self.parts[1:]:
            if part.bottom <= y <= part.top:
                e = ray_exit(part.section(y)[2], cx, cz, dx, dz)
                if e is not None:
                    d = max(d, e)
        return cx, cz, d

    def inside(self, x, z, y, margin=0.0):
        return any(p.inside(x, z, y, margin) for p in self.parts)

    def add_spurs(self, candidates, route=None):
        """Grows on the candidate spurs that keep clear of `route` (built on the main peak
        alone, before them). Returns how many fitted."""
        n = 0
        for s in candidates:
            if route is None or route.keeps_clear(s):
                self.parts.append(s)
                n += 1
        return n

    def write(self, kit, name, parent, body='rock', cap='grass', snow=None):
        self.main.write(kit, name, parent, body, cap, snow, reserve_top=True)   # the summit stays clear (a chest, the last step)
        for i, p in enumerate(self.parts[1:]):
            p.write(kit, '%sSpur%d' % (name, i + 1), parent, body, cap, snow)


def spurs(rng, main, count, angles_deg, height=(0.35, 0.65), radius=(0.35, 0.5), ground=0.0, sharp=True, n=14):
    """Lesser peaks grown into a main one round its foot, at about the given angles."""
    out = []
    r0 = main.profile[1][1]
    for a in angles_deg[:count]:
        th = math.radians(a + rng.uniform(-12, 12))
        cx, cz, foot = main.section(ground)
        d = ray_hit(foot, cx, cz, math.cos(th), math.sin(th))
        r = r0 * rng.uniform(*radius)
        dist = d - r * 0.35
        sx, sz = cx + dist * math.cos(th), cz + dist * math.sin(th)
        h = ground + (main.top - ground) * rng.uniform(*height)
        prof = peak_profile(rng, main.bottom, ground, h, r, sharp=sharp, steps=5)
        out.append(Massif(rng, sx, sz, prof, n=n, rough=0.18, aspect=rng.uniform(1.0, 1.5), heading=th,
                          lean=(-math.cos(th) * r * 0.3, -math.sin(th) * r * 0.3), crag=0.08))
    return out


def peak_profile(rng, bottom, ground, height, r, sharp=False, steps=6):
    """A (height, radius) profile for a range peak: wide foot, steepening, a small (or, if
    `sharp`, pointed) top."""
    prof = [(bottom, r * 1.04), (ground, r)]
    for i in range(1, steps + 1):
        t = i / steps
        y = ground + (height - ground) * t
        rr = r * (1.0 - t ** rng.uniform(0.8, 1.15)) + (0.6 if sharp else r * 0.06) * t
        prof.append((y, max(rr, 0.6 if sharp else 1.2)))
    return prof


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


def range_peak(rng, x, z, nx, nz, tx, tz, height, radius, bottom=-14.0, ground=0.0, n=16, sharp=True, push=0.85):
    """One peak of an edge range, its valley-side foot on (x, z): wide along the edge, steep."""
    heading = math.atan2(tz, tx)
    aspect = rng.uniform(1.25, 1.8)
    d = radius * push + rng.uniform(-3.0, 3.0)
    cx, cz = x + nx * d, z + nz * d
    prof = peak_profile(rng, bottom, ground, height, radius, sharp=sharp, steps=6)
    lean = (nx * radius * rng.uniform(0.1, 0.35), nz * radius * rng.uniform(0.1, 0.35))   # leaning away from the valley
    return Massif(rng, cx, cz, prof, n=n, rough=0.2, aspect=aspect, heading=heading, lean=lean, crag=0.1, wander=1.0)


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
