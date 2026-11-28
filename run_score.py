"""Experimental homr + image-evidence octave review for any local PDF/image.

Produces separate baseline, provisional candidate and conservatively published
MusicXML per page. Does not claim whole-score accuracy or merge page context.
"""
import argparse,hashlib,json,shutil,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent;RESEARCH=ROOT.parent
sys.path[:0]=[str(RESEARCH/'homr'),str(ROOT/'scripts')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    inputs=ap.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--pdf',type=Path);inputs.add_argument('--image',type=Path)
    ap.add_argument('--pages',help='PDF pages, e.g. 2,4-5; default: all pages')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    source=(args.pdf or args.image).resolve();out=args.out.resolve()
    if out.exists() and any(out.iterdir()):ap.error('Output directory must be empty; prior results are preserved.')
    out.mkdir(parents=True,exist_ok=True)
    if args.image and args.pages:ap.error('--pages applies only to PDF input')
    pages=[1];doc=None
    if args.pdf:
        import fitz
        doc=fitz.open(source)
        if args.pages:
            pages=[]
            for item in args.pages.split(','):
                endpoints=list(map(int,item.split('-')))
                if len(endpoints)==1:pages.append(endpoints[0])
                elif len(endpoints)==2:pages.extend(range(endpoints[0],endpoints[1]+1))
                else:ap.error('Invalid page selection')
            pages=sorted(set(pages))
        else:pages=list(range(1,len(doc)+1))
        if not pages or min(pages)<1 or max(pages)>len(doc):ap.error('PDF page selection is out of range')
    import torch
    torch.set_num_threads(4);torch.manual_seed(20261111)
    import onnxruntime as ort
    ort.preload_dlls()
    import cv2
    import homr.main as homr_main
    import homr.staff_parsing as parsing
    from homr.music_xml_generator import XmlGeneratorArguments
    from repair_octave import repair
    from atomic_octave import publish
    from lxml import etree
    schema_root=RESEARCH/'optimal-omr/models/musicxml-schema'
    class Resolver(etree.Resolver):
        def resolve(self,url,pubid,context):
            local=schema_root/url.split('/')[-1]
            if local.exists():return self.resolve_filename(str(local),context)
    parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
    schema=etree.XMLSchema(etree.parse(str(schema_root/'musicxml.xsd'),parser))
    captured=[];geometry=None
    cleanup=parsing._clean_up_voice
    def capture(symbols):
        result=cleanup(symbols)
        captured.append([{**{k:getattr(s,k) for k in ['rhythm','pitch','lift','articulation','slur','position']},
                          'image_coordinates':list(map(float,s.image_coordinates)) if s.image_coordinates is not None else None}
                         for s in result])
        return result
    parsing._clean_up_voice=capture
    single_detect=homr_main.detect_single_staffs
    def capture_geometry(image_path,config):
        nonlocal geometry
        single=single_detect(image_path,config)
        symbols=homr_main.predict_symbols(single.debug,single.predictions)
        geometry={'heads':[{'center':list(map(float,single.to_input_image(h.center))),
                            'size':list(map(float,h.size))} for h in symbols.noteheads],
                  'staffs':[{'points':[{'source_lines':[list(map(float,single.to_input_image((p.x,y)))) for y in p.y]}
                                      for p in staff.grid]} for staff in single.staffs]}
        return single
    homr_main.detect_single_staffs=capture_geometry
    cfg=homr_main.ProcessingConfig(False,False,False,False,-1,True,True,False,False)
    manifest={'source':str(source),'sha256':sha(source),'pages_selected':pages,
              'dpi':300 if args.pdf else None,'experimental':True,'reference_used_for_inference':False,
              'whole_score_accuracy_verified':False,'cross_page_context_supported':False,
              'digit_ablation_control':'Fixed small pinhole confusion in development; retain publication gate and source review.',
              'code':[{'path':str(p),'sha256':sha(p)} for p in sorted((ROOT/'scripts').glob('*.py'))]+[{'path':str(Path(__file__)),'sha256':sha(Path(__file__))}],
              'pages':[]}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    for page in pages:
        start=time.perf_counter();captured.clear();geometry=None
        directory=out/f'page-{page:02d}';directory.mkdir()
        image=directory/'source.png'
        if doc:doc[page-1].get_pixmap(dpi=300,colorspace=fitz.csGRAY).save(str(image))
        else:
            gray=cv2.imread(str(source),0)
            if gray is None:raise ValueError('Unable to decode source image')
            cv2.imwrite(str(image),gray)
        homr_main.process_image(str(image),cfg,XmlGeneratorArguments())
        (directory/'tokens.json').write_text(json.dumps(captured,indent=2))
        (directory/'segmentation.json').write_text(json.dumps(geometry,indent=2))
        candidate=directory/'candidate.musicxml';primary=directory/'source.musicxml'
        audit=repair(image,primary,directory/'tokens.json',geometry,candidate)
        published=directory/'published.musicxml'
        publication=publish(primary,candidate,audit,published)
        schema.assertValid(etree.parse(str(candidate)));schema.assertValid(etree.parse(str(published)))
        row={'page':page,'directory':str(directory),'source_image_sha256':sha(image),
             'candidate_changes':audit['modified_notes'],'published_changes':publication['published_modified_notes'],
             'status':publication['status'],'xsd_valid':True,'seconds':round(time.perf_counter()-start,2)}
        manifest['pages'].append(row);(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps(row),flush=True)
    if doc:doc.close()
if __name__=='__main__':main()
