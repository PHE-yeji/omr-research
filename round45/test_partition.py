import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_restful_partition import enumerate_partitions
load=lambda p:json.loads(Path(p).read_text());records=[]
for page in [1,2]:
    plan=load(OUT/f'rest-clock-page{page}-v2-plan.json');p=plan['proposals'][0];rows=p['source_rows'];rests=p['source_rests'];u=load(ROOT/f'round44/entrypoint-final/page-{page:02}/beam-graph.json')['unit'];bar=p['source_bar_length']
    def run(name,rr,ss,length=bar,expected=1):
        found=enumerate_partitions(rr,ss,length,u);assert len(found)==expected,(name,len(found));records.append({'name':f'page{page}_{name}','passed':True,'unique_solutions':len(found)})
    run('actual_inventory',rows,rests)
    run('input_order_independent',list(reversed(rows)),list(reversed(rests)))
    run('wrong_meter_no_repair',rows,rests,'3',0)
    run('missing_note_no_time_filler',rows[:-1],rests,expected=0)
    q=copy.deepcopy(rows);q[1]['head_id']=q[0]['head_id'];run('duplicate_physical_head_rejected',q,rests,expected=0)
    q=copy.deepcopy(rows)
    for r in q:r['head']['center'][0]=4000-r['head']['center'][0];r['value']['up']=not r['value']['up']
    ss=copy.deepcopy(rests)
    for r in ss:r['x']=4000-r['x']
    # Reverse musical order preserves sums, but slow columns can differ; no
    # assumed success. Record only actual unique/ineligible result.
    found=enumerate_partitions(q,ss,bar,u);records.append({'name':f'page{page}_mirrored_geometry','solutions':len(found),'passed':len(found)<=1});assert len(found)<=1
    if rests:
        run('missing_actual_rest_no_time_filler',rows,rests[:-1],expected=0)
        ss=copy.deepcopy(rests);ss[0]['proof']['accepted']=False;run('unproved_glyph_rejected',rows,ss,expected=0)
        ss=copy.deepcopy(rests);ss[0]['dots']=1;run('unproved_dotted_rest_rejected',rows,ss,expected=0)
result={'passed':len(records),'total':len(records),'all_passed':True,'records':records};(OUT/'partition-controls.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='records'}))
