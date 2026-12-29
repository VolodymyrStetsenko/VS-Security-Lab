"""I use frozen metadata for the sample and retrieve public inputs by digest."""
import concurrent.futures,hashlib,json,subprocess
from pathlib import Path

def retrieve(record):
    data=subprocess.check_output(['curl','-qfsSL','--proto','=https','--proto-redir','=https','--max-time','60','--retry','2',record['url']])
    if hashlib.sha256(data).hexdigest()!=record['sha256']:
        raise ValueError('Upstream bytes differ: '+record['url'])
    return data

def process(pair):
    name,record=pair
    raw=retrieve(record)
    if name.startswith('USN-'):
        d=json.loads(raw)
        if d['id']!=name or d['is_hidden'] or d['published']!=record['published']:
            raise ValueError(name)
        fields=['name','version','is_visible','pocket']
        rel={s:[{k:b[k] for k in fields} for b in rows if not b['is_source']] for s,rows in d['release_packages'].items() if s in ('jammy','noble','resolute','stonking')}
        return name,dict(published=d['published'],url=record['url'],releases=rel)
    return name,raw

if __name__=='__main__':
    src=json.loads(Path('sources.json').read_text())
    rows={k:v for k,v in src.items() if not k.isdigit()}
    if len(rows)!=61: raise ValueError('Incomplete source index')
    out=Path('input')
    out.mkdir(exist_ok=False)
    notices={}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for name,data in pool.map(process,rows.items()):
            if name.startswith('USN-'): notices[name]=data
            else: (out/name).write_bytes(data)
    (out/'notices.json').write_text(json.dumps(notices,indent=1,sort_keys=True)+'\n')
