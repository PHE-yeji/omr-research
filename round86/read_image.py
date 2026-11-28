"""Local image -> untouched first prediction -> source-gated whole-second fix.

This narrowly scoped native fix does not depend on the prior 28-page candidate
history. It is not the complete Chinese lyrics/cross-page/cadenza pipeline.
"""
import argparse
import dataclasses
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image',required=True,type=Path)
    ap.add_argument('--out',required=True,type=Path)
    a=ap.parse_args();source=a.image.resolve();out=a.out.resolve()
    if out.exists():raise ValueError('Output already exists; retain first predictions in a new directory')
    out.mkdir(parents=True)
    original=out/('original'+source.suffix);shutil.copyfile(source,original)
    from PIL import Image
    image=out/'source.png';im=Image.open(original);im.convert('RGB').save(image)
    assert Image.open(image).tobytes()==im.convert('RGB').tobytes()
    import torch
    torch.set_num_threads(4);torch.manual_seed(20261111)
    from copisteria import pipeline,read
    from copisteria.paths import EVIDENCE
    model=read.load_model(EVIDENCE,'cuda');owner=pipeline.read_revised;capture={}
    def captured(*args,**kwargs):
        rd=owner(*args,**kwargs);capture['layout']=dataclasses.asdict(rd.layout);return rd
    try:
        pipeline.read_revised=captured
        details=pipeline.run_page(image,model,out,device='cuda')
        torch.cuda.synchronize()
    finally:pipeline.read_revised=owner
    (out/'layout.json').write_text(json.dumps(capture['layout'],default=str,indent=2),encoding='utf-8')
    from native_whole_seconds import write_case
    result=write_case(out)
    candidate=out/'whole-seconds-candidate.musicxml';candidate.write_text(result.pop('candidate_xml'),encoding='utf-8')
    result.pop('baseline_xml')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    result.update(image=str(source),original_copy=str(original),original_sha256=sha(original),source_image=str(image),
                  source_image_sha256=sha(image),baseline=str(out/'source.musicxml'),baseline_sha256=sha(out/'source.musicxml'),
                  candidate=str(candidate),candidate_sha256=sha(candidate),pipeline_details=details,
                  existing_cohort_history_used=False,manual_transcription_used=False,
                  scope='source-gated whole-note-second attachment only',full_lyrics_and_general_goal_complete=False)
    (out/'whole-seconds-audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(out),extended_attachments=len(result['extended_attachments']),history_used=False),indent=2))

if __name__=='__main__':main()
