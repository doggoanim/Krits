"""A top-down map of everything solid in a generated level, 1 cell per metre.

Every solid block a generator places is stamped in (its top height and what it's made of),
so scattering can ask "is this a flat, free spot, and what's the ground here?" anywhere: on
the tiers, on a mountain's terraces, on an island. Spots can also be reserved (roads, set
pieces, ramps, water) so nothing gets scattered there."""
import math
import numpy as np

ZONES = ['none', 'grass', 'dry', 'sand', 'rock', 'stone', 'dirt', 'road', 'water', 'wood']
Z = {name: i for i, name in enumerate(ZONES)}


class Field:
    def __init__(self, x0, x1, z0, z1, cell=1.0, floor=-14.0):
        self.x0, self.z0, self.cell = x0, z0, cell
        self.nx = int(math.ceil((x1 - x0) / cell))
        self.nz = int(math.ceil((z1 - z0) / cell))
        self.h = np.full((self.nx, self.nz), floor, np.float32)     # top of the highest solid thing
        self.zone = np.zeros((self.nx, self.nz), np.int8)            # what that top is made of
        self.res = np.zeros((self.nx, self.nz), bool)                # reserved: keep scatter off
        self.xs = x0 + (np.arange(self.nx) + 0.5) * cell             # cell centres
        self.zs = z0 + (np.arange(self.nz) + 0.5) * cell

    # ---------------------------------------------------------------- stamping
    def _box(self, cx, cz, sx, sz, yaw):
        """(slices, mask) of the cells inside a box of size (sx, sz) centred on (cx, cz),
        turned by `yaw` degrees like a Godot node (its +Z faces (sin yaw, cos yaw))."""
        r = 0.5 * math.hypot(sx, sz) + self.cell
        i0 = max(0, int((cx - r - self.x0) / self.cell)); i1 = min(self.nx, int((cx + r - self.x0) / self.cell) + 1)
        k0 = max(0, int((cz - r - self.z0) / self.cell)); k1 = min(self.nz, int((cz + r - self.z0) / self.cell) + 1)
        if i0 >= i1 or k0 >= k1:
            return None, None
        dx = self.xs[i0:i1][:, None] - cx
        dz = self.zs[k0:k1][None, :] - cz
        t = math.radians(yaw)
        c, s = math.cos(t), math.sin(t)
        lx = dx * c - dz * s
        lz = dx * s + dz * c
        return (slice(i0, i1), slice(k0, k1)), (np.abs(lx) <= sx / 2) & (np.abs(lz) <= sz / 2)

    def raise_box(self, cx, cz, sx, sz, yaw, top, zone):
        """A solid box: wherever it's the highest thing, its top becomes the ground."""
        sl, m = self._box(cx, cz, sx, sz, yaw)
        if sl is None:
            return
        h, zn = self.h[sl], self.zone[sl]
        up = m & (top >= h - 1e-3)
        h[up] = top
        zn[up] = Z[zone]

    def paint(self, cx, cz, sx, sz, yaw, zone, y_lo, y_hi):
        """A decal (no collision) changes what the ground is, where it lies on the ground."""
        sl, m = self._box(cx, cz, sx, sz, yaw)
        if sl is None:
            return
        h, zn = self.h[sl], self.zone[sl]
        zn[m & (h >= y_lo) & (h <= y_hi)] = Z[zone]

    def flood(self, x0, x1, z0, z1, level):
        """Marks everything in the rect lower than `level` as water (call it right after
        building the bed; islands raised later turn back into ground)."""
        sl, m = self._box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.0)
        if sl is not None:
            self.zone[sl][m & (self.h[sl] < level)] = Z['water']

    def reserve(self, x0, x1, z0, z1, pad=0.0):
        self.reserve_box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 2 * pad, z1 - z0 + 2 * pad, 0.0)

    def reserve_box(self, cx, cz, sx, sz, yaw=0.0):
        sl, m = self._box(cx, cz, sx, sz, yaw)
        if sl is not None:
            self.res[sl] |= m

    def reserve_disc(self, cx, cz, r):
        self.reserve_box(cx, cz, 2 * r, 2 * r, 0.0)

    def reserve_line(self, pts, half_width):
        """Reserves a corridor along a polyline (a road)."""
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, bz - az)
            yaw = math.degrees(math.atan2(bx - ax, bz - az))
            self.reserve_box((ax + bx) / 2, (az + bz) / 2, 2 * half_width, L + 2 * half_width, yaw)

    # ---------------------------------------------------------------- queries
    def _cell(self, x, z):
        i, k = int((x - self.x0) / self.cell), int((z - self.z0) / self.cell)
        if 0 <= i < self.nx and 0 <= k < self.nz:
            return i, k
        return None

    def height(self, x, z):
        c = self._cell(x, z)
        return float(self.h[c]) if c else None

    def zone_at(self, x, z):
        c = self._cell(x, z)
        return ZONES[self.zone[c]] if c else 'none'

    def flat(self, x, z, radius=2.0, zones=None, ignore_reserved=False):
        """(height, zone) if (x, z) is free ground that stays level for `radius` metres all
        round (so nothing lands on an edge, a step or a slope), else None."""
        c = self._cell(x, z)
        if c is None:
            return None
        h0 = self.h[c]
        zone = ZONES[self.zone[c]]
        if zones is not None and zone not in zones:
            return None
        if zone in ('water', 'road', 'none'):
            return None
        for k in range(8):
            a = k * math.pi / 4
            for rr in (radius * 0.5, radius):
                cc = self._cell(x + math.cos(a) * rr, z + math.sin(a) * rr)
                if cc is None or abs(self.h[cc] - h0) > 0.05:
                    return None
                if not ignore_reserved and self.res[cc]:
                    return None
        if not ignore_reserved and self.res[c]:
            return None
        return float(h0), zone
