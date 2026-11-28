"""Apply source-only plans, then evaluate separately against the publisher."""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45'
sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9'),str(ROOT/'round34')]
from source_rest_export import apply
from source_temporal_notes import read
from homr_xml_boundaries import apply as boundaries
from source_volta_close import detect as volta_plan,apply as volta_apply
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text())
paths=[];audits=[]
for page in [1,2]:
    plan=load(OUT/f'rest-clock-page{page}-v2-plan.json');candidate=Path(plan['candidate']);stage=OUT/f'page{page}-development-stage.musicxml'
    audit=apply(plan,candidate,stage);assert len(audit['changes'])==1 and not audit['withheld'],audit
    schema().assertValid(etree.parse(str(stage)))
    before=ET.parse(candidate).getroot();after=ET.parse(stage).getroot();mi=plan['proposals'][0]['measure']
    fields=['measure','staff','onset','duration','step','alter','octave','grace','chord']
    signature=lambda root:collections.Counter(tuple(n[k]for k in fields)for n in read(root))
    assert signature(before)==signature(after),'Pitched fields changed'
    assert all(ET.tostring(a)==ET.tostring(b)for i,(a,b)in enumerate(zip(before.findall('part/measure'),after.findall('part/measure')),1)if i!=mi)
    boundary_target=OUT/f'page{page}-development-boundaries.musicxml';boundary=boundaries(stage,boundary_target,homr_forward_repeat_convention=True)
    case=ROOT/f'round44/entrypoint-final/baseline/page-{page:02}'
    closing=volta_plan(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',boundary_target,boundary['measure_maps'][1])
    final=OUT/f'page{page}-development-final.musicxml'
    if closing['proposals']:volta_apply(closing,boundary_target,case/'source.png',final)
    else:final.write_bytes(boundary_target.read_bytes())
    schema().assertValid(etree.parse(str(final)));paths.append(final);audits.append({'page':page,'audit':audit,'boundary':boundary,'volta':closing,'all_pitched_fields_unchanged':True,'other_measure_xml_unchanged':True})
old=load(ROOT/'round44/entrypoint-final/manifest.json');paths.extend(Path(r['candidate'])for r in old['pages'][2:])
root=ET.parse(paths[0]).getroot();part=root.find('part');part[:]=[];i=0
for path in paths:
    for measure in ET.parse(path).findall('part/measure'):
        i+=1;n=copy.deepcopy(measure);n.set('number',str(i));part.append(n)
target=OUT/'assembled-development.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)))
reference=ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml';result=compare(reference,target)
assert result['strict']['full_equal']and result['strict']['matches']==1103,result['strict']
assert result['native_whole_document']['full_equal']and result['native_whole_document']['matches']==1382
from source_actual_rests import events
def visible(path):
    rows=[]
    for mi,rr in events(ET.parse(path).getroot()).items():
        for r in rr:
            if r['node'].get('print-object')=='no':continue
            kind=r['type']
            if r['onset']=='0'and r['duration']=='4'and(kind=='whole'or r['node'].find('rest').get('measure')=='yes'):kind='full-measure-4'
            rows.append((mi,r['staff'],r['onset'],r['duration'],kind,r['dots'],r['grace']))
    return collections.Counter(rows)
expected,actual=visible(reference),visible(target)
rest={'expected':sum(expected.values()),'observed':sum(actual.values()),'matches':sum((expected&actual).values()),'full_equal':expected==actual,'missing':list((expected-actual).elements()),'extra':list((actual-expected).elements()),'hidden_reference_rests_excluded':9,'whole_measure_equivalence':True,'voice_identity_not_certified':True}
assert rest['full_equal'],rest
result.update(rests=rest,source_only_export_audits=audits,post_reference_development=True,source22_mapping_correction='page2 local4, not local6',full_notation_certified=False,candidate=str(target))
(OUT/'development-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k]for k in ['strict','native_per_bar','native_whole_document','rests']},indent=2))
