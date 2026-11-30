"""Build the review integration without running or changing original science."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'site-v2'
def sha(data): return hashlib.sha256(data).hexdigest()
def evidence():
    raw=json.loads((ROOT/'website/data/cases.json').read_text())
    study=json.loads((ROOT/'results/study.json').read_text())
    methods=['original','uniform','boundary','exhaustive','random','cvc5']
    comparison=lambda r:{k:r[k] for k in ['args','reference','candidate','different','reference_id','candidate_id']}
    cases=[]
    for c in raw['cases']:
        row={k:c[k] for k in ['id','family','guard_source']}
        row['source_sha256']=raw['programs'][c['program']]['source_sha256']
        row['original']=[comparison(r) for r in c['original']]
        row['methods']={}
        for m in methods:
            row['methods'][m]={k:c['methods'][m][k] for k in ['search_ms','solver_statuses','deadline_overrun']}
            row['methods'][m]['extra']=[comparison(r) for r in c['methods'][m]['extra']]
        cases.append(row)
    return {'cases':cases,'families':study['family_order'],'primary':study['primary'],'module_sha256':raw['module_sha256'],'source_hashes':{n:sha((ROOT/n).read_bytes()) for n in ['website/data/cases.json','results/native-receipts.json','results/study.json']}}
def render(raw):
    script=(ROOT/'ui-src/review.js').read_bytes()
    return (ROOT/'ui-src/template.html').read_text().replace('/* STYLES */',(ROOT/'ui-src/review.css').read_text()).replace('<!-- EDITOR -->',(ROOT/'ui-src/page-tools.html').read_text()).replace('DATA_SHA',sha(raw)).replace('APP_SRI','sha256-'+base64.b64encode(hashlib.sha256(script).digest()).decode())
def main():
    seals=json.loads((ROOT/'experiments/witness-review-v2/original-file-seals.json').read_text())
    for row in seals['files']: assert sha((ROOT/row['path']).read_bytes())==row['sha256'],row['path']
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    original=json.loads((ROOT/'ui-src/original-site-manifest.json').read_text())['files']
    with zipfile.ZipFile(ROOT/'ui-src/original-site.zip') as archive:
        assert set(archive.namelist())==set(original)
        assert sum(row.file_size for row in archive.infolist())<20000000
        for name in original:
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            raw=archive.read(name);assert sha(raw)==original[name]
            if name=='.nojekyll': continue
            target=OUT/'original'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    shutil.copytree(ROOT/'website/fonts',OUT/'fonts')
    shutil.copy2(OUT/'original/favicon.svg',OUT/'favicon.svg')
    raw=(json.dumps(evidence(),separators=(',',':'),allow_nan=False)+'\n').encode()
    (OUT/'evidence.json').write_bytes(raw)
    (OUT/'index.html').write_text(render(raw))
    shutil.copy2(ROOT/'ui-src/review.js',OUT/'review.js')
    (OUT/'evidence').mkdir()
    for name in ['FINDINGS.md','PROTOCOL.md','SOURCE_COVERAGE.md','AMENDMENTS.md']: shutil.copy2(ROOT/name,OUT/'evidence'/name)
    for name in ['study.json','validation.json','diagnostic-observations.json']: shutil.copy2(ROOT/'results'/name,OUT/'evidence'/name)
    files={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in sorted(OUT.rglob('*')) if p.is_file()}
    (OUT/'manifest.json').write_text(json.dumps({'files':files},indent=2)+'\n')
    print(f'Built {len(files)+1} files; all {len(seals["files"])} original seals preserved.')
if __name__=='__main__': main()
