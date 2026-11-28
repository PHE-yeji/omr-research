import ast,collections,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33';UN=ROOT/'round32/unseen-different-engraving'
sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9'),str(OUT)]
from xml_events import analyze
from run_checks import schema
from lxml import etree
from xml_boundaries import apply
candidate=OUT/'joplin-development-v2.musicxml';schema().assertValid(etree.parse(str(candidate)))
# Reuse only the independently evaluated native-reading functions, not its
# top-level workflow or paths, so first-result reports cannot be overwritten.
source=ROOT/'round32/evaluate_new_page.py';tree=ast.parse(source.read_text(encoding='utf-8'));wanted={'merge_context','one_measure','native'};functions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in wanted],type_ignores=[])
import copy,verovio
from fractions import Fraction
ns={'copy':copy,'ET':ET,'collections':collections,'verovio':verovio,'Fraction':Fraction,'order':{tag:i for i,tag in enumerate(['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','directive','measure-style'])}}
exec(compile(functions,str(source),'exec'),ns)
reference=UN/'evaluation-only-last-page.musicxml';rows=[]
for i in range(1,22):
    r=ns['native'](ns['one_measure'](reference,i));c=ns['native'](ns['one_measure'](candidate,i));rows.append({'source_label':i+63,'expected':sum(r.values()),'observed':sum(c.values()),'matches':sum((r&c).values()),'complete':r==c})
whole={}
for name,p in [('reference',reference),('sealed_first',UN/'first-inference/source-document-meter/page-04.musicxml'),('development',candidate)]:whole[name]=ns['native'](p.read_text(encoding='utf-8'))
ec,oc=whole['reference'],whole['development'];first=whole['sealed_first'];dump=lambda cc:[{'midi':p,'onset':str(t),'duration':str(d),'count':v}for(p,t,d),v in cc.items()]
again=OUT/'joplin-idempotent.musicxml';audit=apply(candidate,again);assert not audit['changes']and again.read_bytes()==candidate.read_bytes()
fields=['measure_index','staff','onset','duration','type','actual_notes','normal_notes','grace','step','alter','octave'];count=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee if not e['rest']);e=count(analyze(reference)[1]);o=count(analyze(candidate)[1]);assert e==o
sealed=json.loads((UN/'first-inference-frozen-result.json').read_text());assert hashlib.sha256(Path(sealed['candidate']).read_bytes()).hexdigest()==sealed['candidate_sha256']
result={'post_reference_development_not_first_test':True,'schema_valid':True,'strict_pitch_time':[sum((e&o).values()),sum(e.values())],'per_bar_native':{'expected':sum(r['expected']for r in rows),'observed':sum(r['observed']for r in rows),'matches':sum(r['matches']for r in rows),'complete_bars':sum(r['complete']for r in rows),'bars':21},'whole_page_native':{'expected':sum(ec.values()),'observed':sum(oc.values()),'matches':sum((ec&oc).values()),'equal':ec==oc,'missing':dump(ec-oc),'extra':dump(oc-ec)},'sealed_first_whole_page_native':{'expected':sum(ec.values()),'observed':sum(first.values()),'matches':sum((ec&first).values()),'equal':ec==first},'idempotent_bytes':True,'sealed_first_unchanged':True,'rows':rows,'general_goal_complete':False}
(OUT/'development-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['rows','whole_page_native']},indent=2));print(json.dumps(result['whole_page_native'],indent=2))
