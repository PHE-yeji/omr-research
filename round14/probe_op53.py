"""Diagnose the current failed source reconstruction; no inference changes."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from xml_events import analyze
out=ROOT/'round14';out.mkdir(exist_ok=True)
sources={r['page']:Path(r['candidate']).parent for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text())}
rows=[]
for page,mi in [(4,5),(7,5),(14,1)]:
    folder=sources[page];g=json.loads((folder/'source-events.json').read_text());ss=json.loads((folder/'augmented-segmentation.json').read_text())
    bb=json.loads((folder/'beam-graph.json').read_text());case=ROOT/'round11/op53-full-entrypoint/baseline'/f'page-{page:02}'
    tt=json.loads((case/'tokens.json').read_text());gray=cv2.imread(str(case/'source.png'),0)
    nn,reject=align(ET.parse(case/'source.musicxml').getroot(),tt);assert not reject
    aa,ctx=assign(nn,ss,g['octave_spans'],gray,2,{1:0},written_index)
    bytoken={n['token']['token_index']:(n,aa.get(i))for i,n in enumerate(nn)}
    attacks=[a for a in g['attacks']if a['measure']==mi]
    extras=[e for e in g['extra_events']if e['token']['measure']==mi]
    simple=[]
    for e in extras:
        t=e['token'];n,a=bytoken.get(t['token_index'],(None,None))
        simple.append({**e,'assigned_head':a,'xml_pitch':None if n is None else f"{n['step']}{n['alter']}:{n['octave']}"})
    row={'page':page,'measure':mi,'case':str(case),'cache':str(folder),'unit':bb['unit'],
        'attacks':attacks,'extras':simple,'reviews':[r for r in g['review']if r.get('measure')==mi],
        'discarded_duplicates':g['discarded_duplicate_beam_head_hypotheses']}
    (out/f'page-{page:02}-probe.json').write_text(json.dumps(row,indent=2))
    print('page',page,'target',g['targets'],'source_heads',sum(len(a['heads'])for a in attacks),'attacks',len(attacks))
    print('group votes',dict(collections.Counter((a['beam_id'],a['logical_voice'],a['staff_index'],a['cross_staff_beam'])for a in attacks)))
    print('extras',[(e['kind'],e['token']['token_index'],e['token']['rhythm'],e['token'].get('pitch'),e.get('source_onset'),e.get('source_voice'),e.get('assigned_head',{}).get('head_id')if e.get('assigned_head')else None)for e in simple])
    print('review',row['reviews'])
    # Render the complete source system containing the target run.
    sysi=min(a['system_index']for a in attacks);points=[p for s in ss['staffs'][2*sysi:2*sysi+2]for p in s['points']]
    top=min(y for p in points for x,y in p['source_lines'])-5*bb['unit'];bottom=max(y for p in points for x,y in p['source_lines'])+5*bb['unit']
    cv2.imwrite(str(out/f'page-{page:02}-target-system.png'),gray[max(0,round(top)):min(gray.shape[0],round(bottom)),:])
