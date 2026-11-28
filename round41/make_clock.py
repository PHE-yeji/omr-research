"""Keep all complete-clock gates, add source value proof at pixel boundary."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';s=(ROOT/'rhythm/source_alternating_clock.py').read_text(encoding='utf-8');start=s.index('def value(');end=s.index('\ndef physical_bars(',start)
helper='''def value(gray,head,staff,u):
    from source_contested_support import roles
    from source_quantized_values import read as quantized
    vv=roles(gray,head,staff,u)
    if len(vv)==1:return vv[0]
    if vv:return None
    return quantized(gray,head,staff,u)
'''
s=s[:start]+helper+s[end:]
s=s.replace("if len(fast)<4 or any(r['dots']or r['value'].get('flag')for r in fast):continue","if len(fast)<4 or any(r['dots']for r in fast):continue")
s=s.replace('proofs,covered=coupled_rails(gray,fast,u)',"proofs,covered=coupled_rails(gray,[r for r in fast if not r['value'].get('flag')],u)\n        covered.update(r['ordinal']for r in fast if r['value'].get('flag',{}).get('accepted'))")
s=s.replace('        rests=[];valid=True;',"        rests=[];omitted_rests=[];valid=True;")
needle="            if point is None:valid=False;break\n            physical=sis[1]"
replacement="""            if point is None:valid=False;break
            from source_local_rest import read as local_rest,absence as absent_rest
            physical=sis[1]if t['position'].startswith('lower')else sis[0]
            if t['rhythm'].startswith('note') and t['pitch']=='_':
                evidence=local_rest(gray,point,u)
                blank=absent_rest(gray,point,seg['staffs'][physical],u)
                if evidence['candidates']or blank is None or not blank['accepted']:valid=False;break
                omitted_rests.append({'token_index':ti,'token':t,'source_absence':evidence,'independently_blank_region':blank,'only_after_complete_independent_clocks':True})
                continue
            physical=sis[1]"""
assert s.count(needle)==1;s=s.replace(needle,replacement)
s=s.replace("            elif not candidates:\n                proof=overlapped_rest", "            elif not candidates:\n                local=local_rest(gray,point,u)\n                if local['accepted']:\n                    proof=local['candidates'][0]\n                    box=proof['box'];rests.append({'rest':True,'token_index':ti,'x':box[0]+box[2]/2,'staff_index':physical,'staff':'2'if physical==sis[1]else'1','type':proof['kind'],'dots':0,'duration':str(VALUES[proof['kind']]),'proof':proof})\n                    continue\n                proof=overlapped_rest")
s=s.replace('if not changed:continue',"if not changed:continue\n        if not any(r['value'].get('quantization_proof')for r in rr):continue")
s=s.replace("'changed_note_ordinals':[r['ordinal']for r in changed]", "'changed_note_ordinals':[r['ordinal']for r in changed],'omitted_generator_rests':omitted_rests")
s=s.replace("        proposals.append(","        for r in rr:r.update(baseline_ordinal=r['ordinal'],new_source_role=False)\n        proposals.append(")
s=s[:s.index("if __name__=='__main__':")];(OUT/'source_quantized_clock.py').write_text(s,encoding='utf-8');print('Derived complete source clock, old modules unchanged.')
