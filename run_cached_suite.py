"""Re-evaluate cached actual recognitions without repeating model inference."""
import argparse,hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from repair_octave import repair
from atomic_octave import publish
from lxml import etree
schema_root=ROOT.parent/'optimal-omr/models/musicxml-schema'
class Resolver(etree.Resolver):
    def resolve(self,url,pubid,context):
        p=schema_root/url.split('/')[-1]
        if p.exists():return self.resolve_filename(str(p),context)
parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
schema=etree.XMLSchema(etree.parse(str(schema_root/'musicxml.xsd'),parser))
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round3');ap.add_argument('--include-new-round3',action='store_true');args=ap.parse_args()
out=args.out;out.mkdir(exist_ok=True,parents=True)
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((ROOT/'scripts').glob('*.py'))]
def verify():
    assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'] for e in frozen)
(out/'code-manifest.json').write_text(json.dumps(frozen,indent=2))
cases=[]
for c in sorted((ROOT.parent/'reuse-validation/runs').iterdir()):
    if (c/'segmentation.json').exists():cases.append((c.name,c,c/'source.musicxml','development'))
for e in json.loads((ROOT/'heldout-plan.json').read_text()):
    c=Path(e['directory']);cases.append((e['id'],c,c/'source.musicxml','round1_holdout_now_diagnostic'))
if args.include_new_round3:
    for work in ['liszt','schumann']:
        manifest=json.loads((ROOT/'heldout-round3'/work/'manifest.json').read_text())
        for e in manifest['pages']:
            c=Path(e['directory']);cases.append((f"{work}-round3-p{e['page']:02d}",c,c/'source.musicxml','round3_holdout_now_regression'))
rows=[]
for name,c,primary,split in cases:
    start=time.perf_counter();row={'id':name,'split':split,'source':str(c),'primary':str(primary)}
    try:
        candidate=out/(name+'.candidate.musicxml');final=out/(name+'.published.musicxml')
        audit=repair(c/'source.png',primary,c/'tokens.json',json.loads((c/'segmentation.json').read_text()),candidate)
        publication=publish(primary,candidate,audit,final)
        schema.assertValid(etree.parse(str(candidate)));schema.assertValid(etree.parse(str(final)))
        row.update(spans=len(audit['spans']),confirmed_spans=sum(s['confirmed'] for s in audit['spans']),
                   candidate_modified=audit['modified_notes'],published_modified=publication['published_modified_notes'],
                   review=sum(d['reason'] not in ['explicit_octave_span_and_matching_written_notehead','already_at_sounding_octave'] for d in audit['decisions']),
                   status=publication['status'],xsd_valid=True,
                   alignment_rejections=len(audit['alignment_rejections']),completed=True)
        row.update(generator_replay_notes=sum(n['alignment']=='verified_generator_replay' for n in audit['decisions']),
                   source_matched_notes=len(audit['source_assignments']),
                   source_unassigned_span_heads=len(audit['unassigned_span_heads']))
    except Exception as exc:
        traceback.print_exc();row.update(completed=False,error=str(exc))
    verify();row['seconds']=round(time.perf_counter()-start,2);rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
