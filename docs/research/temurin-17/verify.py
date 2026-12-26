"""Read-only Temurin metadata check. Python 3.12+, no packages. No artifact fetches."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / 'sources.json').read_text())
PHASES = ('parent','merge','revert')
COLS = ['tag','name','asset_id','digest','asset_url_sha256',
        'market_digest','checksum_base_sha256','signature_base_sha256',*PHASES]
TABLE = ROOT / 'records.csv'

def require(ok, context):
    if not ok:
        raise ValueError(context)

def fingerprint(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def get(url):
    # Only fixed GitHub source locations, never a URL read from a package record.
    with urlopen(url, timeout=40) as r:
        return r.read()

def reconstruct(cache):
    snapshot = {}
    for path in CFG['files']:
        for pos, ref in enumerate(CFG['revs']):
            sha = CFG['blobs'][path][pos]
            raw = ((cache / sha).read_bytes() if cache else
                   get(f'https://raw.githubusercontent.com/adoptium/marketplace-data/{ref}/{path}'))
            require(hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() == sha,
                    f'Input changed: {ref} {path}')
            snapshot[pos,path] = json.loads(raw)
    for pos in range(3):
        require('17/index.json' in snapshot[pos,'index.json']['indexes'], 'root index')
        require(['17/'+x for x in snapshot[pos,'17/index.json']['releases'][:3]]
                == CFG['files'][:3], 'selection changed')
    require(len(set(CFG['blobs']['17/index.json'])) == 1, 'version index drift')
    output = []
    for j,(tag,rid,n) in enumerate(CFG['catalogs']):
        if cache:
            assets = json.loads((cache / f'release{j}.json').read_text())
        else:
            rel = json.loads(get(f'https://api.github.com/repos/adoptium/temurin17-binaries/releases/{rid}'))
            require(rel['tag_name']==tag and rel['id']==rid, 'release identity')
            assets = [[x[k] for k in ('name','id','browser_download_url','digest','updated_at')]
                      for x in rel['assets']]
        catalog = {a[0]:a for a in assets}
        require(len(catalog)==len(assets)==n, f'catalog changed: {tag}')
        states = []
        clocks = []
        for pos in range(3):
            release, = snapshot[pos, CFG['files'][j]]['releases']
            require(release['release_name']==tag, 'tag mismatch')
            packs = [x['package'] for x in release['binaries']]
            clocks.append((release['last_updated_timestamp'],
                           {x['package']['name']: x['timestamp'] for x in release['binaries']}))
            by_name = {p['name']:p for p in packs}
            require(len(by_name)==len(packs), 'duplicate name')
            states.append(by_name)
        require(clocks[0] == clocks[1] == clocks[2], 'timestamp drift')
        require(states[0].keys()==states[1].keys()==states[2].keys(), 'key drift')
        for name in sorted(states[0]):
            packs = [s[name] for s in states]
            p = packs[0]
            require(all({k:v for k,v in x.items() if k!='link'}==
                        {k:v for k,v in p.items() if k!='link'} for x in packs), 'package drift')
            require(all(x['link'].rsplit('/',1)[-1]==name for x in packs), 'basename')
            bases = []
            for ext,field in [('.sha256.txt','sha256sum_link'),('.sig','signature_link')]:
                require(p[field].endswith(ext) and p[field]==catalog[name+ext][2], 'sidecar')
                bases.append(fingerprint(p[field].removesuffix(ext)))
            _,aid,url,digest,_ = catalog[name]
            require(digest and digest.startswith('sha256:') and len(digest)==71, 'missing hash')
            output.append([tag,name,str(aid),digest,fingerprint(url),'sha256:'+p['sha256sum'],
                           *bases,*[fingerprint(x['link']) for x in packs]])
    stream = io.StringIO()
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(COLS)
    writer.writerows(output)
    return stream.getvalue().encode()

def audit(raw):
    reader = csv.DictReader(io.StringIO(raw.decode()))
    rows = list(reader)
    require(reader.fieldnames==COLS and len(rows)==62, 'schema or denominator')
    require(len({(x['tag'],x['name']) for x in rows})==62, 'duplicate key')
    require(len({x['asset_id'] for x in rows})==62, 'duplicate asset')
    for (tag,_,_),n in zip(CFG['catalogs'],[20,20,22],strict=True):
        require(sum(x['tag']==tag for x in rows)==n,'tag count')
    for x in rows:
        for key in ['asset_url_sha256', 'signature_base_sha256', 'checksum_base_sha256', *PHASES]:
            require(len(x[key]) == 64 and len(bytes.fromhex(x[key])) == 32, 'URL fingerprint')
        require(x['digest'].startswith('sha256:') and len(x['digest']) == 71, 'digest format')
    for phase in PHASES:
        bad = [x['name'] for x in rows if x[phase]!=x['asset_url_sha256']]
        hot = 'OpenJDK17U-jdk_x64_linux_hotspot_17.0.21.1_2.tar.gz'
        require(bad==([hot] if phase=='merge' else []),phase)
        for x in rows:
            require(x['digest']==x['market_digest'], 'digest')
            require(x['checksum_base_sha256']==x['signature_base_sha256']==x['asset_url_sha256'],
                    'sidecar disagreement')
        print(f'{phase:6}  digest 62/62  URL {len(rows)-len(bad)}/62  mismatches {bad}')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    opts=ap.add_mutually_exclusive_group()
    opts.add_argument('--fetch',action='store_true',help='rebuild from GitHub over HTTPS')
    opts.add_argument('--cache',type=Path,help='rebuild from local source projections')
    args=ap.parse_args()
    table=TABLE.read_bytes()
    if args.fetch or args.cache:
        require(reconstruct(args.cache)==table,'source projection differs from records.csv')
        print('Source comparison passed')
    audit(table)
