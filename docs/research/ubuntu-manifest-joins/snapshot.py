"""Freeze only package facts. Recover a clean copy of the inputs offline."""
import json,sys,base64,zlib,textwrap
from pathlib import Path
src=json.loads(Path('sources.json').read_text())
index=sorted(k for k in src if '_' in k)
folder=Path('input')
archive=Path('facts.zlib.b64')
def encode():
    notices=json.loads((folder/'notices.json').read_text())
    inventory={}
    for name in index:
        lines=(folder/name).read_text().splitlines()
        inventory[name]=[s.split() for s in lines if not s.startswith('snap:')]
    for n in notices.values():
        for rows in n['releases'].values():
            rows.sort(key=lambda b: (b['name'],b['version'],b['pocket'],b['is_visible']))
    return json.dumps([inventory,notices],sort_keys=True,separators=(',',':')).encode()
def decode():
    return zlib.decompress(base64.b64decode(archive.read_bytes()))
if sys.argv[1:]==['freeze']:
    with archive.open('x') as f:
        f.write('\n'.join(textwrap.wrap(base64.b64encode(zlib.compress(encode(),9)).decode(),100))+'\n')
elif sys.argv[1:]==['check']:
    if decode()!=encode(): raise ValueError('Snapshot differs from retrieved inputs')
    print('Matched all package facts')
elif sys.argv[1:]==[]:
    inventory,notices=json.loads(decode())
    if sorted(inventory)!=index or sorted(notices)!=sorted(n for n in src if n.startswith('USN-')):
        raise ValueError('Wrong source set')
    folder.mkdir(exist_ok=False)
    for key in index:
        (folder/key).write_text(''.join(f'{p}\t{v}\n' for p,v in inventory[key]))
    (folder/'notices.json').write_text(json.dumps(notices,indent=1,sort_keys=True)+'\n')
else:
    sys.exit('usage: python3 snapshot.py [check|freeze]')
