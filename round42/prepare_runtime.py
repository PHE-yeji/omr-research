import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42'
def history(s):return re.sub(r'round(?:40|41)',lambda m:{'round40':'round41','round41':'round42'}[m.group()],s)
for name in ['run_full.py','run_disabled.py','verify_full.py','production_checks.py','integrate.py']:
    s=history((ROOT/'round41'/name).read_text(encoding='utf-8')).replace('quantized','paired').replace('Quantized','Paired')
    if name in ['run_full.py','run_disabled.py','verify_full.py']:
        s=s.replace('99','105').replace('all105','all105')
    if name=='verify_full.py':
        s=s.replace('[10]if page==3','[9]if page==3').replace("'matches':1087","'matches':1095").replace("'complete_bars':48","'complete_bars':49").replace("['matches']==1363","['matches']==1371").replace("['source_label']=='43'","['source_label']=='42'")
    if name=='production_checks.py':s=s.replace('test_paired','test_paired')
    if name=='integrate.py':
        s=s.replace('len(old)==95','len(old)==99').replace("controls['passed']==33","controls['passed']==38")
        old="['source_paired_values.py','source_local_rest.py','source_paired_clock.py','source_paired_export.py']"
        new="['source_joined_values.py','source_typed_assignment.py','source_hollow_centres.py','source_temporal_notes.py','source_paired_clock.py','source_paired_export.py']"
        assert old in s;s=s.replace(old,new).replace('all4_modules','all6_modules')
        s=s.replace('Experimental: resolve only half-pixel stem boundaries and reconstruct complete source clocks, dropping unpitched-token rests only with independent blank-source proof','Experimental: bind two existing notes to two source-proved stem roles and preserve timed source clefs under complete independent clocks').replace('Integrated optional half-pixel source clock.','Integrated optional typed paired-role source clock.')
    assert not(OUT/name).exists();(OUT/name).write_text(s,encoding='utf-8')
print('Prepared current optional runtime and independent full-PDF verification.')
