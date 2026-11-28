"""Read-only comparison of vocal span marks and source dynamics."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as E
from evaluate import BASE, events, load

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args=parser.parse_args()
    assert not args.out.exists()
    ref=load(BASE/'evaluation-only/vocal-spans-reference-v1.json')
    ranges=load(BASE/'evaluation-only/vocal-reference-v1.json')['page_measures']
    result=[]
    for page, (first,last) in enumerate(ranges,1):
        path=BASE/'first-pass-v1'/f'page-{page:02}'/'export/candidate.musicxml'
        if not path.is_file():
            continue
        root=E.parse(path).getroot(); part=root.find('part'); parsed=events(part)
        opened={};slurs=[];ties=[];dynamics=[];fermata=[]
        for number, (measure, notes) in enumerate(zip(part.findall('measure'),parsed),first):
            for note, xml in zip(notes,measure.findall('note')):
                key=dict(measure=number,onset=note['onset'],pitch=note['pitch'])
                for slur in note['slurs']:
                    ident=slur.get('number','1')
                    if slur['type']=='start':opened[ident]=key
                    elif slur['type']=='stop':slurs.append(dict(start=opened.pop(ident,None),stop=key))
                for tie in note['ties']:
                    ties.append(dict(**key,type=tie))
                if xml.find('notations/fermata') is not None:fermata.append(key)
            cursor=F(0);div=F(measure.findtext('attributes/divisions','12'))
            for xml in measure:
                if xml.tag=='direction':
                    for dyn in xml.findall('direction-type/dynamics/*'):
                        dynamics.append(dict(source_measure=number,onset=str(cursor),symbol=dyn.tag))
                elif xml.tag=='note' and xml.find('chord') is None:
                    cursor+=F(xml.findtext('duration','0'))/div
                elif xml.tag in ['forward','backup']:
                    cursor+=F(xml.findtext('duration','0'))/div*(1 if xml.tag=='forward' else -1)
        expected=[dict(start=dict(measure=s['measure'],**s['start']),stop=dict(measure=s['measure'],**s['stop']))
                  for s in ref['slurs'] if first<=s['measure']<=last]
        canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False)
        exp_set={canon(x) for x in expected};actual_set={canon(x) for x in slurs}
        result.append(dict(page=page,expected_slurs=len(expected),actual_slurs=len(slurs),
            exact_source_slurs=len(exp_set & actual_set),
            missing_slurs=[json.loads(x) for x in sorted(exp_set-actual_set)],
            unexpected_slurs=[json.loads(x) for x in sorted(actual_set-exp_set)],
            actual_ties=ties,unexpected_vocal_dynamics=dynamics,actual_fermata=fermata,
            unclosed_slurs=opened))
    args.out.write_text(json.dumps(dict(reference=ref,pages=result),ensure_ascii=False,indent=2),encoding='utf8')
    for p in result:
        print(json.dumps({k:v for k,v in p.items() if k not in ['missing_slurs','unexpected_slurs','actual_ties','unexpected_vocal_dynamics','actual_fermata','unclosed_slurs']},ensure_ascii=False),
              'unexpected dynamics',len(p['unexpected_vocal_dynamics']))

if __name__=='__main__':main()
