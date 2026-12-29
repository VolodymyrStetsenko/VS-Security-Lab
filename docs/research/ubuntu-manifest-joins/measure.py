import csv,json,subprocess,collections
from pathlib import Path
inv={}
for key in sorted(k for k in json.load(open('sources.json')) if '_' in k):
    p=Path('input')/key
    items={}
    for line in p.read_text().splitlines():
        if line.startswith('snap:'): continue
        name,v=line.split()
        base=name.removesuffix(':amd64')
        assert base not in items and ':' not in base
        items[base]=(name,v)
    inv[key]=items
cases=[]; hits=[]
for uid,d in json.load(open('input/notices.json')).items():
    cohort='current' if d['published']>='2026-12-28T14:15:53' else 'previous'
    assert cohort=='current' or d['published']<'2026-12-29'
    for key,items in inv.items():
        s=key.split('_')[0]
        for visible in [0,1]:
            if s not in d['releases']:
                cases.append([cohort,uid,key,visible,'NA','','','','']);continue
            rows=[b for b in d['releases'][s] if not visible or b['is_visible']]
            literal=norm=matched=0
            for b in sorted(rows,key=lambda b:(b['name'],b['version'])):
                if b['name'] not in items:continue
                name,v=items[b['name']]
                rc=subprocess.run(['dpkg','--compare-versions',v,'lt',b['version']]).returncode
                assert rc in (0,1)
                below=int(rc==0)
                exact=int(name==b['name'])
                norm+=below
                literal+=exact*below
                matched+=1
                if not visible:hits.append([uid,key,name,v,b['name'],b['version'],b['pocket'],int(b['is_visible']),exact,below])
            status='literal' if literal else 'added' if norm else 'none'
            cases.append([cohort,uid,key,visible,status,len(rows),matched,literal,norm])
for f,h,data in [('cases','set notice inventory visible_only status binary_rows matched_rows literal_lower normalized_lower',cases),('matches','notice inventory token version binary reference pocket visible exact lower',hits)]:
    with open(f+'.csv','w') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(h.split())
        writer.writerows(data)
for group in ['current','previous']:
    for mode in [0,1]:
        rows=[r for r in cases if r[0]==group and r[3]==mode]
        print(group,mode,collections.Counter(r[4] for r in rows),[sum(x or 0 for x in col) for col in list(zip(*rows))[5:]])
