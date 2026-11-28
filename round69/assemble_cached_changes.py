"""Transfer verified stage pitch-only edits to the already assembled document.

Reuses frozen document context and proves all XML outside changed pitch and
accidental children remains byte-identical under reverse restoration.
"""
import argparse,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_temporal_notes import read
from source_ordinary_ledger_pitch import FIELDS
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,required=True);ap.add_argument('--runs',type=Path,nargs='+',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=load(a.manifest);original=Path(m['candidate']);assert sha(original)==m['candidate_sha256'];f=load(O/'stack-frozen-v1.json');assert all(sha(q['path'])==q['sha256']for q in f);rows={}
for folder in a.runs:
 q=load(folder/'results.json');assert q['frozen_inputs_unchanged'];assert all(sha(p['path'])==p['sha256']for p in load(folder/'prototype-frozen.json'))
 for row in q['pages']:
  assert row['page']not in rows;rows[row['page']]=(folder,row);assert sha(row['candidate'])==row['candidate_sha256']
assert set(rows)=={p['page']for p in m['pages']};root=ET.parse(original).getroot();old_bytes=ET.tostring(root);notes=read(root);backups={};changes=[];prior_measures=0
for page in m['pages']:
 folder,row=rows[page['page']];source=Path(row['original_candidate']);assert source==Path(page['candidate_before_document_context']);old=read(ET.parse(source).getroot());new=read(ET.parse(row['candidate']).getroot());assert len(old)==len(new);audit=load(folder/f'page-{page["page"]:02}/audit.json');assert len(audit['changes'])==len(row['changes'])
 for c in audit['changes']:
  i=c['ordinal'];before,after=old[i],new[i];mi=prior_measures+page['xml_boundary_measure_map'][str(before['measure'])];matches=[(j,n)for j,n in enumerate(notes)if n['measure']==mi and all(n[k]==before[k]for k in FIELDS if k not in ['measure','clef'])];assert len(matches)==1,(page['page'],i,mi,len(matches));j,n=matches[0];assert j not in backups;backups[j]=copy.deepcopy(n['node']);pitch=n['node'].find('pitch');idx=list(n['node']).index(pitch);n['node'].remove(pitch);n['node'].insert(idx,copy.deepcopy(after['node'].find('pitch')))
  for ac in n['node'].findall('accidental'):n['node'].remove(ac)
  if after['node'].find('accidental')is not None:raise ValueError('Explicit sign transfer requires schema-position proof')
  changes.append({'page':page['page'],'measure_index':mi,'ordinal':j,'before_pitch':c['before_pitch'],'after_pitch':c['after_pitch']})
 prior_measures+=len(ET.parse(page['candidate']).findall('part/measure'))
after=read(root);assert len(notes)==len(after);assert all(all(x[k]==y[k]for k in FIELDS if k not in ['step','alter','octave'])for x,y in zip(notes,after));reverse=copy.deepcopy(root);rr=read(reverse)
for j,n in backups.items():
 old=rr[j]['node'];parent=next(p for p in reverse.findall('part/measure')if old in list(p));parent[list(parent).index(old)]=n
assert ET.tostring(reverse)==old_bytes
target=a.out/'candidate.musicxml'
if changes:ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
else:target.write_bytes(original.read_bytes())
schema().assertValid(etree.parse(str(target)));record={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'original_candidate':str(original),'original_candidate_sha256':sha(original),'complete_pdf_pages':len(m['pages']),'page_predictions_and_document_context_reused':True,'changes':changes,'exact_reverse_xml_restored':True,'all_other_xml_identical':True,'no_clock_or_note_inventory_changes':True,'development_on_consumed_scores':True,'reference_not_opened_by_assembly':True,'general_goal_complete':False};(a.out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
