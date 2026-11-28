"""Independent evaluation utilities; never imported by inference code."""
import ast,collections,copy,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
tree=ast.parse((ROOT/'round32/evaluate_new_page.py').read_text(encoding='utf-8'));functions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in {'merge_context','one_measure','native'}],type_ignores=[])
order={tag:i for i,tag in enumerate(['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'])}
exec(compile(functions,'independent-evaluation-functions.py','exec'))
FIELDS=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes']
RHYTHM=['measure_index','staff','onset','duration','type','actual_notes','normal_notes','grace']
def count(events,fields=FIELDS):return collections.Counter(tuple(e[k]for k in fields)for e in events if not e['rest'])
def compare(reference,candidate):
    reference,candidate=Path(reference),Path(candidate)
    re=analyze(reference)[1];ce=analyze(candidate)[1];a,b=count(re),count(ce)
    ref_bars=ET.parse(reference).findall('part/measure');cand_bars=ET.parse(candidate).findall('part/measure');rows=[]
    for mi in range(1,max(len(ref_bars),len(cand_bars))+1):
        ee=[e for e in re if e['measure_index']==mi];oo=[e for e in ce if e['measure_index']==mi];ec,oc=count(ee),count(oo)
        row={'measure_index':mi,'source_label':ref_bars[mi-1].get('number')if mi<=len(ref_bars)else None,'expected':sum(ec.values()),'observed':sum(oc.values()),'strict_matches':sum((ec&oc).values()),'note_rhythm_matches':sum((count(ee,RHYTHM)&count(oo,RHYTHM)).values()),'strict_complete':ec==oc,'missing':[dict(zip(FIELDS,k))for k in(ec-oc).elements()],'extra':[dict(zip(FIELDS,k))for k in(oc-ec).elements()]}
        if mi<=min(len(ref_bars),len(cand_bars)):
            er=native(one_measure(reference,mi));ob=native(one_measure(candidate,mi));row['native']={'expected':sum(er.values()),'observed':sum(ob.values()),'matches':sum((er&ob).values()),'complete':er==ob}
        rows.append(row)
    er=native(Path(reference).read_text(encoding='utf-8'));ob=native(Path(candidate).read_text(encoding='utf-8'));dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':n}for(p,t,d),n in cc.items()]
    return {'strict':{'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'reference_bars':len(ref_bars),'candidate_bars':len(cand_bars),'complete_bars':sum(r['strict_complete']for r in rows),'full_equal':a==b and len(ref_bars)==len(cand_bars)},'native_per_bar':{'expected':sum(r.get('native',{}).get('expected',0)for r in rows),'observed':sum(r.get('native',{}).get('observed',0)for r in rows),'matches':sum(r.get('native',{}).get('matches',0)for r in rows),'complete_bars':sum(r.get('native',{}).get('complete',False)for r in rows)},'native_whole_document':{'expected':sum(er.values()),'observed':sum(ob.values()),'matches':sum((er&ob).values()),'full_equal':er==ob,'missing':dump(er-ob),'extra':dump(ob-er)},'rows':rows}
