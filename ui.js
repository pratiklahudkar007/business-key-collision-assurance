'use strict';
const $=id=>document.getElementById(id),labels={raw_scoped:'Exact scoped key',global_first:'Unscoped normalized first',scoped_normalized:'Unique scoped normalized',strict:'Contract + witness gate'};let last=null,loaded=null;
async function api(path,body){const r=await fetch(path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(!r.ok){let d;try{d=await r.json()}catch{};throw Error(typeof d?.detail==='string'?d.detail:'Invalid input or request failed')}return r}
function node(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function row(parent,vals){const tr=node('tr');vals.forEach(x=>tr.append(node('td',x)));parent.append(tr)}
function fixture(){return {scenario:$('scenario').value,seed:Number($('seed').value),row_id:Number($('rowid').value)}}
function override(){return {scope:$('scope').value,kind:$('kind').value,raw:$('raw').value,witness:$('witness').value,witness_state:$('state').value}}
function editor(d){$('scope').value=d.scope;$('kind').value=d.kind;$('raw').value=d.raw;$('witness').value=d.witness;$('state').value=d.witness_state}
function report(d){
 const strict=d.results.strict;$('status').textContent=strict.status==='MATCH'?'Candidate link supported by asserted evidence':'HOLD · '+strict.reason;
 $('context').textContent=d.master_size+' authoritative rows · '+(d.custom?'Edited key (no oracle)':'Synthetic fixture '+d.row_id)+' · witness '+d.input.witness_state;
 $('rawval').textContent=d.input.raw;$('canon').textContent=strict.canonical??'—';$('oracle').textContent=d.oracle??'Not available for edited case';
 const container=$('methods');container.replaceChildren();
 Object.entries(d.results).forEach(([k,v])=>{const art=node('article',undefined,'method '+k),head=node('div',undefined,'head');
 const wrong=!!d.oracle&&!!v.uid&&v.uid!==d.oracle,match=v.status==='MATCH';
 head.append(node('h3',labels[k]),node('span',wrong?'WRONG MATCH':match?'MATCH':'HOLD','state '+(wrong?'wrong':match?'':'hold')));
 art.append(head,node('p',v.reason),node('p','Selected UID: '+(v.uid??'—')),node('p',v.candidates.length+' candidate(s)'));
 const ul=node('ul');v.candidates.forEach(c=>ul.append(node('li',c)));if(v.candidates.length)art.append(ul);container.append(art)});
}
async function run(custom=false){last=null;$('export').disabled=true;$('error').textContent='';$('load').disabled=true;$('run').disabled=true;
 try{const body=custom?{...loaded,override:override()}:fixture();if(custom&&!loaded)throw Error('Load a fixture first');
 const d=await(await api('/api/evaluate',body)).json();if(!custom){if(JSON.stringify(body)!==JSON.stringify(fixture()))throw Error('Fixture changed; reload');loaded=body;editor(d.input)}
 else if(JSON.stringify(body.override)!==JSON.stringify(override()))throw Error('Edited input changed; evaluate again');
 report(d);last=body;$('export').disabled=false;
 }catch(e){$('error').textContent=e.message;$('status').textContent='No valid comparison';$('methods').replaceChildren();$('context').textContent='';['rawval','canon','oracle'].forEach(id=>$(id).textContent='—')}
 finally{$('load').disabled=false;$('run').disabled=!loaded}}
$('fixture').addEventListener('submit',e=>{e.preventDefault();run()});$('custom').addEventListener('submit',e=>{e.preventDefault();run(true)});
$('fixture').addEventListener('input',()=>{loaded=null;last=null;$('export').disabled=true;$('run').disabled=true;$('status').textContent='Load the selected fixture'});
$('custom').addEventListener('input',()=>{last=null;$('export').disabled=true;$('status').textContent='Edited inputs — evaluate again'});
$('export').addEventListener('click',async()=>{if(!last)return;try{const r=await api('/api/export',last),u=URL.createObjectURL(await r.blob()),a=node('a');a.href=u;a.download='key-reconciliation.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}catch(e){$('error').textContent=e.message}});
(async()=>{try{const o=await(await api('/api/options')).json();Object.entries(o.scenarios).forEach(([k,v])=>{const n=node('option',v);n.value=k;$('scenario').append(n)});const b=await(await api('/api/benchmark')).json();$('stats').textContent=b.total_cases.toLocaleString()+' synthetic input rows; '+b.seeds+' paired seeds; '+b.cases_per_scenario_seed+' cases per seed and scenario.';b.scenarios.forEach(s=>Object.entries(s.methods).forEach(([m,v])=>row($('bench'),[s.scenario,labels[m],v.correct.toLocaleString(),v.wrong.toLocaleString(),v.hold.toLocaleString()])));await run()}catch(e){$('error').textContent=e.message}})();
