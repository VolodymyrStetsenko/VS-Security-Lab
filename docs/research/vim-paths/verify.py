"""Recount frozen Git metadata and Debian path matches. No network required."""
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / 'inputs.json').read_text(encoding='utf8'))


def check(ok, error):
    if not ok:
        raise ValueError(error)


def classify(row):
    tag = row['tag']
    check(row['marker'] == ['+/**/', '+    ' + tag.split('.')[-1] + ','], tag)
    files = row['files']
    check('src/version.c' in files and len(files) == len(set(files)), tag)
    body = [p for p in files if p != 'src/version.c' and not p.startswith('src/testdir/')]
    check(len(body) == 1, 'Review mixed or missing payload in ' + tag)
    path = body[0]
    check(path.startswith('runtime/') or (path.startswith('src/') and path.endswith('.c')), path)
    return path


def candidates(suite, snap, names):
    # Optional inputs are the complete newline-delimited Debian package lists.
    selected = snap['candidates']
    check(len(set(selected)) == len(selected), suite)
    check(all(p.rsplit('/', 1)[-1] in names for p in selected), suite)
    if len(sys.argv) == 2:
        paths = sorted((Path(sys.argv[1]) / (suite + '.list')).read_text(encoding='utf8').splitlines())
        digest = hashlib.sha256(('\n'.join(paths) + '\n').encode()).hexdigest()
        check(len(paths) == snap['paths'] and digest == snap['sha256'], 'Manifest drift: ' + suite)
        check([p for p in paths if p.rsplit('/', 1)[-1] in names] == selected, suite)
    return selected


def recount():
    cohort = data['cohort']
    check([x['tag'] for x in cohort] == [f'v9.2.{n}' for n in range(1606, 1612)], 'cohort')
    check(len(set(x['sha'] for x in cohort)) == len(set(x['cve'] for x in cohort)) == 6, 'ids')
    paths = [classify(x) for x in cohort]
    runtime = [p for p in paths if p.startswith('runtime/')]
    names = {p.rsplit('/', 1)[-1] for p in runtime}
    check(len(names) == len(runtime), 'Shared name across fixes requires a separate join')
    print(f'{len(paths)} version markers | {len(runtime)} runtime | {len(paths)-len(runtime)} C')
    for suite, snap in data['manifests'].items():
        files = candidates(suite, snap, names)
        total = exact = 0
        missing = []
        for patch, path in zip(cohort, paths):
            if path not in runtime:
                continue
            hits = [p for p in files if p.endswith('/' + path.split('/')[-1])]
            match = snap['root'] + path.removeprefix('runtime/')
            n = hits.count(match)
            if not n:
                missing.append(path)
            total += len(hits)
            exact += n
            yield [suite, patch['tag'], path, str(len(hits)), str(n), str(len(hits)-n)]
        print(f'{suite}: {total} names | {exact} exact | {total-exact} other | missing {missing}')


if __name__ == '__main__':
    check(len(sys.argv) <= 2, 'Usage: python3 verify.py [directory-with-both-lists]')
    rows = list(recount())
    with (HERE / 'results.csv').open(encoding='utf8', newline='') as stream:
        check(list(csv.reader(stream))[1:] == rows, 'results.csv differs')
    print('PASS')
