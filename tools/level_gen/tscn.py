"""Tiny .tscn writer for generating level scenes (Godot 4 text format)."""
import math
import numpy as np


class Raw(str):
    """A value written as-is (ExtResource(...), Vector3(...), ...)."""


class SN(str):
    """A StringName (&"...")."""


def f(x):
    if abs(x) < 1e-9:
        x = 0.0
    s = ('%.5f' % x).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


def fmt(v):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, SN):
        return '&"%s"' % v
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f(v)
    if isinstance(v, str):
        return '"%s"' % v.replace('\\', '\\\\').replace('"', '\\"')
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(fmt(x) for x in v) + ']'
    raise TypeError(v)


def vec3(x, y, z):
    return Raw('Vector3(%s, %s, %s)' % (f(x), f(y), f(z)))


def vec2(x, y):
    return Raw('Vector2(%s, %s)' % (f(x), f(y)))


def color(r, g, b, a=1.0):
    return Raw('Color(%s, %s, %s, %s)' % (f(r), f(g), f(b), f(a)))


def basis(yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    """Basis = Ry(yaw) * Rx(pitch) * Rz(roll) * S (degrees)."""
    y, p, r = (math.radians(a) for a in (yaw, pitch, roll))
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return ry @ rx @ rz @ np.diag(scale)


def xf(pos, yaw=0.0, pitch=0.0, roll=0.0, scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    m = basis(yaw, pitch, roll, scale)
    # tscn stores the basis row by row
    vals = [m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2], m[2, 0], m[2, 1], m[2, 2], pos[0], pos[1], pos[2]]
    return Raw('Transform3D(%s)' % ', '.join(f(v) for v in vals))


class Scene:
    def __init__(self, root_name, root_type='Node3D', root_props=None, groups=None):
        self.ext_list = []      # (type, path, id)
        self.ext_ids = {}
        self.subs = []          # (type, id, props)
        self.nodes = []         # (header, props)
        self.children = {}      # parent path -> set of names
        self._sub_n = 0
        head = '[node name="%s" type="%s"' % (root_name, root_type)
        if groups:
            head += ' groups=[%s]' % ', '.join('"%s"' % g for g in groups)
        self.nodes.append((head + ']', root_props or {}))

    def ext(self, type_, path):
        key = (type_, path)
        if key not in self.ext_ids:
            rid = '%d_%s' % (len(self.ext_list) + 1, path.split('/')[-1].split('.')[0][:24])
            self.ext_ids[key] = rid
            self.ext_list.append((type_, path, rid))
        return Raw('ExtResource("%s")' % self.ext_ids[key])

    def sub(self, type_, props, sid=None):
        self._sub_n += 1
        sid = sid or '%s_%d' % (type_, self._sub_n)
        self.subs.append((type_, sid, props))
        return Raw('SubResource("%s")' % sid)

    def node(self, name, parent='.', type_=None, instance=None, props=None, groups=None):
        names = self.children.setdefault(parent, set())
        base, n = name, 1
        while name in names:
            n += 1
            name = '%s%d' % (base, n)
        names.add(name)
        head = '[node name="%s"' % name
        if type_:
            head += ' type="%s"' % type_
        head += ' parent="%s"' % parent
        if instance is not None:
            head += ' instance=%s' % instance
        if groups:
            head += ' groups=[%s]' % ', '.join('"%s"' % g for g in groups)
        self.nodes.append((head + ']', props or {}))
        return name if parent == '.' else '%s/%s' % (parent, name)

    def write(self, path):
        out = ['[gd_scene format=3]', '']
        for t, p, i in self.ext_list:
            out.append('[ext_resource type="%s" path="%s" id="%s"]' % (t, p, i))
        out.append('')
        for t, i, props in self.subs:
            out.append('[sub_resource type="%s" id="%s"]' % (t, i))
            for k, v in props.items():
                out.append('%s = %s' % (k, fmt(v)))
            out.append('')
        for head, props in self.nodes:
            out.append(head)
            for k, v in props.items():
                out.append('%s = %s' % (k, fmt(v)))
            out.append('')
        open(path, 'w').write('\n'.join(out))


def seg_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L = dx * dx + dz * dz
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L))
    cx, cz = ax + dx * t, az + dz * t
    return math.hypot(px - cx, pz - cz)


def poly_dist(px, pz, pts):
    return min(seg_dist(px, pz, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))


def box_xf(center, size, yaw=0.0):
    """Transform for one of the 2x2x2 terrain cubes, scaled to `size` (x, y, z) and turned by `yaw`."""
    return xf(center, yaw=yaw, scale=(size[0] / 2, size[1] / 2, size[2] / 2))


def ramp_xf(p0, p1, width, thick=0.6):
    """Transform for a terrain cube laid as a ramp: its top surface runs along the centreline
    from p0 to p1 (3D points), `width` wide."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    horiz = math.hypot(dx, dz)
    length = math.hypot(horiz, dy)
    yaw = math.degrees(math.atan2(dx, dz))
    pitch = -math.degrees(math.atan2(dy, horiz))
    n = basis(yaw, pitch)[:, 1]   # the top surface's normal
    mid = np.array([(p0[i] + p1[i]) / 2 for i in range(3)]) - n * thick / 2
    return xf(tuple(mid), yaw=yaw, pitch=pitch, scale=(width / 2, thick / 2, length / 2))


def ramp_angle(p0, p1):
    return math.degrees(math.atan2(abs(p1[1] - p0[1]), math.hypot(p1[0] - p0[0], p1[2] - p0[2])))
