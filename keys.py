"""Synthetic scope-aware business-key reconciliation. No actual master data."""
from __future__ import annotations
import random,re,unicodedata
from collections import defaultdict,Counter
SCOPES=('NORTH-ERP','SOUTH-ERP','WEST-ERP')
KINDS=('numeric','opaque')
SCENARIOS={
 'ordinary':'Ordinary scoped IDs; same code in different ledgers',
 'numeric_alias':'Valid leading-zero alias for numeric contracts',
 'opaque_collision':'Case-distinct opaque codes',
 'canonical_duplicate':'Duplicate authoritative numeric canonical key',
 'missing_scope':'Missing or unknown declared ledger',
 'confusable':'Unicode lookalike identifier outside ASCII contract',
 'wrong_key':'Valid but incorrect key; independent witness disagrees',
 'shared_wrong':'Wrong key and false independent-witness assertion',
 'unknown_witness':'Valid key without independent witness evidence',
}
def unsafe(raw):
    t=unicodedata.normalize('NFKC',raw).strip().casefold()
    return t.lstrip('0') or '0' if t.isascii() and t.isdecimal() else t

def canonical(raw,kind):
    if not isinstance(raw,str) or not 1<=len(raw)<=40:raise ValueError('Invalid key length')
    if kind=='numeric':
        if not re.fullmatch('[0-9]+',raw):raise ValueError('Numeric contract accepts ASCII digits only')
        return raw.lstrip('0') or '0'
    if kind=='opaque':
        if not re.fullmatch('[A-Za-z0-9_-]+',raw):raise ValueError('Opaque contract accepts exact ASCII alphanumeric, underscore and hyphen')
        return raw
    raise ValueError('Unknown key contract')

def master(seed,scenario):
    if scenario not in SCENARIOS:raise ValueError('Unknown scenario')
    rows=[]
    for scope in SCOPES:
        for kind in KINDS:
            for i in range(24):
                code=str(i+1) if kind=='numeric' else (('A' if i%2==0 else 'a')+str(i//2+1).zfill(3) if scenario=='opaque_collision' else 'A'+str(i+1).zfill(3))
                rows.append({'uid':f'{scope}/{kind}/{i:02d}','scope':scope,'kind':kind,'key':code})
    if scenario=='canonical_duplicate':
        # A second authoritative UID under each of six numeric canonical values.
        for scope in SCOPES:
            for i in (0,1):
                rows.append({'uid':f'{scope}/numeric/duplicate-{i}','scope':scope,'kind':'numeric','key':'000'+str(i+1)})
    # Stable master order randomized so first-match is demonstrably arbitrary.
    random.Random(seed).shuffle(rows)
    return rows

class Lookup:
    def __init__(self,rows):
        self.rows=rows;self.raw=defaultdict(list);self.global_unsafe=defaultdict(list);self.scoped_unsafe=defaultdict(list);self.valid=defaultdict(list)
        seen=set()
        for x in rows:
            uid=x['uid']
            if uid in seen:raise ValueError('Duplicate UID')
            seen.add(uid);s,k,r=x['scope'],x['kind'],x['key']
            if s not in SCOPES:raise ValueError('Unknown master scope')
            c=canonical(r,k);u=unsafe(r)
            self.raw[s,k,r].append(uid);self.global_unsafe[u].append(uid);self.scoped_unsafe[s,k,u].append(uid);self.valid[s,k,c].append(uid)
    def query(self,scope,kind,raw,witness,witness_state):
        if witness_state not in ('independent','unknown','shared'):raise ValueError('Unknown witness state')
        if not isinstance(raw,str) or not 1<=len(raw)<=40 or not isinstance(witness,str) or len(witness)>100:raise ValueError('Invalid input')
        def result(candidates,reason,first=False):
            uid=candidates[0] if candidates and (first or len(candidates)==1) else None
            return {'uid':uid,'candidates':list(candidates),'status':'MATCH' if uid else 'HOLD','reason':reason if uid else ('Ambiguous candidates' if len(candidates)>1 else 'No candidate')}
        u=unsafe(raw)
        base={'raw_scoped':result(self.raw[scope,kind,raw],'Exact scoped key'),
              'global_first':result(self.global_unsafe[u],'Unscoped normalized first match',True),
              'scoped_normalized':result(self.scoped_unsafe[scope,kind,u],'Unique scoped normalized key')}
        c=None;choices=[];reason='';uid=None
        if scope not in SCOPES:reason='Missing or unsupported ledger scope'
        else:
            try:c=canonical(raw,kind)
            except ValueError as e:reason=str(e)
            if c is not None:
                choices=self.valid[scope,kind,c]
                if len(choices)!=1:reason='Canonical key collision' if choices else 'No authoritative candidate'
                elif witness_state!='independent':reason='Independent source witness not established'
                elif witness!=choices[0]:reason='Independent witness disagrees with key match'
                else:uid=choices[0];reason='Unique scoped contract key and concordant asserted witness'
        base['strict']={'uid':uid,'candidates':list(choices),'status':'MATCH' if uid else 'HOLD','reason':reason,'canonical':c}
        return base

def cases(seed,scenario):
    if scenario not in SCENARIOS:raise ValueError('Unknown scenario')
    base=master(seed,'opaque_collision' if scenario=='opaque_collision' else 'ordinary')
    rows=[]
    for i,x in enumerate(base):
        s,k,r=x['scope'],x['kind'],x['key'];uid=x['uid'];w=uid;state='independent'
        if scenario=='numeric_alias' and k=='numeric':r='000'+r
        if scenario=='canonical_duplicate' and k=='numeric' and int(r) in (1,2):r='000'+r
        if scenario=='missing_scope' and i%3==0:s=''
        if scenario=='confusable' and i%3==0:
            r=''.join(chr(ord(t)+0xFEE0) if '!'<=t<='~' else t for t in r)
        if scenario in ('wrong_key','shared_wrong') and i%3==0:
            # Valid key points to a different UID in the same declared scope/contract.
            alt=next(a for a in base if a['scope']==s and a['kind']==k and a['uid']!=uid)
            r=alt['key']
            if scenario=='shared_wrong':w=alt['uid'] # false claim of independence
        if scenario=='unknown_witness' and i%3==0:state='unknown';w=''
        rows.append({'row_id':i,'scope':s,'kind':k,'raw':r,'witness':w,'witness_state':state,'oracle':uid})
    return rows

METHODS=('raw_scoped','global_first','scoped_normalized','strict')
def result_for(seed,scenario,row_id=0,override=None):
    m=master(seed,scenario);xs=cases(seed,scenario)
    if not 0<=row_id<len(xs):raise ValueError('Unknown row')
    x=xs[row_id];inp={k:x[k] for k in ('scope','kind','raw','witness','witness_state')}
    if override is not None:inp=override
    results=Lookup(m).query(**inp)
    return {'scenario':scenario,'seed':seed,'row_id':row_id,'input':inp,'oracle':x['oracle'] if override is None else None,
      'results':results,'master_size':len(m),'row_count':len(xs),'custom':override is not None}
def benchmark(seeds=30):
    agg={s:{m:Counter(correct=0,wrong=0,hold=0) for m in METHODS} for s in SCENARIOS}
    for seed in range(502,502+seeds):
        for s in SCENARIOS:
            idx=Lookup(master(seed,s))
            for x in cases(seed,s):
                out=idx.query(**{k:x[k] for k in ('scope','kind','raw','witness','witness_state')})
                for method,res in out.items():
                    agg[s][method]['hold' if res['uid'] is None else 'correct' if res['uid']==x['oracle'] else 'wrong']+=1
    return {'seeds':seeds,'cases_per_scenario_seed':144,'total_cases':seeds*len(SCENARIOS)*144,
            'scenarios':[{'scenario':s,'methods':{m:dict(c) for m,c in agg[s].items()}} for s in SCENARIOS]}
if __name__=='__main__':
    import json
    print(json.dumps(benchmark(),indent=2))
