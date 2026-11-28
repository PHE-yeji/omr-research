"""Exception-activated source recovery; successful original pages are reusable."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();old=json.loads((R/'round67/stack-integrated-frozen.json').read_text());assert len(old)==273 and all(sha(q['path'])==q['sha256']for q in old)
def replace(s,a,b,count=1):
 assert s.count(a)==count,(a,s.count(a));return s.replace(a,b)
s=(R/'run_free_cadenza.py').read_text();s=replace(s,'ROOT=Path(__file__).resolve().parent','ROOT=Path(__file__).resolve().parents[1]');s=replace(s,"sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]","sys.path[:0]=[str(ROOT/'round68'),str(ROOT/'experimental'),str(ROOT/'scripts'),str(ROOT/'rhythm')]")
s=replace(s,"    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()","    ap.add_argument('--no-filled-chord-recovery',action='store_true')\n    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()")
s=replace(s,"    if args.glyph_model:\n        frozen.extend","    frozen.extend({'path':str(p),'sha256':sha(p)}for p in [ROOT/'run_free_cadenza.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'])\n    if args.glyph_model:\n        frozen.extend")
s=replace(s,"              'source_rest_clocks_enabled':args.source_rest_clocks,","              'source_rest_clocks_enabled':args.source_rest_clocks,\n              'filled_cluster_guard_recovery_enabled':not args.no_filled_chord_recovery,")
anchor="else'free-cadenza.candidate.musicxml');audit=export_candidate(graph,candidate)"
block="""else'free-cadenza.candidate.musicxml')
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
            audit=export_candidate(graph,candidate);evidence.update(rebuilt_export_passed_original_guard=True,recovered_clusters=len(seg['filled_chord_cluster_recovery']['accepted']),recovered_rails=raw_beams['positive_cluster_rail_recovery']);(folder/'filled-cluster-guard-recovery.json').write_text(json.dumps(evidence,indent=2))"""
s=replace(s,anchor,block);target=O/'run_free_cadenza_lazy.py';assert not target.exists();compile(s,str(target),'exec');target.write_text(s)
s=(R/'run_source_supported.py').read_text();s=replace(s,'ROOT=Path(__file__).resolve().parent','ROOT=Path(__file__).resolve().parents[1]');s=replace(s,"ap.add_argument('--no-verified-tie-order',action='store_true');a=ap.parse_args()","ap.add_argument('--no-verified-tie-order',action='store_true');ap.add_argument('--no-filled-chord-recovery',action='store_true');ap.add_argument('--cached-masks',type=Path);a=ap.parse_args()")
s=replace(s,"set((ROOT/'experimental').glob('*.py'))|{Path(__file__).resolve()}","set((ROOT/'experimental').glob('*.py'))|{ROOT/'run_source_supported.py',Path(__file__).resolve(),ROOT/'round68/run_free_cadenza_lazy.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'}")
s=replace(s,"'cached_baseline':a.cached_baseline is not None,","'recovery_after_first_run_failure':True,'filled_cluster_guard_recovery_enabled':not a.no_filled_chord_recovery,'cached_baseline':a.cached_baseline is not None,")
anchor="folder.mkdir();page_manifest=old_manifest"
block="""original_graph=load(Path(old_row['candidate']).parent/'source-events.json');groups={}
                for event in original_graph['extra_events']:
                    if event['kind']=='preserved_note':groups.setdefault((event['token']['measure'],event['token']['staff'],event['source_chord_group']),[]).append(event)
                assert all(ET.fromstring(min(group,key=lambda e:e['source_note_order'])['node_xml']).find('chord')is None for group in groups.values()),'Cannot reuse original stage whose initial export would activate recovery'
                folder.mkdir();page_manifest=old_manifest"""
s=replace(s,anchor,block)
s=replace(s,"cmd=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case'","cmd=[sys.executable,str(ROOT/'round68/run_free_cadenza_lazy.py'),'--case'")
s=replace(s,"*OPTIONS,'--out',str(folder)];(out/f'page-{page:02}-command.json')","*OPTIONS,'--out',str(folder)];cmd+=['--no-filled-chord-recovery']if a.no_filled_chord_recovery else[];cmd+=['--masks',str(a.cached_masks/f'page-{page:02}'/case.name/'masks')]if a.cached_masks and(a.cached_masks/f'page-{page:02}'/case.name/'masks/mapping.json').exists()else[];(out/f'page-{page:02}-command.json')")
target=O/'run_source_supported_lazy.py';assert not target.exists();compile(s,str(target),'exec');target.write_text(s)
new=old+[{'path':str(p),'sha256':sha(p)}for p in [O/'run_source_supported_lazy.py',O/'run_free_cadenza_lazy.py',O/'source_filled_chord_clusters.py',O/'source_cluster_beams.py']];assert len(new)==277 and len({q['path']for q in new})==277;(O/'isolated-lazy-stack-frozen-v1.json').write_text(json.dumps(new,indent=2));print('Frozen 277-input guarded recovery; original273 unchanged')
