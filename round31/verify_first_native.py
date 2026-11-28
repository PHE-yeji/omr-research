import json
from pathlib import Path
from evaluate_xml import ns,ROOT
UN=ROOT/'round29/unseen-op55no2';first=UN/'first-inference/page-05/source.candidate.musicxml';rows=[]
for mi in range(1,11):
    a,ag=ns['read'](ns['excerpt'](UN/'evaluation-only-last-page.musicxml',mi,False));b,bg=ns['read'](ns['excerpt'](first,mi,False));rows.append({'source_label':mi+57,'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'complete':a==b and ag==bg})
r={'first_frozen_candidate_unchanged':True,'merged_attribute_excerpt_importer_used':True,'expected':sum(v['expected']for v in rows),'observed':sum(v['observed']for v in rows),'matches':sum(v['matches']for v in rows),'complete_bars':sum(v['complete']for v in rows),'rows':rows};assert r['matches']==102 and r['expected']==202 and r['observed']==201 and r['complete_bars']==5;(ROOT/'round31/first-native-confirmation.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='rows'}))
