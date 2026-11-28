"""Source-only independent staff partition and numeral-gate diagnostic."""
import json,sys
from pathlib import Path
import cv2
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_chord_partition import partition
from source_structural_beam_numerals import read as digits,actual_signs
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());g=cv2.imread(str(Path(m['pages'][0]['case'])/'source.png'),0);p=json.loads((ROOT/'round60/page1-inventory-v3.json').read_text());c=next(c for c in p['candidates']if c['staff_indices']==[2,3]and c['barlines'][0]['x']==1439);u=19.205557600294412;out=[]
for staff in ['1','2']:
    attacks=[a for a in c['attacks']if a['staff']==staff];total=sum((F(a['duration'])for a in attacks),F(0));lengths=[]
    for n in range(1,5):
        length=total/n;clocks=partition(attacks,length,u)
        if clocks:lengths.append({'length':str(length),'solutions':clocks})
    rows=[r for r in c['rows']if r['staff']==staff];groups=[];signs=actual_signs(g,rows,u)
    for b in c['source_rails']:
        rr=[r for r in rows if r['id']in b['source_role_ids']]
        if len(rr)!=len(b['source_role_ids']):continue
        d=rr[0]['value']['stem']['direction'];beam={**b['actual_rail'],'id':len(groups),'attack_count':len(rr),'attacks':[{'heads':[{'stem_direction':d}]}for r in rr]};exclusion=digits(g,beam,u,rows,signs,c['barlines']);groups.append({'ids':b['source_role_ids'],'proof':exclusion})
    out.append({'staff':staff,'total_source_written_durations':str(total),'lengths':lengths,'numeric_groups':groups})
(ROOT/'round60/staff-clock-probe-v2.json').write_text(json.dumps(out,indent=2));print([(q['staff'],[(r['length'],len(r['solutions']))for r in q['lengths']],[(b['ids'],b['proof']['excluded'],b['proof']['largest_supported_glyph_fraction'])for b in q['numeric_groups']])for q in out])
