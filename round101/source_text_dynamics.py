"""Remove only dynamics occupying source-proved, bound CJK lyric glyphs."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round98'),str(ROOT/'round77')]
from copisteria_replay import reading
from copisteria import write
from interval_positions import refine_row,flat,cjk
from source_glyph_groups import glyph_groups

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def canonical(node):
    return (node.tag,tuple(sorted(node.attrib.items())),(node.text or '').strip(),
            tuple(canonical(child) for child in node))

def dynamic_sources(case):
    """Carry the exact _events tuple through the owning writer to emitted XML."""
    rd=reading(case)
    owning_events,owning_direction=write._events,write._direction
    tuples={};captured=[]
    def events(rd,staff,bar,*arguments):
        notes,dirs,marks=owning_events(rd,staff,bar,*arguments)
        for direction in dirs:
            if direction[1]!='dyn':continue
            choices=[s for s in rd.layout.syms if s.staff==staff and s.bar==bar
                     and write._real(rd,s.i) and write._cls(rd,s.i)=='dynam_'+direction[2]
                     and abs(s.cx-direction[0])<1e-6]
            # Keep the tuple itself alive: object ids alone can be recycled.
            tuples[id(direction)]=(direction,choices,staff,bar)
        return notes,dirs,marks
    def direction(measure,value,staff_no):
        owning_direction(measure,value,staff_no)
        if value[1]!='dyn':return
        saved=tuples.get(id(value))
        assert saved is not None and saved[0] is value,'Dynamic tuple lost owning source'
        _,choices,staff,bar=saved
        node=measure.findall('direction')[-1]
        node.set('source-dynamic-identity',str(len(captured)))
        proof=None
        if len(choices)==1:
            symbol=choices[0]
            proof=dict(symbol_index=symbol.i,source_staff=staff,source_bar=bar,
                       source_box=list(symbol.box),predicted_class=write._cls(rd,symbol.i))
        captured.append(proof)
    try:
        write._events=events;write._direction=direction
        root=E.fromstring(write.write(rd))
    finally:
        write._events=owning_events;write._direction=owning_direction
    result=[]
    for pi,part in enumerate(root.findall('part'),1):
        for mi,measure in enumerate(part.findall('measure'),1):
            for index,node in enumerate(measure.findall('direction')):
                tag=node.attrib.pop('source-dynamic-identity',None)
                if tag is not None:
                    result.append(dict(part=pi,measure=mi,direction_index=index,
                        source_proof=captured[int(tag)],xml=E.tostring(node,encoding='unicode')))
    assert canonical(root)==canonical(E.parse(Path(case)/'source.musicxml').getroot()),'Owning original tree changed'
    return root,result,rd.layout

def same_glyph(a,b):
    return all(a.get(k)==b.get(k) for k in ['box','ink_pixels','width','height'])

def confirmed_characters(case,data,root,owners,layout,gray,inputs):
    notes=root.findall('.//note')
    assert len(notes)==len(owners),'Source note ownership length differs'
    roles=[(pi,mi,n.findtext('staff','1'),n.findtext('voice','1'))
           for pi,p in enumerate(root.findall('part'),1)
           for mi,m in enumerate(p.findall('measure'),1) for n in m.findall('note')]
    assert roles==[(o['part'],o['measure'],o['staff'],o['voice']) for o in owners]
    source_sha=sha(Path(case)/'source.png')
    existing=[(lyric,owner) for note,owner in zip(notes,owners)
              if owner.get('source_proof') for lyric in note.findall('lyric')]
    result=[];cache={}
    for row in data['rows']:
        if not row.get('mobile_view') or not row.get('server_view'):continue
        groups=glyph_groups(gray,row)
        complete_groups=glyph_groups(gray,{**row,'top':row['box'][1],'bottom':row['box'][3]})
        def complete_glyph(glyph):
            if glyph is None:return None
            a,b,c,d=glyph['box']
            choices=[g for g in complete_groups if g['box'][0]==a and g['box'][2]==c
                     and g['box'][1]<=b and d<=g['box'][3]
                     and .85*g['height']<=glyph['height']<=g['height']]
            return choices[0] if len(choices)==1 else None
        views=[]
        for label in ['mobile_view','server_view']:
            path=Path(row[label]['view']).with_name('row.json')
            if not path.is_file():break
            if path not in cache:
                raw=load(path)
                assert raw['spacing_view']['source_sha256']==source_sha,'OCR view source image changed'
                assert raw['staff_index']==row['staff_index'],'OCR physical staff differs'
                cache[path]=refine_row(raw,gray)
                inputs[str(path.resolve())]=sha(path)
            views.append(cache[path])
        if len(views)!=2:continue
        for char in flat(row):
            glyph=char.get('source_glyph_proof')
            if not cjk(char['text']) or char.get('confidence',0)<.85 or glyph is None:continue
            if not any(same_glyph(g,glyph) for g in groups):continue
            complete=complete_glyph(glyph)
            if complete is None:continue
            pair=[]
            for view in views:
                matches=[c for c in flat(view) if complete_glyph(c.get('source_glyph_proof')) is not None
                         and same_glyph(complete_glyph(c['source_glyph_proof']),complete)]
                if len(matches)!=1 or matches[0]['text']!=char['text']:break
                pair.append(matches[0])
            if len(pair)!=2 or min(c['confidence'] for c in pair)<.4 or max(c['confidence'] for c in pair)<.9:continue
            bindings=[]
            for lyric,owner in existing:
                # The existing lyric is an independent writer identity, not
                # a free OCR string near a music symbol.
                if lyric.findtext('text','')!=char['text']:continue
                proof=owner['source_proof'];symbol=layout.syms[proof['symbol_index']]
                assert symbol.i==proof['symbol_index'] and symbol.staff==proof['source_staff']
                assert list(symbol.box)==proof['source_box'],'Native note source box changed'
                payload=json.dumps([source_sha,row['row_id'],char['box'],symbol.i,lyric.get('number','1')],sort_keys=True)
                identifier='source-page-lyric-'+hashlib.sha256(payload.encode()).hexdigest()[:20]
                if lyric.get('id')==identifier:bindings.append((lyric,owner))
            if len(bindings)!=1:continue
            lyric,owner=bindings[0]
            result.append(dict(text=char['text'],row_id=row['row_id'],glyph=complete,bound_glyph=glyph,
                source_staff=owner['source_proof']['source_staff'],part=owner['part'],measure=owner['measure'],
                staff=owner['staff'],lyric_id=lyric.get('id'),verse=lyric.get('number','1'),
                ocr_views=[dict(text=c['text'],score=c['confidence']) for c in pair],
                related_models_and_source_not_independent=True))
    return result

def overlaps_glyph(box,glyph,gray):
    a,b,c,d=box;x0,y0,x1,y1=glyph['box']
    if not x0<=(a+c)/2<=x1 or not y0<=(b+d)/2<=y1:return None
    area=max(0,min(c,x1)-max(a,x0))*max(0,min(d,y1)-max(b,y0))
    dynamic_area=(c-a)*(d-b);glyph_area=(x1-x0)*(y1-y0)
    if dynamic_area<=0 or glyph_area<=0 or area/dynamic_area<.75 or area/glyph_area<.5:return None
    xa,ya,xb,yb=[int(round(v)) for v in box]
    if min(xa,ya)<0 or xb>gray.shape[1] or yb>gray.shape[0]:return None
    mask=gray[ya:yb,xa:xb]<150
    yy,xx=np.nonzero(mask)
    if not len(xx):return None
    fraction=float(np.mean((xx+xa>=x0)&(xx+xa<x1)&(yy+ya>=y0)&(yy+ya<y1)))
    if fraction<.9:return None
    return dict(dynamic_area_coverage=area/dynamic_area,glyph_area_coverage=area/glyph_area,
                dynamic_ink_in_confirmed_glyph=fraction)

def prepare(case,candidate,rows,owners):
    case,candidate,rows=map(lambda p:Path(p).resolve(),[case,candidate,rows])
    data=load(rows);source=case/'source.png'
    assert data['source']['sha256']==sha(source),'Source pixels do not match OCR evidence'
    gray=cv2.imread(str(source),0);assert gray is not None
    inputs={str(p):sha(p) for p in [source,case/'layout.json',case/'source.reading.json',case/'source.musicxml',candidate,rows]}
    root=E.parse(candidate).getroot();original,sources,layout=dynamic_sources(case)
    before=E.tostring(root)
    characters=confirmed_characters(case,data,root,owners,layout,gray,inputs)
    planned={};review=[]
    for record in sources:
        proof=record['source_proof']
        matches=[]
        if proof is not None:
            for char in characters:
                if char['part']!=record['part'] or char['source_staff']!=proof['source_staff']:continue
                support=overlaps_glyph(proof['source_box'],char['glyph'],gray)
                if support is not None:matches.append(dict(character=char,overlap=support))
        identity=(record['part'],record['measure'],record['direction_index'])
        if len(matches)==1:planned[identity]=dict(**record,**matches[0])
        else:review.append(dict(identity=identity,source_proof=proof,reason='no_unique_bound_cjk_glyph_conflict'))
    removed=[];repeated=[];restore=[]
    for pi,(oldpart,part) in enumerate(zip(original.findall('part'),root.findall('part')),1):
        assert len(oldpart.findall('measure'))==len(part.findall('measure')),'Original measure context differs'
        for mi,(oldmeasure,measure) in enumerate(zip(oldpart.findall('measure'),part.findall('measure')),1):
            rows_for_measure=[r for r in sources if (r['part'],r['measure'])==(pi,mi)]
            actual=[d for d in measure.findall('direction') if d.find('direction-type/dynamics') is not None]
            baseline=[E.fromstring(r['xml']) for r in rows_for_measure]
            retained=[n for r,n in zip(rows_for_measure,baseline) if (pi,mi,r['direction_index']) not in planned]
            current=[canonical(d) for d in actual]
            if current==[canonical(d) for d in baseline]:
                child_indices={id(node):index for index,node in enumerate(measure)}
                for r,node in zip(rows_for_measure,actual):
                    key=(pi,mi,r['direction_index'])
                    if key in planned:
                        index=child_indices[id(node)]
                        restore.append((pi,mi,index,copy.deepcopy(node)))
                        measure.remove(node)
                        removed.append(dict(**planned[key],candidate_child_index=index,
                            candidate_xml=E.tostring(node,encoding='unicode'),candidate_tail=node.tail))
            elif current==[canonical(d) for d in retained]:
                repeated.extend(planned[(pi,mi,r['direction_index'])] for r in rows_for_measure
                                if (pi,mi,r['direction_index']) in planned)
            else:
                raise AssertionError('Current dynamic sequence differs from owning source or complete proved correction')
    assert len(original.findall('part'))==len(root.findall('part')),'Original part context differs'
    restored=copy.deepcopy(root)
    for pi,mi,index,node in sorted(restore,key=lambda item:item[:3]):
        restored.findall('part')[pi-1].findall('measure')[mi-1].insert(index,node)
    assert before==E.tostring(restored),'Changes exceeded source-proved dynamic removals'
    assert all(sha(p)==digest for p,digest in inputs.items())
    return root,dict(removed_dynamics=removed,repeated_proved_removals=repeated,review=review,
        inputs=[dict(path=p,sha256=s) for p,s in inputs.items()],
        notes_and_lyrics_exact=True,all_other_xml_exact=True,raw_predictions_and_source_pixels_unchanged=True,
        source_text_used_only_with_existing_bound_lyric=True,manual_transcription_used=False,
        whole_score_accuracy_verified=False)
