import argparse,json,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round35/regression';OUT.mkdir(exist_ok=True);sys.path.insert(0,str(ROOT/'round35'))
from source_volta_close import detect
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();rows=[];records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[a.shard::2]
for r in records:
    started=time.time();case=Path(r['source_baseline']);candidate=Path(r['candidate']);count=len(ET.parse(candidate).findall('part/measure'));mapping={str(i):i for i in range(1,count+1)}
    try:result=detect(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',candidate,mapping)
    except (AssertionError,ValueError)as e:result={'proposals':[],'review':['provenance_rejected:'+str(e)],'reference_used':False}
    row={'case':r['case'],'proposals':result['proposals'],'review':result['review'],'seconds':round(time.time()-started,2)};rows.append(row);(OUT/(r['case']+'.json')).write_text(json.dumps(result,indent=2));(OUT/f'results-{a.shard}.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows},indent=2));print(json.dumps({'case':r['case'],'proposals':len(result['proposals']),'review':len(result['review'])}),flush=True)
