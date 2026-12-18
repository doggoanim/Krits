"""Edits made to world/outskirts.tscn by hand in the Godot editor, kept here so re-running
outskirts.py doesn't undo them. Each is found by what it is (its parent) and where the
generator put it on the ground (x, z — not height, which often rides on something tunable
like a wall's height), so it still applies when node numbering shifts or heights are retuned;
apply() reports any it couldn't find (the generator no longer makes that node there).

To keep a new hand edit: add it below (REMOVE: delete it; MOVE: its new transform, copied from
the saved scene; REMOVE_GROUPS: every node of that name under that parent)."""
import re

# The Gatewood: trees cleared off the maze walls and out of the Hollow, a few moved
REMOVE = [
    ('Props/Trees', (29.5, 12.233, 160.747)),
    ('Props/Trees', (-31.625, 11.124, 193.333)),
    ('Props/Trees', (-31.625, 10.371, 184.667)),
    ('Props/Trees', (-23.25, 10.718, 219.333)),
    ('Props/Trees', (-23.25, 11.155, 202.0)),
    ('Props/Trees', (-14.875, 10.355, 210.667)),
    ('Props/Trees', (-14.875, 11.462, 202.0)),
    ('Props/Trees', (-6.5, 10.927, 219.333)),
    ('Props/Trees', (-6.5, 9.921, 210.667)),
    ('Props/Trees', (1.875, 10.711, 219.333)),
    ('Props/Trees', (10.25, 10.94, 193.333)),
    ('Props/Trees', (18.625, 10.251, 219.333)),
    ('Props/Trees', (18.625, 10.711, 210.667)),
    ('Props/Trees', (18.625, 11.086, 202.0)),
    ('Props/Trees', (18.625, 11.452, 193.333)),
    ('Props/Trees', (-21.25, 0.03, 190.617)),
    ('Props/Trees', (10.25, 11.329, 197.667)),
    ('Props/Trees', (20.625, 0.03, 226.108)),
    ('Props/Trees', (18.625, 9.618, 206.333)),
    ('Props/Trees', (16.625, 0.03, 207.95)),
    ('Props/Trees', (14.438, 9.313, 184.667)),
    ('Props/Trees', (14.826, 0.03, 205.747)),
    ('Props/Trees', (-18.484, -6.97, 161.463)),
    ('Props/Trees', (-16.117, -6.97, 161.296)),
]
MOVE = [
    ('Props/Trees', (-33.625, 0.03, 226.108), 'Transform3D(-0.74351, 0, 0.89492, 0, 1.16348, 0, -0.89492, 0, -0.74351, -36.91964, 0.03, 224.14478)'),
    ('Props/Trees', (-16.875, 0.03, 222.325), 'Transform3D(1.09463, 0, 0.5658, 0, 1.23221, 0, -0.5658, 0, 1.09463, -18.96881, 0.03, 223.0792)'),
    ('Props/Trees', (-12.875, 0.03, 226.108), 'Transform3D(1.21821, 0, 0.7002, 0, 1.4051, 0, -0.7002, 0, 1.21821, -7.435401, 0.030000953, 224.13907)'),
    ('Props/Trees', (-2.312, 0.03, 217.333), 'Transform3D(0.43822, 0, 1.14085, 0, 1.22212, 0, -1.14085, 0, 0.43822, -1.8510823, 0.03, 215.1604)'),
    ('Props/Trees', (14.438, 0.03, 212.667), 'Transform3D(1.11339, 0, 0.71623, 0, 1.32387, 0, -0.71623, 0, 1.11339, 17.678326, 0.03, 215.24776)'),
    ('Props/Trees', (-24.643, -6.97, 162.012), 'Transform3D(0.9911351, 0, 2.6035228, 0, 3.3337178, 0, -2.3785539, 0, 1.0848789, -26.133736, -6.97, 154.42198)'),
]
# The Hollow's floor tiles (the pit has no floor of its own now)
REMOVE_GROUPS = [
    ('Terrain/Gatewood/Floor', 'PitFloor'),
]

_TF = re.compile(r'Transform3D\(([^)]*)\)')
_PARENT = re.compile(r' parent="([^"]*)"')
_NAME = re.compile(r'name="([^"]*)"')


def _pos(props):
    m = _TF.search(str(props.get('transform', ''))) if isinstance(props, dict) else None
    if not m:
        return None
    v = [float(x) for x in m.group(1).split(',')]
    return v[9], v[10], v[11]


def _near(p, q, tol=0.5):
    # x, z only: a tree's height often rides on something tunable (a wall or post's height), so
    # matching on height too would silently stop finding it the next time that's retuned. Ground
    # position is what actually identifies which tree this was.
    return p is not None and abs(p[0] - q[0]) <= tol and abs(p[2] - q[2]) <= tol


def apply(scene, raw):
    """Applies every edit to `scene` (a tscn.Scene) before it's written. `raw` wraps a literal
    for the scene file (tscn.Raw)."""
    keep, gone_paths = [], set()
    removes = list(REMOVE)
    moves = list(MOVE)
    for head, props in scene.nodes:
        pm, nm = _PARENT.search(head), _NAME.search(head)
        parent = pm.group(1) if pm else None
        path = (parent + '/' if parent and parent != '.' else '') + (nm.group(1) if nm else '')
        if parent is not None and any(parent == g or parent.startswith(g + '/') for g in gone_paths):
            gone_paths.add(path)   # under something removed
            continue
        p = _pos(props)
        hit = next((r for r in removes if r[0] == parent and _near(p, r[1])), None)
        if hit is None and any(parent == g and nm and re.fullmatch(re.escape(n) + r'\d*', nm.group(1)) for (g, n) in REMOVE_GROUPS):
            hit = True
        if hit is not None:
            if hit is not True:
                removes.remove(hit)
            gone_paths.add(path)
            continue
        mv = next((m for m in moves if m[0] == parent and _near(p, m[1])), None)
        if mv is not None:
            moves.remove(mv)
            props = dict(props)
            props['transform'] = raw(mv[2])
        keep.append((head, props))
    scene.nodes[:] = keep
    for r in removes + moves:
        print('hand edit not found (the generator no longer puts a node there):', r[:2])
    print('hand edits: %d nodes removed' % len(gone_paths))
