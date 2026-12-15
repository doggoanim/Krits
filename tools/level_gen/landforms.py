"""Bigger built shapes from Kit pieces: towers with a spiral of ledges, stairs and pillars.
(Natural rock - mountains, the range round a level - is rock.py; climbing routes up it are
route.py.)

Player reach these are tuned for: a jump clears ~2.2 m, the auto step is 0.6 m, slopes over
30 degrees slide, ladders and vine walls climb."""
import math

SIDES = [(0, 1), (1, 0), (0, -1), (-1, 0)]   # outward direction of a box's +Z, +X, -Z, -X face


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
