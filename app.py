from pathlib import Path
import csv,io,json
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,Field,StrictInt
from keys import result_for,SCENARIOS,SCOPES,KINDS
ROOT=Path(__file__).parent
app=FastAPI(title='Business key collision assurance',version='1.0')
class Custom(BaseModel):
    scope:str=Field(max_length=40)
    kind:str=Field(max_length=20)
    raw:str=Field(min_length=1,max_length=40)
    witness:str=Field(max_length=100)
    witness_state:str=Field(max_length=20)
class Request(BaseModel):
    scenario:str='ordinary'
    seed:StrictInt=Field(502,ge=0,le=999999)
    row_id:StrictInt=Field(0,ge=0,le=143)
    override:Custom|None=None
def evaluate(r):
    try:return result_for(r.seed,r.scenario,r.row_id,r.override.model_dump() if r.override else None)
    except ValueError as e:raise HTTPException(422,str(e))
def safe(v):
    return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v
@app.get('/')
def home():return FileResponse(ROOT/'index.html')
@app.get('/style.css')
def css():return FileResponse(ROOT/'style.css')
@app.get('/ui.js')
def js():return FileResponse(ROOT/'ui.js')
@app.get('/api/options')
def options():return {'scenarios':SCENARIOS,'scopes':SCOPES,'kinds':KINDS}
@app.get('/api/benchmark')
def benchmark():return json.loads((ROOT/'benchmark.json').read_text())
@app.post('/api/evaluate')
def analyze(r:Request):return evaluate(r)
@app.post('/api/export')
def export(r:Request):
    d=evaluate(r);buf=io.StringIO()
    fields=['scenario','seed','row_id','scope','kind','raw','witness','witness_state','oracle','method','uid','status','reason','canonical','candidates']
    w=csv.DictWriter(buf,fieldnames=fields);w.writeheader()
    for m,v in d['results'].items():
        a={k:d[k] for k in ('scenario','seed','row_id','oracle')}|d['input']|{'method':m,**v,'candidates':' | '.join(v['candidates'])}
        w.writerow({k:safe(a.get(k,'')) for k in fields})
    return Response(buf.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=key-reconciliation.csv'})
