"""Restore measured attributes only for independently accepted measured roles."""
import ast,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round31';old=ROOT/'rhythm/source_physical_role_export.py';save=OUT/'before-measured-time-fix';save.mkdir(exist_ok=True);shutil.copy2(old,save/old.name);shutil.copy2(OUT/'op55-development.musicxml',save/'op55-development.musicxml');code=old.read_text(encoding='utf-8')
needle="if len(rows)==len(nn)and collections.Counter(map(fields,rows))==collections.Counter(map(actual,nn))and not any(n['grace']or n['chord']for n in nn):already_correct.append(pr['measure']);continue"
replace="if len(rows)==len(nn)and collections.Counter(map(fields,rows))==collections.Counter(map(actual,nn))and not any(n['grace']or n['chord']for n in nn)and root.findall('part')[pr['part']-1].findall('measure')[pr['measure']-1].find('attributes/time/senza-misura')is None:already_correct.append(pr['measure']);continue"
assert code.count(needle)==1;code=code.replace(needle,replace)
needle="        accepted.append((pr,bindings,extras,transfers,recovered))"
replace="""        measured_time=None
        if m.find('attributes/time/senza-misura')is not None:
            # The source plan already proved actual printed tuplet counts
            # and a complete independent ordinary role. A previous free
            # reconstruction marker must not override that measured evidence.
            # Keep the existing primary numerical convention; full-PDF source
            # meter inheritance remains a separate, explicitly inferred step.
            source_part=ET.parse(p['primary']).getroot().findall('part')[pr['part']-1]
            numerical=[t for mm in source_part.findall('measure')[:pr['measure']]for t in mm.findall('attributes/time')if str(t.findtext('beats')).isdigit()and str(t.findtext('beat-type')).isdigit()]
            if not numerical or F(int(numerical[-1].findtext('beats'))*4,int(numerical[-1].findtext('beat-type')))!=F(pr['meter']):
                withheld.append({'measure':pr['measure'],'reason':'no_matching_existing_numeric_source_context_for_measured_role'});continue
            measured_time=[numerical[-1].findtext('beats'),numerical[-1].findtext('beat-type')]
        accepted.append((pr,bindings,extras,transfers,recovered,measured_time))"""
assert code.count(needle)==1;code=code.replace(needle,replace)
code=code.replace('for pr,bindings,extras,transfers,recovered in accepted:','for pr,bindings,extras,transfers,recovered,measured_time in accepted:')
needle="        children+=tail;m[:]=children;changes.append({'measure':pr['measure'],'source_roles':len(pr['source_notes']),"
replace="""        if measured_time:
            for attrs in [c for c in children if c.tag=='attributes']:
                for time in attrs.findall('time'):
                    if time.find('senza-misura')is not None:
                        time[:]=[];ET.SubElement(time,'beats').text=measured_time[0];ET.SubElement(time,'beat-type').text=measured_time[1]
        children+=tail;m[:]=children;changes.append({'measure':pr['measure'],'restored_measured_numeric_time':measured_time,'source_roles':len(pr['source_notes']),"""
assert code.count(needle)==1;code=code.replace(needle,replace);ast.parse(code);old.write_text(code,encoding='utf-8');(OUT/'export_roles_final.py').write_text(code,encoding='utf-8');print('Restored measured attributes in accepted source-role transactions only.')
