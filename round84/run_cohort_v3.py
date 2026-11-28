"""Run the identical source-defined delayed-entry export repair on all 28 pages."""
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import verovio
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round9')]
from copisteria_replay import reading
from run_checks import schema
from source_staff_context import repair
from render_staff_visibility import carry_visibility

load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROOT/'round84/final-candidates-v3';out.mkdir(exist_ok=False)
    render=ROOT/'round84/final-render-v3';render.mkdir(exist_ok=False)
    validator=schema();rows=[]
    for row in load(ROOT/'round82/final-candidates-v1/results.json')['pages']:
        folder=f'{row["work"]}/page-{row["page"]:02}'
        source=Path(row['candidate']);assert sha(source)==row['candidate_sha256']
        old=ET.parse(source).getroot();rd=reading(ROOT/'round73/copisteria-first-v1'/folder)
        new,changes=repair(old,rd)
        assert [ET.tostring(n)for n in old.findall('.//note')]==[ET.tostring(n)for n in new.findall('.//note')]
        target=out/folder;target.mkdir(parents=True);file=target/'candidate.musicxml'
        if changes:ET.ElementTree(new).write(file,encoding='utf-8',xml_declaration=True)
        else:shutil.copyfile(source,file)
        valid=validator.validate(etree.parse(str(file)))
        assert valid,[str(e)for e in validator.error_log]
        rendered=[];logs=[];before_defs=[];after_defs=[]
        for label,inputfile in [('before',source),('after',file)]if changes else[('after',file)]:
            tk=verovio.toolkit();tk.setOptions(dict(inputFrom='musicxml',pageWidth=2100,pageHeight=2970,scale=35,adjustPageHeight=True,header='none',footer='none',breaks='auto',font='Leipzig'))
            assert tk.loadFile(str(inputfile))
            mei=tk.getMEI();mr=ET.fromstring(mei);ns={'m':'http://www.music-encoding.org/ns/mei'}
            visibility=[]
            if changes and label=='after':
                mr,visibility=carry_visibility(new,mr)
                ET.register_namespace('',ns['m'])
                mei=ET.tostring(mr,encoding='unicode')
                tk.setOptions(dict(inputFrom='mei',breaks='encoded'))
                assert tk.loadData(mei)
                (target/'visibility-audit.json').write_text(json.dumps(visibility,indent=2),encoding='utf-8')
            defs=[dict(n=s.get('n'),clefs=[c.attrib for c in s.findall('m:clef',ns)])for s in mr.findall('.//m:staffDef',ns)]
            if label=='before':before_defs=defs
            else:after_defs=defs
            place=render/folder/label;place.mkdir(parents=True)
            (place/'imported.mei').write_text(mei,encoding='utf-8')
            for page in range(1,tk.getPageCount()+1):
                dst=place/f'layout-{page:02}.svg';dst.write_text(tk.renderToSVG(page),encoding='utf-8')
                rendered.append(dict(stage=label,path=str(dst),sha256=sha(dst)))
            logs.append(dict(stage=label,log=tk.getLog()))
        audit=dict(work=row['work'],page=row['page'],source=str(source),source_sha256=sha(source),candidate=str(file),candidate_sha256=sha(file),
                   changes=changes,old_notes_and_lyrics_exact=True,schema_valid=valid,
                   imported_staff_definitions_before=before_defs,imported_staff_definitions_after=after_defs,
                   renders=rendered,render_logs=logs,whole_score_perfect_support_verified=False)
        (target/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8');rows.append(audit)
        print(json.dumps(dict(work=row['work'],page=row['page'],changed_parts=len(changes),schema_valid=valid,render_pages=len(rendered)),ensure_ascii=False),flush=True)
    (out/'results.json').write_text(json.dumps(dict(pages=rows,changed_pages=sum(bool(r['changes'])for r in rows),changed_parts=sum(len(r['changes'])for r in rows),all_existing_notes_and_lyrics_exact=True,general_goal_complete=False),indent=2),encoding='utf-8')
