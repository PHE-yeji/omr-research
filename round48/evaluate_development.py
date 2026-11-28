import ast,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round48';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from evaluation_helpers import compare
from source_temporal_notes import read
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();manifest=load(OUT/'entrypoint-page1-development/manifest.json');assert len(manifest['pages'])==1;first=Path(manifest['pages'][0]['candidate']);old=load(ROOT/'round47/first-inference/manifest.json');second=Path(old['pages'][1]['candidate']);root=ET.parse(first).getroot();part=root.find('part');part[:]=[];i=0
for path in [first,second]:
    for m in ET.parse(path).findall('part/measure'):
        i+=1;n=copy.deepcopy(m);n.set('number',str(i));part.append(n)
target=OUT/'assembled-prefix-development.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);reference=ROOT/'round47/evaluation-only-publisher.musicxml';result=compare(reference,target);tree=ast.parse((ROOT/'round45/audit_midi.py').read_text());selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'];scope={};exec(compile(ast.Module(body=selected,type_ignores=[]),'independent-midi-evaluation','exec'),scope);native=scope['native'];a,_,_=native(reference.read_text());b,raw,_=native(target.read_text());(OUT/'prefix-development.mid').write_bytes(raw)
seal=load(ROOT/'round47/first-seal.json');assert sha(seal['candidate'])==seal['candidate_sha256'];assert all(sha(r['candidate'])==r['sha256']for r in seal['pages']);frozen=load(ROOT/'round45/stack-final-frozen.json');assert all(sha(r['path'])==r['sha256']for r in frozen);assert sha(ROOT/'round47/first-inference/baseline/page-01/source.png')!=sha(OUT/'actual-page1-development/baseline/page-01/source.png')
import cv2,numpy as np
assert np.array_equal(cv2.imread(str(ROOT/'round47/first-inference/baseline/page-01/source.png'),0),cv2.imread(str(OUT/'actual-page1-development/baseline/page-01/source.png'),0))
oldroot=ET.parse(old['pages'][0]['candidate']).getroot();newroot=ET.parse(first).getroot();fields=['staff','voice','onset','duration','step','alter','octave','grace','chord'];oldnotes=read(oldroot);newnotes=read(newroot);same=[]
for mi in range(1,6):
    aa=[{k:n[k]for k in fields}for n in oldnotes if n['measure']==mi];bb=[{k:n[k]for k in fields}for n in newnotes if n['measure']==mi];same.append({'measure':mi,'equal':aa==bb})
result.update(actual_midi={'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'full_equal':a==b},prefix_source_proof=load(OUT/'actual-page1-development/prefix-proofs.json'),first_system_other_notes_comparison=same,production_stack186_unchanged=True,first_predictions_preserved=True,actual_source_pixels_unchanged=True,source_png_encoding_changed=True,post_reference_development_not_new_blind_success=True,whole_candidate_uses_changed_first_page_and_original_second_page=True,general_goal_complete=False,candidate=str(target),candidate_sha256=sha(target));(OUT/'development-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','native_per_bar','actual_midi','first_system_other_notes_comparison']},indent=2))
