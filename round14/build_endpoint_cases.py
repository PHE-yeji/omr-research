"""Real source reconstruction using refined rails, no reference access."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_cadenza import build,export_candidate
from voice_serialization import canonicalize
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();args.out.mkdir(exist_ok=True)
valid=schema()
for page in [4,7,14]:
    p=json.loads((ROOT/'round14'/f'page-{page:02}-probe.json').read_text());case=Path(p['case']);cache=Path(p['cache']);start=time.perf_counter()
    ss=json.loads((cache/'augmented-segmentation.json').read_text());bb=json.loads((ROOT/'round14'/f'page-{page:02}-endpoint-beams.json').read_text())
    folder=args.out/f'page-{page:02}';folder.mkdir(exist_ok=True)
    g=build(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,ROOT/'accidental-cnn/experiment3/model.pt',True)
    (folder/'source-events.json').write_text(json.dumps(g,indent=2));export_candidate(g,folder/'candidate.musicxml');canonicalize(folder/'candidate.musicxml',folder/'candidate.musicxml')
    valid.assertValid(etree.parse(str(folder/'candidate.musicxml')))
    print(json.dumps({'page':page,'targets':g['targets'],'head_count':sum(len(a['heads'])for a in g['attacks']),'seconds':round(time.perf_counter()-start,2)}),flush=True)
