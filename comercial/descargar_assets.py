"""Descarga los recursos CC0 de Poly Haven que usa scenes.py. Uso: python descargar_assets.py assets"""
import json, os, sys, urllib.request
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'assets')
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-downloader/1.0'}), timeout=120).read()
def info(n): return json.loads(get(f'https://api.polyhaven.com/files/{n}'))
def save(rel, data):
    p = os.path.normpath(os.path.join(R, rel)); assert p.startswith(R); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data); print(rel)
save('hdri/studio_small_09.hdr', get(info('studio_small_09')['hdri']['2k']['hdr']['url']))
for t in ('wood_table_001', 'terrazzo_tiles'):
    d = info(t)
    for m in ('Diffuse', 'Rough', 'nor_gl'): save(f'tex/{t}_{m}.jpg', get(d[m]['2k']['jpg']['url']))
b = info('bar_chair_round_01')['blend']['1k']['blend']; save('models/bar_chair_round_01/bar_chair_round_01.blend', get(b['url']))
for k, v in b['include'].items(): save(f'models/bar_chair_round_01/{k}', get(v['url']))
