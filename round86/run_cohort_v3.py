"""One image-supported rule over all current 28 pages; preserve all old files."""
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as E
from pathlib import Path

import verovio
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round82'),str(ROOT/'round84'),str(ROOT/'round9')]
from current_source_ownership import provenance
from render_staff_visibility import carry_visibility
from run_checks import schema
from source_whole_seconds import plan
from checked_whole_transfer import repair
from native_whole_seconds import write_case

sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8'))

if __name__=='__main__':
    out=ROOT/'round86/final-candidates-v3';out.mkdir(exist_ok=False)
    renders=ROOT/'round86/final-render-v3';renders.mkdir(exist_ok=False)
    validator=schema();rows=[]
    for row in load(ROOT/'round85/final-candidates-v2/results.json')['pages']:
        folder=f'{row["work"]}/page-{row["page"]:02}';case=ROOT/'round73/copisteria-first-v1'/folder
        source=Path(row['candidate']);assert sha(source)==row['candidate_sha256']
        proposals=plan(case);owners=provenance(folder)
        old=E.parse(source).getroot();native=write_case(case)if proposals else None
        new,changes=repair(old,owners,proposals,native)
        added=sum(c['kind']=='restore_clipped_member'for c in changes)
        assert len(old.findall('.//note'))+added==len(new.findall('.//note'))
        assert [E.tostring(n)for n in old.findall('.//lyric')]==[E.tostring(n)for n in new.findall('.//lyric')]
        target=out/folder;target.mkdir(parents=True);file=target/'candidate.musicxml'
        if changes:E.ElementTree(new).write(file,encoding='utf-8',xml_declaration=True)
        else:shutil.copyfile(source,file)
        assert validator.validate(etree.parse(str(file))),list(validator.error_log)
        display=renders/folder;display.mkdir(parents=True)
        tk=verovio.toolkit();tk.setOptions(dict(inputFrom='musicxml',pageWidth=2100,pageHeight=2970,scale=35,adjustPageHeight=True,header='none',footer='none',breaks='auto',font='Leipzig'))
        assert tk.loadFile(str(file));mei,vis=carry_visibility(new,E.fromstring(tk.getMEI()))
        E.register_namespace('','http://www.music-encoding.org/ns/mei')
        data=E.tostring(mei,encoding='unicode');(display/'imported.mei').write_text(data,encoding='utf-8')
        if vis:
            tk.setOptions(dict(inputFrom='mei',breaks='encoded'));assert tk.loadData(data)
        images=[]
        for page in range(1,tk.getPageCount()+1):
            dest=display/f'layout-{page:02}.svg';dest.write_text(tk.renderToSVG(page),encoding='utf-8');images.append(str(dest))
        audit=dict(work=row['work'],page=row['page'],candidate=str(file),candidate_sha256=sha(file),source=str(source),source_sha256=sha(source),
                   source_proposals=proposals,changes=changes,all_existing_pitches_and_lyrics_exact=True,
                   schema_valid=True,renders=images,render_log=tk.getLog(),visibility_transfer=vis,whole_score_perfect_support_verified=False)
        (target/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8');rows.append(audit)
        print(json.dumps(dict(work=row['work'],page=row['page'],proposals=len(proposals),changes=len(changes))),flush=True)
    (out/'results.json').write_text(json.dumps(dict(pages=rows,source_proved_whole_second_chords=sum(len(r['changes'])for r in rows),general_goal_complete=False),indent=2),encoding='utf-8')
