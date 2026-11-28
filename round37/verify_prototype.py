import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
stack=json.loads((ROOT/'round36/stack-final-frozen.json').read_text());assert len(stack)==144 and all(sha(r['path'])==r['sha256']for r in stack)
controls=json.loads((OUT/'controls/results.json').read_text());assert controls['all_passed']and controls['passed']==14
matrix=json.loads((OUT/'clef-controls/results.json').read_text());assert matrix['passed']==12 and matrix['total']==14 and all(not r['accepted']or r['actual']==r['expected']for r in matrix['rows'])
reg=[json.loads((OUT/f'regression-final-{i}/results.json').read_text())for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)
result={'current144_stack_unchanged':True,'source_controls':[14,14],'clef_matrix_exact_acceptances':[12,14],'clef_matrix_safe_rejections':2,'clef_matrix_false_accepted_sign_line_octave':0,'old_actual_source_pages':33,'proposals':[(r['case'],r['proposed_notes'])for shard in reg for r in shard['rows']if r['proposals']],'whole_score_still_failed':True,'general_goal_complete':False};(OUT/'prototype-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
