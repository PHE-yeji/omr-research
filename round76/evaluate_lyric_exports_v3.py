"""Actual final MusicXML text, with raw OCR and source association separated."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
sys.path.insert(0,str(ROOT/'round72'))
from evaluate_lyric_text_controls import distance
from source_lyric_export import characters

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cjk=lambda s:''.join(c for c in s if '\u4e00'<=c<='\u9fff')

def main():
    reference=ROOT/'round75/lyric-text-reference-v2.json';cases=[]
    for case in load(reference)['rows']:
        folder=f'{case["work"]}/page-{case["page"]:02}'
        oldrows=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
        row=[r for r in oldrows if r['staff_index']==case['staff_index']][case['verse_index']];rid=row['row_id']
        previous=load(ROOT/'round75/lyric-additions-v4'/folder/'audit.json')
        candidates=[]
        candidates+=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
        candidates+=previous['additions']
        oldcount=len(candidates)
        centered=load(ROUND/'final-candidates-v2'/folder/'audit.json')['additions']
        for r in centered:
            r['note']={'x':r['first_attack_source_x']}
        candidates+=centered
        for stage in ['lyric-additions-v1','lyric-additions-v3']:
            candidates+=load(ROUND/stage/folder/'audit.json')['additions']
        def actual(file,props):
            nodes={n.get('id'):n for n in ET.parse(file).getroot().iter('lyric')}
            rr=sorted([r for r in props if r['source_row_id']==rid],key=lambda r:r['note']['x'])
            text=''.join(nodes[r['id']].findtext('text','')for r in rr)
            return text
        before=ROOT/'round75/lyric-additions-v4'/folder/'candidate.musicxml'
        final=ROUND/'final-candidates-v3'/folder/'candidate.musicxml'
        bound=load(ROUND/'source-enriched-rows-v1'/folder/'rows.json')['rows']
        raw=''.join(c['text']for c in characters(next(r for r in bound if r['row_id']==rid)))
        a=actual(before,candidates[:oldcount]);b=actual(final,candidates)
        assert case['text']==cjk(case['text'])
        cases.append({**case,'source_row_id':rid,'old_actual_export':a,'new_actual_export':b,
            'source_enriched_hypotheses':raw,'old_edits':distance(case['text'],cjk(a)),
            'new_edits':distance(case['text'],cjk(b)),'new_exact':case['text']==cjk(b),
            'candidate':str(final),'candidate_sha256':sha(final),
            'punctuation_not_in_reference':True,'character_and_glyph_note_association_sample_only':True})
    result={'rows':cases,'reference_characters':sum(len(r['text'])for r in cases),
        'old_actual_export_edits':sum(r['old_edits']for r in cases),
        'new_actual_export_edits':sum(r['new_edits']for r in cases),'new_exact_rows':sum(r['new_exact']for r in cases),
        'reference_sha256':sha(reference),'known_development_not_blind':True,
        'full_lyric_accuracy_verified':False,'full_voice_verse_and_melisma_accuracy_verified':False,
        'punctuation_accuracy_verified':False}
    (ROUND/'lyric-export-evaluation-v3.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))

if __name__=='__main__':main()
