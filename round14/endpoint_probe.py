import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from beam_endpoints import recover_long_stems
from beam_groups import consolidate
for page in [4,7,14]:
    p=json.loads((ROOT/'round14'/f'page-{page:02}-probe.json').read_text());cache=Path(p['cache']);case=Path(p['case'])
    raw=json.loads((cache/'raw-beam-graph.json').read_text());ss=json.loads((cache/'augmented-segmentation.json').read_text());rr=recover_long_stems(case/'source.png',raw,ss)
    bb=consolidate(case/'source.png',rr);(ROOT/'round14'/f'page-{page:02}-endpoint-beams.json').write_text(json.dumps(bb,indent=2))
    (ROOT/'round14'/f'page-{page:02}-endpoint-raw.json').write_text(json.dumps(rr,indent=2))
    print('page',page,'rejected',len(rr['rejected_through_stem_contacts']),'recovered',len(rr['recovered_actual_long_stems']))
    for b in bb['beams']:
        if b['attack_count']>=15:print(b['id'],b['attack_count'],[h for a in b['attacks']for h in a['head_ids']])
