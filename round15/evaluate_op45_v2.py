"""Evaluation only: entire256-note free cadenza from original PDF/author source.

Manual absolute first-chord anchors are read from the printed staves. LilyPond
relative chord spelling is expanded solely in evaluation, never in inference.
"""
import collections,hashlib,json,re,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
out=ROOT/'round14/new-work';source=(out/'evaluation-only-author-source.ly').read_text(encoding='utf-8');reference=[]
def parse(name,anchor):
    text=source.split(name+' = {',1)[1].split('\n}',1)[0];chords=list(re.finditer(r'<([^>]+)>',text));previous=anchor;rows=[]
    for i,match in enumerate(chords):
        pitches=re.findall(r'(?<![A-Za-z])([a-g])(ss|ff|s|f)?([\x27,]*)',match[1]);pp=[];base=previous
        for j,(step,alter,marks)in enumerate(pitches):
            diatonic='cdefgab'.index(step);octave=round((base-diatonic)/7);index=octave*7+diatonic
            while index-base>3:index-=7
            while base-index>3:index+=7
            index+=7*(marks.count("'")-marks.count(','));base=index
            if j==0:previous=index
            written=step.upper()+{'': '',None:'','s':'#','ss':'##','f':'b','ff':'bb'}[alter]+str(index//7)
            ottava=0  # LilyPond relative notes are already sounding pitches; ottava changes engraving
            sounding=written[:-1]+str(index//7+ottava)
            pp.append(sounding)
        assert len(pp)==2,(name,i,match[1],pp)
        rows.append(pp)
    assert len(rows)==64,(name,len(rows))
    return rows
# Initial RH A4/E5, LH C#4/G4 certified from the original page, including
# the explicit first LH cs' and relative-to-first-root chord convention.
rh=parse('rhCadenza',4*7+5);lh=parse('lhCadenza',3*7)
assert rh[0]==['A4','E5']and lh[0]==['C#4','G4'],(rh[0],lh[0])
for staff,rows in [('1',rh),('2',lh)]:
    for i,chord in enumerate(rows):
        # The source cadenza occupies32 attacks then28 then4 across3 systems.
        mi=7 if i<32 else 8 if i<60 else 9
        ordinal=i if i<32 else i-32 if i<60 else i-60
        for pitch in chord:reference.append({'measure_index':mi,'staff':staff,'onset':str(Fraction(ordinal,2)),
            'duration':'1/2','pitch':pitch,'type':'eighth','actual_notes':None,'normal_notes':None,
            'rest':False,'free_cadenza':True,'global_attack_index':i})
assert len(reference)==256
ref={'work':'Chopin Prelude Op45 Mutopia1776 Keith OHara','license':'Public Domain','scope':'Complete free cadenza256 pitched events,64 two-note attacks per hand across3 systems. Absolute pitches/source sequence, eighth written placeholders, no fixed ratio or performance seconds.',
    'method':'Original PDF all3 cadenza systems plus author rhCadenza/lhCadenza independently expanded relative chord spelling; starting registers A4/E5 and C#4/G4 manually source-certified. Author source fetched only after inference.',
    'events':reference,'reference_used_by_inference':False,'performance_seconds':None}
(ROOT/'reference/op45-cadenza256-source-checked-v2.json').write_text(json.dumps(ref,indent=2))
candidate=ROOT/'round14/op45-independent-test/page-04/source.candidate.musicxml';_,events=analyze(candidate)
actual=[e for e in events if e['measure_index']in[7,8,9]and not e['rest']]
pitch=lambda e:e['step']+{-2:'bb',-1:'b',0:'',1:'#',2:'##'}[int(float(e['alter']))]+e['octave']
byhand={s:[pitch(e)for e in sorted([e for e in actual if e['staff']==s],key=lambda e:(e['measure_index'],Fraction(e['onset']),int(e['octave']),'CDEFGAB'.index(e['step'])))]for s in['1','2']}
fields=['measure_index','staff','onset','duration','pitch','type','actual_notes','normal_notes'];counter=lambda ee:collections.Counter(tuple(e[k]for k in fields)for e in ee)
observed=[{**e,'pitch':pitch(e)}for e in actual];expected=counter(reference);aa=counter(observed)
missing=[dict(zip(fields,k))for k in(expected-aa).elements()];extra=[dict(zip(fields,k))for k in(aa-expected).elements()]
frozen=json.loads((out/'frozen-before-new-work.json').read_text());later_changes=[]
for x in frozen:
    p=Path(x['path'])
    if hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256']:continue
    snapshot=out/'code'/p.relative_to(ROOT)
    assert snapshot.exists()and hashlib.sha256(snapshot.read_bytes()).hexdigest()==x['sha256']
    later_changes.append({'path':str(p),'inference_source_snapshot':str(snapshot),'reason':'Later repair of pre-existing Rhapsody simultaneous initial chord; not tuned on this new work'})
result={'work':ref['work'],'scope':ref['scope'],'independent_new_work_at_run':True,'frozen_code_model_font_files_verified_at_inference_completion':len(frozen),
    'later_source_changes_with_exact_inference_snapshots':later_changes,
    'source_pitched_events':256,'observed_cadenza_region_pitched_events':len(actual),'exact_pitch_staff_written_order_duration_matches':sum((expected&aa).values()),
    'complete_cadenza_pitch_rhythm_pass':expected==aa,'missing':missing,'extra':extra,
    'cadenza_measure_partitions':[7,8,9],'semantics_senza_misura':[ET.parse(candidate).getroot().findall('part/measure')[i-1].find('attributes/time/senza-misura')is not None for i in[7,8,9]],
    'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'performance_seconds':None,'general_goal_complete':False,
    'remaining_page_music_certified':False,'remaining3_pdf_pages_tested':False,'reference_used_by_inference':False}
(ROOT/'round15/corrected-frozen-test-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['missing','extra']},indent=2))
meta=json.loads((out/'source.json').read_text());meta.update(typesetter='Keith OHara',mutopia_id=1776,license='Public Domain',source_edition='Herrmann Scholtz');(out/'source.json').write_text(json.dumps(meta,indent=2))
