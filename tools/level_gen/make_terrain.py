"""Makes terrain pieces by recolouring the existing hand-drawn terrain textures (same
doodles, new palette) and cloning the terrain glbs to point at them: the desert set (sand,
dry grass, sandstone, mud) and snow caps."""
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # the project folder
import json, struct, hashlib, os, shutil
import numpy as np
from PIL import Image

SH = ROOT + '/assets/shared_textures/'
TER = ROOT + '/assets/world/terrain/'

def recolor(src, dst_base, base, ink, fmt):
    img = np.asarray(Image.open(SH + src).convert('RGB')).astype(np.float32)
    flat = img.reshape(-1, 3)
    vals, counts = np.unique((flat // 4) * 4, axis=0, return_counts=True)
    bg = vals[counts.argmax()].astype(np.float32) + 2.0
    dist = np.linalg.norm(img - bg, axis=2)
    # strength of the doodle stroke at each pixel (0 = plain background)
    far = np.percentile(dist[dist > 12], 90) if (dist > 12).any() else 40.0
    t = np.clip((dist - 6.0) / max(far - 6.0, 1.0), 0.0, 1.0)[..., None]
    out = np.array(base, np.float32) * (1 - t) + np.array(ink, np.float32) * t
    # keep a whisper of the original's grain so flat areas aren't dead
    grain = (img.mean(axis=2, keepdims=True) - bg.mean()) * 0.08
    out = np.clip(out + grain * (1 - t), 0, 255).astype(np.uint8)
    im = Image.fromarray(out)
    data_hash = hashlib.md5(out.tobytes()).hexdigest()[:6]
    name = '%s_%s.%s' % (dst_base, data_hash, fmt)
    for old in os.listdir(SH):   # replace an earlier run's file
        if old.startswith(dst_base + '_') and not old.endswith('.import'):
            os.remove(SH + old)
            if os.path.exists(SH + old + '.import'):
                os.remove(SH + old + '.import')
    im.save(SH + name, quality=92) if fmt == 'jpg' else im.save(SH + name)
    return name

def clone_glb(src, dst, tex_name, mat_name):
    b = open(TER + src, 'rb').read()
    clen, = struct.unpack('<I', b[12:16])
    js = json.loads(b[20:20 + clen])
    rest = b[20 + clen:]   # the BIN chunk, untouched
    js['images'] = [{'name': mat_name, 'uri': '../../shared_textures/' + tex_name}]
    for m in js['materials']:
        m['name'] = mat_name
    new = json.dumps(js, separators=(',', ':')).encode()
    new += b' ' * ((4 - len(new) % 4) % 4)
    body = struct.pack('<II', len(new), 0x4E4F534A) + new + rest
    out = struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body
    open(TER + dst, 'wb').write(out)
    imp = open(TER + src + '.import').read()
    imp = '\n'.join(l for l in imp.split('\n') if not l.startswith('uid=') and not l.startswith('path=') and not l.startswith('source_file=') and not l.startswith('dest_files='))
    imp = imp.replace('[deps]\n', '[deps]\n\nsource_file="res://assets/world/terrain/%s"\n' % dst)
    open(TER + dst + '.import', 'w').write(imp)
    # nocol templates embed their own image in some cases (darkened grass); we
    # always use the uri form, built from the plain-uri templates below.

SAND = (238, 204, 132); SAND_INK = (204, 160, 92)
DARK_SAND = (222, 180, 108); DARK_SAND_INK = (188, 140, 78)
SANDSTONE = (226, 172, 112); SANDSTONE_INK = (168, 108, 66)
DRY = (158, 182, 70); DRY_INK = (124, 146, 50)
MUD = (168, 122, 84); MUD_INK = (120, 82, 54)
SNOW = (238, 244, 250); SNOW_INK = (196, 212, 234)


def desert():
    sand = recolor('grass1_d197b0.jpg', 'sand', SAND, SAND_INK, 'jpg')
    dark_sand = recolor('grass1_d197b0.jpg', 'sand_dark', DARK_SAND, DARK_SAND_INK, 'jpg')
    dry = recolor('grass1_d197b0.jpg', 'dry_grass', DRY, DRY_INK, 'jpg')
    mud = recolor('dirt_b6307e.png', 'cracked_mud', MUD, MUD_INK, 'png')
    stone = recolor('rock_ce4261.png', 'sandstone', SANDSTONE, SANDSTONE_INK, 'png')
    clone_glb('grass_terrain.glb', 'sand_terrain.glb', sand, 'sand')
    clone_glb('nocol_grass_terrain.glb', 'nocol_sand_terrain.glb', sand, 'sand')
    clone_glb('nocol_grass_terrain.glb', 'nocol_dark_sand_terrain.glb', dark_sand, 'sand_dark')
    clone_glb('grass_terrain.glb', 'dry_grass_terrain.glb', dry, 'dry_grass')
    clone_glb('nocol_grass_terrain.glb', 'nocol_dry_grass_terrain.glb', dry, 'dry_grass')
    clone_glb('nocol_grass_terrain.glb', 'nocol_mud_terrain.glb', mud, 'cracked_mud')
    clone_glb('rock_terrain.glb', 'sandstone_terrain.glb', stone, 'sandstone')
    clone_glb('nocol_rock_terrain.glb', 'nocol_sandstone_terrain.glb', stone, 'sandstone')
    print(sand, dark_sand, dry, mud, stone)


def snow():
    """Snow caps for high rock (the Outskirts' peaks)."""
    tex = recolor('grass1_d197b0.jpg', 'snow', SNOW, SNOW_INK, 'jpg')
    clone_glb('grass_terrain.glb', 'snow_terrain.glb', tex, 'snow')
    clone_glb('nocol_grass_terrain.glb', 'nocol_snow_terrain.glb', tex, 'snow')
    print(tex)


if __name__ == '__main__':
    # python make_terrain.py [desert] [snow]: which sets to (re)make (both if none named).
    # Re-making a set clones its glbs afresh (new import uids), so only re-make what changed.
    import sys
    for name in sys.argv[1:] or ['desert', 'snow']:
        {'desert': desert, 'snow': snow}[name]()
