"""Assemble the same prefix/model outputs without source note/clock repairs.

Uses the same document context, boundary, volta and tie-order assembly as the
candidate. This is not a stock upstream homr run: the shared source prefix and
existing generator are retained. No evaluation reference is opened here.
"""
import argparse
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_meter_context import run as meter
from homr_xml_boundaries import apply as boundary
from source_volta_close import detect as close,apply as close_apply
from source_document_volta_export import run as document_volta
from source_document_ties import plan as tie_plan
from source_document_ties_export import apply as tie_apply
from source_verified_tie_order import plan as order_plan,apply as order_apply
from run_checks import schema
from lxml import etree

ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve();out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();baseline=load(a.baseline/'manifest.json');rows=[{'page':q['page'],'case':str(Path(q['directory']).resolve()),'candidate':str((Path(q['directory'])/'source.musicxml').resolve())}for q in baseline['pages']];inputs=[Path(q[k])for q in rows for k in ['candidate']];before={str(p):sha(p)for p in inputs};mt=meter(rows,out/'meter');pp=[]
for row,mr in zip(rows,mt['pages']):
 page=row['page'];case=Path(row['case']);b=out/f'page{page}-boundaries.musicxml';audit=boundary(mr['candidate'],b,homr_forward_repeat_convention=True);p=close(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',b,audit['measure_maps'][1]);target=out/f'page{page}.musicxml'
 if p['proposals']:close_apply(p,b,case/'source.png',target)
 else:target.write_bytes(b.read_bytes())
 pp.append({**row,'candidate':str(target),'xml_boundary_measure_map':audit['measure_maps'][1]})
v=document_volta(pp,out/'volta');pp=v['pages'];root=ET.parse(pp[0]['candidate']).getroot();root.find('part')[:]=[];mi=0
for row in pp:
 for m in ET.parse(row['candidate']).findall('part/measure'):
  mi+=1;n=copy.deepcopy(m);n.set('number',str(mi));root.find('part').append(n)
assembled=out/'before-document-ties.musicxml';ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);p=tie_plan(pp,assembled);tied=out/'before-verified-tie-order.musicxml';ta=tie_apply(p,assembled,tied);op=order_plan(tied);candidate=out/'candidate.musicxml';oa=order_apply(op,tied,candidate);before_ordering=out/'candidate-before-attribute-ordering.musicxml';before_ordering.write_bytes(candidate.read_bytes());tree=ET.parse(candidate);allnotes=[ET.tostring(n)for n in tree.findall('part/measure/note')];tags=['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'];changes=[]
for mi,m in enumerate(tree.findall('part/measure'),1):
 for aa in m.findall('attributes'):
  oldtags=[c.tag for c in aa];aa[:]=sorted(aa,key=lambda c:tags.index(c.tag)if c.tag in tags else len(tags))
  if oldtags!=[c.tag for c in aa]:changes.append({'measure':mi,'before':oldtags,'after':[c.tag for c in aa]})
assert allnotes==[ET.tostring(n)for n in tree.findall('part/measure/note')]
note_tags=['grace','cue','chord','pitch','unpitched','rest','duration','tie','instrument','footnote','level','voice','type','dot','accidental','time-modification','stem','notehead','notehead-text','staff','beam','notations','lyric','play','listen'];note_changes=[]
for i,n in enumerate(tree.findall('part/measure/note')):
 oldtags=[c.tag for c in n];old_children=sorted(ET.tostring(c)for c in n);oldattrs=dict(n.attrib);n[:]=sorted(n,key=lambda c:note_tags.index(c.tag)if c.tag in note_tags else len(note_tags))
 assert old_children==sorted(ET.tostring(c)for c in n)and oldattrs==n.attrib
 if oldtags!=[c.tag for c in n]:note_changes.append({'ordinal':i,'before':oldtags,'after':[c.tag for c in n]})
tree.write(candidate,encoding='utf-8',xml_declaration=True);(out/'schema-child-order-audit.json').write_text(json.dumps({'attribute_changes':changes,'note_changes':note_changes,'all_note_child_xml_bytes_and_attributes_unchanged':True,'note_order_unchanged':True},indent=2));schema().assertValid(etree.parse(str(candidate)))
assert before=={str(p):sha(p)for p in inputs}
record={'candidate':str(candidate),'candidate_sha256':sha(candidate),'complete_pages':len(rows),'source_pdf':baseline['source'],'source_inputs':[{'path':p,'sha256':h}for p,h in before.items()],'all_initial_model_outputs_unchanged':True,'same_prefix_and_generator_not_stock_upstream_homr':True,'source_note_pitch_clock_repair_steps_not_applied':True,'same_document_context_boundary_volta_tie_assembly':True,'document_tie_audit':ta,'verified_tie_order_audit':oa,'reference_not_opened':True};(out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps({k:v for k,v in record.items()if k not in ['source_inputs','document_tie_audit','verified_tie_order_audit']},indent=2))
