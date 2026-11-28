"""Build explicit isolated runners; owning 273 inputs stay unchanged."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=json.loads((R/'round67/stack-integrated-frozen.json').read_text())
assert len(frozen)==273 and all(sha(q['path'])==q['sha256'] for q in frozen)
def replace(s,old,new,count=1):
 assert s.count(old)==count,(old,s.count(old));return s.replace(old,new)
for name in ['run_free_cadenza.py','run_source_supported.py']:
 target=O/name;assert not target.exists();s=(R/name).read_text()
 s=replace(s,'ROOT=Path(__file__).resolve().parent','ROOT=Path(__file__).resolve().parents[1]')
 if name=='run_free_cadenza.py':
  s=replace(s,"sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]","sys.path[:0]=[str(ROOT/'round68'),str(ROOT/'experimental'),str(ROOT/'scripts'),str(ROOT/'rhythm')]")
  s=replace(s,'from beam_graph import detect','from beam_graph import detect as detect_before_cluster_rails\nfrom source_cluster_beams import recover as recover_cluster_rails\nfrom source_filled_chord_clusters import augment as recover_filled_clusters\nimport cv2,numpy as np\n\ndef detect(image,seg):\n    return recover_cluster_rails(cv2.imread(str(image),0),detect_before_cluster_rails(image,seg),seg)')
  s=replace(s,"    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()","    ap.add_argument('--no-filled-chord-clusters',action='store_true')\n    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()")
  s=replace(s,"    if args.glyph_model:\n        frozen.extend", "    frozen.extend({'path':str(p),'sha256':sha(p)}for p in [ROOT/'run_free_cadenza.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'])\n    if args.glyph_model:\n        frozen.extend")
  s=replace(s,"              'source_rest_clocks_enabled':args.source_rest_clocks,","              'source_rest_clocks_enabled':args.source_rest_clocks,\n              'filled_chord_clusters_enabled':not args.no_filled_chord_clusters,")
  s=replace(s,"        (folder/'augmented-segmentation.json').write_text(json.dumps(seg,indent=2))", "        if not args.no_filled_chord_clusters:\n            (folder/'segmentation-before-filled-clusters.json').write_text(json.dumps(seg,indent=2))\n            u=float(np.median([(p['source_lines'][-1][1]-p['source_lines'][0][1])/4 for st in seg['staffs']for p in st['points']]))\n            seg=recover_filled_clusters(cv2.imread(str(case/'source.png'),0),seg,u)\n        (folder/'augmented-segmentation.json').write_text(json.dumps(seg,indent=2))")
 else:
  s=replace(s,"ap.add_argument('--no-verified-tie-order',action='store_true');a=ap.parse_args()","ap.add_argument('--no-verified-tie-order',action='store_true');ap.add_argument('--no-filled-chord-clusters',action='store_true');ap.add_argument('--cached-masks',type=Path);a=ap.parse_args()")
  s=replace(s,"set((ROOT/'experimental').glob('*.py'))|{Path(__file__).resolve()}","set((ROOT/'experimental').glob('*.py'))|{ROOT/'run_source_supported.py',Path(__file__).resolve(),ROOT/'round68/run_free_cadenza.py',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'round68/source_cluster_beams.py'}")
  s=replace(s,"'cached_baseline':a.cached_baseline is not None,","'recovery_after_first_run_failure':True,'filled_chord_clusters_enabled':not a.no_filled_chord_clusters,'cached_baseline':a.cached_baseline is not None,")
  s=replace(s,"str(ROOT/'run_free_cadenza.py')","str(ROOT/'round68/run_free_cadenza.py')",2)
  s=replace(s,"*OPTIONS,'--out',str(folder)];(out/f'page-{page:02}-command.json')","*OPTIONS,'--out',str(folder)];cmd+=['--no-filled-chord-clusters']if a.no_filled_chord_clusters else[];cmd+=['--masks',str(a.cached_masks/f'page-{page:02}'/case.name/'masks')]if a.cached_masks and(a.cached_masks/f'page-{page:02}'/case.name/'masks/mapping.json').exists()else[];(out/f'page-{page:02}-command.json')")
  s=replace(s,"    out.mkdir(parents=True,exist_ok=True);validator=schema();", "    if a.cached_stages:ap.error('Isolated recovery must recompute all page corrections; use only --cached-baseline and --cached-masks')\n    out.mkdir(parents=True,exist_ok=True);validator=schema();")
 compile(s,str(target),'exec');target.write_text(s)
new=frozen+[{'path':str(p),'sha256':sha(p)}for p in [O/'run_source_supported.py',O/'run_free_cadenza.py',O/'source_filled_chord_clusters.py',O/'source_cluster_beams.py']]
assert len(new)==277 and len({q['path']for q in new})==277
(O/'isolated-stack-frozen-v1.json').write_text(json.dumps(new,indent=2))
print('Prepared isolated 277-input recovery; original 273 unchanged')
