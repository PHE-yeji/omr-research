"""Retain all complete-clock proof gates; change only typed source ownership."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39'
s=(ROOT/'rhythm/source_shared_clock.py').read_text(encoding='utf-8')
start=s.index('def physical_roles(');end=s.index('\ndef plan(',start)
s=s[:start]+"from source_contested_support import resolve_contested,roles as physical_roles\n"+s[end:]
s=s.replace('assigned,_=assign(notes,seg,[],gray,2,{1:0},written_index);tagged=',"assigned,ownership=resolve_contested(notes,seg,[],gray,2,{1:0},written_index);omitted=set(ownership['rejected_extra_ordinals']);tagged=")
s=s.replace("nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi]", "nn=[(i,n)for i,n in enumerate(notes)if n['measure']==mi and i not in omitted]\n        contests=[p for p in ownership['contests']if notes[p['removed_ordinal']]['measure']==mi]\n        if not contests:continue")
s=s.replace("if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step'])or not roles:valid=False;break", "if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step'])or len(roles)!=1:valid=False;break")
s=s.replace('if not changed:continue',"if changed:\n            review.append({'measure':mi,'reason':'other_source_clock_or_value_change_required'});continue")
s=s.replace("if not any(r.get('new_source_role')for r in rr):continue",'')
s=s.replace("if value(gray,h,seg['staffs'][si],u)is not None:unowned.append(hid)","if physical_roles(gray,h,seg['staffs'][si],u):unowned.append(hid)")
s=s.replace("'changed_note_ordinals':[r['ordinal']for r in changed]", "'changed_note_ordinals':[],'contests':contests,'removed_note_ordinals':[p['removed_ordinal']for p in contests]")
s=s[:s.index("if __name__=='__main__':")]
(OUT/'source_contested_clock.py').write_text(s,encoding='utf-8')
print('Derived clock proof; production unchanged.')
