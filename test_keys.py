import csv,io,json,sqlite3,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from keys import *
from app import app,safe
class KeyTests(unittest.TestCase):
    def test_numeric_alias(self):
        for r in ('3','003','00003'):self.assertEqual(canonical(r,'numeric'),'3')
        self.assertEqual(canonical('000','numeric'),'0')
    def test_opaque_exact(self):
        self.assertNotEqual(canonical('001','opaque'),canonical('1','opaque'))
        self.assertNotEqual(canonical('A001','opaque'),canonical('a001','opaque'))
    def test_invalid_numeric(self):
        for x in (' 1','1 ','١','１','+1','1.0','', '1'*41):
            with self.assertRaises(ValueError):canonical(x,'numeric')
    def test_opaque_invalid(self):
        for x in (' A','A!','Ａ','é','a\n',''):
            with self.assertRaises(ValueError):canonical(x,'opaque')
        self.assertEqual(canonical('A_B-0','opaque'),'A_B-0')
    def test_unsafe_collision(self):
        self.assertEqual(unsafe('Ａ001'),unsafe('a001'))
        self.assertEqual(unsafe('0001'),'1')
        self.assertEqual(unsafe(' 000 '),'0')
    def test_master_cardinality(self):
        for s in SCENARIOS:
            m=master(502,s);self.assertEqual(len(m),150 if s=='canonical_duplicate' else 144)
            self.assertEqual(len({x['uid'] for x in m}),len(m))
    def test_reproducible(self):
        for s in SCENARIOS:
            self.assertEqual(master(502,s),master(502,s));self.assertEqual(cases(502,s),cases(502,s))
            self.assertEqual(len(cases(502,s)),144)
    def test_duplicate_uid_invalid(self):
        m=master(502,'ordinary')
        with self.assertRaises(ValueError):Lookup(m+[m[0]])
    def test_bad_master_scope(self):
        with self.assertRaises(ValueError):Lookup([{'uid':'x','scope':'other','kind':'numeric','key':'2'}])
    def test_scope_collision(self):
        i=Lookup(master(502,'ordinary'))
        self.assertEqual(len(i.global_unsafe['1']),3)
        r=i.query('NORTH-ERP','numeric','1','NORTH-ERP/numeric/00','independent')
        self.assertEqual(r['strict']['uid'],'NORTH-ERP/numeric/00')
        self.assertEqual(len(r['global_first']['candidates']),3)
    def test_duplicate_canonical_hold(self):
        i=Lookup(master(502,'canonical_duplicate'))
        r=i.query('NORTH-ERP','numeric','0001','NORTH-ERP/numeric/00','independent')
        self.assertEqual(r['raw_scoped']['uid'],'NORTH-ERP/numeric/duplicate-0')
        self.assertEqual(r['strict']['status'],'HOLD');self.assertEqual(len(r['strict']['candidates']),2)
    def test_opaque_normalized_hold(self):
        i=Lookup(master(502,'opaque_collision'))
        r=i.query('NORTH-ERP','opaque','a001','NORTH-ERP/opaque/01','independent')
        self.assertEqual(r['scoped_normalized']['status'],'HOLD');self.assertEqual(r['strict']['uid'],'NORTH-ERP/opaque/01')
    def test_missing_scope(self):
        r=Lookup(master(502,'ordinary')).query('','numeric','1','NORTH-ERP/numeric/00','independent')
        self.assertIn('scope',r['strict']['reason']);self.assertIsNone(r['strict']['uid'])
    def test_confusable(self):
        r=Lookup(master(502,'ordinary')).query('NORTH-ERP','numeric','１','NORTH-ERP/numeric/00','independent')
        self.assertIsNone(r['strict']['uid']);self.assertEqual(r['scoped_normalized']['uid'],'NORTH-ERP/numeric/00')
    def test_wrong_witness(self):
        r=Lookup(master(502,'ordinary')).query('NORTH-ERP','numeric','1','NORTH-ERP/numeric/01','independent')
        self.assertIn('disagrees',r['strict']['reason'])
    def test_shared_or_unknown(self):
        i=Lookup(master(502,'ordinary'))
        for state in ('unknown','shared'):
            self.assertIsNone(i.query('NORTH-ERP','numeric','1','NORTH-ERP/numeric/00',state)['strict']['uid'])
    def test_unknown_contract(self):
        r=Lookup(master(502,'ordinary')).query('NORTH-ERP','other','1','NORTH-ERP/numeric/00','independent')
        self.assertEqual(r['strict']['status'],'HOLD');self.assertIn('contract',r['strict']['reason'])
    def test_hidden_wrong(self):
        for scenario in ('wrong_key','shared_wrong'):
            d=result_for(502,scenario,0)
            if scenario=='wrong_key':self.assertEqual(d['results']['strict']['status'],'HOLD')
            else:self.assertNotEqual(d['results']['strict']['uid'],d['oracle'])
    def test_custom_oracle_absent(self):
        d=result_for(502,'ordinary',0,{'scope':'NORTH-ERP','kind':'numeric','raw':'001','witness':'NORTH-ERP/numeric/00','witness_state':'independent'})
        self.assertIsNone(d['oracle']);self.assertEqual(d['results']['strict']['uid'],'NORTH-ERP/numeric/00')
    def test_sqlite_independent_candidate_oracle(self):
        for scenario in SCENARIOS:
            m=master(502,scenario);idx=Lookup(m)
            with sqlite3.connect(':memory:') as c:
                c.execute('CREATE TABLE master(uid TEXT, scope TEXT, kind TEXT, raw TEXT, norm TEXT, canon TEXT)')
                c.executemany('INSERT INTO master VALUES(?,?,?,?,?,?)',[(x['uid'],x['scope'],x['kind'],x['key'],unsafe(x['key']),canonical(x['key'],x['kind'])) for x in m])
                for x in cases(502,scenario):
                    s,k,r=x['scope'],x['kind'],x['raw'];o=idx.query(s,k,r,x['witness'],x['witness_state'])
                    for name,sql,args in [('raw_scoped','SELECT uid FROM master WHERE scope=? AND kind=? AND raw=?',(s,k,r)),('global_first','SELECT uid FROM master WHERE norm=?',(unsafe(r),)),('scoped_normalized','SELECT uid FROM master WHERE scope=? AND kind=? AND norm=?',(s,k,unsafe(r)))]:
                        self.assertEqual(o[name]['candidates'],[z[0] for z in c.execute(sql,args)])
                    if s in SCOPES:
                        try:can=canonical(r,k)
                        except ValueError:continue
                        self.assertEqual(o['strict']['candidates'],[z[0] for z in c.execute('SELECT uid FROM master WHERE scope=? AND kind=? AND canon=?',(s,k,can))])
    def test_benchmark_reproducible(self):
        b=json.loads(Path('benchmark.json').read_text());self.assertEqual(b,benchmark());self.assertEqual(b['total_cases'],38880)
        for s in b['scenarios']:
            for v in s['methods'].values():self.assertEqual(sum(v.values()),4320)
    def test_csv_formula_safety(self):
        for x in ('=1+1','  @SUM(1)','+1','-1'):self.assertTrue(safe(x).startswith("'"))
        self.assertEqual(safe('A01'),'A01')
class ApiTests(unittest.TestCase):
    def setUp(self):self.c=TestClient(app);self.req={'scenario':'ordinary','seed':502,'row_id':0}
    def test_assets(self):
        for p in ('/','/style.css','/ui.js','/api/options','/api/benchmark'):self.assertEqual(self.c.get(p).status_code,200)
        self.assertIn('Same-looking key',self.c.get('/').text)
    def test_evaluate(self):
        r=self.c.post('/api/evaluate',json=self.req);self.assertEqual(r.status_code,200);self.assertEqual(r.json(),result_for(502,'ordinary',0))
    def test_export(self):
        r=self.c.post('/api/export',json=self.req);self.assertEqual(r.status_code,200);rows=list(csv.DictReader(io.StringIO(r.text)));self.assertEqual(len(rows),4)
        self.assertEqual({x['method'] for x in rows},set(METHODS));self.assertIn('key-reconciliation.csv',r.headers['content-disposition'])
    def test_validation(self):
        for x in ({'scenario':'bad'},{'seed':-1},{'row_id':144},{'row_id':True},{'override':{'scope':'x'}}):
            self.assertEqual(self.c.post('/api/evaluate',json=self.req|x).status_code,422)
    def test_custom(self):
        r=self.c.post('/api/evaluate',json=self.req|{'override':{'scope':'NORTH-ERP','kind':'numeric','raw':'0002','witness':'NORTH-ERP/numeric/01','witness_state':'independent'}})
        self.assertEqual(r.status_code,200);self.assertIsNone(r.json()['oracle']);self.assertEqual(r.json()['results']['strict']['status'],'MATCH')
    def test_missing_scope(self):
        d=self.c.post('/api/evaluate',json=self.req|{'scenario':'missing_scope'}).json()
        self.assertEqual(d['results']['strict']['status'],'HOLD')
if __name__=='__main__':unittest.main()
