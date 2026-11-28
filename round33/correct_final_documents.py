import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
for name in ['finalize.py','REPRODUCE.md','HANDOFF-FINAL.md']:
    p=OUT/name;s=p.read_text(encoding='utf-8')
    for a,b in [('==17','==19'),('[17,17]','[19,19]'),('17/17','19/19'),('17项','19项'),('checks17/17','checks19/19'),('checks17','checks19'),('Final production17','Final production19'),('Final production checks17','Final production checks19'),('生产17','生产19'),('one-line guard skips','guards skip'),('added one guard:','added guards:'),('只有起始反复号','只有起始反复号')]:s=s.replace(a,b)
    s=s.replace('Final production checks19/19.','Final production checks19/19, including preservation of unknown measure/barline metadata.')
    s=s.replace('All other source bytes identical.','A second guard preserves unknown measure/barline metadata; all other source bytes identical.')
    s=s.replace('最终生产19/19保护检查、4/4实际入口结果回放字节一致','最终生产19/19保护检查、4/4实际入口结果回放字节一致；第二页另有1项不支持的空上下文保留复核')
    s=s.replace("'final_guard_only_blocks_ambiguous_empty_forward_repeat':True,","'final_guards_block_ambiguous_empty_forward_repeat_and_unknown_boundary_metadata':True,'unresolved_other_page_boundary_reviews':1,")
    p.write_text(s,encoding='utf-8')
p=OUT/'final-guard-integration.json';r=json.loads(p.read_text());r['only_final_change']='two conservative guards: skip no-event forward-repeat movement and preserve unknown measure/barline metadata';p.write_text(json.dumps(r,indent=2))
