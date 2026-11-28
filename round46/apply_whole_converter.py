"""Experimental replay of homr's existing tie converter after page assembly.

This is an unintegrated prototype. Cross-page physical curve/provenance guards
and deliberately mismatched controls remain required before production use.
"""
import argparse,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT.parent/'homr'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from homr.music_xml_generator import convert_ties
from source_temporal_notes import read
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();assert args.candidate.resolve()!=args.out.resolve();root=ET.parse(args.candidate).getroot();old=read(root);snap=[ET.tostring(n['node'])for n in old]
for part in root.findall('part'):convert_ties(part)
new=read(root);fields=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord'];assert [[n[k]for k in fields]for n in old]==[[n[k]for k in fields]for n in new];changes=[{'ordinal':i,'identity':{k:n[k]for k in fields},'before':b.decode(),'after':ET.tostring(n['node'],encoding='unicode')}for i,(n,b)in enumerate(zip(new,snap))if ET.tostring(n['node'])!=b];ET.ElementTree(root).write(args.out,encoding='utf-8',xml_declaration=True);args.out.with_suffix('.audit.json').write_text(json.dumps({'candidate':str(args.candidate),'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'changes':changes,'all_note_fields_preserved':True,'reference_used':False,'production_not_modified':True},indent=2));print(json.dumps({'changed_endpoints':len(changes),'candidate':str(args.out)}))
