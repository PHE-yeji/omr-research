"""Compare independent Audiveris accidental glyphs on actual source windows."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
mapping={'FLAT':'flat','NATURAL':'natural','SHARP':'sharp','DOUBLE_SHARP':'double_sharp','DOUBLE_FLAT':'double_flat'}
references=json.loads((ROOT/'experiment3/real-evaluation-corrected.json').read_text())['rows']
rows=[]
for name in ['liebestraum3-p02','liebestraum3-p05']:
    root=ET.parse(ROOT/'audiveris-probe'/name/'sheet.xml').getroot()
    staffs={s.get('id'):s for s in root.findall('.//staff')}
    glyphs=[]
    for node in root.iter('alter'):
        kind=mapping.get(node.get('shape'));bound=node.find('bounds');staff=staffs.get(node.get('staff'))
        if kind is None or bound is None or staff is None or node.get('pitch')is None:continue
        x,y,w,h=[float(bound.get(k))for k in ['x','y','w','h']];cx=x+w/2
        lines=staff.findall('lines/line')
        if len(lines)!=5:continue
        ys=[]
        for line in lines:
            ps=line.findall('point');ys.append(float(np.interp(cx,[float(p.get('x'))for p in ps],[float(p.get('y'))for p in ps])))
        unit=(ys[-1]-ys[0])/4;cy=ys[2]+float(node.get('pitch'))*unit/2
        glyphs.append({'id':node.get('id'),'kind':kind,'center':[cx,cy],'bounds':[x,y,w,h],
                       'grade':float(node.get('ctx-grade',node.get('grade','0'))),'staff':node.get('staff')})
    used=set()
    for reference in [e for e in references if e['case']==name]:
        hx,hy=reference['center'];choices=[]
        for glyph in glyphs:
            gx,gy=glyph['center'];dx=hx-gx;dy=abs(hy-gy)
            if not 7<dx<65 or dy>11:continue
            choices.append((dy/20+.15*dx/20,glyph))
        glyph=min(choices,key=lambda a:a[0])[1]if choices else None
        predicted=glyph['kind']if glyph else'none'
        rows.append({'case':name,'head_id':reference['head_id'],'source_group_index':reference['source_group_index'],
                     'expected_visible_glyph':reference['expected_visible_glyph'],'audiveris_visible_glyph':predicted,
                     'audiveris_glyph':glyph,'correct':predicted==reference['expected_visible_glyph'],
                     'cnn_visible_glyph':reference['predicted_visible_glyph'],'cnn_correct':reference['correct']})
result={'scope':'Same selected already-examined source windows; glyph evidence comparison only, not complete OMR export accuracy.',
        'examples':len(rows),'audiveris_correct':sum(r['correct']for r in rows),'cnn_correct':sum(r['cnn_correct']for r in rows),
        'cases':{},'rows':rows,'integrated_into_production':False}
for case in ['liebestraum3-p02','liebestraum3-p05']:
    rr=[r for r in rows if r['case']==case];result['cases'][case]={'examples':len(rr),'audiveris_correct':sum(r['correct']for r in rr),'cnn_correct':sum(r['cnn_correct']for r in rr)}
(ROOT/'audiveris-probe/glyph-comparison-corrected.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
print('CHROMATIC_ERRORS',json.dumps([{k:v for k,v in row.items()if k!='audiveris_glyph'}for row in rows if row['case']=='liebestraum3-p05'and not row['correct']],indent=2))
