"""Evaluate post-reference octave fix while preserving sealed first failure."""
import collections,hashlib,json,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from xml_events import analyze
OUT=ROOT/'round29/op62-v1';SOURCE=ROOT/'round28/unseen-op62';candidate=OUT/'candidate.musicxml';ref=SOURCE/'evaluation-only-last-page.musicxml';frozen=json.loads((SOURCE/'first-inference-frozen-result.json').read_text());assert hashlib.sha256(Path(frozen['candidate']).read_bytes()).hexdigest()==frozen['candidate_sha256'];schema().assertValid(etree.parse(str(candidate)))
_,ee=analyze(ref);_,oo=analyze(candidate);fields=['measure_index','staff','onset','duration','rest','grace','step','alter','octave','type','actual_notes','normal_notes'];counter=lambda events:collections.Counter(tuple(e[k]for k in fields)for e in events if not e['rest']);strict=sum((counter(ee)&counter(oo)).values());prefix=(ROOT/'round20/verify_native_page.py').read_text(encoding='utf-8').split('rows=[]\nfor mi')[0];ns={'__file__':str(ROOT/'round20/verify_native_page.py')};exec(compile(prefix,'native-helper.py','exec'),ns);rows=[]
for mi in range(1,10):
    a,gg=ns['read'](ns['excerpt'](ref,mi,False));b,hh=ns['read'](ns['excerpt'](candidate,mi,False));rows.append({'source_label':85+mi,'timed_expected':sum(a.values()),'timed_observed':sum(b.values()),'exact_timed':sum((a&b).values()),'timed_all_equal':a==b,'graces_equal':gg==hh})
result={'scope':'post-reference development; first frozen failure remains143/155','candidate':str(candidate),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'strict_fields':[strict,sum(not e['rest']for e in ee)],'native_timed':[sum(r['exact_timed']for r in rows),sum(r['timed_expected']for r in rows)],'complete_timed_bars':sum(r['timed_all_equal']for r in rows),'rows':rows,'original_first_failure_sha_preserved':True,'whole_score_expressions_verified':False,'general_goal_complete':False};(OUT/'evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
