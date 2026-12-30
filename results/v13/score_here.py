"""Score the decoded files with the locked public scorer. The trained copies stayed on Colab, so their own file hashes can't be checked here; everything else is."""
import sys,json
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]))
from pathlib import Path
from v13 import score as S
D=Path(__file__).resolve().parent; C={}
for name in S.COPIES:
    f=D/name; who=json.loads((f/'identity.json').read_text()); S.verify(who,who); r=json.loads((f/'competence-receipt.json').read_text()); S.verify(r,who); C[name]={}
    for p in 'ABD':
        q=f/f'panel-{p}.json'
        if not q.exists(): continue
        d=json.loads(q.read_text()); S.verify(d,who); assert d['rows_sha256']==S.rows_hash(d['rows']) and d['adapter_sha256']==who['weights_sha256']
        x=C[name][p]=S.read(d['rows'],p)
        print(name,p,'right',x['right'],'usable',x['usable'],'onset',x['onset'],'handover',x['handover'],'v12',x['v12_handover'],'unresolved',x['unresolved'],'worst',x['worst_sham'],x['worst_matched_sham'],x['worst_random'],'err %.1e'%x['no_op_error'],'| letter',[x['flips'][b]['letter'] for b in range(24)],'| route',[x['flips'][b]['route'] for b in range(24)])
print('VERDICT',S.verdict(C))
