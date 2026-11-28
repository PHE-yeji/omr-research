"""Independent, identity-based notation inventory; never imported by inference."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
def inventories(path):
    root=ET.parse(path).getroot();result={};ambiguous=[]
    for n in read(root):
        identity=tuple(n[k]for k in ['measure','staff','onset','duration','step','alter','octave','grace'])
        def nodes(parent):
            if parent is None:return []
            return [{'tag':c.tag,'attributes':{k:v for k,v in sorted(c.attrib.items())if k in ['type','placement','orientation','number','line-type','bracket','show-number','show-type','arpeggiate','direction']},'text':(c.text or '').strip()or None,'children':nodes(c)}for c in parent]
        row={'ties':sorted(c.get('type')for c in n['node'].findall('tie')),'notations':nodes(n['node'].find('notations')),'beams':[(c.get('number','1'),c.text)for c in n['node'].findall('beam')],'stem':n['node'].findtext('stem'),'voice':n['voice']}
        if identity in result:ambiguous.append(identity)
        result[identity]=row
    return result,ambiguous
reference=ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml';candidate=OUT/'assembled-development.musicxml';expected,ea=inventories(reference);actual,aa=inventories(candidate);diffs=[]
for key in expected.keys()&actual.keys():
    changes={field:{'reference':expected[key][field],'candidate':actual[key][field]}for field in expected[key]if expected[key][field]!=actual[key][field]}
    if changes:diffs.append({'identity':key,'differences':changes})
counts=collections.Counter(field for d in diffs for field in d['differences']);result={'reference_note_identities':len(expected),'candidate_note_identities':len(actual),'ambiguous_reference_identities':ea,'ambiguous_candidate_identities':aa,'differing_fields':dict(counts),'differences':diffs,'not_all_differences_are_errors':True,'source_review_required':True,'post_reference_development':True,'full_expression_layout_certified':False};(OUT/'expression-inventory.json').write_text(json.dumps(result,indent=2));print(json.dumps({'identities':[len(expected),len(actual)],'differing_fields':dict(counts),'ambiguous':[len(ea),len(aa)]}))
