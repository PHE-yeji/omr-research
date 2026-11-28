from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
text=(ROOT/'round27/arpeggio_notation_prototype.py').read_text(encoding='utf-8').split("if __name__=='__main__':")[0]
text=text.replace("[str(ROOT/'round27'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]","[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]")
text=text.replace('from source_arpeggio_probe_reader import','from source_arpeggio_wave import')
text=text.replace("        changed=0\n", "        if any(n['grace'] for n in rows) or sum(n['chord'] for n in rows)!=len(rows)-1:\n            not_applied.append({'measure':pr['measure'],'reason':'candidate_chord_roles_changed'});continue\n        conflicting=[c for n in rows for c in n['node'].findall('notations/non-arpeggiate')]+[c for n in rows for c in n['node'].findall('notations/arpeggiate') if c.get('direction') is not None or c.get('number') not in [None,'1']]\n        if conflicting:\n            not_applied.append({'measure':pr['measure'],'reason':'existing_arpeggio_semantics_require_source_resolution'});continue\n        changed=0\n")
(ROOT/'round28/source_arpeggio.py').write_text(text,encoding='utf-8')
(ROOT/'round28/source_arpeggio_wave.py').write_bytes((ROOT/'round27/source_arpeggio_probe_reader.py').read_bytes())
print('Prepared arpeggio prototype with current candidate conflict protection')
