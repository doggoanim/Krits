"""Building blocks for generated outdoor levels in Chesburg's style: stretched terrain cubes
(rock bodies with grass / sand / snow caps), decals, ladders, vine walls, plank bridges, moving
platforms, bounce mushrooms and chests. Every solid piece is also stamped into a Field, so
scattering later knows where the ground is."""
import math
import random
from tscn import Raw, SN, xf, vec3, color, box_xf
from field import Field

TER = 'res://assets/world/terrain/'


class Kit:
    def __init__(self, scene, field: Field, seed=1):
        self.S, self.F = scene, field
        self.rng = random.Random(seed)
        self._mats = {}   # resource -> (zone, solid)

        def ter(name, zone, solid=True):
            r = scene.ext('PackedScene', TER + name + '.glb')
            self._mats[r] = (zone, solid)
            return r
        # solid
        self.GRASS = ter('grass_terrain', 'grass')
        self.DRY = ter('dry_grass_terrain', 'dry')
        self.SAND = ter('sand_terrain', 'sand')
        self.DIRT = ter('dirt_terrain', 'dirt')
        self.ROCK = ter('rock_terrain', 'rock')
        self.STONE = ter('sandstone_terrain', 'stone')
        self.SNOW = ter('snow_terrain', 'snow')
        # decals: no collision, only change what the ground is
        self.NC_GRASS = ter('nocol_darkened_grass_terrain', 'grass', False)
        self.NC_DRY = ter('nocol_dry_grass_terrain', 'dry', False)
        self.NC_SAND = ter('nocol_sand_terrain', 'sand', False)
        self.NC_SAND_DARK = ter('nocol_dark_sand_terrain', 'sand', False)
        self.NC_ROCK = ter('nocol_rock_terrain', 'rock', False)
        self.NC_STONE = ter('nocol_sandstone_terrain', 'stone', False)
        self.NC_SNOW = ter('nocol_snow_terrain', 'snow', False)
        self.NC_DIRT = ter('nocol_dirt_terrain', 'dirt', False)
        self.NC_MUD = ter('nocol_mud_terrain', 'dirt', False)
        self._vine_mat = None

    def scr(self, name):
        return self.S.ext('Script', 'res://world/%s.gd' % name)

    def res(self, path, type_='PackedScene'):
        return self.S.ext(type_, path)

    def group(self, path):
        """Makes sure a Node3D group node exists at `path` (parents first)."""
        parts = path.split('/')
        for i in range(len(parts)):
            parent = '/'.join(parts[:i]) or '.'
            if parts[i] not in self.S.children.get(parent, set()):
                self.S.node(parts[i], parent, type_='Node3D')
        return path

    # ---------------------------------------------------------------- terrain cubes
    def box(self, r, cx, cz, sx, sz, y0, y1, yaw=0.0, parent='Terrain', name='block'):
        """One terrain cube, (sx, y1 - y0, sz) big, centred on (cx, cz), turned by yaw."""
        n = self.S.node(name, parent, instance=r, props={'transform': box_xf((cx, (y0 + y1) / 2, cz), (sx, y1 - y0, sz), yaw)})
        zone, solid = self._mats[r]
        if solid:
            self.F.raise_box(cx, cz, sx, sz, yaw, y1, zone)
        else:
            self.F.paint(cx, cz, sx, sz, yaw, zone, y0 - 0.4, y1 + 0.05)
        return n

    def block(self, r, x0, x1, y0, y1, z0, z1, parent='Terrain', yaw=0.0, name='block'):
        return self.box(r, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, y1, yaw, parent, name)

    def slab(self, r, cx, cz, sx, sz, top, yaw=0.0, thick=0.15, parent='Terrain', name='Patch'):
        """A thin decal lying on the ground, its top at `top`."""
        return self.box(r, cx, cz, sx, sz, top - thick, top, yaw, parent, name)

    def tiles(self, r, x0, x1, z0, z1, y0, y1, name, parent='Terrain/Ground', piece=50.0):
        """Fills a rect in ~50 m pieces, so the hand-drawn textures keep Chesburg's scale."""
        nx, nz = max(1, round((x1 - x0) / piece)), max(1, round((z1 - z0) / piece))
        for i in range(nx):
            for k in range(nz):
                self.block(r, x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0, y1,
                           z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz, parent=parent, name=name)

    def layer(self, body, cap, cx, cz, sx, sz, y0, top, yaw=0.0, parent='Terrain', name='Rock', cap_t=0.25, lip=0.12):
        """A rock body with a coloured top you can stand on. A solid cap is the walking surface
        (slightly wider than the body, so their sides never share a plane); a decal cap
        (nocol_*) is laid just over the body's top instead."""
        if cap is None:
            return self.box(body, cx, cz, sx, sz, y0, top, yaw, parent, name)
        if self._mats[cap][1]:
            self.box(body, cx, cz, sx, sz, y0, top - cap_t, yaw, parent, name)
            return self.box(cap, cx, cz, sx + 2 * lip, sz + 2 * lip, top - cap_t, top, yaw, parent, name + 'Top')
        self.box(body, cx, cz, sx, sz, y0, top, yaw, parent, name)
        return self.box(cap, cx, cz, max(sx - 0.2, 0.2), max(sz - 0.2, 0.2), top - 0.03, top + 0.2, yaw, parent, name + 'Top')

    def ramp(self, r, p0, p1, width, parent='Terrain/Ramps', thick=0.8, name='Ramp'):
        from tscn import ramp_xf
        return self.S.node(name, parent, instance=r, props={'transform': ramp_xf(p0, p1, width, thick)})

    # ---------------------------------------------------------------- climbing pieces
    def ladder(self, x, y, z, yaw, h, parent='Terrain/Climbs'):
        """Its back against whatever is behind it; climbed from the side `yaw` faces."""
        self.S.node('Ladder', parent, type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=yaw), 'script': self.scr('ladder'), 'height': h})
        self.F.reserve_box(x + 0.8 * math.sin(math.radians(yaw)), z + 0.8 * math.cos(math.radians(yaw)), 2.0, 2.0, yaw)

    def vine_wall(self, x, y0, z, h, yaw, width=2.6, parent='Terrain/Climbs'):
        if self._vine_mat is None:
            tex = self.res('res://assets/textures/path.jpg', 'Texture2D')
            self._vine_mat = self.S.sub('StandardMaterial3D', {'albedo_color': color(0.31, 0.72, 0.06), 'albedo_texture': tex})
        mesh = self.S.sub('BoxMesh', {'size': vec3(width, h, 0.1)})
        shape = self.S.sub('BoxShape3D', {'size': vec3(width, h, 0.1)})
        n = self.S.node('VineWall', parent, type_='StaticBody3D', props={'transform': xf((x, y0 + h / 2, z), yaw=yaw), 'collision_layer': 257, 'collision_mask': 257})
        self.S.node('Mesh', n, type_='MeshInstance3D', props={'material_override': self._vine_mat, 'mesh': mesh})
        self.S.node('Shape', n, type_='CollisionShape3D', props={'shape': shape})
        self.F.reserve_box(x + 0.8 * math.sin(math.radians(yaw)), z + 0.8 * math.cos(math.radians(yaw)), width + 0.6, 2.0, yaw)

    def plank_bridge(self, p0, p1, width=1.8, rails=True, parent='Terrain/Climbs', name='PlankBridge'):
        """A rope-and-plank bridge whose deck runs from p0 to p1 (both (x, y, z) on its top)."""
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        L = math.hypot(dx, dz)
        assert math.degrees(math.atan2(abs(dy), L)) < 24, (p0, p1)
        yaw = math.degrees(math.atan2(dx, dz))
        self.S.node(name, parent, type_='StaticBody3D', props={'transform': xf(p0, yaw=yaw), 'script': self.scr('plank_bridge'),
                                                              'length': L, 'width': width, 'rise': dy, 'rails': rails})
        self.F.reserve_line([(p0[0], p0[2]), (p1[0], p1[2])], width / 2 + 0.8)

    def mover(self, x, y, z, travel, size=(3.0, 0.6, 3.0), period=8.0, pause=1.2, phase=0.0, parent='Terrain/Climbs', name='MovingPlatform'):
        """A MovingPlatform: its top starts at (x, y, z) and glides `travel` away and back."""
        self.S.node(name, parent, type_='AnimatableBody3D', props={'transform': xf((x, y, z)), 'script': self.scr('moving_platform'),
                                                                   'size': vec3(*size), 'travel': vec3(*travel), 'period': period,
                                                                   'pause': pause, 'phase': phase})
        self.F.reserve_line([(x, z), (x + travel[0], z + travel[2])], max(size[0], size[2]) / 2 + 1.0)

    def mushroom(self, x, y, z, scale=1.0, bounce=1.45, parent='Props/Interactives', name='Mushroom'):
        """A bouncy mushroom (PlayProp MUSHROOM). Scaled up it's a springboard to high places."""
        self.S.node(name, parent, type_='StaticBody3D', props={'transform': xf((x, y, z), yaw=self.rng.uniform(0, 360), scale=scale),
                                                              'script': self.scr('play_prop'), 'kind': 3, 'mushroom_bounce': bounce})
        self.F.reserve_disc(x, z, 0.9 * scale + 0.6)

    def chest(self, name, x, y, z, yaw, cid, loot, count=1, parent='Props'):
        self.S.node(name, parent, instance=self.res('res://world/chest.tscn'), props={
            'transform': xf((x, y, z), yaw=yaw), 'chest_id': SN(cid), 'loot_id': SN(loot), 'loot_count': count})
        self.F.reserve_disc(x, z, 1.6)
