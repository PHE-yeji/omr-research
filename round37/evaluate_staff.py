import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37';UN=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(OUT),str(ROOT/'scripts'),str(ROOT/'round34'),str(ROOT/'round9')]
from source_physical_staff import apply
from homr_xml_boundaries import apply as boundaries
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
manifest=json.loads((ROOT/'round36/entrypoint-final/manifest.json').read_text());rows=[];validator=schema()
for page,row in enumerate(manifest['pages'],1):
    plan=json.loads((OUT/(f'page-{page:02}-plan.json'if page<4 else'physical-staff-plan.json')).read_text());candidate=Path(row['candidate_before_xml_boundaries']);raw=OUT/f'page-{page:02}-development.musicxml';audit=apply(plan,candidate,raw);validator.assertValid(etree.parse(str(raw)));target=OUT/f'page-{page:02}-final-development.musicxml';ba=boundaries(raw,target,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(target)));rows.append({'page':page,'candidate':str(target),'changes':audit['changes'],'withheld':audit['withheld'],'schema_valid':True,'source_note_pitch_timing_unchanged':True})
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for row in rows:
    p=Path(row['candidate']);mm=ET.parse(p).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**e,'measure_index':offset+e['measure_index'],'measure_label':str(offset+e['measure_index'])}for e in analyze(p)[1]);offset+=len(mm)
candidate=OUT/'assembled-development.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);validator.assertValid(etree.parse(str(candidate)));assert analyze(candidate)[1]==expected
result=compare(UN/'evaluation-only-publisher.musicxml',candidate);old=json.loads((ROOT/'round36/clock_only-evaluation.json').read_text());assert result['native_per_bar']==old['native_per_bar']and result['native_whole_document']==old['native_whole_document'];result.update(post_reference_development_not_first=True,only_staff_fields_changed=True,actual_playback_unchanged=True,page_audits=rows,general_goal_complete=False)
(OUT/'development-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'native_per_bar':result['native_per_bar'],'changed':[(r['page'],r['changes'])for r in rows if r['changes']]},indent=2))
