"""Experimental reusable whole-PDF source-supported OMR candidate entrypoint.

Keeps all first predictions and audit trails. The existing runner and models
are not modified. Whole-work accuracy and automatic publication are unapproved.
"""
import argparse,copy,hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT/'round9')]
from lxml import etree
from run_checks import schema
from source_complete_lane import plan as lane_plan
from source_complete_lane_export import apply as lane_apply
from source_stem_chord_clock import plan as chord_plan
from source_stem_chord_export import apply as chord_apply
from source_document_ties import plan as document_tie_plan
from source_document_ties_export import apply as document_tie_apply
from source_missing_body import plan as missing_body_plan
from source_missing_body_export import apply as missing_body_apply
from source_body_clock import plan as body_clock_plan
from source_body_clock_export import apply as body_clock_apply
from source_grace_chord_clock import plan as grace_chord_plan
from source_grace_chord_export import apply as grace_chord_apply
from source_multirole_clock import plan as multirole_plan
from source_multirole_export import apply as multirole_apply
from source_dotted_note_reflow import plan as dotted_reflow_plan
from source_dotted_note_export import apply as dotted_reflow_apply
from source_ordinary_staff_clock import plan as ordinary_staff_plan
from source_ordinary_staff_export import apply as ordinary_staff_apply
from source_joint_staff_clock import plan as joint_staff_plan
from source_joint_staff_export import apply as joint_staff_apply
from source_recovered_chord_clock import plan as recovered_chord_plan
from source_recovered_chord_export import apply as recovered_chord_apply
from source_owned_chord_pitch import plan as owned_chord_plan
from source_owned_chord_export import apply as owned_chord_apply
from source_complete_retained_pitch import plan as retained_chord_plan
from source_complete_retained_export import apply as retained_chord_apply
from source_verified_tie_order import plan as tie_order_plan,apply as tie_order_apply
from source_document_volta_export import run as document_volta_run
from source_meter_context import validate_sources,run as meter_run
from homr_xml_boundaries import apply as boundary_apply
from source_volta_close import detect as volta_plan,apply as volta_apply
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
OPTIONS=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock','--source-anchor-clock','--source-arpeggios','--source-closed-octaves','--source-numbered-clock','--source-physical-role-clock','--source-alternating-clock','--source-physical-staff','--source-shared-clock','--source-contested-role','--source-mixed-clock','--source-quantized-clock','--source-paired-clock','--source-counterstem-clock','--source-rest-clocks']
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.no_document_volta=False;a.no_document_ties=False;a.no_verified_tie_order=False;out=a.out.resolve()
    if out.exists()and any(out.iterdir()):ap.error('Use a new empty output directory')
    out.mkdir(parents=True,exist_ok=True);validator=schema();frozen=load(ROOT/'round68/assembly-stack-frozen-v1.json')
    def unchanged():assert all(sha(q['path'])==q['sha256']for q in frozen)
    unchanged();(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));baseline=load(ROOT/'round67/unseen-op48no1/first-inference/baseline/manifest.json');ordered=[];parts=[];record=None
    for page in range(1,7):
        folder=ROOT/'round68/op48-guarded-recovery-v1'if page==1 else ROOT/f'round68/op48-guarded-page-{page:02}-v1';m=load(folder/'manifest.json');rows=[q for q in m['pages']if q['page']==page];assert len(rows)==1
        if page!=1:assert m['page_phase_complete']and len(m['pages'])==1
        f=load(folder/'frozen-inputs.json');assert len(f)==(277 if page==1 else 278)and all(sha(q['path'])==q['sha256']for q in f)
        assert all({q['path']:q['sha256']for q in frozen}.get(q['path'])==q['sha256']for q in f)
        row=copy.deepcopy(rows[0]);assert sha(row['candidate'])==row['candidate_sha256'];assert Path(row['case']).resolve()==Path(baseline['pages'][page-1]['directory']).resolve();assert row['source_sha256']==baseline['pages'][page-1]['source_image_sha256'];validator.assertValid(etree.parse(row['candidate']))
        if record is None:record={k:v for k,v in m.items()if k!='pages'};record['pages']=[]
        record['pages'].append(row);ordered.append({'page':page,'case':row['case'],'candidate':row['candidate']});parts.append({'page':page,'page_manifest':str(folder/'manifest.json'),'candidate':row['candidate'],'candidate_sha256':row['candidate_sha256'],'input_entries':len(f)})
    record.update(independent_page_phases=parts,first_attempt_failed=True,recovery_after_first_run_failure=True,not_a_first_attempt_blind_success=True,reference_unread_during_all_recovery_phases=True);(out/'page-phase-assembly-inputs.json').write_text(json.dumps(parts,indent=2))
    record['source_document_identity']=validate_sources(ordered);meter=meter_run(ordered,out/'document-meter');finaldir=out/'final-pages';finaldir.mkdir()
    for row,meter_row,source in zip(record['pages'],meter['pages'],baseline['pages']):
        page=row['page'];case=Path(source['directory']);before=Path(meter_row['candidate']);boundary=finaldir/f'page-{page:02}-boundaries.musicxml';audit=boundary_apply(before,boundary,homr_forward_repeat_convention=True);closing=volta_plan(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',boundary,audit['measure_maps'][1]);(finaldir/f'page-{page:02}-volta-plan.json').write_text(json.dumps(closing,indent=2));target=finaldir/f'page-{page:02}.musicxml'
        if closing['proposals']:volta_apply(closing,boundary,case/'source.png',target)
        else:target.write_bytes(boundary.read_bytes())
        validator.assertValid(etree.parse(str(target)));row.update(candidate_before_document_context=row['candidate'],candidate=str(target),candidate_sha256=sha(target),xml_boundary_measure_map=audit['measure_maps'][1]);unchanged()
    record['source_supported_document_volta_changes']=[]
    if not a.no_document_volta:
        pages=[{k:r[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for r in record['pages']];closing=document_volta_run(pages,out/'document-volta');record['source_supported_document_volta_changes']=closing['audit']['changes']
        for row,closed in zip(record['pages'],closing['pages']):
            validator.assertValid(etree.parse(closed['candidate']));row.update(candidate_before_document_volta=row['candidate'],candidate=closed['candidate'],candidate_sha256=sha(closed['candidate']))
        unchanged()
    root=ET.parse(record['pages'][0]['candidate']).getroot();part=root.find('part');part[:]=[];index=0
    for row in record['pages']:
        for m in ET.parse(row['candidate']).findall('part/measure'):
            index+=1;n=copy.deepcopy(m);n.set('number',str(index));part.append(n)
    assembled=out/'before-document-ties.musicxml';ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);validator.assertValid(etree.parse(str(assembled)));final=out/'before-verified-tie-order.musicxml';tie_audit={'changes':[]}
    if not a.no_document_ties:
        pages=[{k:r[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for r in record['pages']];plan=document_tie_plan(pages,assembled);(out/'document-tie-plan.json').write_text(json.dumps(plan,indent=2));tie_audit=document_tie_apply(plan,assembled,final);(out/'document-tie-audit.json').write_text(json.dumps(tie_audit,indent=2))
    else:final.write_bytes(assembled.read_bytes())
    validator.assertValid(etree.parse(str(final)));before_order=final;final=out/'candidate.musicxml';order_audit={'changes':[]}
    if not a.no_verified_tie_order:
        order=tie_order_plan(before_order);(out/'verified-tie-order-plan.json').write_text(json.dumps(order,indent=2));order_audit=tie_order_apply(order,before_order,final);(out/'verified-tie-order-audit.json').write_text(json.dumps(order_audit,indent=2))
    else:final.write_bytes(before_order.read_bytes())
    record.update(candidate_before_verified_tie_order=str(before_order),source_verified_tie_order_changes=order_audit['changes'])
    validator.assertValid(etree.parse(str(final)));record.update(candidate_before_document_ties=str(assembled),candidate=str(final),candidate_sha256=sha(final),complete_pdf_pages=len(record['pages']),source_supported_document_tie_changes=tie_audit['changes'],whole_document_ties_reconstructed=bool(tie_audit['changes']),all_document_ties_certified=False,free_cadenza_fixed_performance_duration_claimed=False);unchanged();(out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps({'completed_pages':len(record['pages']),'candidate':str(final),'source_supported_document_tie_changes':len(tie_audit['changes']),'automatic_publication_approved':False}),flush=True)
if __name__=='__main__':main()
