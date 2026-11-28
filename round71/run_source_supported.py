"""Experimental reusable whole-PDF source-supported OMR candidate entrypoint.

Keeps all first predictions and audit trails. The existing runner and models
are not modified. Whole-work accuracy and automatic publication are unapproved.
"""
import argparse,copy,hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round70'),str(ROOT/'round69'),str(ROOT/'experimental'),str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT/'round9')]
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
from source_ordinary_ledger_pitch import plan as ledger_plan,apply as ledger_apply
from source_missing_grace_numbered import plan as grace_missing_plan,apply as grace_missing_apply
from source_document_volta_export import run as document_volta_run
from source_meter_context import validate_sources,run as meter_run
from homr_xml_boundaries import apply as boundary_apply
from source_volta_close import detect as volta_plan,apply as volta_apply
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
OPTIONS=['--measured-tuplets','--source-accidentals','--source-clock','--short-octaves','--local-source-rhythm','--long-source-beams','--source-ornaments','--source-backbone','--source-attack-clock','--source-beam-pitches','--source-stem-roles','--source-polyphonic-clock','--source-anchor-clock','--source-arpeggios','--source-closed-octaves','--source-numbered-clock','--source-physical-role-clock','--source-alternating-clock','--source-physical-staff','--source-shared-clock','--source-contested-role','--source-mixed-clock','--source-quantized-clock','--source-paired-clock','--source-counterstem-clock','--source-rest-clocks']
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--pdf',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--glyph-model',type=Path,default=ROOT/'accidental-cnn/experiment3/model.pt');ap.add_argument('--cached-baseline',type=Path,help='A complete immutable run_score baseline for this exact PDF; prefix inference was not rerun');ap.add_argument('--cached-stages',type=Path,help='Reuse only completed upstream pages with unchanged code, image, candidate and model hashes');ap.add_argument('--no-source-prefix',action='store_true');ap.add_argument('--no-lane-clock',action='store_true');ap.add_argument('--no-chord-clock',action='store_true');ap.add_argument('--no-document-ties',action='store_true');ap.add_argument('--no-missing-body',action='store_true');ap.add_argument('--no-body-clock',action='store_true');ap.add_argument('--no-grace-chord',action='store_true');ap.add_argument('--no-multirole-clock',action='store_true');ap.add_argument('--no-dotted-note-reflow',action='store_true');ap.add_argument('--no-ordinary-staff-clock',action='store_true');ap.add_argument('--no-joint-staff-clock',action='store_true');ap.add_argument('--no-document-volta',action='store_true');ap.add_argument('--no-recovered-chord',action='store_true');ap.add_argument('--no-pitch-preserving-reflow',action='store_true');ap.add_argument('--no-source-symbol-ownership',action='store_true');ap.add_argument('--no-retained-chord-union',action='store_true');ap.add_argument('--no-verified-tie-order',action='store_true');ap.add_argument('--no-filled-chord-recovery',action='store_true');ap.add_argument('--cached-masks',type=Path);ap.add_argument('--no-ledger-pitch',action='store_true');ap.add_argument('--no-missing-grace',action='store_true');ap.add_argument('--no-accidental-owner',action='store_true');a=ap.parse_args();out=a.out.resolve();pdf=a.pdf.resolve()
    if a.cached_stages:ap.error('Upstream stage cache can bypass the owner veto; reuse only baseline and masks.')
    if out.exists()and any(out.iterdir()):ap.error('Use a new empty output directory; earlier predictions are preserved.')
    out.mkdir(parents=True,exist_ok=True);validator=schema();previous=load(ROOT/'round45/stack-final-frozen.json')
    assert all(sha(r['path'])==r['sha256']for r in previous),'Underlying production stack differs from tested build'
    files={Path(r['path'])for r in load(ROOT/'round70/stack-frozen-v2.json')}|{ROOT/'round70/source_missing_grace_numbered.py'}|{Path(r['path'])for r in load(ROOT/'round69/stack-frozen-v1.json')}|{ROOT/'round69/source_complete_ledger_columns.py',ROOT/'round69/source_ordinary_ledger_pitch.py'}|{Path(r['path'])for r in previous}|set((ROOT/'experimental').glob('*.py'))|{ROOT/'run_source_supported.py',Path(__file__).resolve(),ROOT/'round68/run_free_cadenza_lazy.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'}|{Path(r['path'])for r in load(ROOT/'round70/stack-final-frozen-v3.json')}|{ROOT/'round71/source_accidental_owner.py',ROOT/'round71/run_free_cadenza_owned.py'};frozen=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    def unchanged():assert all(sha(r['path'])==r['sha256']for r in frozen),'Code/model/font input changed during run'
    record={'source_accidental_owner_veto_enabled':not a.no_accidental_owner,'experimental':True,'automatic_publication_approved':False,'reference_used_for_inference':False,'whole_score_accuracy_certified':False,'general_goal_complete':False,'source_pdf':str(pdf),'source_sha256':sha(pdf),'source_prefix_enabled':not a.no_source_prefix,'source_lane_clock_enabled':not a.no_lane_clock,'source_stem_chord_enabled':not a.no_chord_clock,'source_supported_document_ties_enabled':not a.no_document_ties,'source_missing_body_enabled':not a.no_missing_body,'source_body_clock_enabled':not a.no_body_clock,'source_grace_chord_enabled':not a.no_grace_chord,'source_multirole_clock_enabled':not a.no_multirole_clock,'source_dotted_note_reflow_enabled':not a.no_dotted_note_reflow,'source_ordinary_staff_clock_enabled':not a.no_ordinary_staff_clock,'source_joint_staff_clock_enabled':not a.no_joint_staff_clock,'source_document_volta_enabled':not a.no_document_volta,'source_recovered_chord_enabled':not a.no_recovered_chord,'source_pitch_preserving_reflow_enabled':not a.no_pitch_preserving_reflow,'source_symbol_ownership_enabled':not a.no_source_symbol_ownership,'source_retained_chord_union_enabled':not a.no_retained_chord_union,'source_verified_tie_order_enabled':not a.no_verified_tie_order,'recovery_after_first_run_failure':True,'source_missing_grace_enabled':not a.no_missing_grace,'source_ordinary_ledger_pitch_enabled':not a.no_ledger_pitch,'source_ordinary_ledger_pitch_experimental':True,'filled_cluster_guard_recovery_enabled':not a.no_filled_chord_recovery,'cached_baseline':a.cached_baseline is not None,'prefix_reinferred':a.cached_baseline is None and not a.no_source_prefix,'pages':[]}
    (out/'manifest.json').write_text(json.dumps(record,indent=2))
    if a.cached_baseline:baseline_dir=a.cached_baseline.resolve()
    else:
        baseline_dir=out/'baseline';runner=ROOT/'run_score.py'if a.no_source_prefix else ROOT/'experimental/baseline_with_source_prefix.py';cmd=[sys.executable,str(runner),'--pdf',str(pdf),'--out',str(baseline_dir)];(out/'baseline-command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True)
    baseline=load(baseline_dir/'manifest.json');assert Path(baseline['source']).resolve()==pdf and baseline['sha256']==sha(pdf);ordered=[]
    for source in baseline['pages']:
        unchanged();page=source['page'];case=Path(source['directory']);assert sha(case/'source.png')==source['source_image_sha256'];folder=out/f'page-{page:02}';cached=a.cached_stages/f'page-{page:02}'if a.cached_stages else None;reuse=False
        if cached is not None and(cached/'manifest.json').exists():
            old_manifest=load(cached/'manifest.json');reuse=len(old_manifest['pages'])==1
            if reuse:
                old_row=old_manifest['pages'][0];assert Path(old_row['case']).resolve()==case.resolve()and old_row['source_sha256']==source['source_image_sha256'];assert sha(old_row['candidate'])==old_row['candidate_sha256'];assert all(sha(r['path'])==r['sha256']for r in old_manifest['code']);old_command=load(a.cached_stages/f'page-{page:02}-command.json');assert old_command[:old_command.index('--out')]==[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--glyph-model',str(a.glyph_model.resolve()),*OPTIONS];original_graph=load(Path(old_row['candidate']).parent/'source-events.json');groups={}
                for event in original_graph['extra_events']:
                    if event['kind']=='preserved_note':groups.setdefault((event['token']['measure'],event['token']['staff'],event['source_chord_group']),[]).append(event)
                assert all(ET.fromstring(min(group,key=lambda e:e['source_note_order'])['node_xml']).find('chord')is None for group in groups.values()),'Cannot reuse original stage whose initial export would activate recovery'
                folder.mkdir();page_manifest=old_manifest
        if not reuse:
            cmd=[sys.executable,str(ROOT/('round68/run_free_cadenza_lazy.py' if a.no_accidental_owner else 'round71/run_free_cadenza_owned.py')),'--case',str(case),'--glyph-model',str(a.glyph_model.resolve()),*OPTIONS,'--out',str(folder)];cmd+=['--no-filled-chord-recovery']if a.no_filled_chord_recovery else[];cmd+=['--masks',str(a.cached_masks/f'page-{page:02}'/case.name/'masks')]if a.cached_masks and(a.cached_masks/f'page-{page:02}'/case.name/'masks/mapping.json').exists()else[];(out/f'page-{page:02}-command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True);page_manifest=load(folder/'manifest.json')
        assert len(page_manifest['pages'])==1;row=copy.deepcopy(page_manifest['pages'][0]);row['upstream_stage_reused_with_hash_checks']=reuse;candidate=Path(row['candidate']);stage=candidate.parent
        if not a.no_lane_clock:
            plan=lane_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',load(stage/'augmented-segmentation.json'),load(stage/'beam-graph.json')['unit'],candidate);(folder/'complete-lane-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'complete-lane.musicxml';audit=lane_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'complete-lane-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_complete_lane=str(candidate),candidate=str(target),source_complete_lane_changes=audit['changes']);candidate=target
        if not a.no_chord_clock:
            plan=chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',load(stage/'augmented-segmentation.json'),load(stage/'beam-graph.json')['unit'],candidate);(folder/'stem-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'stem-chord.musicxml';audit=chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'stem-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_stem_chord=str(candidate),candidate=str(target),source_stem_chord_changes=audit['changes']);candidate=target
        if not a.no_missing_body:
            plan=missing_body_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'missing-body-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'missing-body.musicxml';audit=missing_body_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'missing-body-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_missing_body=str(candidate),candidate=str(target),source_missing_body_changes=audit['changes']);candidate=target
        if not a.no_body_clock:
            plan=body_clock_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'body-clock-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'body-clock.musicxml';audit=body_clock_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'body-clock-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_body_clock=str(candidate),candidate=str(target),source_body_clock_changes=audit['changes']);candidate=target
        if not a.no_grace_chord:
            plan=grace_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'grace-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'grace-chord.musicxml';audit=grace_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'grace-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_grace_chord=str(candidate),candidate=str(target),source_grace_chord_changes=audit['changes']);candidate=target
        if not a.no_multirole_clock:
            plan=multirole_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'multirole-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'multirole.musicxml';audit=multirole_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'multirole-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_multirole_clock=str(candidate),candidate=str(target),source_multirole_changes=audit['changes']);candidate=target
        if not a.no_dotted_note_reflow:
            plan=dotted_reflow_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'dotted-reflow-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'dotted-reflow.musicxml';audit=dotted_reflow_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'dotted-reflow-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_dotted_note_reflow=str(candidate),candidate=str(target),source_dotted_note_reflow_changes=audit['changes']);candidate=target
        if not a.no_ordinary_staff_clock:
            plan=ordinary_staff_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'ordinary-staff-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'ordinary-staff.musicxml';audit=ordinary_staff_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'ordinary-staff-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_ordinary_staff_clock=str(candidate),candidate=str(target),source_ordinary_staff_changes=audit['changes']);candidate=target
        if not a.no_joint_staff_clock:
            plan=joint_staff_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'joint-staff-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'joint-staff.musicxml';audit=joint_staff_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'joint-staff-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_joint_staff_clock=str(candidate),candidate=str(target),source_joint_staff_changes=audit['changes']);candidate=target
        if not a.no_recovered_chord:
            plan=recovered_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate,permit_pitch_preserving_reflow=not a.no_pitch_preserving_reflow);(folder/'recovered-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'recovered-chord.musicxml';audit=recovered_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'recovered-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_recovered_chord=str(candidate),candidate=str(target),source_recovered_chord_changes=audit['changes']);candidate=target
        if not a.no_source_symbol_ownership:
            plan=owned_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'symbol-owned-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'symbol-owned-chord.musicxml';audit=owned_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'symbol-owned-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_symbol_owned_chord=str(candidate),candidate=str(target),source_symbol_owned_chord_changes=audit['changes']);candidate=target
        if not a.no_retained_chord_union:
            plan=retained_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'retained-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'retained-chord.musicxml';audit=retained_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'retained-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_retained_chord=str(candidate),candidate=str(target),source_retained_chord_changes=audit['changes']);candidate=target
        if not a.no_ledger_pitch:
            ledger=ledger_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'ordinary-ledger-plan.json').write_text(json.dumps(ledger,indent=2));target=folder/'ordinary-ledger.musicxml';audit=ledger_apply(ledger,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'ordinary-ledger-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_ordinary_ledger=str(candidate),candidate=str(target),source_ordinary_ledger_changes=audit['changes']);candidate=target
        if not a.no_missing_grace:
            gp=grace_missing_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'missing-grace-plan.json').write_text(json.dumps(gp,indent=2));target=folder/'missing-grace.musicxml';audit=grace_missing_apply(gp,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'missing-grace-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_missing_grace=str(candidate),candidate=str(target),source_missing_grace_changes=audit['changes']);candidate=target
        row.update(page=page,candidate_sha256=sha(candidate));record['pages'].append(row);ordered.append({'page':page,'case':str(case),'candidate':str(candidate)});(out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps({'page':page,'complete_lane_changes':row.get('source_complete_lane_changes',[]),'stem_chord_changes':row.get('source_stem_chord_changes',[]),'missing_body_changes':row.get('source_missing_body_changes',[]),'body_clock_changes':row.get('source_body_clock_changes',[]),'grace_chord_changes':row.get('source_grace_chord_changes',[]),'multirole_changes':row.get('source_multirole_changes',[]),'dotted_note_reflow_changes':row.get('source_dotted_note_reflow_changes',[]),'ordinary_staff_changes':row.get('source_ordinary_staff_changes',[]),'joint_staff_changes':row.get('source_joint_staff_changes',[]),'recovered_chord_changes':row.get('source_recovered_chord_changes',[]),'symbol_owned_chord_changes':row.get('source_symbol_owned_chord_changes',[]),'retained_chord_changes':row.get('source_retained_chord_changes',[]),'candidate':str(candidate)}),flush=True)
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
