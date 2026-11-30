"""Check release identity and every projected native output against its saved receipt."""
import json
from build_upgrade import ROOT,OUT,evidence,render,sha
seals=json.loads((ROOT/'experiments/witness-review-v2/original-file-seals.json').read_text())
for row in seals['files']:assert sha((ROOT/row['path']).read_bytes())==row['sha256'],row['path']
manifest=json.loads((OUT/'manifest.json').read_text())['files'];assert set(manifest)=={str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json'}
for n,h in manifest.items():assert sha((OUT/n).read_bytes())==h,n
raw=(OUT/'evidence.json').read_bytes();d=json.loads(raw);assert d==evidence();assert (OUT/'index.html').read_text()==render(raw);assert (OUT/'review.js').read_bytes()==(ROOT/'ui-src/review.js').read_bytes()
native=json.loads((ROOT/'results/native-receipts.json').read_text());assert native['process_exit']==0 and native['module_sha256']==d['module_sha256'];receipts={r['id']:r for r in native['receipts']};checked=0
assert len(d['cases'])==136 and len({c['id'] for c in d['cases']})==136 and len(d['families'])==12
for c in d['cases']:
 for m in c['methods'].values():
  assert len(m['extra'])<=3
  for v in c['original']+m['extra']:
   for key in ['reference','candidate']:
    r=receipts[v[key+'_id']];assert r['status']=='success' and r['module_sha256']==d['module_sha256'];assert r['args']==v['args'] and json.dumps(r['outputs'])==json.dumps(v[key]);checked+=1
   assert v['different']==(json.dumps(v['reference'])!=json.dumps(v['candidate']))
assert d['primary']['target_met'] is True
print(f'Validated {len(manifest)+1} release files, 136 candidates, {checked} projected receipt references and {len(seals["files"])} original seals.')
