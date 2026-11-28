from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(O/'test_pitch_export.py').read_text().replace('pitch-export-controls-v1','pitch-export-controls-v2').replace("str(R/'scripts')]","str(R/'scripts'),str(R/'round9')]").replace('==1and','==1 and')
old="aa=read(ET.parse(candidate).getroot());bb=read(ET.parse(target).getroot());check('only_single_existing_pitch_changes',len(aa)==len(bb)and sum(a['step']!=b['step']or a['alter']!=b['alter']or a['octave']!=b['octave']for a,b in zip(aa,bb))==1)"
new="""aa=read(ET.parse(candidate).getroot());bb=read(ET.parse(target).getroot());corrections={r['ordinal']:r for q in p['proposals']for r in q['source_rows']if r['source_note']is not None};paired=[]
for i,a in enumerate(aa):
 expected=[a[k]for k in ['step','alter','octave']]
 if i in corrections:expected=corrections[i]['new_pitch']
 matches=[b for b in bb if [b[k]for k in ['step','alter','octave']]==expected and all(a[k]==b[k]for k in ['measure','staff','voice','onset','duration'])];assert len(matches)==1;paired.append((a,matches[0]))
check('only_single_existing_pitch_changes',len(aa)==len(bb)and sum([a[k]for k in ['step','alter','octave']]!=[b[k]for k in ['step','alter','octave']]for a,b in paired)==1)"""
assert s.count(old)==1;s=s.replace(old,new).replace('for a,b in zip(aa,bb)','for a,b in paired')
(O/'test_pitch_export_v2.py').write_text(s)
print('Prepared actual source-identity control comparisons')
