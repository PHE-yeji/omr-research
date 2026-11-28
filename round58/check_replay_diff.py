import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_multirole_clock import plan
p=json.loads((ROOT/'round58/page1-role-plan-v8.json').read_text());q=plan(**{k:Path(v)for k,v in p['inference_inputs'].items()},candidate=Path(p['candidate']));(ROOT/'round58/page1-replay-v8.json').write_text(json.dumps(q,indent=2));diff=[]
def compare(a,b,path=''):
    if type(a)!=type(b):diff.append({'path':path,'types':[type(a).__name__,type(b).__name__],'a':str(a)[:160],'b':str(b)[:160]});return
    if isinstance(a,dict):
        if set(a)!=set(b):diff.append({'path':path,'keys_differ':True});return
        for k in a:compare(a[k],b[k],path+'/'+str(k))
    elif isinstance(a,list):
        if len(a)!=len(b):diff.append({'path':path,'length':[len(a),len(b)]});return
        for i,(aa,bb)in enumerate(zip(a,b)):compare(aa,bb,path+'/'+str(i))
    elif a!=b:diff.append({'path':path,'a':a,'b':b})
compare(p,q);(ROOT/'round58/replay-difference-v8.json').write_text(json.dumps(diff,indent=2));print(json.dumps(diff[:20],indent=2))
