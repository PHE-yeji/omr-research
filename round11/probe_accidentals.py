"""Inspect actual accidental windows for all independently matched heads."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT/'accidental-cnn')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from octave_lines import staff_lines
from glyph_reader import GlyphReader
case=ROOT/'round10/schubert-independent-test/baseline/page-01';out=ROOT/'round11/probe';out.mkdir(parents=True,exist_ok=True)
gray=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text())
notes,rejections=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not rejections
assignments,contexts=assign(notes,seg,[],gray,2,{1:0},written_index)
ordered=sorted(assignments);heads=[assignments[i]['head']for i in ordered]
unit=(staff_lines(seg['staffs'][0],1000)[-1]-staff_lines(seg['staffs'][0],1000)[0])/4
reader=GlyphReader(ROOT/'accidental-cnn/experiment3/model.pt');glyphs=reader.read(gray,heads,unit);rows=[]
for index,ni in enumerate(ordered):
    n=notes[ni];a=assignments[ni];h=a['head'];x,y=h['center']
    row={k:n[k]for k in['part','measure','staff','voice','step','alter','octave','onset','duration']}
    row.update({'ordinal':ni,'head_id':a['head_id'],'center':h['center'],'assignment_margin':a['assignment_margin'],'glyph':glyphs[index]});rows.append(row)
    if n['staff']=='1'and n['measure']in[5,13]and n['onset']in['0','1/3','2/3']:
        patch=gray[round(y-2.8*unit):round(y+2.8*unit),round(x-4*unit):round(x+unit)]
        cv2.imwrite(str(out/f'm{n["measure"]}-{n["onset"].replace("/","_")}-head{a["head_id"]}.png'),cv2.resize(patch,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))
(out/'all-matched-glyphs.json').write_text(json.dumps({'unit':unit,'matched':len(rows),'notes':len(notes),'rows':rows},indent=2))
print(json.dumps({'unit':unit,'matched':len(rows),'notes':len(notes),'bad_notes':[r for r in rows if r['staff']=='1'and r['measure']in[5,13]and r['onset']=='1/3']},indent=2))
