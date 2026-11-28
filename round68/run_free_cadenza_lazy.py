"""Experimental reusable PDF/cached-case -> source-graph cadenza candidate.

Produces a separate candidate, preserving the baseline and conservative octave
publication. It does not automatically approve free-time semantics or pitches.
"""
import argparse,hashlib,json,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round68'),str(ROOT/'experimental'),str(ROOT/'scripts'),str(ROOT/'rhythm')]
from split_touching_heads import augment
from beam_graph import detect
from beam_groups import consolidate
from source_cadenza import build,export_candidate
from lxml import etree

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    inputs=ap.add_mutually_exclusive_group(required=True);inputs.add_argument('--case',type=Path);inputs.add_argument('--pdf',type=Path)
    ap.add_argument('--pages');ap.add_argument('--masks',type=Path,help='Existing same-image segmentation pixels (case input only)')
    ap.add_argument('--glyph-model',type=Path,help='Experimental actual-scan accidental classifier; candidates still require review')
    ap.add_argument('--measured-tuplets',action='store_true',help='Also reconstruct complete measured voices supported by actual printed digits, companion beams and meter')
    ap.add_argument('--source-accidentals',action='store_true',help='Check ordinary-note accidentals with actual glyph shapes and the scan classifier; requires --glyph-model')
    ap.add_argument('--source-clock',action='store_true',help='Repair supported logical-voice handoffs across physical staves, preserving pitches and durations')
    ap.add_argument('--short-octaves',action='store_true',help='Read actual closed short octave brackets over complete single attacks')
    ap.add_argument('--local-source-rhythm',action='store_true',help='Repair source-supported partial triplets and shared two-stem noteheads; canonicalize voice streams afterward')
    ap.add_argument('--long-source-beams',action='store_true',help='Validate endpoints of dense long rails and recover actual cross-staff stems beyond15 staff spaces')
    ap.add_argument('--source-meter',action='store_true',help='Infer cross-page numeric meter context from actual PDF source glyphs; requires all PDF pages, preserves note timing and marks inference reviewable')
    ap.add_argument('--source-ornaments',action='store_true',help='Experimental: recover actual masked head cores and represent supported unnumbered small-note groups as editorial grace groups with no fixed tuplet/performance duration')
    ap.add_argument('--source-backbone',action='store_true',help='Experimental: infer measured dense groups only between independently established source time columns; requires --glyph-model')
    ap.add_argument('--source-attack-clock',action='store_true',help='Experimental: recover merged chord heads and schedule complete printed beam/flag streams including chord tuplets; requires --glyph-model')
    ap.add_argument('--source-beam-pitches',action='store_true',help='Experimental: correct complete-beam source pitches and provably empty in-staff accidental slots; requires --glyph-model')
    ap.add_argument('--source-stem-roles',action='store_true',help='Experimental: recover a separate held quarter role when a disconnected opposite-stem head contaminated beam sampling')
    ap.add_argument('--source-polyphonic-clock',action='store_true',help='Experimental: schedule fully source-proved polyphonic voices with printed tuplets, real rests and small ornaments')
    ap.add_argument('--source-anchor-clock',action='store_true',help='Experimental: recover omitted heads and mixed beam/rest values between independently complete source accompaniment columns; requires --glyph-model')
    ap.add_argument('--source-arpeggios',action='store_true',help='Experimental: annotate every member of a source-proved arpeggiated chord; writes no numeric performance delays')
    ap.add_argument('--source-closed-octaves',action='store_true',help='Experimental: transfer complete source-proved closed octave spans atomically into the final candidate')
    ap.add_argument('--source-numbered-clock',action='store_true',help='Experimental: reread complete single-voice staff streams and prove printed tuplet intervals from an independent source accompaniment')
    ap.add_argument('--source-physical-role-clock',action='store_true',help='Experimental: reconstruct complete measured source roles with independent held notes, printed tuplets and guarded missing/duplicate model notes; requires --glyph-model')
    ap.add_argument('--xml-boundaries',action='store_true',help='Experimental: repair zero-event homr boundary containers and the known homr forward-repeat convention after all note reconstruction; preserves every musical event')
    ap.add_argument('--source-alternating-clock',action='store_true',help='Experimental: complete source-proved straight cross-staff paired-beam clock with independent held/rest roles; preserves pitches, note inventory and written values')
    ap.add_argument('--source-physical-staff',action='store_true',help='Experimental: repair only uniquely proved alternate physical staff using actual local clefs, pitch lattice, written values and an owned rail partner; changes no pitch or timing')
    ap.add_argument('--source-shared-clock',action='store_true',help='Experimental: restore a source-proved shared-head fast role only with opposite actual stems and three independently complete source clocks')
    ap.add_argument('--source-volta-close',action='store_true',help='Experimental: restore a missing open volta endpoint proved by actual numeral, line, hook, grand-staff endpoint and later music; requires --xml-boundaries')
    ap.add_argument('--source-contested-role',action='store_true',help='Experimental: remove only a uniquely source-proved surplus prediction that stole a genuine note head, with complete independent source clocks and no other event changes')
    ap.add_argument('--source-mixed-clock',action='store_true',help='Experimental: separate source-proved hollow/filled bodies and reconstruct complete independent mixed-value streams with guarded added/surplus roles')
    ap.add_argument('--source-quantized-clock',action='store_true',help='Experimental: resolve only half-pixel stem boundaries and reconstruct complete source clocks, dropping unpitched-token rests only with independent blank-source proof')
    ap.add_argument('--source-paired-clock',action='store_true',help='Experimental: bind two existing notes to two source-proved stem roles and preserve timed source clefs under complete independent clocks')
    ap.add_argument('--source-counterstem-clock',action='store_true',help='Experimental: reconstruct unique complete counterstem clocks with physical key, accidental exclusion, timed small clefs and mixed beam hooks')
    ap.add_argument('--source-rest-clocks',action='store_true',help='Experimental: bind actual undotted rest glyphs and rebuild complete source clocks; omit model rests only after positive-symbol ownership and actual blank-source proof')
    ap.add_argument('--no-filled-chord-recovery',action='store_true')
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    out=args.out.resolve()
    if args.source_accidentals and not args.glyph_model:ap.error('--source-accidentals requires --glyph-model')
    if args.source_backbone and not args.glyph_model:ap.error('--source-backbone requires --glyph-model')
    if args.source_attack_clock and not args.glyph_model:ap.error('--source-attack-clock requires --glyph-model')
    if args.source_beam_pitches and not args.glyph_model:ap.error('--source-beam-pitches requires --glyph-model')
    if args.source_anchor_clock and not args.glyph_model:ap.error('--source-anchor-clock requires --glyph-model')
    if args.source_physical_role_clock and not args.glyph_model:ap.error('--source-physical-role-clock requires --glyph-model')
    if args.source_meter and (not args.pdf or args.pages):ap.error('--source-meter requires a complete --pdf with no --pages selection')
    if args.source_volta_close and not args.xml_boundaries:ap.error('--source-volta-close requires --xml-boundaries for explicit source measure mapping')
    if out.exists() and any(out.iterdir()):ap.error('Use an empty output directory; earlier results are preserved.')
    out.mkdir(exist_ok=True,parents=True)
    if args.case and args.pages:ap.error('--pages requires --pdf')
    if args.pdf and args.masks:ap.error('--masks applies only to a single --case')
    frozen=[{'path':str(p),'sha256':sha(p)} for p in sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))+[Path(__file__)]]
    frozen.extend({'path':str(p),'sha256':sha(p)}for p in [ROOT/'run_free_cadenza.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'])
    if args.glyph_model:
        frozen.extend({'path':str(p),'sha256':sha(p)}for p in [args.glyph_model.resolve(),ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py'])
    if args.source_rest_clocks:
        frozen.extend({'path':str(p),'sha256':sha(p)}for p in [ROOT/'accidental-cnn/fonts'/name for name in ['MScore.otf','MScore-LICENSE.txt','MScore-README.md','MScore-SOURCE.json']])
    manifest={'experimental':True,'automatic_publication_approved':False,'performance_seconds':None,
              'measured_tuplets_enabled':args.measured_tuplets,
              'ordinary_source_accidentals_enabled':args.source_accidentals,
              'source_clock_enabled':args.source_clock,
              'short_source_octaves_enabled':args.short_octaves,
              'local_source_rhythm_enabled':args.local_source_rhythm,
              'long_source_beams_enabled':args.long_source_beams,
              'source_document_meter_enabled':args.source_meter,
              'editorial_source_ornaments_enabled':args.source_ornaments,
              'source_measured_backbone_enabled':args.source_backbone,
              'source_chord_attack_clock_enabled':args.source_attack_clock,
              'source_beam_pitch_checks_enabled':args.source_beam_pitches,
              'source_independent_stem_roles_enabled':args.source_stem_roles,
              'source_polyphonic_clock_enabled':args.source_polyphonic_clock,
              'source_anchor_clock_enabled':args.source_anchor_clock,
              'source_arpeggio_notation_enabled':args.source_arpeggios,
              'source_closed_octave_transfer_enabled':args.source_closed_octaves,
              'source_numbered_clock_enabled':args.source_numbered_clock,
              'source_physical_role_clock_enabled':args.source_physical_role_clock,
              'homr_xml_boundaries_enabled':args.xml_boundaries,
              'source_alternating_clock_enabled':args.source_alternating_clock,
              'source_physical_staff_enabled':args.source_physical_staff,
              'source_shared_clock_enabled':args.source_shared_clock,
              'source_volta_close_enabled':args.source_volta_close,
              'source_contested_role_enabled':args.source_contested_role,
              'source_mixed_clock_enabled':args.source_mixed_clock,
              'source_quantized_clock_enabled':args.source_quantized_clock,
              'source_paired_clock_enabled':args.source_paired_clock,
              'source_counterstem_clock_enabled':args.source_counterstem_clock,
              'source_rest_clocks_enabled':args.source_rest_clocks,
              'filled_cluster_guard_recovery_enabled':not args.no_filled_chord_recovery,
              'reference_used_for_inference':False,'code':frozen,'pages':[]}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    if args.pdf:
        command=[sys.executable,str(ROOT/'run_score.py'),'--pdf',str(args.pdf),'--out',str(out/'baseline')]
        if args.pages:command+=['--pages',args.pages]
        subprocess.run(command,check=True)
        baseline=json.loads((out/'baseline/manifest.json').read_text());cases=[Path(e['directory']) for e in baseline['pages']]
    else:cases=[args.case.resolve()]
    schema_root=ROOT.parent/'optimal-omr/models/musicxml-schema'
    class Resolver(etree.Resolver):
        def resolve(self,u,p,c):
            local=schema_root/u.split('/')[-1]
            if local.exists():return self.resolve_filename(str(local),c)
    parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
    schema=etree.XMLSchema(etree.parse(str(schema_root/'musicxml.xsd'),parser))
    for case in cases:
        started=time.perf_counter();folder=out/case.name;folder.mkdir(exist_ok=True)
        mask_dir=args.masks.resolve() if args.masks else folder/'masks'
        if not (mask_dir/'mapping.json').exists():
            subprocess.run([sys.executable,str(ROOT/'rhythm/capture_masks.py'),str(case/'source.png'),'--out',str(mask_dir)],check=True)
        mapping=json.loads((mask_dir/'mapping.json').read_text())
        recorded=mapping.get('source_sha256')
        if recorded is None:
            original=Path(mapping['source'])
            if not original.exists():raise ValueError('Legacy masks lack input hash and original image is unavailable')
            recorded=sha(original)
        assert recorded==sha(case/'source.png'),'Masks belong to another source image'
        seg=augment(case/'source.png',json.loads((case/'segmentation.json').read_text()),mask_dir)
        if args.source_ornaments:
            from mask_head_cores import augment as recover_mask_cores
            (folder/'segmentation-before-core-recovery.json').write_text(json.dumps(seg,indent=2))
            seg=recover_mask_cores(case/'source.png',seg,mask_dir)
        (folder/'augmented-segmentation.json').write_text(json.dumps(seg,indent=2))
        raw_beams=detect(case/'source.png',seg);(folder/'raw-beam-graph.json').write_text(json.dumps(raw_beams,indent=2))
        if args.long_source_beams:
            from beam_endpoints import recover_long_stems
            raw_beams=recover_long_stems(case/'source.png',raw_beams,seg)
            (folder/'endpoint-refined-raw-beam-graph.json').write_text(json.dumps(raw_beams,indent=2))
        beams=consolidate(case/'source.png',raw_beams);(folder/'beam-graph.json').write_text(json.dumps(beams,indent=2))
        graph=build(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,args.glyph_model,args.measured_tuplets)
        (folder/'source-events.json').write_text(json.dumps(graph,indent=2))
        candidate=folder/('source.candidate.musicxml'if args.measured_tuplets or args.source_accidentals or args.source_clock or args.short_octaves or args.local_source_rhythm or args.long_source_beams or args.source_backbone or args.source_attack_clock or args.source_beam_pitches else'free-cadenza.candidate.musicxml')
        try:audit=export_candidate(graph,candidate)
        except ValueError as failure:
            if args.no_filled_chord_recovery or str(failure)!='Preserved chord root is missing; candidate requires review':raise
            import collections,xml.etree.ElementTree as ET,cv2
            from source_filled_chord_clusters import augment as recover_filled
            from source_cluster_beams import recover as recover_rails
            groups=collections.defaultdict(list)
            for event in graph['extra_events']:
                if event['kind']=='preserved_note':groups[event['token']['measure'],event['token']['staff'],event['source_chord_group']].append(event)
            orphan_groups=[sorted(group,key=lambda e:e['source_note_order'])for group in groups.values()if ET.fromstring(min(group,key=lambda e:e['source_note_order'])['node_xml']).find('chord')is not None]
            affected={e['token']['staff_index']for group in orphan_groups for e in group}
            if not affected:raise
            (folder/'failed-before-filled-recovery-source-events.json').write_text(json.dumps(graph,indent=2));(folder/'segmentation-before-filled-recovery.json').write_text(json.dumps(seg,indent=2))
            evidence={'initial_export_failure':str(failure),'activation_staff_indices':sorted(affected),'orphan_note_orders':[[e['source_note_order']for e in group]for group in orphan_groups],'reference_used':False}
            gray=cv2.imread(str(case/'source.png'),0);seg=recover_filled(gray,seg,beams['unit'],affected)
            (folder/'augmented-segmentation.json').write_text(json.dumps(seg,indent=2));raw_beams=recover_rails(gray,detect(case/'source.png',seg),seg)
            (folder/'raw-beam-graph.json').write_text(json.dumps(raw_beams,indent=2))
            if args.long_source_beams:raw_beams=recover_long_stems(case/'source.png',raw_beams,seg)
            beams=consolidate(case/'source.png',raw_beams);(folder/'beam-graph.json').write_text(json.dumps(beams,indent=2));graph=build(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,args.glyph_model,args.measured_tuplets);(folder/'source-events.json').write_text(json.dumps(graph,indent=2))
            # The exact original export guard remains active on the rebuilt graph.
            audit=export_candidate(graph,candidate);evidence.update(rebuilt_export_passed_original_guard=True,recovered_clusters=len(seg['filled_chord_cluster_recovery']['accepted']),recovered_rails=raw_beams['positive_cluster_rail_recovery']);(folder/'filled-cluster-guard-recovery.json').write_text(json.dumps(evidence,indent=2))
        accidental_audit=None
        if args.source_accidentals:
            from source_accidentals import plan as plan_accidentals,apply as apply_accidentals
            accidental_plan=plan_accidentals(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,args.glyph_model,graph['targets'])
            (folder/'source-accidentals-plan.json').write_text(json.dumps(accidental_plan,indent=2))
            accidental_audit=apply_accidentals(accidental_plan,candidate,candidate)
            (folder/'pre-accidental-reconstruction-audit.json').write_text(json.dumps({**audit,'stage':'before_ordinary_source_accidental_pass'},indent=2))
        accidental_measures=sorted({c['measure']for c in accidental_audit['changes']})if accidental_audit else[]
        clock_audit=None
        if args.source_clock:
            from source_clock import plan as plan_clock,apply as apply_clock
            clock_plan=plan_clock(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['targets'])
            (folder/'source-clock-plan.json').write_text(json.dumps(clock_plan,indent=2))
            clock_audit=apply_clock(clock_plan,candidate,candidate)
        clock_measures=sorted({c['measure']for c in clock_audit['changed_measures']})if clock_audit else[]
        short_audit=None
        if args.short_octaves:
            from short_octave_source import plan as plan_short_octaves,apply as apply_short_octaves
            short_plan=plan_short_octaves(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,graph['targets'])
            (folder/'short-octave-plan.json').write_text(json.dumps(short_plan,indent=2))
            short_audit=apply_short_octaves(short_plan,candidate,candidate)
        short_measures=sorted({c['measure']for c in short_audit['changes']})if short_audit else[]
        local_audit=None
        if args.local_source_rhythm:
            from partial_source_rhythm import plan as plan_local_rhythm,apply as apply_local_rhythm
            excluded=set(graph['targets'])|set(clock_measures)|set(short_measures)
            local_plan=plan_local_rhythm(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,excluded)
            (folder/'local-source-rhythm-plan.json').write_text(json.dumps(local_plan,indent=2))
            local_audit=apply_local_rhythm(local_plan,candidate,candidate)
        local_measures=sorted({c['measure']for c in local_audit['changed_measures']})if local_audit else[]
        partial_audit=None;partial_measures=[]
        if args.local_source_rhythm and args.measured_tuplets:
            from source_partial_groups import plan as plan_partial_groups,apply as apply_partial_groups
            partial_plan=plan_partial_groups(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph,set(clock_measures)|set(short_measures)|set(local_measures))
            (folder/'partial-source-groups-plan.json').write_text(json.dumps(partial_plan,indent=2))
            partial_audit=apply_partial_groups(partial_plan,graph,candidate,candidate)
            (folder/'partial-source-groups-audit.json').write_text(json.dumps(partial_audit,indent=2))
            partial_measures=[c['measure']for c in partial_audit['changed_measures']]
        if args.source_clock or args.local_source_rhythm:
            from voice_serialization import canonicalize
            canonicalize(candidate,candidate)
        ornament_measures=[]
        if args.source_ornaments:
            from unmeasured_ornaments import plan as ornament_plan
            from ornament_export import apply as apply_ornaments
            proposal=ornament_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph)
            proposal['proposals']=[p for p in proposal['proposals']if p['measure']not in partial_measures]
            (folder/'source-ornaments-plan.json').write_text(json.dumps(proposal,indent=2))
            if proposal['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-editorial-ornaments.musicxml')
                ornament_audit=apply_ornaments(graph,proposal['proposals'],candidate,candidate)
                (folder/'source-ornaments-audit.json').write_text(json.dumps(ornament_audit,indent=2))
                ornament_measures=[p['measure']for p in proposal['proposals']]
        backbone_measures=[];backbone_review=[]
        if args.source_backbone:
            from source_measured_backbone import plan as plan_backbone,apply as apply_backbone
            backbone_plan=plan_backbone(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            (folder/'source-backbone-plan.json').write_text(json.dumps(backbone_plan,indent=2))
            backbone_review=backbone_plan['review']
            if backbone_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-backbone.musicxml')
                backbone_audit=apply_backbone(backbone_plan,candidate,candidate)
                (folder/'source-backbone-audit.json').write_text(json.dumps(backbone_audit,indent=2))
                backbone_measures=[p['measure']for p in backbone_plan['proposals']]
        attack_measures=[];attack_review=[]
        if args.source_attack_clock:
            from source_attack_clock import plan as plan_attack_clock,apply as apply_attack_clock
            attack_plan=plan_attack_clock(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            # Already accepted prior source-clock measures retain ownership.
            attack_plan['proposals']=[p for p in attack_plan['proposals']if p['measure']not in backbone_measures+partial_measures+local_measures+clock_measures]
            attack_review=attack_plan['review'];(folder/'source-attack-clock-plan.json').write_text(json.dumps(attack_plan,indent=2))
            if attack_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-attack-clock.musicxml')
                attack_audit=apply_attack_clock(attack_plan,candidate,candidate)
                (folder/'source-attack-clock-audit.json').write_text(json.dumps(attack_audit,indent=2))
                attack_measures=[p['measure']for p in attack_plan['proposals']]
        beam_pitch_measures=[];beam_pitch_audit={'changes':[],'not_applied':[]}
        if args.source_beam_pitches:
            from source_beam_identity_pitch import plan as plan_beam_pitches,apply as apply_beam_pitches
            beam_pitch_plan=plan_beam_pitches(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            (folder/'source-beam-pitches-plan.json').write_text(json.dumps(beam_pitch_plan,indent=2))
            if beam_pitch_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-beam-pitches.musicxml')
                beam_pitch_audit=apply_beam_pitches(beam_pitch_plan,candidate,candidate)
            (folder/'source-beam-pitches-audit.json').write_text(json.dumps(beam_pitch_audit,indent=2))
            beam_pitch_measures=sorted({p['measure']for p in beam_pitch_audit['changes']})
        stem_role_measures=[];stem_role_audit={'changes':[],'not_applied':[]}
        if args.source_stem_roles:
            from source_independent_stem_roles import plan as plan_stem_roles,apply as apply_stem_roles
            stem_role_plan=plan_stem_roles(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'])
            (folder/'source-stem-roles-plan.json').write_text(json.dumps(stem_role_plan,indent=2))
            if stem_role_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-stem-roles.musicxml')
                stem_role_audit=apply_stem_roles(stem_role_plan,candidate,candidate)
            (folder/'source-stem-roles-audit.json').write_text(json.dumps(stem_role_audit,indent=2))
            stem_role_measures=sorted({p['measure']for p in stem_role_audit['changes']})
        poly_measures=[];poly_audit={'changes':[],'not_applied':[]};poly_review=[]
        if args.source_polyphonic_clock:
            from source_polyphonic_clock import plan as plan_polyphonic,apply as apply_polyphonic
            poly_plan=plan_polyphonic(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'])
            (folder/'source-polyphonic-clock-plan.json').write_text(json.dumps(poly_plan,indent=2));poly_review=poly_plan['review']
            if poly_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-polyphonic-clock.musicxml')
                poly_audit=apply_polyphonic(poly_plan,candidate,candidate)
            (folder/'source-polyphonic-clock-audit.json').write_text(json.dumps(poly_audit,indent=2))
            poly_measures=sorted({p['measure']for p in poly_audit['changes']})
        anchor_measures=[];anchor_audit={'changes':[],'not_applied':[]};anchor_review=[]
        if args.source_anchor_clock:
            from source_anchor_clock import plan as plan_anchor_clock,apply as apply_anchor_clock
            anchor_plan=plan_anchor_clock(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            (folder/'source-anchor-clock-plan.json').write_text(json.dumps(anchor_plan,indent=2));anchor_review=anchor_plan['review']
            if anchor_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-anchor-clock.musicxml')
                anchor_audit=apply_anchor_clock(anchor_plan,candidate,candidate)
            (folder/'source-anchor-clock-audit.json').write_text(json.dumps(anchor_audit,indent=2))
            anchor_measures=sorted({p['measure']for p in anchor_audit['changes']})
        arpeggio_measures=[];arpeggio_audit={'changes':[],'not_applied':[]}
        if args.source_arpeggios:
            from source_arpeggio import plan as plan_arpeggios,apply as apply_arpeggios
            arpeggio_plan=plan_arpeggios(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'])
            (folder/'source-arpeggio-plan.json').write_text(json.dumps(arpeggio_plan,indent=2))
            if arpeggio_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-arpeggios.musicxml')
                arpeggio_audit=apply_arpeggios(arpeggio_plan,candidate,candidate)
            (folder/'source-arpeggio-audit.json').write_text(json.dumps(arpeggio_audit,indent=2))
            arpeggio_measures=sorted({p['measure']for p in arpeggio_audit['changes']})
        closed_octave_measures=[];closed_octave_audit={'changes':[],'not_applied':[],'closed_source_octave_notation_scopes':[]}
        if args.source_closed_octaves:
            from source_closed_octave_transfer import plan as plan_closed_octaves,apply as apply_closed_octaves
            # Original same-image segmentation preserves the source-token
            # provenance used by the atomic octave gate. Other local geometry
            # passes retain their own IDs and complete earlier score edits.
            closed_octave_plan=plan_closed_octaves(case/'source.png',case/'source.musicxml',case/'tokens.json',json.loads((case/'segmentation.json').read_text()))
            (folder/'source-closed-octave-plan.json').write_text(json.dumps(closed_octave_plan,indent=2))
            if closed_octave_plan['transactions']:
                shutil.copy2(candidate,folder/'candidate-before-source-closed-octaves.musicxml')
                closed_octave_audit=apply_closed_octaves(closed_octave_plan,candidate,candidate)
            (folder/'source-closed-octave-audit.json').write_text(json.dumps(closed_octave_audit,indent=2))
            closed_octave_measures=sorted({p['measure']for p in closed_octave_audit['changes']})
        numbered_measures=[];numbered_audit={'changes':[],'withheld':[],'already_correct_measures':[]}
        if args.source_numbered_clock:
            from source_numbered_clock import plan as plan_numbered,apply as apply_numbered
            numbered_plan=plan_numbered(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'])
            (folder/'source-numbered-clock-plan.json').write_text(json.dumps(numbered_plan,indent=2))
            if numbered_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-numbered-clock.musicxml')
                numbered_audit=apply_numbered(numbered_plan,candidate,candidate)
            (folder/'source-numbered-clock-audit.json').write_text(json.dumps(numbered_audit,indent=2))
            numbered_measures=[p['measure']for p in numbered_audit['changes']]
        physical_measures=[];physical_audit={'changes':[],'withheld':[],'already_correct_measures':[]}
        if args.source_physical_role_clock:
            from source_physical_role_clock import plan as plan_physical_roles
            from source_physical_role_export import apply as apply_physical_roles
            physical_plan=plan_physical_roles(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            physical_plan['source_candidate_sha256']=sha(candidate)
            (folder/'source-physical-role-plan.json').write_text(json.dumps(physical_plan,indent=2))
            if physical_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-physical-roles.musicxml')
                physical_audit=apply_physical_roles(physical_plan,candidate,case/'source.png',case/'tokens.json',candidate)
            (folder/'source-physical-role-audit.json').write_text(json.dumps(physical_audit,indent=2))
            physical_measures=[p['measure']for p in physical_audit['changes']]
        alternating_measures=[];alternating_audit={'changes':[],'withheld':[]}
        if args.source_alternating_clock:
            from source_alternating_clock import plan as plan_alternating
            from source_alternating_export import apply as apply_alternating
            alternating_plan=plan_alternating(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-alternating-plan.json').write_text(json.dumps(alternating_plan,indent=2))
            if alternating_plan['proposals']:
                saved=folder/'candidate-before-source-alternating.musicxml';shutil.copy2(candidate,saved)
                alternating_audit=apply_alternating(alternating_plan,saved,candidate)
            (folder/'source-alternating-audit.json').write_text(json.dumps(alternating_audit,indent=2))
            alternating_measures=[p['measure']for p in alternating_audit['changes']]
        physical_staff_measures=[];physical_staff_audit={'changes':[],'withheld':[]}
        if args.source_physical_staff:
            from source_physical_staff import plan as plan_physical_staff,apply as apply_physical_staff
            staff_plan=plan_physical_staff(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'],graph['octave_spans'])
            (folder/'source-physical-staff-plan.json').write_text(json.dumps(staff_plan,indent=2))
            if staff_plan['proposals']:
                saved=folder/'candidate-before-source-physical-staff.musicxml';shutil.copy2(candidate,saved)
                physical_staff_audit=apply_physical_staff(staff_plan,saved,candidate)
            (folder/'source-physical-staff-audit.json').write_text(json.dumps(physical_staff_audit,indent=2))
            physical_staff_measures=sorted({p['measure']for p in physical_staff_audit['changes']})
        shared_measures=[];shared_audit={'changes':[],'withheld':[]}
        if args.source_shared_clock:
            from source_shared_clock import plan as plan_shared
            from source_shared_export import apply as apply_shared
            shared_plan=plan_shared(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-shared-plan.json').write_text(json.dumps(shared_plan,indent=2))
            if shared_plan['proposals']:
                saved=folder/'candidate-before-source-shared.musicxml';shutil.copy2(candidate,saved)
                shared_audit=apply_shared(shared_plan,saved,candidate)
            (folder/'source-shared-audit.json').write_text(json.dumps(shared_audit,indent=2))
            shared_measures=sorted({p['measure']for p in shared_audit['changes']})
        contested_measures=[];contested_audit={'changes':[],'withheld':[]}
        if args.source_contested_role:
            from source_contested_clock import plan as plan_contested
            from source_contested_export import apply as apply_contested
            contested_plan=plan_contested(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-contested-plan.json').write_text(json.dumps(contested_plan,indent=2))
            if contested_plan['proposals']:
                saved=folder/'candidate-before-source-contested.musicxml';shutil.copy2(candidate,saved)
                contested_audit=apply_contested(contested_plan,saved,candidate)
            (folder/'source-contested-audit.json').write_text(json.dumps(contested_audit,indent=2))
            contested_measures=sorted({p['measure']for p in contested_audit['changes']})
        mixed_measures=[];mixed_audit={'changes':[],'withheld':[]}
        if args.source_mixed_clock:
            from source_mixed_clock import plan as plan_mixed
            from source_mixed_export import apply as apply_mixed
            mixed_plan=plan_mixed(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-mixed-plan.json').write_text(json.dumps(mixed_plan,indent=2))
            if mixed_plan['proposals']:
                saved=folder/'candidate-before-source-mixed.musicxml';shutil.copy2(candidate,saved)
                mixed_audit=apply_mixed(mixed_plan,saved,candidate)
            (folder/'source-mixed-audit.json').write_text(json.dumps(mixed_audit,indent=2))
            mixed_measures=sorted({p['measure']for p in mixed_audit['changes']})
        quantized_measures=[];quantized_audit={'changes':[],'withheld':[]}
        if args.source_quantized_clock:
            from source_quantized_clock import plan as plan_quantized
            from source_quantized_export import apply as apply_quantized
            quantized_plan=plan_quantized(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-quantized-plan.json').write_text(json.dumps(quantized_plan,indent=2))
            if quantized_plan['proposals']:
                saved=folder/'candidate-before-source-quantized.musicxml';shutil.copy2(candidate,saved)
                quantized_audit=apply_quantized(quantized_plan,saved,candidate)
            (folder/'source-quantized-audit.json').write_text(json.dumps(quantized_audit,indent=2))
            quantized_measures=sorted({p['measure']for p in quantized_audit['changes']})
        paired_measures=[];paired_audit={'changes':[],'withheld':[]}
        if args.source_paired_clock:
            from source_paired_clock import plan as plan_paired
            from source_paired_export import apply as apply_paired
            paired_plan=plan_paired(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-paired-plan.json').write_text(json.dumps(paired_plan,indent=2))
            if paired_plan['proposals']:
                saved=folder/'candidate-before-source-paired.musicxml';shutil.copy2(candidate,saved)
                paired_audit=apply_paired(paired_plan,saved,candidate)
            (folder/'source-paired-audit.json').write_text(json.dumps(paired_audit,indent=2))
            paired_measures=sorted({p['measure']for p in paired_audit['changes']})
        counterstem_measures=[];counterstem_audit={'changes':[],'withheld':[]}
        if args.source_counterstem_clock:
            from source_counterstem_clock import plan as plan_counterstem
            from source_counterstem_export import apply as apply_counterstem
            counterstem_plan=plan_counterstem(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'],candidate)
            (folder/'source-counterstem-plan.json').write_text(json.dumps(counterstem_plan,indent=2))
            if counterstem_plan['proposals']:
                saved=folder/'candidate-before-source-counterstem.musicxml';shutil.copy2(candidate,saved)
                counterstem_audit=apply_counterstem(counterstem_plan,saved,candidate)
            (folder/'source-counterstem-audit.json').write_text(json.dumps(counterstem_audit,indent=2))
            counterstem_measures=sorted({p['measure']for p in counterstem_audit['changes']})
        rest_measures=[];rest_audit={'changes':[],'withheld':[]}
        if args.source_rest_clocks:
            from source_rest_clock import plan as plan_rests
            from source_rest_export import apply as apply_rests
            rest_plan=plan_rests(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'],candidate)
            (folder/'source-rest-plan.json').write_text(json.dumps(rest_plan,indent=2))
            if rest_plan['proposals']:
                saved=folder/'candidate-before-source-rest.musicxml';shutil.copy2(candidate,saved)
                rest_audit=apply_rests(rest_plan,saved,candidate)
            (folder/'source-rest-audit.json').write_text(json.dumps(rest_audit,indent=2))
            rest_measures=sorted({p['measure']for p in rest_audit['changes']})
        schema.assertValid(etree.parse(str(candidate)))
        row={'case':str(case),'source_sha256':recorded,'candidate':str(candidate),
             'candidate_sha256':sha(candidate),'changed_measures':sorted(set(graph['targets'])|set(accidental_measures)|set(clock_measures)|set(short_measures)|set(local_measures)|set(partial_measures)|set(backbone_measures)|set(attack_measures)|set(beam_pitch_measures)|set(stem_role_measures)|set(poly_measures)|set(anchor_measures)|set(arpeggio_measures)|set(closed_octave_measures)|set(numbered_measures)|set(physical_measures)),
             'cadenza_or_tuplet_reconstruction_measures':graph['targets'],
             'source_accidental_changed_measures':accidental_measures,
             'source_accidental_pitch_changes':accidental_audit['applied_changes']if accidental_audit else 0,
             'source_clock_changed_measures':clock_measures,
             'source_clock_timing_or_voice_changes':len(clock_audit['timing_or_voice_changes'])if clock_audit else 0,
             'short_octave_changed_measures':short_measures,
             'short_octave_pitch_changes':short_audit['applied_changes']if short_audit else 0,
             'local_source_rhythm_changed_measures':local_measures,
             'local_source_rhythm_token_changes':sum(len(p['edits'])for p in local_audit['proposals'])if local_audit else 0,
             'partial_source_group_measures':partial_measures,
             'editorial_ornament_measures':ornament_measures,
             'source_backbone_measures':backbone_measures,
             'source_attack_clock_measures':attack_measures,
             'source_beam_pitch_measures':beam_pitch_measures,
             'source_beam_pitch_changes':len(beam_pitch_audit['changes']),
             'source_beam_pitch_proposals_not_applied':len(beam_pitch_audit['not_applied']),
             'source_stem_role_measures':stem_role_measures,
             'source_stem_role_changes':len(stem_role_audit['changes']),
             'source_stem_role_proposals_not_applied':len(stem_role_audit['not_applied']),
             'source_polyphonic_clock_measures':poly_measures,
             'source_polyphonic_clock_changes':len(poly_audit['changes']),
             'source_polyphonic_clock_proposals_not_applied':len(poly_audit['not_applied']),
             'source_anchor_clock_measures':anchor_measures,
             'source_anchor_clock_changes':len(anchor_audit['changes']),
             'source_anchor_clock_proposals_not_applied':len(anchor_audit['not_applied']),
             'source_arpeggio_measures':arpeggio_measures,
             'source_arpeggio_members_added':sum(p['members_annotated']for p in arpeggio_audit['changes']),
             'source_arpeggio_proposals_not_applied':len(arpeggio_audit['not_applied']),
             'source_physical_role_clock_measures':physical_measures,
             'source_physical_role_clock_withheld':len(physical_audit['withheld']),
             'source_numbered_clock_measures':numbered_measures,
             'source_numbered_clock_withheld':len(numbered_audit['withheld']),
             'source_closed_octave_measures':closed_octave_measures,
             'source_closed_octave_changes':len(closed_octave_audit['changes']),
             'source_closed_octave_notation_scopes':len(closed_octave_audit['closed_source_octave_notation_scopes']),
             'source_closed_octave_transactions_not_applied':len(closed_octave_audit['not_applied']),
             'source_backbone_ratio_basis':'inferred from printed values and physical simultaneous columns; not claimed to be printed numerals',
             'ornament_fixed_duration_claimed':False,
             'mask_head_cores_recovered':len(seg.get('mask_core_recovery',{}).get('added_heads',[])),
             'malformed_heads_removed':len(seg.get('mask_core_recovery',{}).get('removed_invalid_heads',[])),
             'source_beamed_heads':sum(len(a['heads']) for a in graph['attacks']),
             'touching_head_splits':len(seg['touching_head_splits']),
             'source_beam_through_contacts_rejected':len(raw_beams.get('rejected_through_stem_contacts',[])),
             'source_long_stems_recovered':len(raw_beams.get('recovered_actual_long_stems',[])),
             'measured_tuplet_measures':sorted(set(map(int,graph.get('measured_tuplet_measures',{})))|set(partial_measures)|set(backbone_measures)|set(attack_measures)),
             'algorithm_review_items':len(graph['review'])+len(backbone_review)+len(attack_review)+len(poly_review)+len(anchor_review)+sum(len(a.get('review',[]))for a in [accidental_audit,clock_audit,short_audit,local_audit]if a is not None),'xsd_valid':True,
             'voice_written_placeholder_endpoints_equal':all(m['voice_end_placeholders_equal'] for m in audit['measures']if m.get('measure')not in partial_measures+backbone_measures+attack_measures)and all(len(set(m['endpoints'].values()))==1 for m in (partial_audit or{}).get('changed_measures',[])),
             'seconds':round(time.perf_counter()-started,2),'automatic_publication_approved':False}
        row['source_alternating_clock_measures']=alternating_measures
        row['source_alternating_clock_withheld']=len(alternating_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(alternating_measures))
        row['source_physical_staff_measures']=physical_staff_measures
        row['source_physical_staff_withheld']=len(physical_staff_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(physical_staff_measures))
        row['source_shared_clock_measures']=shared_measures
        row['source_shared_clock_withheld']=len(shared_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(shared_measures))
        row['source_contested_role_measures']=contested_measures
        row['source_contested_role_withheld']=len(contested_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(contested_measures))
        row['source_mixed_clock_measures']=mixed_measures
        row['source_mixed_clock_withheld']=len(mixed_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(mixed_measures))
        row['source_quantized_clock_measures']=quantized_measures
        row['source_quantized_clock_withheld']=len(quantized_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(quantized_measures))
        row['source_paired_clock_measures']=paired_measures
        row['source_paired_clock_withheld']=len(paired_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(paired_measures))
        row['source_counterstem_clock_measures']=counterstem_measures
        row['source_counterstem_clock_withheld']=len(counterstem_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(counterstem_measures))
        row['source_rest_clock_measures']=rest_measures
        row['source_rest_clock_withheld']=len(rest_audit['withheld'])
        row['changed_measures']=sorted(set(row['changed_measures'])|set(rest_measures))
        manifest['pages'].append(row)
        assert all(sha(Path(e['path']))==e['sha256'] for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(row),flush=True)
    if args.source_meter:
        from source_meter_context import run as apply_document_meter,validate_sources
        ordered=[{'page':b['page'],'case':b['directory'],'candidate':p['candidate']} for b,p in zip(baseline['pages'],manifest['pages'])]
        manifest['source_meter_document_identity']=validate_sources(ordered)
        meter=apply_document_meter(ordered,out/'source-document-meter')
        for row,evidence in zip(manifest['pages'],meter['pages']):
            file=Path(evidence['candidate']);schema.assertValid(etree.parse(str(file)))
            row['candidate_before_source_meter']=row['candidate'];row['candidate']=str(file);row['candidate_sha256']=sha(file)
            row['source_meter_changed_measures']=sorted({c['measure']for c in evidence['changes']})
            row['changed_measures']=sorted(set(row['changed_measures'])|set(row['source_meter_changed_measures']))
            row['source_meter_context_inferred']=evidence['context'] is not None
            row['source_meter_context_certified']=False
            row['algorithm_review_items']+=len(evidence['review'])+int(bool(evidence['changes']))
        manifest['source_meter_audit']=str((out/'source-document-meter/results.json').resolve())
        assert all(sha(Path(e['path']))==e['sha256'] for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps({'source_document_meter_completed':True,'pages':len(meter['pages']),'changes':sum(len(p['changes'])for p in meter['pages']),'context_certified':False}),flush=True)
    if args.xml_boundaries:
        from homr_xml_boundaries import apply as apply_xml_boundaries
        boundary_dir=out/'xml-boundaries';boundary_dir.mkdir()
        for page_number,row in enumerate(manifest['pages'],1):
            before_record=json.loads(json.dumps(row))
            current=Path(row['candidate']);target=boundary_dir/(Path(row['case']).name+'.musicxml')
            audit=apply_xml_boundaries(current,target,homr_forward_repeat_convention=True)
            schema.assertValid(etree.parse(str(target)))
            audit['pre_boundary_page_record']=before_record
            audit_path=boundary_dir/(Path(row['case']).name+'.audit.json')
            audit_path.write_text(json.dumps(audit,indent=2))
            row['candidate_before_xml_boundaries']=str(current)
            row['candidate']=str(target.resolve());row['candidate_sha256']=sha(target)
            measure_map=audit['measure_maps'][1]
            for key,value in list(row.items()):
                if key.endswith('_measures')and isinstance(value,list)and all(isinstance(v,int)for v in value):
                    row[key]=sorted({measure_map[v]for v in value if v in measure_map})
            row['xml_boundary_changes']=len(audit['changes'])
            row['xml_boundary_audit']=str(audit_path.resolve())
            row['xml_boundary_measure_map']=measure_map
            row['algorithm_review_items']+=len(audit['withheld'])
            row['candidate_index_space']='after proven zero-event boundary containers; source geometry retains original indices'
        assert all(sha(Path(e['path']))==e['sha256']for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps({'xml_boundaries_completed':True,'pages':len(manifest['pages']),'changes':sum(r['xml_boundary_changes']for r in manifest['pages'])}),flush=True)
    if args.source_volta_close:
        from source_volta_close import detect as plan_volta_close,apply as apply_volta_close
        volta_dir=out/'source-volta-close';volta_dir.mkdir()
        for row in manifest['pages']:
            case=Path(row['case']);current=Path(row['candidate']);target=volta_dir/(case.name+'.musicxml')
            closing_plan=plan_volta_close(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',current,row['xml_boundary_measure_map'])
            (volta_dir/(case.name+'.plan.json')).write_text(json.dumps(closing_plan,indent=2))
            if closing_plan['proposals']:apply_volta_close(closing_plan,current,case/'source.png',target)
            else:shutil.copy2(current,target)
            schema.assertValid(etree.parse(str(target)))
            row['candidate_before_source_volta']=str(current);row['candidate']=str(target.resolve());row['candidate_sha256']=sha(target)
            row['source_volta_closed_measures']=sorted({p['end_measure']for p in closing_plan['proposals']})
            row['changed_measures']=sorted(set(row['changed_measures'])|set(row['source_volta_closed_measures']))
            row['algorithm_review_items']+=len(closing_plan['review'])
        assert all(sha(Path(e['path']))==e['sha256']for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps({'source_volta_closed':True,'pages':len(manifest['pages']),'changes':sum(len(r['source_volta_closed_measures'])for r in manifest['pages'])}),flush=True)
if __name__=='__main__':main()
