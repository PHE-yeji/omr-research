"""Actual cached-score inference and preservation/regression checks.

Caches contain source pixels, masks and model outputs, not pitch answers.
The manual references are read by evaluation only after inference is finished.
"""
import argparse,collections,hashlib,json,sys,time
from pathlib import Path
from fractions import Fraction
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from beam_groups import consolidate
from beam_graph import detect
from source_cadenza import build,export_candidate
from xml_events import analyze


def schema():
    folder=ROOT.parent/'optimal-omr/models/musicxml-schema'
    class Resolver(etree.Resolver):
        def resolve(self,u,p,c):
            local=folder/u.split('/')[-1]
            if local.exists():return self.resolve_filename(str(local),c)
    parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
    return etree.XMLSchema(etree.parse(str(folder/'musicxml.xsd'),parser))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    out=args.out
    if out.exists() and any(out.iterdir()):raise ValueError('Use a new output folder')
    out.mkdir(parents=True,exist_ok=True)
    files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'accidental-cnn/glyph_reader.py',Path(__file__)]
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
    (out/'frozen.json').write_text(json.dumps(frozen,indent=2));valid=schema();rows=[]
    cases=[('arabesque',ROOT/'round9/arabesque-independent-test/baseline/page-01',ROOT/'round9/arabesque-independent-test/page-01',None),
           ('op27',ROOT/'round8/op27-independent-test/baseline/page-06',ROOT/'round8/op27-independent-test/page-06',None),
           ('nocturne',ROOT/'round7/nocturne-independent-test/baseline/page-03',ROOT/'round7/nocturne-independent-test/page-03',None),
           ('rhapsody-p2',ROOT/'round5/rhapsody-test/baseline/page-02',ROOT/'round5/rhapsody-test/page-02',ROOT/'round6/p2-raw-beams.json'),
           ('rhapsody-p5',ROOT/'round5/rhapsody-test/baseline/page-05',ROOT/'round5/rhapsody-test/page-05',ROOT/'round6/p5-raw-beams.json'),
           ('liebestraum-p2',ROOT.parent/'reuse-validation/runs/liebestraum3-p02',ROOT/'round6/regression-p2-run1/liebestraum3-p02',None),
           ('liebestraum-p5',ROOT.parent/'reuse-validation/runs/liebestraum3-p05',ROOT/'round6/regression-p5-run1/liebestraum3-p05',None)]
    for name,case,cached,rawpath in cases:
        started=time.perf_counter();folder=out/name;folder.mkdir()
        seg=json.loads((cached/'augmented-segmentation.json').read_text())
        raw=json.loads((ROOT/('round8/op27-independent-test/page-06/raw-beam-graph.json'if name=='op27'else 'round9/arabesque-independent-test/page-01/raw-beam-graph.json'if name=='arabesque'else 'round8/checks-run1/'+name+'/raw-beam-graph.json')).read_text())
        (folder/'raw-beam-graph.json').write_text(json.dumps(raw,indent=2))
        beams=consolidate(case/'source.png',raw)
        (folder/'beam-graph.json').write_text(json.dumps(beams,indent=2))
        graph=build(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,ROOT/'accidental-cnn/experiment3/model.pt',True)
        (folder/'source-events.json').write_text(json.dumps(graph,indent=2))
        candidate=folder/'candidate.musicxml';audit=export_candidate(graph,candidate);valid.assertValid(etree.parse(str(candidate)))
        _,before=analyze(case/'source.musicxml');stats,after=analyze(candidate)
        untouched=[]
        for stream in graph['preserved_staffs'].values():
            def select(events):return [e for e in events if e['measure_index']==stream['measure'] and e['staff']==stream['staff']]
            assert select(before)==select(after)
            untouched.append({'measure':stream['measure'],'staff':stream['staff'],'events':len(select(before)),
                              'exact_event_preservation':True,'source_accuracy_claimed':False})
        regressions=[]
        if name.startswith('liebestraum'):
            oldfolder=ROOT/'round5'/('runner-p2/liebestraum3-p02'if name.endswith('p2')else'runner-p5/liebestraum3-p05')
            _,old=analyze(oldfolder/'free-cadenza.candidate.musicxml')
            measures=[11,12]if name.endswith('p2')else[4]
            fields=['onset','duration','staff','rest','grace','chord','type','dots','step','alter','octave','actual_notes','normal_notes']
            for mi in measures:
                def content(events):return [{k:e[k]for k in fields}for e in events if e['measure_index']==mi]
                assert content(old)==content(after),(name,mi)
                regressions.append({'measure':mi,'prior_source_checked_events_preserved':True,'pitched_events':sum(not e['rest']for e in after if e['measure_index']==mi)})
        assert not stats['malformed']
        row={'case':name,'candidate':str(candidate),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
             'targets':graph['targets'],'source_beamed_heads':sum(len(a['heads'])for a in graph['attacks']),
             'untouched_staffs':untouched,'regression':regressions,
             'review_count':len(graph['review']),'xsd_valid':True,'new_work_full_pitch_or_rhythm_accuracy_certified':False,
             'automatic_publication_approved':False,'seconds':round(time.perf_counter()-started,2)}
        rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
        assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)


if __name__=='__main__':main()
