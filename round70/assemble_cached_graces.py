"""Transfer inserted source graces into frozen assembled document context."""
import argparse,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'round69'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_missing_grace import sig
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--layout',type=Path,required=True);ap.add_argument('--assembled',type=Path,required=True);ap.add_argument('--runs',type=Path,nargs='+',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=load(a.layout);root=ET.parse(a.assembled).getroot();original=ET.tostring(root);notes=read(root);rows={};freeze=load(O/'stack-final-frozen-v3.json');assert len(freeze)==289 and all(sha(q['path'])==q['sha256']for q in freeze)
for folder in a.runs:
 assert all(sha(q['path'])==q['sha256']for q in load(folder/'prototype-frozen.json'))
 for row in load(folder/'results.json')['pages']:
  assert row['page']not in rows and sha(row['candidate'])==row['candidate_sha256'];rows[row['page']]=(folder,row)
assert set(rows)=={q['page']for q in m['pages']};offset=0;added=[];changes=[]
for page in m['pages']:
 folder,row=rows[page['page']];old=read(ET.parse(row['original_candidate']).getroot());new=read(ET.parse(row['candidate']).getroot());audit=load(folder/f'page-{page["page"]:02}/audit.json');plan=load(folder/f'page-{page["page"]:02}/plan.json');expected={ins['xml_id']:ins for p in plan['proposals']for ins in p['insertions']};assert len(expected)==len(audit['changes'])
 for node in [n['node']for n in new if n['node'].get('id')in expected]:
  ins=expected[node.get('id')];anchor=old[ins['before_ordinal']];mi=anchor['measure'];newmi=offset+page['xml_boundary_measure_map'][str(mi)];local=[n for n in old if n['measure']==mi];target=[n for n in notes if n['measure']==newmi];index=next(i for i,n in enumerate(local)if n['node']is anchor['node'])
  # Compare every musical field except the page-local measure number.
  assert len(local)==len(target)and all(sig(x)[:1]+sig(x)[2:]==sig(y)[:1]+sig(y)[2:]for x,y in zip(local,target)),(page['page'],mi,newmi)
  oldnode=target[index]['node'];parent=next(mm for mm in root.findall('part/measure')if oldnode in list(mm));n=copy.deepcopy(node);assert not any(q.get('id')==n.get('id')for q in root.iter('note'));parent.insert(list(parent).index(oldnode),n);added.append((parent,n));changes.append({'page':page['page'],'measure_index':newmi,'pitch':ins['pitch'],'xml_id':ins['xml_id']})
 offset+=len(ET.parse(page['candidate']).findall('part/measure'))
saved=ET.tostring(root)
for parent,n in added:parent.remove(n)
assert ET.tostring(root)==original
target=a.out/'candidate.musicxml'
if added:ET.ElementTree(ET.fromstring(saved)).write(target,encoding='utf-8',xml_declaration=True)
else:target.write_bytes(a.assembled.read_bytes())
schema().assertValid(etree.parse(str(target)));record={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'original_candidate':str(a.assembled.resolve()),'original_candidate_sha256':sha(a.assembled),'complete_pdf_pages':len(m['pages']),'changes':changes,'all_existing_XML_and_note_clocks_preserved':True,'exact_reverse_xml_restored':True,'cached_predictions_and_document_context':True,'reference_not_opened_by_assembly':True,'development_on_consumed_scores':True,'general_goal_complete':False};(a.out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
