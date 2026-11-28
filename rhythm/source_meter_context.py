"""Carry actual document meter into pages whose generator guessed a meter.

Only complete ordered PDF-page sequences starting at page1 are eligible.
Source symbols are re-read on every page. Same-length inferred replacements
never rewrite note/rest timing. Unrecognized/mid-page changes stop context
propagation. Absence of detected changes is an inference, not certification.
"""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_meter_numeric_words import detect
from xml_events import analyze
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate_sources(pages):
    """Bind caller-supplied page lists to completed runs of the same PDF."""
    documents=set();document_paths=set()
    for row in pages:
        case=Path(row['case']).resolve();manifest=json.loads((case.parent/'manifest.json').read_text())
        document=Path(manifest['source']);assert document.suffix.lower()=='.pdf','Document context requires a PDF source'
        assert sha(document)==manifest['sha256'],'Original document changed'
        records=[p for p in manifest['pages'] if p['page']==row['page'] and Path(p['directory']).resolve()==case]
        assert len(records)==1 and sha(case/'source.png')==records[0]['source_image_sha256'],'Page identity changed'
        documents.add(manifest['sha256']);document_paths.add(document)
    assert len(documents)==1,'Page list mixes different source documents'
    import fitz
    with fitz.open(next(iter(document_paths))) as doc:assert len(pages)==len(doc),'All original document pages are required'
    assert [p['page']for p in pages]==list(range(1,len(pages)+1)),'Page list must be complete and ordered'
    return {'document_sha256':next(iter(documents)),'page_count':len(pages),'source_page_identities_verified':True}
def match_start_token(token,starts):
    point=token.get('image_coordinates')
    if point is None:return None
    x,y=point
    for g in starts:
        center=(g['upper']['center'][1]+g['lower']['center'][1])/2
        if abs(x-g['x'])<2*g['unit']and abs(y-center)<3*g['unit']:
            return {'basis':'near_actual_start_signature','staff_indices':[g['staff_index']]}
    # A single model token can attend between two printed grand-staff
    # signatures. Both actual numerical words must agree at the same column.
    for a in starts:
        for b in starts:
            if {a['staff_index'],b['staff_index']}!={0,1}or(a['numerator'],a['denominator'])!=(b['numerator'],b['denominator']):continue
            unit=min(a['unit'],b['unit'])
            if abs(a['x']-b['x'])>=.3*unit or abs(x-(a['x']+b['x'])/2)>=2*unit:continue
            ay=(a['upper']['center'][1]+a['lower']['center'][1])/2;by=(b['upper']['center'][1]+b['lower']['center'][1])/2
            if min(ay,by)<=y<=max(ay,by):return {'basis':'two_independent_agreeing_printed_staff_signatures_at_same_column','staff_indices':[0,1],'numerator':a['numerator'],'denominator':a['denominator']}
    return None

def run(pages,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert [r['page'] for r in pages]==list(range(1,len(pages)+1)), 'Source context requires ordered contiguous pages starting at1'
    state=None;rows=[]
    for row in pages:
        case=Path(row['case']);candidate=Path(row['candidate']);page=row['page']
        source=case/'source.png';seg=json.loads((case/'segmentation.json').read_text());tokens=json.loads((case/'tokens.json').read_text())
        glyphs=detect(cv2.imread(str(source),0),seg);flat=[t for voice in tokens for t in voice]
        meter_tokens=[t for t in flat if t['rhythm'].startswith('timeSignature')]
        # Starting symbols must precede all actual note/rest locations on the
        # first system. A detected signature elsewhere blocks inheritance.
        top_staff=seg['staffs'][0];ys=[pt[1] for pt in top_staff['points'][0]['source_lines']]
        lower_staff=seg['staffs'][1] if len(seg['staffs'])>1 else top_staff
        bottom=max(pt[1] for pt in lower_staff['points'][0]['source_lines'])
        u=(ys[-1]-ys[0])/4
        music=[t['image_coordinates'][0] for t in flat if t.get('image_coordinates') and t['rhythm'].startswith(('note','rest')) and ys[0]-5*u<t['image_coordinates'][1]<bottom+5*u]
        first_x=min(music) if music else None
        accepted=glyphs['accepted'];starts=[g for g in accepted if g['staff_index']<2 and first_x is not None and g['x']<first_x]
        kinds={(g['numerator'],g['denominator']) for g in starts}
        others=[g for g in accepted if g not in starts]
        reasons=[];established=False;token_matches=[]
        if len(kinds)==1 and not others:
            # Every model time-signature token must also be located beside
            # one of the source-confirmed starting pairs. Unmatched tokens
            # may mark an unsupported change later in the page.
            token_matches=[match_start_token(t,starts)for t in meter_tokens]
            matched=all(v is not None for v in token_matches)
            if matched:
                n,d=next(iter(kinds));state={'numerator':n,'denominator':d,'established_page':page,'source_sha256':sha(source),'actual_glyphs':starts};established=True
            else:state=None;reasons.append('unmatched_model_meter_token')
        elif meter_tokens or accepted:
            state=None;reasons.append('unconfirmed_or_midpage_meter_change')
        # A strong isolated half may be a damaged/change signature; do not
        # interpret rejected pair detection as evidence of unchanged meter.
        suspicious=[r for r in glyphs['review'] if r['upper']['classification']['accepted'] or r['lower']['classification']['accepted'] or r.get('basis')=='actual_stacked_numeric_words_shape_and_five_line_geometry']
        if suspicious:state=None;reasons.append('partly_readable_meter_requires_review')
        root=ET.parse(candidate).getroot();before=analyze(candidate)[1];changes=[]
        if state:
            wanted=Fraction(state['numerator']*4,state['denominator'])
            for mi,m in enumerate(root.findall('part/measure'),1):
                # The first inferred meter and hidden restoration meters
                # after a free cadenza belong to this page's model context.
                for t in m.findall('attributes/time'):
                    if t.find('senza-misura') is not None:continue
                    try:current=Fraction(int(t.findtext('beats'))*4,int(t.findtext('beat-type')))
                    except (ValueError,TypeError):reasons.append('unsupported_xml_meter');continue
                    if current!=wanted:reasons.append('different_meter_length_requires_rhythm_reconstruction');continue
                    old=(int(t.findtext('beats')),int(t.findtext('beat-type')));new=(state['numerator'],state['denominator'])
                    if old==new:continue
                    # Existing explicit source signatures are not overwritten
                    # unless this page established the same actual glyphs.
                    if meter_tokens and not established:continue
                    t.find('beats').text=str(new[0]);t.find('beat-type').text=str(new[1])
                    changes.append({'measure':mi,'old':old,'new':new,'basis':'actual_document_start_meter_and_contiguous_pages_with_no_detected_change','inherited':not established})
        target=out/f'page-{page:02}.musicxml';assert not target.exists(),'Preserve existing results'
        ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
        assert before==analyze(target)[1],'Meter context must preserve every note/rest event'
        result={'page':page,'case':str(case),'input_candidate':str(candidate),'input_candidate_sha256':sha(candidate),'candidate':str(target.resolve()),'candidate_sha256':sha(target),
                'actual_source_sha256':sha(source),'glyphs':glyphs,'model_time_token_matches':token_matches,'context':copy.deepcopy(state),'changes':changes,'review':reasons,
                'note_rest_events_preserved':True,'absence_of_meter_change_certified':False,'automatic_publication_approved':False}
        rows.append(result);(out/f'page-{page:02}.audit.json').write_text(json.dumps(result,indent=2))
    result={'pages':rows,'source_context_inferred':True,'general_goal_complete':False}
    (out/'results.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--pages',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    pages=json.loads(a.pages.read_text());validate_sources(pages);r=run(pages,a.out)
    print(json.dumps([{'page':p['page'],'changes':p['changes'],'review':p['review']}for p in r['pages']],indent=2))
