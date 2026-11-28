"""Preserve IDs on diagnostic copies to trace actual importer onset changes."""
import copy
import json
import sys
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import verovio

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73/copisteria-source/src'),str(ROOT/'round84')]
from source_staff_context import _timing

def inspect(path,out):
    root=E.parse(path).getroot();spans,_,_=_timing(root);wanted={};counter=0
    for pi,part in enumerate(root.findall('part'),1):
        div=F(1);elapsed=F(0)
        for mi,m in enumerate(part.findall('measure'),1):
            cursor=F(0);onset=F(0)
            for el in m:
                if el.tag=='attributes'and el.find('divisions')is not None:div=F(el.findtext('divisions'))
                elif el.tag in ['backup','forward']:cursor+=F(el.findtext('duration'))/div*(1 if el.tag=='forward'else -1)
                elif el.tag=='note':
                    ident=f'diagnostic-p{pi}-m{mi}-n{counter}';counter+=1;el.set('id',ident)
                    if el.find('chord')is None:onset=cursor
                    duration=F(el.findtext('duration','0'))/div
                    wanted[ident]=dict(part=pi,measure=mi,staff=el.findtext('staff','1'),voice=el.findtext('voice','1'),
                                      local_onset=str(onset),global_onset=str(elapsed+onset),duration=str(duration),
                                      step=el.findtext('pitch/step'),octave=el.findtext('pitch/octave'),type=el.findtext('type'),
                                      grace=el.find('grace')is not None,rest=el.find('rest')is not None,
                                      time_modification=E.tostring(el.find('time-modification'),encoding='unicode')if el.find('time-modification')is not None else None)
                    if el.find('chord')is None:cursor+=duration
            elapsed+=spans[mi-1]
    out.mkdir(exist_ok=False)
    diag=out/'id-tagged.musicxml';E.ElementTree(root).write(diag,encoding='utf-8',xml_declaration=True)
    tk=verovio.toolkit();tk.setOptions(dict(inputFrom='musicxml'))
    assert tk.loadFile(str(diag))
    mei=tk.getMEI();(out/'imported.mei').write_text(mei,encoding='utf-8')
    tm=tk.renderToTimemap();(out/'timemap.json').write_text(json.dumps(tm,indent=2),encoding='utf-8')
    starts={}
    for t in tm:
        for ident in t.get('on',[]):starts.setdefault(ident,[]).append(str(t['qstamp']))
    rows=[]
    for ident,w in wanted.items():
        if w['rest']or w['grace']:continue
        vals=starts.get(ident,[])
        row=dict(id=ident,**w,actual_onsets=vals)
        row['equal']=bool(vals)and abs(float(vals[0])-float(F(w['global_onset'])))<1e-6
        row['delta']=str(F(vals[0])-F(w['global_onset']))if vals else None
        rows.append(row)
    (out/'diagnosis.json').write_text(json.dumps(dict(path=str(path),events=rows),indent=2),encoding='utf-8')
    return rows

if __name__=='__main__':
    for work in ['chishui','yingshanhong','jiewo']:
        rows=inspect(ROOT/f'round84/final-candidates-v3/{work}/page-01/candidate.musicxml',ROOT/f'round85/import-diagnostic-v1-{work}')
        print(work,'events',len(rows),'preserved IDs',sum(bool(r['actual_onsets'])for r in rows))
        for r in [r for r in rows if not r['equal']and r['actual_onsets']][:12]:print(json.dumps(r))
