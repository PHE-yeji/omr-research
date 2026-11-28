"""Add only the original-source-proved missing ending close; preserve music."""
import copy,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_document_volta import plan as replan
from source_document_ties import sha
from source_counterstem_export import semantic
from xml_events import analyze
import json

def apply(plan,candidate,target):
 candidate,target=Path(candidate),Path(target);assert candidate.resolve()!=target.resolve()
 def unchanged(reason):target.write_bytes(candidate.read_bytes());return {'changes':[],'withheld':[reason],'reference_used':False}
 if not plan['proposals']:return unchanged('no_source_proposal')
 if sha(candidate)!=plan['candidate_sha256']:return unchanged('candidate_changed_or_already_applied')
 if any(sha(q['path'])!=q['sha256']for q in plan['source_inputs']):return unchanged('source_changed')
 if replan(plan['pages'],candidate)!=plan:return unchanged('plan_differs_from_full_document_source_replay')
 root=ET.parse(candidate).getroot();before=copy.deepcopy(root);mm=root.findall('part/measure');added=[]
 for p in plan['proposals']:
  m=mm[p['end_measure']-1];bar=m.find('barline[@location="right"]')
  if bar is None:bar=ET.SubElement(m,'barline',location='right')
  if bar.find('ending')is not None:return unchanged('existing_ending_protected')
  e=ET.Element('ending',number=p['ending_number'],type=p['type']);repeat=bar.find('repeat');bar.insert(list(bar).index(repeat),e)if repeat is not None else bar.append(e);added.append((m,bar,e))
 pending=target.with_suffix('.pending.musicxml');ET.ElementTree(root).write(pending,encoding='utf-8',xml_declaration=True)
 assert analyze(candidate)[1]==analyze(pending)[1],'Musical event changed'
 check=copy.deepcopy(root)
 for p in plan['proposals']:
  m=check.findall('part/measure')[p['end_measure']-1];bar=m.find('barline[@location="right"]');e=bar.find('ending');bar.remove(e)
  old=before.findall('part/measure')[p['end_measure']-1].find('barline[@location="right"]')
  if old is None:m.remove(bar)
 assert semantic(check)==semantic(before),'Unrelated XML content changed'
 pending.replace(target);return {'changes':[{k:p[k]for k in ['start_measure','end_measure','ending_number','type']}for p in plan['proposals']],'reference_used':False,'all_note_rest_direction_and_expression_nodes_unchanged':True,'only_proved_ending_close_added':True,'candidate_sha256':sha(target)}

def run(pages,out):
 """Project verified document-only closing edits back to their owning pages."""
 out=Path(out);out.mkdir(exist_ok=False);pages=copy.deepcopy(pages);root=ET.parse(pages[0]['candidate']).getroot();root.find('part')[:]=[];locations=[];mi=0
 for row in pages:
  for local,m in enumerate(ET.parse(row['candidate']).findall('part/measure'),1):
   mi+=1;n=copy.deepcopy(m);n.set('number',str(mi));root.find('part').append(n);locations.append((row['page'],local))
 assembled=out/'assembled-input.musicxml';ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);p=replan(pages,assembled);(out/'plan.json').write_text(json.dumps(p,indent=2));target=out/'assembled-output.musicxml';audit=apply(p,assembled,target);(out/'audit.json').write_text(json.dumps(audit,indent=2))
 if not audit['changes']:return {'pages':pages,'audit':audit}
 wanted={}
 for q in audit['changes']:
  page,local=locations[q['end_measure']-1];wanted.setdefault(page,[]).append((local,q))
 for row in pages:
  if row['page']not in wanted:continue
  rr=ET.parse(row['candidate']).getroot()
  for local,q in wanted[row['page']]:
   m=rr.findall('part/measure')[local-1];bar=m.find('barline[@location="right"]')
   if bar is None:bar=ET.SubElement(m,'barline',location='right')
   assert bar.find('ending')is None;e=ET.Element('ending',number=q['ending_number'],type=q['type']);repeat=bar.find('repeat');bar.insert(list(bar).index(repeat),e)if repeat is not None else bar.append(e)
  path=out/f'page-{row["page"]:02}.musicxml';ET.ElementTree(rr).write(path,encoding='utf-8',xml_declaration=True);row['candidate']=str(path.resolve())
 expected=ET.parse(target).getroot();reassembled=copy.deepcopy(expected);reassembled.find('part')[:]=[];mi=0
 for row in pages:
  for m in ET.parse(row['candidate']).findall('part/measure'):
   mi+=1;n=copy.deepcopy(m);n.set('number',str(mi));reassembled.find('part').append(n)
 assert semantic(reassembled)==semantic(expected),'Projected page closing differs from verified document edit'
 return {'pages':pages,'audit':audit}
