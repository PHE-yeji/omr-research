"""Save original complete physical staff bars for independent transcription."""
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=ROOT/'round79/changed-source-bars-v1';out.mkdir(exist_ok=False)
frozen=[];records=[]
for page in load(ROOT/'round79/music-recovery-v1/results.json')['pages']:
    folder=f"{page['work']}/page-{page['page']:02}";audit=load(ROOT/'round79/music-recovery-v1'/folder/'audit.json')
    if not audit['insertions']:continue
    layout=load(ROOT/'round73/copisteria-first-v1'/folder/'layout.json')
    own=load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes']
    source=ROOT/'round72/pages'/folder/'source.png';image=Image.open(source).convert('RGB')
    for r in audit['insertions']:
        p=r['proposal'];si=p['owning_source_staff'];st=layout['staves'][si];u=p['unit']
        prev=next(n for n in own if n.get('proof')and n['proof'].get('source_staff_index')==si and n['part']==p['part']and n['measure']==p['measure'])
        bar=layout['syms'][prev['proof']['symbol_index']]['bar'];b=layout['syms'][st['bars'][bar]]['box']
        cropbox=[max(0,round(b[0]-u)),max(0,round(st['y0']-4*u)),min(image.width,round(b[2]+u)),min(image.height,round(st['y1']+5*u))]
        crop=image.crop(cropbox);file=out/f"{page['work']}-{page['page']:02}-p{p['part']}-m{p['measure']}.png";crop.save(file)
        records.append({'work':page['work'],'page':page['page'],'part':p['part'],'measure':p['measure'],'voice':p['voice'],'staff':p['staff'],'source_crop':str(file),'source_crop_box':cropbox,'source_sha256':sha(source)})
    frozen.extend([{'path':page['candidate'],'sha256':sha(Path(page['candidate']))},{'path':str(ROOT/'round79/music-recovery-v1'/folder/'audit.json'),'sha256':sha(ROOT/'round79/music-recovery-v1'/folder/'audit.json')}])
for f in sorted((ROOT/'round79').glob('*.py')):frozen.append({'path':str(f),'sha256':sha(f)})
(ROOT/'round79/frozen-before-complete-bar-transcription-v1.json').write_text(json.dumps(frozen,indent=2))
(out/'inventory.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
