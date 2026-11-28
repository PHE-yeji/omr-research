"""One preserved raw OCR comma cannot punctuate two recovered lyric nodes."""
import argparse
import copy
import importlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    file=ROOT/'round76/final-candidates-v2/chishui/page-02/candidate.musicxml';audit=None
    if a.module:
        m=importlib.import_module(a.module);audit=m.export('chishui',2,a.out/'candidate');file=Path(audit['candidate'])
    notes=list(ET.parse(file).getroot().iter('note'))
    checks=[{'name':'source-comma-punctuates-recovered-lai-once','passed':notes[109].findtext('lyric/text')=='火'and notes[111].findtext('lyric/text')=='唻，'}]
    if a.module:
        data=m.case_data('chishui',2)
        changed=copy.deepcopy(data)
        for row in changed['prior_rows']:
            if row['row_id']==1:
                for segment in row['segments']:
                    for c in segment['characters']:
                        if c['text']=='，':c['box']=[[0,0],[1,0],[1,1],[0,1]]
        checks.append({'name':'different-raw-punctuation-has-no-shared-ownership','passed':not m.propose(**changed)})
        changed=copy.deepcopy(data)
        for p in changed['repeat_additions']:p['source_repeat_match']=None
        checks.append({'name':'no-source-recovered-glyph-precludes-punctuation-move','passed':not m.propose(**changed)})
        checks.append({'name':'music-preserved-exactly','passed':audit['all_actual_music_events_preserved']})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
